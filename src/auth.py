"""
auth.py — comptes utilisateurs et historique des échanges (SQLite, bibliothèque standard).

Sécurité :
  - le mot de passe n'est JAMAIS stocké : on garde un « hachage » PBKDF2-SHA256
    (200 000 tours, sel aléatoire de 16 octets par utilisateur) ;
  - la comparaison se fait en temps constant (hmac.compare_digest).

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
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "users.db"
ITERATIONS = 200_000
DEMO_USER = ("lea", "Léa", "Lea2002")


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
    return con


def _hash(password: str, salt: bytes) -> bytes:
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, ITERATIONS)


def create_user(username: str, display_name: str, password: str) -> tuple[bool, str]:
    username = username.strip().lower()
    if not re.fullmatch(r"[a-z0-9_.-]{3,30}", username):
        return False, "Identifiant : 3 à 30 caractères (lettres, chiffres, . _ -)."
    if len(password) < 8:
        return False, "Le mot de passe doit faire au moins 8 caractères."
    salt = os.urandom(16)
    try:
        with _conn() as con:
            con.execute("INSERT INTO users VALUES (?, ?, ?, ?, ?)",
                        (username, display_name.strip() or username, salt, _hash(password, salt),
                         datetime.now().isoformat(timespec="seconds")))
    except sqlite3.IntegrityError:
        return False, "Cet identifiant est déjà pris."
    return True, "Compte créé."


def check_login(username: str, password: str) -> str | None:
    """Renvoie le nom affiché si le mot de passe est bon, sinon None."""
    with _conn() as con:
        row = con.execute("SELECT display_name, salt, pwd_hash FROM users WHERE username = ?",
                          (username.strip().lower(),)).fetchone()
    if row and hmac.compare_digest(_hash(password, row[1]), row[2]):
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
        con.execute("INSERT OR REPLACE INTO users VALUES (?, ?, ?, ?, ?)",
                    (username, name, salt, _hash(password, salt), datetime.now().isoformat(timespec="seconds")))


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
