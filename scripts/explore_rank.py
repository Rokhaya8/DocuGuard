"""Cherche à quel rang la recherche place les passages qui contiennent la réponse."""
from docuguard.index import build_index

index = build_index("data/rapport_onu_2026.pdf")
attendu = "11 opérations de maintien de la paix"

formulations = [
    "Combien d'opérations de maintien de la paix l'ONU mène-t-elle ?",
    "Combien de missions politiques et d'opérations de maintien de la paix l'ONU compte-t-elle ?",
]

for question in formulations:
    # On demande TOUS les chunks, classés du plus proche au plus éloigné
    results = index.search(question, k=len(index.chunks))
    print(f"=== {question}")
    for rang, r in enumerate(results, start=1):
        if attendu in r["text"]:
            print(f"  Réponse au rang {rang} | score {r['score']:.3f} | page {r['page']}")
    print()