"""Configuration centrale de DocuGuard."""
import os

from dotenv import load_dotenv

# Lit le fichier .env et charge son contenu dans les variables d'environnement
load_dotenv()

# Clé API : lue depuis l'environnement, jamais écrite dans le code
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
if not GOOGLE_API_KEY:
    raise RuntimeError("GOOGLE_API_KEY introuvable : vérifie ton fichier .env")

# Modèle Gemini à utiliser (modifiable dans .env sans toucher au code)
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.6-flash")

# --- Découpage du texte (étape 1, partie B) ---
CHUNK_SIZE = 800      # taille maximale d'un chunk, en caractères
CHUNK_OVERLAP = 120   # caractères répétés entre deux chunks consécutifs

# --- Embeddings (étape 1, partie C) ---
# Modèle multilingue : il comprend le français. Vecteurs de 384 nombres.
EMBED_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

TOP_K = 4  # nombre de passages renvoyés par la recherche

# "hybrid" = embeddings + BM25 ; "dense" = embeddings seuls (ancienne version)
SEARCH_MODE = "hybrid"
RRF_K = 60  # constante de la fusion par rangs (valeur standard)

# --- Garde-fous (étape 1, partie D) ---
# Sous ce score, aucun passage n'est jugé assez proche : refus sans appeler Gemini.
# Volontairement bas : il ne doit éliminer que les questions hors sujet.
MIN_SCORE = 0.40

# --- Extraction structurée (étape 2) ---
# Taille maximale du texte envoyé à Gemini pour faire la fiche
EXTRACT_MAX_CHARS = 150_000

# --- Agent (étape 3) ---
# Modèle utilisé par l'agent. Par défaut le même que pour le reste du projet.
# Si l'agent s'arrête trop tôt ou choisit mal ses outils, essaie gemini-3.6-flash.
AGENT_MODEL = os.getenv("AGENT_MODEL", GEMINI_MODEL)