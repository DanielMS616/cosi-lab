"""Sucht zu einer Frage passende Absätze im gewählten RAG-Bestand."""

import re
from time import perf_counter

from rag_bestaende import lade_rag_bestandsname
from rag_embeddings import (
    EMBEDDING_MODELLE,
    E5_MODELL,
    kodiere_e5_frage,
    lade_e5_modell,
)


# Die Wortgrenzen verhindern, dass P-17 auch auf P-170 passt.
KENNUNGSMUSTER = re.compile(r"\b(?:P|S)-[0-9]+\b")


def ziehe_kennung_vor(treffer, zielkennung):
    """Zieht Treffer vor, die die gesuchte Kennung im Absatz nennen."""
    passend = []
    rest = []

    for fundstelle in treffer:
        # Wir prüfen den Absatztext. Der Dateiname allein reicht nicht.
        kennungen = KENNUNGSMUSTER.findall(fundstelle["text"].upper())
        if zielkennung in kennungen:
            passend.append(fundstelle)
        else:
            rest.append(fundstelle)

    # Innerhalb beider Gruppen bleibt die Reihenfolge der Vektorsuche erhalten.
    return passend + rest


def suche_fuer_frage(
    frage,
    top_k=None,
    *,
    kennung_vorziehen=False,
    embedding="e5",
    bestand=None,
):
    """Gibt Fundstellen, E5-Ladedauer und Suchdauer zurück."""
    treffer, e5_load_ms, retrieval_ms, _ = suche_fuer_frage_mit_strategie(
        frage,
        top_k,
        kennung_vorziehen=kennung_vorziehen,
        embedding=embedding,
        bestand=bestand,
    )
    return treffer, e5_load_ms, retrieval_ms


def suche_fuer_frage_mit_strategie(
    frage,
    top_k=None,
    *,
    kennung_vorziehen=False,
    embedding="e5",
    bestand=None,
):
    """Gibt zusätzlich die tatsächlich verwendete Suchstrategie zurück."""
    if embedding not in EMBEDDING_MODELLE:
        raise ValueError(f"Unbekannte Embedding-Auswahl: {embedding!r}")

    embedding_modell = EMBEDDING_MODELLE[embedding]

    # Prüfe den Bestand vor dem Modellaufruf. Bei None gilt RAG_BESTAND.
    bestandsname = lade_rag_bestandsname(bestand)

    # Die PostgreSQL-Bibliotheken brauchen wir erst bei einer Suche.
    from rag_db import suche_abschnitte

    # Bei OpenRouter wird kein lokales E5-Modell geladen.
    e5_load_ms = 0
    if embedding_modell == E5_MODELL:
        e5_start = perf_counter()
        modell = lade_e5_modell()
        e5_load_ms = round((perf_counter() - e5_start) * 1_000)

    # Die Suchzeit umfasst Fragekodierung, PostgreSQL und ggf. Nachsortierung.
    suchstart = perf_counter()
    if embedding_modell == E5_MODELL:
        fragevektor = kodiere_e5_frage(modell, frage)
    else:
        from model_openrouter import kodiere_openrouter_texte

        # Ein Text in der Liste ergibt genau einen Vektor.
        fragevektor = kodiere_openrouter_texte([frage])[0]

    zielkennung = None
    suchlimit = top_k
    suchstrategie = embedding
    if kennung_vorziehen:
        suchstrategie = f"{embedding}_kennung_uebersprungen"
        kennungen = set(KENNUNGSMUSTER.findall(frage.upper()))

        # Nur bei genau einer eindeutigen Kennung wird nachsortiert.
        if len(kennungen) == 1:
            zielkennung = kennungen.pop()
            # Hole genug Kandidaten, bevor die Kennung bevorzugt wird.
            if top_k is not None:
                suchlimit = max(top_k, 5)

    # Der Bestand bestimmt die Datenbank, das Modell die Tabelle darin.
    treffer = suche_abschnitte(
        fragevektor,
        suchlimit,
        embedding_modell=embedding_modell,
        bestand=bestandsname,
    )
    if zielkennung is not None:
        treffer = ziehe_kennung_vor(treffer, zielkennung)[:top_k]
        suchstrategie = f"{embedding}_kennung"

    retrieval_ms = round((perf_counter() - suchstart) * 1_000)
    return treffer, e5_load_ms, retrieval_ms, suchstrategie