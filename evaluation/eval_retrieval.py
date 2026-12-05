"""Évalue la recherche seule : le passage qui contient la réponse est-il dans le top k ?"""
import json

from docuguard.config import TOP_K
from docuguard.index import build_index
from docuguard.rag import normalize

QUESTIONS_PATH = "evaluation/questions.json"
PDF_PATH = "data/rapport_onu_2026.pdf"


def find_rank(index, question, preuve, mode):
    """Renvoie le rang du premier passage qui contient la preuve (1 = premier), ou None."""
    results = index.search(question, k=len(index.chunks), mode=mode)
    for rang, result in enumerate(results, start=1):
        if normalize(preuve) in normalize(result["text"]):
            return rang
    return None


def main():
    with open(QUESTIONS_PATH, encoding="utf-8") as f:
        questions = json.load(f)
    index = build_index(PDF_PATH)
    avec_reponse = [q for q in questions if q["type"] == "reponse"]

    print(f"{'Question':<70} | dense | hybride")
    rappel = {"dense": 0, "hybrid": 0}
    for q in avec_reponse:
        rangs = {mode: find_rank(index, q["question"], q["preuve"], mode) for mode in rappel}
        for mode, rang in rangs.items():
            rappel[mode] += rang is not None and rang <= TOP_K
        print(f"{q['question'][:70]:<70} | {str(rangs['dense']):>5} | {str(rangs['hybrid']):>7}")

    for mode, trouves in rappel.items():
        print(f"\nRappel@{TOP_K} ({mode}) : {trouves}/{len(avec_reponse)} = {trouves / len(avec_reponse):.0%}")
if __name__ == "__main__":
    main()