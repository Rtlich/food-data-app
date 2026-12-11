"""
ui.py — briques d'interface partagées par toutes les pages de l'appli.

  - chargement des données (mis en cache : lu une seule fois par Streamlit) ;
  - injection du design (assets/style.css) ;
  - composants HTML : badges éco-score / Nutri-Score, anneau de Score Vert animé,
    cartes produit, bandeau d'en-tête.
"""
from __future__ import annotations

import html
import json
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
import streamlit as st

from chatbot import ProductIndex
from config import APP_FILE, APP_LOG, SOURCE_MENTION
from green_score import add_green_score, score_label
from scanner import ImageUnavailable, fetch_image

ROOT = Path(__file__).resolve().parent.parent
APP_NAME = "EcoBite"
SLOGAN = "Chaque bouchée compte."
VIDEO = ROOT / "assets" / "ecobite_intro.mp4"
PRIVACY_EMAILS = ["r_tlich@stu-psbedu.paris", "sabrine.bendimerad1@gmail.com"]   # contact RGPD
GOAL = 30            # objectif de points : +30 = on passe à un produit au score excellent
ECO_COLORS = {"a-plus": ("#00703c", "#fff"), "a": ("#1e8f4e", "#fff"), "b": ("#60ac0e", "#fff"),
              "c": ("#eeae0e", "#16302b"), "d": ("#ff6f1e", "#fff"), "e": ("#df1f1f", "#fff"),
              "f": ("#8c1d18", "#fff")}
NUTRI_COLORS = {"a": ("#038141", "#fff"), "b": ("#85bb2f", "#fff"), "c": ("#fecb02", "#16302b"),
                "d": ("#ee8100", "#fff"), "e": ("#e63e11", "#fff")}
ECO_TXT = {"a-plus": "A+", "a": "A", "b": "B", "c": "C", "d": "D", "e": "E", "f": "F"}
CAT_EMOJI = {"biscuits": "🍪", "breakfast_cereals": "🥣", "chocolates": "🍫"}
CAT_FR = {"biscuits": "Biscuits", "breakfast_cereals": "Céréales", "chocolates": "Chocolats"}
PALM_TXT = {"oui": ("🌴 Avec huile de palme", "bad"), "non": ("✅ Sans huile de palme", "good"),
            "peut-être": ("⚠️ Huile de palme possible", "warn"), "inconnu": ("❔ Palme : inconnu", "neutral")}


# =============================================================================
# Données
# =============================================================================
@st.cache_data(show_spinner="Chargement des produits…")
def load_products() -> pd.DataFrame:
    return add_green_score(pd.read_parquet(APP_FILE))


@st.cache_resource(show_spinner="Préparation de la recherche…")
def product_index() -> ProductIndex:
    return ProductIndex(load_products())


IMAGES_FILE = ROOT / "data" / "clean" / "images.json"   # code -> adresse de la photo ("" = pas de photo)
_images_lock = threading.Lock()


@st.cache_resource
def _image_store() -> dict:
    """Photos déjà connues, gardées sur disque : une photo n'est demandée qu'une fois à Open Food Facts."""
    return json.loads(IMAGES_FILE.read_text(encoding="utf-8")) if IMAGES_FILE.exists() else {}


def product_image(code: str) -> str | None:
    """Photo du produit (Open Food Facts). None si inconnue ou si l'API ne répond pas pour l'instant."""
    store, code = _image_store(), str(code)
    if code not in store:
        try:
            url = fetch_image(code)
        except ImageUnavailable:
            return None                     # pas mémorisé : on réessaiera plus tard
        with _images_lock:
            store[code] = url
            try:
                IMAGES_FILE.write_text(json.dumps(store), encoding="utf-8")
            except OSError:
                pass
    return store[code] or None


def images_for(codes) -> dict:
    """Photos de plusieurs produits (quelques-unes en parallèle, 12 au plus par page)."""
    codes = [str(c) for c in codes]
    with ThreadPoolExecutor(max_workers=4) as pool:
        return dict(zip(codes, pool.map(product_image, codes)))


@st.cache_data
def load_prep_log() -> pd.DataFrame:
    return pd.read_csv(APP_LOG)


# =============================================================================
# Design
# =============================================================================
def inject_css() -> None:
    css = (ROOT / "assets" / "style.css").read_text(encoding="utf-8")
    st.html(f"<style>{css}</style>")


def footer() -> None:
    st.markdown(f"<div class='sv-footer'>{logo_svg('icon', 22)} <b>{APP_NAME}</b> · {SLOGAN} · "
                f"Projet M1 · {SOURCE_MENTION}</div>", unsafe_allow_html=True)
    _, mid, _ = st.columns([2, 1, 2])
    mid.page_link("pages/7_confidentialite.py", label="Confidentialité (RGPD)", icon="🔒", width="stretch")


def privacy_contact() -> str:
    """Contact du responsable du traitement (RGPD, art. 13) : PRIVACY_CONTACT dans les secrets
    pour le remplacer, sinon les adresses de l'équipe ci-dessous."""
    try:
        if "PRIVACY_CONTACT" in st.secrets:
            return str(st.secrets["PRIVACY_CONTACT"])
    except Exception:
        pass
    return " ou ".join(f"[{m}](mailto:{m})" for m in PRIVACY_EMAILS)


