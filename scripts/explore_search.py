"""Pose quelques questions à l'index et affiche les passages retrouvés."""
from docuguard.index import build_index

print("Construction de l'index...")
index = build_index("data/rapport_onu_2026.pdf")
print(f"{len(index.chunks)} chunks indexés.\n")


# Pour chaque question, un morceau de texte qui prouve que la réponse a été retrouvée.
# None = la question n'a pas de réponse dans le document.
attendus = {
    "Quel pourcentage des besoins humanitaires a été financé ?": "soit 35 %",
    "Combien d'opérations de maintien de la paix l'ONU mène-t-elle ?": "11 opérations de maintien de la paix",
    "Combien de traités multilatéraux ont été déposés en 2025 ?": "654",
    "Quel est le salaire du Secrétaire général ?": None,
}

for question, attendu in attendus.items():
    results = index.search(question)
    print(f"=== {question}")
    for result in results:
        extrait = result["text"][:110]
        print(f"  {result['score']:.3f} | page {result['page']:>2} | {extrait}...")

    if attendu is None:
        print("  -> Question sans réponse : meilleur score =", f"{results[0]['score']:.3f}")
    else:
        trouve = any(attendu in r["text"] for r in results)
        print(f"  -> Réponse ('{attendu}') dans les {len(results)} passages : {trouve}")
    print()