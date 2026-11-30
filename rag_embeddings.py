"""Stellt das gemeinsame E5-Modell für den Import und die Suche bereit."""

from threading import Lock


# Dokumente und Fragen brauchen dasselbe Modell, damit ihre Vektoren
# im selben Raum liegen und sich miteinander vergleichen lassen.
E5_MODELL = "intfloat/multilingual-e5-small"
E5_DIMENSIONEN = 384

# Beide Werte verwenden wir später auch beim OpenRouter-Aufruf.
OPENROUTER_EMBEDDING_MODELL = "openai/text-embedding-3-small"
OPENROUTER_EMBEDDING_DIMENSIONEN = 1536

EMBEDDING_MODELLE = {
    "e5": E5_MODELL,
    "openrouter": OPENROUTER_EMBEDDING_MODELL,
}

# Nach dem ersten Laden bleibt das Modell in diesem Python-Prozess verfügbar.
_e5_modell = None
_ladesperre = Lock()
_kodiersperre = Lock()


def lade_e5_modell():
    """Lädt E5 beim ersten Zugriff und gibt danach dasselbe Modell zurück."""
    global _e5_modell

    # Wenn zwei Anfragen gleichzeitig kommen, darf nur eine das Modell laden.
    with _ladesperre:
        if _e5_modell is None:
            # Wer nur E5_MODELL liest, braucht das Suchpaket noch nicht.
            from sentence_transformers import SentenceTransformer

            _e5_modell = SentenceTransformer(E5_MODELL, device="cpu")

        return _e5_modell


def _pruefe_e5_dimension(vektor):
    """Meldet eine unerwartete Vektorgröße vor dem Datenbankzugriff."""
    anzahl = len(vektor)
    if anzahl != E5_DIMENSIONEN:
        raise ValueError(
            f"E5 erwartet {E5_DIMENSIONEN} Werte pro Vektor, erhalten: {anzahl}."
        )


def kodiere_e5_frage(modell, frage):
    """Erzeugt den E5-Vektor für eine Frage."""
    # E5 erkennt am Präfix, dass dieser Text eine Suchanfrage ist.
    with _kodiersperre:
        vektor = modell.encode(f"query: {frage}", normalize_embeddings=True)

    _pruefe_e5_dimension(vektor)
    return vektor


def kodiere_e5_absaetze(modell, texte):
    """Erzeugt je Absatz einen E5-Vektor in derselben Reihenfolge."""
    # Dokumentabsätze bekommen ein anderes Präfix als Suchfragen.
    passagen = [f"passage: {text}" for text in texte]
    with _kodiersperre:
        vektoren = modell.encode(passagen, normalize_embeddings=True)

    for vektor in vektoren:
        _pruefe_e5_dimension(vektor)
    return vektoren
