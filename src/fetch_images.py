"""
fetch_images.py — pré-charge les photos des produits les plus populaires (optionnel).

Pourquoi : l'appli affiche la photo de chaque produit, demandée à l'API Open Food Facts
produit par produit. L'API limite à 100 produits par minute : on pré-charge donc, lentement
(1 requête par seconde), les N produits les plus populaires, pour que la démo soit fluide.
Résultat : data/clean/images.json (code -> adresse de la photo), lu par ui.product_image.

Lancer :  python src/fetch_images.py  [N=400]
"""
import json
import sys
import time

import pandas as pd

from config import APP_FILE, CLEAN_DIR
from scanner import ImageUnavailable, fetch_image

OUT = CLEAN_DIR / "images.json"


def main(n: int = 400) -> None:
    df = pd.read_parquet(APP_FILE, columns=["code", "category", "popularity"])
    # les plus populaires de chaque rayon, pour que chaque rayon ait ses photos
    top = (df.sort_values("popularity", ascending=False).groupby("category").head(n // 3)["code"].astype(str))
    store = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    todo = [c for c in top if c not in store]
    print(f"{len(store)} photos déjà connues, {len(todo)} à chercher")
    for i, code in enumerate(todo, 1):
        for attempt in range(3):
            try:
                store[code] = fetch_image(code)
                break
            except ImageUnavailable:
                time.sleep(60)          # quota atteint : on attend une minute
        time.sleep(1.0)
        if i % 25 == 0:
            OUT.write_text(json.dumps(store), encoding="utf-8")
            print(f"  {i}/{len(todo)}")
    OUT.write_text(json.dumps(store), encoding="utf-8")
    print(f"OK : {sum(1 for v in store.values() if v)} photos sur {len(store)} produits -> {OUT}")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 400)
