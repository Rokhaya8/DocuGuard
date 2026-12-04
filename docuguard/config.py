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