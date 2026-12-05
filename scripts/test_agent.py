"""Envoie des demandes variées à l'agent et observe ses choix d'outils."""
import time

from docuguard.agent import build_agent, run_agent
from docuguard.index import build_index

index = build_index("data/rapport_onu_2026.pdf")
agent = build_agent(index)

demandes = [
    "Combien de traités multilatéraux ont été déposés en 2025 ?",
    "Fais-moi une fiche de révision de ce document.",
    "Est-il vrai que 98 millions de personnes ont bénéficié d'une aide humanitaire ?",
    "Quel est le salaire du Secrétaire général ?",
]

for demande in demandes:
    print(f"=== {demande}")
    result = run_agent(agent, demande, index.pages)
    print(f"Outils utilisés : {result['tools_used'] or 'aucun'}")
    print(f"Réponse :\n{result['answer']}\n")

    verif = result["verification"]
    nb_ok = sum(c["ok"] for c in verif["citations"])
    print(f"Vérification : {nb_ok}/{len(verif['citations'])} citations exactes à la bonne page")
    for c in verif["citations"]:
        if not c["ok"]:
            print(f"  ✗ page annoncée {c['page_annoncee']}, trouvée {c['page_trouvee']} : « {c['quote'][:80]}… »")
    if verif["pages_non_justifiees"]:
        print(f"  ✗ pages mentionnées sans citation vérifiée : {verif['pages_non_justifiees']}")
    print()
    time.sleep(10)