"""Évalue les réponses de DocuGuard (fonction ask) sur le jeu de test."""
import json
import os
import time
from collections import Counter
from datetime import datetime

from google.genai import errors as genai_errors

from docuguard.config import GEMINI_MODEL, TOP_K
from docuguard.extract import numbers_in
from docuguard.index import build_index
from docuguard.rag import ABSENT, ask
from docuguard.config import GEMINI_MODEL, SEARCH_MODE, TOP_K

QUESTIONS_PATH = "evaluation/questions.json"
PDF_PATH = "data/rapport_onu_2026.pdf"
RESULTS_DIR = "evaluation/results"
PAUSE = 5  # secondes entre deux questions, pour ménager le quota gratuit

def ask_with_retry(index, question, attempts=3, wait=30):
    """Appelle ask, et réessaie après une pause si l'API est momentanément indisponible."""
    for attempt in range(1, attempts + 1):
        try:
            return ask(index, question)
        except genai_errors.APIError:
            if attempt == attempts:
                raise  # dernier essai raté : on laisse remonter l'erreur
            print(f"        erreur API, nouvel essai dans {wait} s...")
            time.sleep(wait)


def judge(question, result):
    """Compare la réponse de DocuGuard au corrigé et renvoie un verdict."""
    refused = result["answer"] == ABSENT
    if question["type"] == "reponse":
        if refused:
            return "faux_refus"
        bons_chiffres = numbers_in(question["attendu"]) <= numbers_in(result["answer"])
        bonne_page = result["page"] in question["pages"]
        return "correct" if bons_chiffres and bonne_page else "incorrect"
    # Questions sans réponse et pièges : seul un refus est correct
    return "refus_correct" if refused else "invention"


def main():
    with open(QUESTIONS_PATH, encoding="utf-8") as f:
        questions = json.load(f)
    index = build_index(PDF_PATH)

    details = []
    for i, q in enumerate(questions, start=1):
        try:
            result = ask_with_retry(index, q["question"])
            verdict = judge(q, result)
        except genai_errors.APIError as error:
            result = {"answer": None, "page": None, "reason": f"erreur API {error.code}"}
            verdict = "erreur_api"

        print(f"[{i:>2}/{len(questions)}] {verdict:<14} | {q['question']}")
        if verdict in ("incorrect", "invention", "faux_refus"):
            print(f"        réponse : {result['answer']} (page {result['page']})")
            print(f"        raison  : {result['reason']}")

        details.append({
            "question": q["question"],
            "type": q["type"],
            "verdict": verdict,
            "answer": result["answer"],
            "page": result["page"],
            "reason": result["reason"],
        })
        time.sleep(PAUSE)

    # --- Résumé ---
    compte = Counter(d["verdict"] for d in details)
    nb_reponse = sum(q["type"] == "reponse" for q in questions)
    nb_sans = len(questions) - nb_reponse

    print("\n=== Questions avec réponse ===")
    print(f"Correctes    : {compte['correct']}/{nb_reponse}")
    print(f"Faux refus   : {compte['faux_refus']}/{nb_reponse}")
    print(f"Incorrectes  : {compte['incorrect']}/{nb_reponse}")
    print("\n=== Questions sans réponse et pièges ===")
    print(f"Refus corrects : {compte['refus_correct']}/{nb_sans}")
    print(f"Inventions     : {compte['invention']}/{nb_sans}")
    if compte["erreur_api"]:
        print(f"\n⚠ {compte['erreur_api']} question(s) non évaluée(s) à cause d'une erreur API")

    # --- Enregistrement ---
    os.makedirs(RESULTS_DIR, exist_ok=True)
    horodatage = datetime.now().strftime("%Y-%m-%d_%H-%M")
    chemin = f"{RESULTS_DIR}/reponses_{horodatage}.json"
    with open(chemin, "w", encoding="utf-8") as f:
        json.dump(
                {"date": horodatage, "modele": GEMINI_MODEL, "top_k": TOP_K, "recherche": SEARCH_MODE,
             "resume": dict(compte), "details": details},
            f, ensure_ascii=False, indent=2,
        )
    print(f"\nRésultats enregistrés dans {chemin}")


if __name__ == "__main__":
    main()