def logo_svg(kind: str = "full", width: int = 260) -> str:
    """Logo EcoBite en SVG intégré : kind = full | white | icon."""
    name = {"full": "logo.svg", "white": "logo_white.svg", "icon": "logo_icon.svg"}[kind]
    svg = (ROOT / "assets" / name).read_text(encoding="utf-8")
    # identifiants uniques : plusieurs logos sur la même page ne doivent pas se mélanger
    svg = svg.replace('id="g"', f'id="g{kind}"').replace("url(#g)", f"url(#g{kind})")
    svg = svg.replace('id="l"', f'id="l{kind}"').replace("url(#l)", f"url(#l{kind})")
    svg = svg.replace('id="b0"', f'id="b{kind}"').replace("url(#b0)", f"url(#b{kind})")
    return svg.replace("<svg ", f"<svg width='{width}' style='vertical-align:middle;max-width:100%;height:auto' ", 1)


def gain_level(gain: float) -> tuple[str, str]:
    """Ce que veut dire un gain de points : (texte, style)."""
    if gain >= GOAL:
        return "échange excellent ⭐", "top"
    if gain >= 10:
        return "bon échange", "good"
    return "petit pas", "small"


def points_explainer() -> str:
    """Encadré : le concept d'échange et ce que valent les points."""
    return f"""
<div class="sv-explain">
  <div class="sv-explain-title">🔄 Le concept d'échange</div>
  <p>Tu gardes tes habitudes : on te propose un produit <b>du même type</b> (un cookie pour un cookie),
  avec un <b>Nutri-Score égal ou meilleur</b>, mais <b>plus vert</b>. La différence de Score Vert entre
  les deux, ce sont les <b>points que tu fais gagner à la planète</b>.</p>
  <div class="sv-scale">
    <div class="sv-scale-step sv-lvl-small"><b>+1 à +9</b><span>petit pas</span></div>
    <div class="sv-scale-step sv-lvl-good"><b>+10 à +29</b><span>bon échange</span></div>
    <div class="sv-scale-step sv-lvl-top"><b>+{GOAL} et plus</b><span>⭐ tu passes à un produit au score excellent</span></div>
  </div>
</div>"""


def hero(title: str, subtitle: str, emoji: str = "🌱") -> None:
    st.markdown(f"""
<div class="sv-hero">
  <div class="sv-leaves"><span>🍃</span><span>🌿</span><span>🍃</span><span>🌱</span></div>
  <div class="sv-hero-brand">{logo_svg('icon', 26)} {APP_NAME}</div>
  <div class="sv-hero-emoji">{emoji}</div>
  <h1>{title}</h1>
  <p>{subtitle}</p>
</div>""", unsafe_allow_html=True)


def esc(x) -> str:
    return html.escape(str(x)) if x is not None and not (isinstance(x, float) and pd.isna(x)) else ""


# =============================================================================
# Composants
# =============================================================================
def eco_badge(grade: str | None) -> str:
    if grade not in ECO_COLORS:
        return "<span class='sv-badge' style='background:#d9dfdc;color:#16302b'>Éco ?</span>"
    bg, fg = ECO_COLORS[grade]
    return f"<span class='sv-badge' style='background:{bg};color:{fg}'>Éco-score {ECO_TXT[grade]}</span>"


def nutri_badge(grade: str | None) -> str:
    if grade not in NUTRI_COLORS:
        return "<span class='sv-badge' style='background:#d9dfdc;color:#16302b'>Nutri ?</span>"
    bg, fg = NUTRI_COLORS[grade]
    return f"<span class='sv-badge' style='background:{bg};color:{fg}'>Nutri-Score {grade.upper()}</span>"


def chip(text: str, kind: str = "neutral") -> str:
    return f"<span class='sv-chip sv-chip-{kind}'>{esc(text)}</span>"


def score_ring(score: float | None, size: int = 132, label: bool = True) -> str:
    """Anneau SVG qui se remplit (animation CSS) jusqu'au Score Vert."""
    txt, color = score_label(score)
    val = 0 if score is None or pd.isna(score) else float(score)
    r = 52
    circ = 2 * 3.14159 * r
    off = circ * (1 - val / 100)
    shown = "?" if score is None or pd.isna(score) else f"{val:.0f}"
    return f"""
<div class="sv-ring" style="width:{size}px">
  <svg viewBox="0 0 120 120" width="{size}" height="{size}">
    <circle cx="60" cy="60" r="{r}" class="sv-ring-bg"/>
    <circle cx="60" cy="60" r="{r}" class="sv-ring-fg" stroke="{color}"
            style="--circ:{circ:.1f};--off:{off:.1f};stroke-dasharray:{circ:.1f};stroke-dashoffset:{off:.1f}"/>
  </svg>
  <div class="sv-ring-val"><b>{shown}</b><small>/100</small></div>
  {f"<div class='sv-ring-label' style='color:{color}'>{txt}</div>" if label else ""}
</div>"""


