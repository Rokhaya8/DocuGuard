"""Réponse aux questions : recherche + Gemini + garde-fous."""
import re

from google import genai
from google.genai import types
from pydantic import BaseModel, Field

from docuguard.config import GEMINI_MODEL, GOOGLE_API_KEY, MIN_SCORE

client = genai.Client(api_key=GOOGLE_API_KEY)

ABSENT = "Information absente du document"

SYSTEM_PROMPT = """Tu es DocuGuard, un assistant qui répond à des questions sur un document.
Règles strictes :
- Réponds UNIQUEMENT à partir des passages fournis. N'utilise jamais tes connaissances générales.
- Si les passages ne contiennent pas la réponse, mets found à false. N'invente rien.
- Sinon, réponds en une ou deux phrases, en français.
- Dans quote, recopie MOT POUR MOT la phrase du passage qui justifie ta réponse, sans la modifier ni la résumer.
- Écris toujours les nombres en chiffres, avec la même unité que dans le passage (par exemple « 35 % »)."""


class Answer(BaseModel):
    """Format imposé à la réponse de Gemini."""

    found: bool = Field(description="true si la réponse est dans les passages, sinon false")
    answer: str = Field(description="La réponse en une ou deux phrases. Vide si found est false.")
    quote: str = Field(description="Phrase recopiée mot pour mot depuis un passage. Vide si found est false.")


def normalize(text):
    """Met un texte sous une forme standard pour comparer des citations."""
    text = text.lower()
    text = text.replace("\u2019", "'").replace("\u2018", "'")  # apostrophes typographiques -> droites
    text = re.sub(r"[«»“”\"]", "", text)  # ignore le style des guillemets
    text = re.sub(r"\s+", " ", text)
    return text.strip(" .;:")  # ignore la ponctuation en début et fin


def find_quote_source(quote, passages):
    """Renvoie le passage qui contient la citation mot pour mot, ou None."""
    q = normalize(quote)
    if not q:
        return None
    for passage in passages:
        if q in normalize(passage["text"]):
            return passage
    return None


def format_passages(passages):
    """Présente les passages à Gemini, chacun avec son numéro et sa page."""
    return "\n\n".join(
        f"[Passage {i} | page {p['page']}]\n{p['text']}"
        for i, p in enumerate(passages, start=1)
    )


def refuse(reason, passages):
    """Réponse type quand DocuGuard refuse de répondre."""
    return {"answer": ABSENT, "quote": None, "page": None, "reason": reason, "passages": passages}


def ask(index, question):
    """Répond à une question sur le document, avec citation, ou refuse."""
    passages = index.search(question)

    # Garde-fou 1 : aucun passage assez proche -> refus sans appeler Gemini
    if not passages or max(p["score"] for p in passages) < MIN_SCORE:
        return refuse("aucun passage assez proche de la question", passages)

    prompt = f"Passages du document :\n\n{format_passages(passages)}\n\nQuestion : {question}"
    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            response_mime_type="application/json",
            response_schema=Answer,
        ),
    )
    result = response.parsed  # objet Answer construit à partir du JSON

    # Garde-fou 2 : Gemini dit que la réponse n'est pas dans les passages
    if result is None or not result.found:
        return refuse("Gemini n'a pas trouvé la réponse dans les passages", passages)

    # Garde-fou 3 : la citation doit exister mot pour mot dans un passage
    source = find_quote_source(result.quote, passages)
    if source is None:
        return refuse("citation introuvable mot pour mot dans les passages", passages)

    return {
        "answer": result.answer,
        "quote": result.quote,
        "page": source["page"],  # calculée par le code, pas par Gemini
        "reason": "ok",
        "passages": passages,
    }