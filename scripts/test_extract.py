"""Génère la fiche de synthèse du document et l'affiche."""
from docuguard.extract import extract
from docuguard.ingest import load_pdf

pages = load_pdf("data/rapport_onu_2026.pdf")
print("Génération de la fiche (cela peut prendre une minute)...\n")
fiche = extract(pages)

print(f"TITRE : {fiche['titre']}\n")
print(f"RÉSUMÉ : {fiche['resume']}")

rubriques = {
    "points_cles": "POINTS CLÉS",
    "chiffres_cles": "CHIFFRES CLÉS",
    "definitions": "DÉFINITIONS",
    "a_retenir": "À RETENIR",
}
for section, label in rubriques.items():
    print(f"\n{label}")
    for item in fiche[section]:
        print(f"  - {item['text']} (page {item['page']})")
        print(f"      preuve : « {item['quote']} »")

print(f"\nÉLÉMENTS ÉCARTÉS (preuve insuffisante) : {len(fiche['rejetes'])}")
for r in fiche["rejetes"]:
    print(f"  - [{r['section']}] {r['text']}")
    print(f"    raison : {r['raison']}")
    print(f"    citation proposée : « {r['quote']} »")