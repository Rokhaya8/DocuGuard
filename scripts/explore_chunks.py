"""Affiche le résultat du découpage, pour vérifier les chunks."""
from docuguard.ingest import chunk_pages, load_pdf

pages = load_pdf("data/rapport_onu_2026.pdf")
chunks = chunk_pages(pages)

sizes = [len(c["text"]) for c in chunks]
print(f"Nombre de chunks : {len(chunks)}")
print(f"Taille min / moyenne / max : {min(sizes)} / {sum(sizes) // len(sizes)} / {max(sizes)}\n")

# Les chunks de la page 20, pour voir où le découpage a coupé
for c in chunks:
    if c["page"] == 20:
        print(f"--- Chunk {c['id']} (page {c['page']}, {len(c['text'])} caractères) ---")
        print(c["text"])
        print()