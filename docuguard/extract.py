"""Extraction structurée : la fiche de synthèse du document."""
import re 
from google.genai import types
from pydantic import BaseModel, Field, ValidationError

from docuguard.config import EXTRACT_MAX_CHARS, GEMINI_MODEL
from docuguard.rag import client, normalize
from google.genai import types


SYSTEM_PROMPT = """Tu es DocuGuard. Tu produis une fiche de synthèse fidèle d'un document.
Règles strictes :
- Utilise UNIQUEMENT des informations présentes dans le document. N'ajoute aucune connaissance extérieure.
- Pour chaque élément, recopie dans quote un court extrait MOT POUR MOT du document qui le prouve
  (une seule phrase, ou un morceau de phrase).
- Si une rubrique ne s'applique pas au document, renvoie une liste vide.
- Rédige en français.
- Couvre l'ensemble du document, du début à la fin : chaque grande partie doit être représentée.
- Si le document contient des sigles, des noms d'initiatives ou des notions techniques, définis-en au moins 2.
- Reprends les chiffres exactement comme dans l'extrait : en chiffres, avec la même unité.
  Ne transforme jamais un nombre en pourcentage, ni l'inverse."""



class Item(BaseModel):
    """Un élément de la fiche, avec sa preuve."""

    text: str = Field(description="L'élément, formulé en une phrase courte.")
    quote: str = Field(description="Extrait recopié mot pour mot du document qui prouve l'élément.")


class DocumentSummary(BaseModel):
    """Format imposé à la fiche de synthèse."""

    titre: str = Field(description="Le titre du document.")
    resume: str = Field(description="Résumé du document en 3 à 5 phrases.")
    points_cles: list[Item] = Field(description="Les 3 à 6 idées principales.")
    chiffres_cles: list[Item] = Field(description="Les 3 à 6 données chiffrées les plus importantes.")
    definitions: list[Item] = Field(description="Les termes, sigles ou notions importants, expliqués (0 à 5).")
    a_retenir: list[Item] = Field(description="Les conclusions ou actions à retenir (2 à 5).")


# Les rubriques dont chaque élément a une citation à vérifier
SECTIONS = ["points_cles", "chiffres_cles", "definitions", "a_retenir"]


def format_document(pages, max_chars=EXTRACT_MAX_CHARS):
    """Assemble le texte des pages, chacune précédée de son numéro, dans la limite de taille."""
    parts = []
    total = 0
    for p in pages:
        block = f"[Page {p['page']}]\n{p['text']}"
        if total + len(block) > max_chars:
            break  # document trop long : on s'arrête avant de dépasser la limite
        parts.append(block)
        total += len(block)
    return "\n\n".join(parts)


def call_gemini(prompt):
    """Envoie le prompt à Gemini et renvoie le texte JSON brut de sa réponse."""
    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            response_mime_type="application/json",
            response_schema=DocumentSummary,
        ),
    )
    return response.text or ""


def find_page(quote, pages):
    """Renvoie la page qui contient la citation mot pour mot, ou None."""
    q = normalize(quote)
    if not q:
        return None
    for p in pages:
        if q in normalize(p["text"]):
            return p["page"]
    return None


def verify_items(summary, pages):
    """Garde les éléments prouvés par le document, et leur ajoute la page."""
    fiche = {"titre": summary.titre, "resume": summary.resume}
    rejetes = []
    for section in SECTIONS:
        gardes = []
        for item in getattr(summary, section):
            rejet = {"section": section, "text": item.text, "quote": item.quote}
            page = find_page(item.quote, pages)
            if page is None:
                rejetes.append({**rejet, "raison": "citation introuvable dans le document"})
            elif not numbers_are_faithful(item.text, item.quote):
                rejetes.append({**rejet, "raison": "chiffres différents de ceux de la preuve"})
            else:
                gardes.append({"text": item.text, "quote": item.quote, "page": page})
        fiche[section] = gardes
    fiche["rejetes"] = rejetes
    return fiche


def extract(pages, max_retries=3):
    """Produit la fiche de synthèse du document, validée et vérifiée."""
    prompt = f"Document :\n\n{format_document(pages)}\n\nProduis la fiche de synthèse de ce document."
    last_error = None

    for attempt in range(1, max_retries + 1):
        current_prompt = prompt
        if last_error:
            current_prompt += (
                f"\n\nTa réponse précédente était invalide : {last_error}\n"
                "Corrige-la en respectant exactement le format demandé."
            )

        raw = call_gemini(current_prompt)
        try:
            summary = DocumentSummary.model_validate_json(raw)
        except ValidationError as error:
            last_error = str(error)
            print(f"Essai {attempt} invalide, nouvel essai...")
            continue  # passe directement à l'essai suivant

        return verify_items(summary, pages)

    raise RuntimeError(f"Fiche invalide après {max_retries} essais : {last_error}")


# Un nombre isolé : "75", "32 000", "14,5"... mais pas le "80" de "ONU80"
NUMBER_RE = re.compile(r"(?<!\w)\d+(?:[ \u00a0\u202f]\d{3})*(?:[,.]\d+)?(?!\w)")
# Une mention de pourcentage
PERCENT_RE = re.compile(r"%|pour cent", re.IGNORECASE)


def numbers_in(text):
    """Renvoie l'ensemble des nombres d'un texte, écrits sous une forme standard."""
    numbers = set()
    for n in NUMBER_RE.findall(text):
        n = re.sub(r"[ \u00a0\u202f]", "", n)  # "32 000" -> "32000"
        numbers.add(n.replace(",", "."))      # "14,5" -> "14.5"
    return numbers


def numbers_are_faithful(item_text, quote):
    """Vérifie que les chiffres de l'élément sont bien ceux de sa preuve."""
    # 1. Chaque nombre de l'élément doit apparaître dans la preuve
    if not numbers_in(item_text) <= numbers_in(quote):
        return False
    # 2. Un pourcentage dans l'élément doit venir d'un pourcentage dans la preuve
    if PERCENT_RE.search(item_text) and not PERCENT_RE.search(quote):
        return False
    return True

LABELS = {
    "points_cles": "Points clés",
    "chiffres_cles": "Chiffres clés",
    "definitions": "Définitions",
    "a_retenir": "À retenir",
}


def format_fiche(fiche):
    """Met en forme la fiche en Markdown, en séparant clairement l'élément et sa preuve."""
    lines = [
        f"## {fiche['titre']}",
        "",
        f"**Résumé** (synthèse rédigée par DocuGuard) : {fiche['resume']}",
    ]
    for section, label in LABELS.items():
        items = fiche[section]
        if not items:
            continue  # rubrique vide : on ne l'affiche pas
        lines += ["", f"### {label}"]
        for item in items:
            lines.append(f"- {item['text']}")
            lines.append(f"  - *Preuve* : « {item['quote']} » (page {item['page']} du PDF)")
    if fiche["rejetes"]:
        lines += ["", f"*{len(fiche['rejetes'])} élément(s) écarté(s) faute de preuve suffisante.*"]
    return "\n".join(lines)