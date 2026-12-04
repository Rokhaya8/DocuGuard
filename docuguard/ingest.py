"""Lecture et préparation des documents PDF."""
import re

import pymupdf

# En dessous de ce nombre de caractères, une page est considérée comme vide
# (couverture, pleine page d'image...)
MIN_PAGE_CHARS = 100

# Options d'extraction : les réglages par défaut + recoller les mots coupés
TEXT_FLAGS = pymupdf.TEXTFLAGS_TEXT | pymupdf.TEXT_DEHYPHENATE


def clean_text(text):
    """Nettoie le texte extrait d'une page.

    Les retours à la ligne d'un PDF suivent la mise en page, pas le sens :
    on les remplace par des espaces, et on réduit les espaces multiples.
    """
        # Césure invisible en fin de ligne : on la supprime avec le retour à la ligne
    # qui la suit, pour recoller le mot ("coor\xad\ndonné" -> "coordonné")
    text = re.sub(r"\u00ad\s*", "", text)
    text = re.sub(r"\s+", " ", text)   # tout bloc d'espaces -> un espace
    return text.strip()


def load_pdf(path):
    """Lit un PDF et renvoie la liste de ses pages utiles.

    Chaque page est un dictionnaire : {"page": numéro, "text": texte nettoyé}.
    Les numéros commencent à 1, comme dans un lecteur de PDF.
    """
    pages = []
    with pymupdf.open(path) as doc:
        for index, page in enumerate(doc):
            text = clean_text(page.get_text(flags=TEXT_FLAGS))
            if len(text) >= MIN_PAGE_CHARS:
                pages.append({"page": index + 1, "text": text})
    return pages