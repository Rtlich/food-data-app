"""
scanner.py — d'une PHOTO à un Score Vert.

1. `read_barcode(image)` : lit le code-barres sur la photo (OpenCV, sans service externe).
   Plusieurs essais (taille, contraste, rotation) car les photos de téléphone sont imparfaites.
2. `find_product(code, df)` : cherche d'abord dans NOS données nettoyées ;
   sinon interroge l'API Open Food Facts pour CE produit seulement (usage autorisé :
   un produit à la fois, jamais de téléchargement en masse).
3. Le Score Vert est calculé par green_score.score_one avec les mêmes règles que le reste.
"""
from __future__ import annotations

import cv2
import numpy as np
import pandas as pd
import requests
from PIL import Image

from green_score import ECO_POINTS, score_one

OFF_URL = "https://world.openfoodfacts.org/api/v2/product/{code}.json"
OFF_FIELDS = ("code,product_name,product_name_fr,brands,quantity,environmental_score_grade,ecoscore_grade,"
              "nutriscore_grade,nova_group,ingredients_analysis_tags,labels_tags,categories_tags,"
              "image_front_small_url")
HEADERS = {"User-Agent": "ScoreVert-StudentProject/1.0 (projet etudiant, usage ponctuel)"}
OUR_CATEGORIES = {"en:biscuits": "biscuits", "en:breakfast-cereals": "breakfast_cereals",
                  "en:chocolates": "chocolates"}

_detector = cv2.barcode.BarcodeDetector()


def valid_gtin(code: str) -> bool:
    """Vérifie la clé de contrôle (dernier chiffre) d'un EAN-8, UPC-A, EAN-13 ou GTIN-14 :
    une lecture fausse est rejetée au lieu d'afficher le mauvais produit."""
    if not code.isdigit() or len(code) not in (8, 12, 13, 14):
        return False
    digits = [int(c) for c in code[:-1]][::-1]
    total = sum(d * (3 if i % 2 == 0 else 1) for i, d in enumerate(digits))
    return (10 - total % 10) % 10 == int(code[-1])


def read_barcode(image: Image.Image) -> str | None:
    """Renvoie le premier code-barres valide trouvé sur la photo, sinon None.

    Le détecteur d'OpenCV rate souvent les codes très nets ou petits : on essaie
    plusieurs versions de l'image (léger flou, rotation) et, pour chacune,
    (a) détection + lecture, puis (b) lecture sur toute l'image comme zone."""
    gray = cv2.cvtColor(np.array(image.convert("RGB")), cv2.COLOR_RGB2GRAY)
    h, w = gray.shape
    if max(h, w) > 1600:                                    # grandes photos : on réduit
        f = 1600 / max(h, w)
        gray = cv2.resize(gray, (int(w * f), int(h * f)), interpolation=cv2.INTER_AREA)
    blur = cv2.GaussianBlur(gray, (5, 5), 0)
    variants = [gray, blur, cv2.equalizeHist(gray),
                cv2.rotate(gray, cv2.ROTATE_90_CLOCKWISE), cv2.rotate(blur, cv2.ROTATE_90_CLOCKWISE)]
    for img in variants:
        ok, infos, _types, _pts = _detector.detectAndDecodeWithType(img)
        found = [c for c in infos if c] if ok else []
        if not found:
            ih, iw = img.shape
            whole = np.array([[[0, ih - 1], [0, 0], [iw - 1, 0], [iw - 1, ih - 1]]], np.float32)
            try:
                ok, infos, _types = _detector.decodeWithType(img, whole)
                found = [c for c in infos if c] if ok else []
            except cv2.error:
                found = []
        for code in found:
            if valid_gtin(code):
                return code
    return None


def _palm_from_tags(tags: list[str]) -> str:
    if "en:palm-oil" in tags:
        return "oui"
    if "en:palm-oil-free" in tags:
        return "non"
    if "en:may-contain-palm-oil" in tags:
        return "peut-être"
    return "inconnu"


def fetch_off(code: str, timeout: float = 8.0) -> dict | None:
    """Un seul produit depuis l'API Open Food Facts. None si introuvable ou hors ligne."""
    try:
        r = requests.get(OFF_URL.format(code=code), params={"fields": OFF_FIELDS},
                         headers=HEADERS, timeout=timeout)
        r.raise_for_status()
        data = r.json()
    except (requests.RequestException, ValueError):
        return None
    if data.get("status") != 1 or not data.get("product"):
        return None
    p = data["product"]
    eco = p.get("environmental_score_grade") or p.get("ecoscore_grade")
    analysis = p.get("ingredients_analysis_tags") or []
    labels = p.get("labels_tags") or []
    cats = p.get("categories_tags") or []
    category = next((v for k, v in OUR_CATEGORIES.items() if k in cats), None)
    nova = p.get("nova_group")
    return {
        "code": code,
        "product_name": p.get("product_name_fr") or p.get("product_name") or "Produit sans nom",
        "brand_main": (p.get("brands") or "Sans marque").split(",")[0].strip(),
        "quantity": p.get("quantity"),
        "environmental_score_grade": eco if eco in ECO_POINTS else None,
        "nutriscore_grade": p.get("nutriscore_grade") if p.get("nutriscore_grade") in list("abcde") else None,
        "nova_filled": int(nova) if nova else None,
        "nova_source": "officiel" if nova else "inconnu",
        "palm_oil": _palm_from_tags(analysis),
        "is_organic": any("organic" in t for t in labels),
        "category": category,
        "categories_tags": cats,
        "image_url": p.get("image_front_small_url"),
        "source": "API Open Food Facts",
    }


def find_product(code: str, df: pd.DataFrame) -> dict | None:
    """Cherche le produit : nos données d'abord, puis l'API. Ajoute le Score Vert."""
    hit = df[df["code"] == code]
    if not hit.empty:
        row = hit.iloc[0].to_dict()
        row["source"] = "données nettoyées"
        nova = row.get("nova_filled")
        row["score"] = score_one(row["environmental_score_grade"], row["palm_oil"],
                                 bool(row["is_organic"]), None if pd.isna(nova) else int(nova))
        return row
    prod = fetch_off(code)
    if prod is None:
        return None
    prod["score"] = score_one(prod["environmental_score_grade"], prod["palm_oil"],
                              prod["is_organic"], prod["nova_filled"])
    prod["green_score"] = prod["score"]["score"]
    # Sous-catégorie : le tag le plus précis du produit qui existe dans nos sous-catégories
    if prod["category"]:
        known = set(df.loc[df["category"] == prod["category"], "sub_category"])
        prod["sub_category"] = next((t for t in reversed(prod["categories_tags"]) if t in known),
                                    "en:" + prod["category"])
    prod["categories_tags"] = ",".join(prod["categories_tags"])   # même format que la base
    return prod
