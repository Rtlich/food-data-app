"""
auth.py — comptes utilisateurs et historique des échanges (SQLite, bibliothèque standard).

Sécurité :
  - le mot de passe n'est JAMAIS stocké : on garde un « hachage » PBKDF2-SHA256
    (200 000 tours, sel aléatoire de 16 octets par utilisateur) ;
  - la comparaison se fait en temps constant (hmac.compare_digest).

RGPD (voir docs/RGPD.md et la page « Confidentialité ») :
  - minimisation : on ne demande ni e-mail, ni nom de famille, ni date de naissance ;
    seulement un identifiant (pseudonyme possible), un prénom facultatif et un mot de passe ;
  - consentement à la politique de confidentialité enregistré (date + version) à l'inscription ;
  - droits de la personne dans l'appli : accès / portabilité (export JSON), rectification,
    effacement (suppression du compte et de tout l'historique), limitation (vider le panier) ;
  - durée de conservation : compte supprimé automatiquement après 12 mois sans connexion.

Limite à connaître : sur Streamlit Community Cloud, le disque est effacé quand l'appli
redémarre. Les comptes créés en ligne sont donc temporaires (suffisant pour une démo) ;
le compte de démonstration « lea » est recréé automatiquement.
"""
from __future__ import annotations

import hashlib
import hmac
import os
import re
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "users.db"
ITERATIONS = 200_000
DEMO_USER = ("lea", "Léa", "Lea2002")
POLICY_VERSION = "2026-12"        # version de la politique de confidentialité acceptée
RETENTION_DAYS = 365              # suppression automatique après 12 mois sans connexion


def _conn() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB_PATH)
    con.execute("""CREATE TABLE IF NOT EXISTS users (
        username TEXT PRIMARY KEY, display_name TEXT NOT NULL,
        salt BLOB NOT NULL, pwd_hash BLOB NOT NULL, created_at TEXT NOT NULL)""")
    con.execute("""CREATE TABLE IF NOT EXISTS swaps (
        id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT NOT NULL,
        from_code TEXT, from_name TEXT, to_code TEXT, to_name TEXT,
        gain REAL, created_at TEXT NOT NULL)""")
    # colonnes ajoutées pour le RGPD (migration douce des bases existantes)
    cols = {r[1] for r in con.execute("PRAGMA table_info(users)")}
    for col in ("consent_at", "consent_version", "last_login"):
        if col not in cols:
            con.execute(f"ALTER TABLE users ADD COLUMN {col} TEXT")
    return con


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _hash(password: str, salt: bytes) -> bytes:
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, ITERATIONS)


def create_user(username: str, display_name: str, password: str, consent: bool = False) -> tuple[bool, str]:
    username = username.strip().lower()
    if not consent:
        return False, "Merci d'accepter la politique de confidentialité pour créer un compte."
    if not re.fullmatch(r"[a-z0-9_.-]{3,30}", username):
        return False, "Identifiant : 3 à 30 caractères (lettres, chiffres, . _ -)."
    if len(password) < 8:
        return False, "Le mot de passe doit faire au moins 8 caractères."
    salt = os.urandom(16)
    try:
        with _conn() as con:
            con.execute("INSERT INTO users (username, display_name, salt, pwd_hash, created_at, consent_at, "
                        "consent_version, last_login) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                        (username, display_name.strip()[:40] or username, salt, _hash(password, salt),
                         _now(), _now(), POLICY_VERSION, _now()))
    except sqlite3.IntegrityError:
        return False, "Cet identifiant est déjà pris."
    return True, "Compte créé."


def check_login(username: str, password: str) -> str | None:
    """Renvoie le nom affiché si le mot de passe est bon, sinon None."""
    with _conn() as con:
        row = con.execute("SELECT display_name, salt, pwd_hash FROM users WHERE username = ?",
                          (username.strip().lower(),)).fetchone()
    if row and hmac.compare_digest(_hash(password, row[1]), row[2]):
        with _conn() as con:
            con.execute("UPDATE users SET last_login = ? WHERE username = ?", (_now(), username.strip().lower()))
        return row[0]
    return None


