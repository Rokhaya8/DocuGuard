"""Affiche ce que PyMuPDF extrait du PDF, pour l'observer avant de le découper."""
from docuguard.ingest import load_pdf

pages = load_pdf("data/rapport_onu_2026.pdf")

print(f"Nombre de pages gardées : {len(pages)}")
total = sum(len(p["text"]) for p in pages)
print(f"Nombre total de caractères : {total}\n")

for position, p in enumerate(pages):
    print(f"pages[{position:>2}] -> page {p['page']:>2} du PDF : {len(p['text']):>5} caractères")

# On cherche la page par son numéro dans le PDF, pas par sa position
page_20 = next(p for p in pages if p["page"] == 20)
print("\n===== Texte nettoyé de la page 20 =====")
print(page_20["text"])

print("\n'coordonné' recollé :", "avons coordonné" in page_20["text"])
print("'coor donné' encore présent :", "coor donné" in page_20["text"])