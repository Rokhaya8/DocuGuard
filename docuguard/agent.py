"""L'agent DocuGuard : Gemini choisit lui-même ses outils."""
import json
import re

from langchain.agents import create_agent
from langchain.tools import tool
from langchain_google_genai import ChatGoogleGenerativeAI

from docuguard.config import AGENT_MODEL, GOOGLE_API_KEY
from docuguard.extract import extract, find_page
from docuguard.rag import ask, normalize 
from google.genai import errors as genai_errors
from docuguard.extract import extract, find_page, format_fiche

SYSTEM_PROMPT = """Tu es DocuGuard, un assistant qui analyse UN document fourni par l'utilisateur.
Règles strictes :
- Tu ne réponds qu'avec des informations obtenues grâce à tes outils. N'utilise jamais tes connaissances générales.
- Pour une question précise (un chiffre, une date, un fait), utilise rechercher_document.
- Pour un résumé, une fiche, les points clés ou une vue d'ensemble, utilise extraire_fiche.
- Pour vérifier qu'une phrase figure vraiment dans le document, utilise verifier_citation.
- Si un outil répond "Information absente du document", dis-le clairement, sans inventer.
- Pour chaque information, cite l'extrait renvoyé par l'outil (champ quote) sous la forme : « extrait » (page X du PDF).
- Ne mets entre « » QUE ces extraits, recopiés sans modification. Tes propres phrases ne sont jamais entre « ».
- Réponds en français.
- N'indique jamais un numéro de page qui ne vient pas du résultat d'un outil."""

# Une citation dans la réponse finale : « extrait » (page X du PDF)
CITATION_RE = re.compile(r"«\s*(.+?)\s*»\s*\(page\s*(\d+)", re.DOTALL)
# Toute mention d'une page dans la réponse
PAGE_RE = re.compile(r"page\s*(\d+)\s*du PDF", re.IGNORECASE)


def check_final_answer(answer, pages):
    """Vérifie les citations et les pages de la réponse finale de l'agent."""
    citations = []
    pages_justifiees = set()
    for quote, page in CITATION_RE.findall(answer):
        page = int(page)
        vraie_page = find_page(quote, pages)
        ok = vraie_page == page
        citations.append({"quote": quote, "page_annoncee": page, "page_trouvee": vraie_page, "ok": ok})
        if ok:
            pages_justifiees.add(page)

    pages_mentionnees = {int(p) for p in PAGE_RE.findall(answer)}
    return {
        "citations": citations,
        "pages_non_justifiees": sorted(pages_mentionnees - pages_justifiees),
    }


def build_agent(index):
    """Crée un agent qui travaille sur le document de cet index."""
    fiche_en_cache = {}  # la fiche est coûteuse : on ne la génère qu'une fois

    @tool
    def rechercher_document(question: str) -> str:
        """Répond à une question précise sur le document (un chiffre, une date, un fait).
        Renvoie la réponse avec un extrait cité et sa page, ou "Information absente du document"."""
        try:
            result = ask(index, question)
        except genai_errors.APIError as error:
            return f"Service Gemini momentanément indisponible (erreur {error.code}). Réessaie dans une minute."
        result.pop("passages", None)  # inutile pour l'agent, et très long
        return json.dumps(result, ensure_ascii=False)

    @tool(return_direct=True)
    def extraire_fiche() -> str:
        """Produit la fiche de synthèse du document entier : titre, résumé, points clés,
        chiffres clés, définitions et éléments à retenir, chacun avec un extrait et sa page.
        À utiliser pour un résumé, une fiche de révision ou une vue d'ensemble."""
        if "fiche" not in fiche_en_cache:
            try:
                fiche_en_cache["fiche"] = extract(index.pages)
            except genai_errors.APIError as error:
                return f"Service Gemini momentanément indisponible (erreur {error.code}). Réessaie dans une minute."
        return format_fiche(fiche_en_cache["fiche"])

    @tool
    def verifier_citation(extrait: str) -> str:
        """Vérifie qu'un extrait figure mot pour mot dans le document.
        Renvoie la page où il se trouve, ou indique qu'il est introuvable."""
        page = find_page(extrait, index.pages)
        if page is None:
            return "Extrait introuvable dans le document."
        return f"Extrait trouvé mot pour mot, page {page} du PDF."

    model = ChatGoogleGenerativeAI(model=AGENT_MODEL, google_api_key=GOOGLE_API_KEY)
    return create_agent(
        model,
        tools=[rechercher_document, extraire_fiche, verifier_citation],
        system_prompt=SYSTEM_PROMPT,
    )

def run_agent(agent, request, agent_pages):
    """Envoie une demande à l'agent. Renvoie sa réponse, les outils utilisés et la vérification."""
    result = agent.invoke({"messages": [{"role": "user", "content": request}]})
    messages = result["messages"]

    tools_used = []
    fiche = None
    for message in messages:
        for call in getattr(message, "tool_calls", None) or []:
            tools_used.append(call["name"])
        # Résultat de l'outil fiche : mis en forme par notre code, on l'affiche tel quel
        if message.type == "tool" and message.name == "extraire_fiche":
            fiche = message.text

    answer = fiche if fiche is not None else messages[-1].text
    return {
        "answer": answer,
        "tools_used": tools_used,
        "verification": check_final_answer(answer, agent_pages),
    }