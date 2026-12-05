"""Pose quelques questions à DocuGuard et affiche ses réponses."""
from docuguard.index import build_index
from docuguard.rag import ask

index = build_index("data/rapport_onu_2026.pdf")

questions = [
    "Quel pourcentage des besoins humanitaires a été financé ?",
    "Combien de traités multilatéraux ont été déposés en 2025 ?",
    "Combien d'opérations de maintien de la paix l'ONU mène-t-elle ?",
    "Quel est le salaire du Secrétaire général ?",
    "Quelle est la meilleure recette de croissants ?",
]

for question in questions:
    result = ask(index, question)
    print(f"=== {question}")
    print(f"Réponse : {result['answer']}")
    if result["quote"]:
        print(f"Citation (page {result['page']} du PDF) : « {result['quote']} »")
    print(f"Statut : {result['reason']}")
    print()