def product_tags(p) -> str:
    palm_txt, palm_kind = PALM_TXT.get(p.get("palm_oil", "inconnu"), PALM_TXT["inconnu"])
    nova = p.get("nova_filled")
    tags = [eco_badge(p.get("environmental_score_grade")), nutri_badge(p.get("nutriscore_grade")),
            chip(palm_txt, palm_kind)]
    if p.get("is_organic"):
        tags.append(chip("🌾 Bio", "good"))
    if nova is not None and not pd.isna(nova):
        est = " (estimé)" if p.get("nova_source") == "estimé" else ""
        tags.append(chip(f"NOVA {int(nova)}{est}", "good" if nova <= 2 else "warn" if nova == 3 else "neutral"))
    else:
        tags.append(chip("NOVA inconnu", "neutral"))
    if p.get("nutrition_suspect"):
        tags.append(chip("⚠️ valeurs nutritionnelles à vérifier", "warn"))
    return " ".join(tags)


def _compact(html_: str) -> str:
    """Retire l'indentation et les lignes vides : sinon Markdown prend du HTML indenté pour du code."""
    return "\n".join(line.strip() for line in html_.splitlines() if line.strip())


def product_photo(url: str | None, cat: str | None) -> str:
    if url:
        return f"<div class='sv-photo'><img src='{esc(url)}' alt='photo du produit' loading='lazy'></div>"
    return f"<div class='sv-photo sv-photo-empty'>{CAT_EMOJI.get(cat, '🛒')}</div>"


def product_card(p, gain: float | None = None, rank: int | None = None, highlight: bool = False,
                 image: str | None = None, photo: bool = True) -> str:
    cat = p.get("category")
    if photo and image is None:
        image = p.get("image_url") or (product_image(str(p.get("code"))) if p.get("code") else None)
    qty = f" · {esc(p.get('quantity'))}" if p.get("quantity") else ""
    gain_html, gain_line = "", ""
    if gain is not None:
        txt, lvl = gain_level(gain)
        gain_html = f"<div class='sv-gain sv-lvl-{lvl}' title='{txt}'>+{gain:.0f} pts</div>"
        sc = p.get("green_score")
        if sc is not None and not pd.isna(sc) and sc >= 75:
            hint = " · produit au score excellent ✅"
        elif gain >= GOAL:
            hint = ""
        else:
            hint = f" · encore +{GOAL - gain:.0f} pour un échange excellent"
        gain_line = f"<div class='sv-gain-line sv-lvl-{lvl}-txt'>🌱 +{gain:.0f} points de Score Vert · {txt}{hint}</div>"
    rank_html = f"<div class='sv-rank'>#{rank}</div>" if rank else ""
    html_ = f"""
<div class="sv-card {'sv-card-hl' if highlight else ''}">
  {rank_html}{gain_html}
  <div class="sv-card-body">
    {product_photo(image, cat) if photo else ""}
    <div class="sv-card-info">
      <div class="sv-card-cat">{CAT_EMOJI.get(cat, '🛒')} {CAT_FR.get(cat, 'Produit')}{qty}</div>
      <div class="sv-card-name">{esc(p.get('product_name'))}</div>
      <div class="sv-card-brand">{esc(p.get('brand_main'))}</div>
      <div class="sv-card-tags">{product_tags(p)}</div>
      {gain_line}
    </div>
    {score_ring(p.get('green_score'), size=104)}
  </div>
</div>"""
    return _compact(html_)


def tile(p, image: str | None) -> str:
    """Vignette du catalogue : grande photo, nom, badges et Score Vert."""
    cat = p.get("category")
    txt, color = score_label(p.get("green_score"))
    sc = p.get("green_score")
    shown = "?" if sc is None or pd.isna(sc) else f"{sc:.0f}"
    return f"""
<div class="sv-tile">
  <div class="sv-tile-img">{f"<img src='{esc(image)}' alt='photo' loading='lazy'>" if image else f"<span>{CAT_EMOJI.get(cat, '🛒')}</span>"}
    <div class="sv-tile-score" style="background:{color}"><b>{shown}</b><small>/100</small></div>
  </div>
  <div class="sv-tile-body">
    <div class="sv-card-cat">{CAT_EMOJI.get(cat, '🛒')} {CAT_FR.get(cat, 'Produit')}</div>
    <div class="sv-tile-name">{esc(p.get('product_name'))}</div>
    <div class="sv-card-brand">{esc(p.get('brand_main'))} · <span style="color:{color};font-weight:700">{txt}</span></div>
    <div class="sv-card-tags">{eco_badge(p.get('environmental_score_grade'))} {nutri_badge(p.get('nutriscore_grade'))}</div>
  </div>
</div>"""


def kpi(value: str, label: str, icon: str) -> str:
    return f"<div class='sv-kpi'><div class='sv-kpi-icon'>{icon}</div><div class='sv-kpi-val'>{value}</div>" \
           f"<div class='sv-kpi-label'>{label}</div></div>"


def fmt_int(n: int) -> str:
    return f"{n:,}".replace(",", " ")
