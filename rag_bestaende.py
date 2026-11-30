"""Ordnet RAG-Bestände ihren Dokumentordnern und Datenbanken zu."""

import os
from pathlib import Path

from dotenv import load_dotenv


RAG_BESTAENDE = {
    "beispiele": ("examples/rag", "cosi_rag"),
    "praxis": ("examples/rag-praxis", "cosi_rag_praxis"),
    "foerdertechnik": ("examples/rag-foerdertechnik", "cosi_rag_foerdertechnik"),
}


def lade_rag_bestandsname(bestand=None):
    """Wählt den übergebenen Bestand oder den konfigurierten Standard."""
    if bestand is None:
        load_dotenv(Path(__file__).with_name(".env"))
        name = os.getenv("RAG_BESTAND", "beispiele")
    else:
        # Die Auswahl gilt nur für diesen Aufruf.
        name = bestand

    if name not in RAG_BESTAENDE:
        erlaubt = ", ".join(RAG_BESTAENDE)
        meldung = f"Unbekannter RAG-Bestand: {name!r}. Erlaubt: {erlaubt}."
        if bestand is None:
            # Ein falscher Eintrag in .env beendet den CLI-Aufruf wie bisher.
            raise SystemExit(meldung)
        raise ValueError(meldung)

    return name


def lade_rag_bestand(bestand=None):
    """Gibt den Ordner und den Datenbanknamen des gewählten Bestands zurück."""
    return RAG_BESTAENDE[lade_rag_bestandsname(bestand)]