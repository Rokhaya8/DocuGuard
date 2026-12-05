"""Évalue la recherche seule : le passage qui contient la réponse est-il dans le top k ?"""
import json

from docuguard.config import TOP_K
from docuguard.index import build_index
from docuguard.rag import normalize

QUESTIONS_PATH = "evaluation/questions.json"
PDF_PATH = "data/rapport_onu_2026.pdf"


def find_rank(index, question, preuve):
    """Renvoie le rang du premier passage qui contient la preuve (1 = premier), ou None."""
    results = index.search(question, k=len(index.chunks))  # tous les chunks, classés
    for rang, result in enumerate(results, start=1):
        if normalize(preuve) in normalize(result["text"]):
            return rang
    return None


def main():
    with open(QUESTIONS_PATH, encoding="utf-8") as f:
        questions = json.load(f)
    index = build_index(PDF_PATH)

    avec_reponse = [q for q in questions if q["type"] == "reponse"]
    trouves = 0
    for q in avec_reponse:
        rang = find_rank(index, q["question"], q["preuve"])
        dans_top_k = rang is not None and rang <= TOP_K
        trouves += dans_top_k
        statut = "OK   " if dans_top_k else "RATÉ "
        print(f"{statut} | rang {str(rang):>4} | {q['question']}")

    print(f"\nRappel@{TOP_K} : {trouves}/{len(avec_reponse)} = {trouves / len(avec_reponse):.0%}")


if __name__ == "__main__":
    main()