def ensure_demo_user() -> None:
    """Crée le compte de démo, ou remet son mot de passe s'il a changé dans DEMO_USER.
    (Le compte de démo n'est pas soumis à la règle des 8 caractères des comptes créés par formulaire.)"""
    username, name, password = DEMO_USER
    if check_login(username, password):
        return
    salt = os.urandom(16)
    with _conn() as con:
        con.execute("INSERT OR REPLACE INTO users (username, display_name, salt, pwd_hash, created_at, "
                    "consent_version) VALUES (?, ?, ?, ?, ?, ?)",
                    (username, name, salt, _hash(password, salt), _now(), "démo"))


def save_swap(username: str, from_code: str, from_name: str, to_code: str, to_name: str, gain: float) -> None:
    with _conn() as con:
        con.execute("INSERT INTO swaps (username, from_code, from_name, to_code, to_name, gain, created_at) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (username, from_code, from_name, to_code, to_name, float(gain),
                     datetime.now().isoformat(timespec="seconds")))


def list_swaps(username: str) -> list[dict]:
    with _conn() as con:
        rows = con.execute("SELECT id, from_code, from_name, to_code, to_name, gain, created_at FROM swaps "
                           "WHERE username = ? ORDER BY id DESC", (username,)).fetchall()
    keys = ["id", "from_code", "from_name", "to_code", "to_name", "gain", "created_at"]
    return [dict(zip(keys, r)) for r in rows]


def delete_swap(username: str, swap_id: int) -> None:
    with _conn() as con:
        con.execute("DELETE FROM swaps WHERE username = ? AND id = ?", (username, swap_id))


# =============================================================================
# RGPD : droits des personnes et durée de conservation
# =============================================================================
def get_profile(username: str) -> dict | None:
    """Droit d'accès : tout ce que l'appli garde sur la personne (sauf le hachage du mot de passe)."""
    with _conn() as con:
        row = con.execute("SELECT username, display_name, created_at, consent_at, consent_version, last_login "
                          "FROM users WHERE username = ?", (username,)).fetchone()
    keys = ["identifiant", "prenom", "compte_cree_le", "consentement_le", "version_politique", "derniere_connexion"]
    return dict(zip(keys, row)) if row else None


def export_user_data(username: str) -> dict:
    """Droit à la portabilité : export lisible par une machine (JSON)."""
    return {"application": "EcoBite", "exporte_le": _now(), "profil": get_profile(username),
            "mot_de_passe": "non exporté : seul un hachage PBKDF2-SHA256 salé est conservé",
            "echanges": list_swaps(username)}


def update_display_name(username: str, display_name: str) -> None:
    """Droit de rectification."""
    with _conn() as con:
        con.execute("UPDATE users SET display_name = ? WHERE username = ?",
                    (display_name.strip()[:40] or username, username))


def change_password(username: str, old: str, new: str) -> tuple[bool, str]:
    if check_login(username, old) is None:
        return False, "Mot de passe actuel incorrect."
    if len(new) < 8:
        return False, "Le nouveau mot de passe doit faire au moins 8 caractères."
    salt = os.urandom(16)
    with _conn() as con:
        con.execute("UPDATE users SET salt = ?, pwd_hash = ? WHERE username = ?", (salt, _hash(new, salt), username))
    return True, "Mot de passe modifié."


def clear_swaps(username: str) -> None:
    with _conn() as con:
        con.execute("DELETE FROM swaps WHERE username = ?", (username,))


def delete_account(username: str) -> None:
    """Droit à l'effacement : le compte et tout son historique sont supprimés définitivement."""
    with _conn() as con:
        con.execute("DELETE FROM swaps WHERE username = ?", (username,))
        con.execute("DELETE FROM users WHERE username = ?", (username,))


def purge_inactive(days: int = RETENTION_DAYS) -> int:
    """Durée de conservation : supprime les comptes sans connexion depuis `days` jours (sauf la démo)."""
    limit = (datetime.now() - timedelta(days=days)).isoformat(timespec="seconds")
    with _conn() as con:
        old = [r[0] for r in con.execute(
            "SELECT username FROM users WHERE username != ? AND COALESCE(last_login, created_at) < ?",
            (DEMO_USER[0], limit))]
        for u in old:
            con.execute("DELETE FROM swaps WHERE username = ?", (u,))
            con.execute("DELETE FROM users WHERE username = ?", (u,))
    return len(old)
