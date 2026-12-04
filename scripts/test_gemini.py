"""Vérifie que la clé API fonctionne et liste les modèles Flash disponibles."""
from google import genai

from docuguard.config import GEMINI_MODEL, GOOGLE_API_KEY

# Le client est l'objet qui envoie nos requêtes à Gemini
client = genai.Client(api_key=GOOGLE_API_KEY)

print("Modèles Flash disponibles :")
for model in client.models.list():
    if "flash" in model.name:
        print(" -", model.name)

print(f"\nTest avec {GEMINI_MODEL} :")
response = client.models.generate_content(
    model=GEMINI_MODEL,
    contents="Réponds en une phrase : à quoi sert un système RAG ?",
)
print(response.text)