"""Lokaler HTTP-Zugang zu RAG-Vorschau, Antworten und gespeicherten Läufen."""

import pathlib
import sqlite3
from contextlib import contextmanager
from json import JSONDecodeError
from typing import Annotated, Literal

from fastapi import FastAPI, HTTPException, Path, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field

from model_openrouter import OPENROUTER_MODELLE, OpenRouterAufrufFehlgeschlagen
from modell_fehler import (
    ModellschluesselFehlt,
    ModellverbindungFehlgeschlagen,
    ModellzeitUeberschritten,
)
from rag_ablauf import beantworte_und_speichere, wiederhole_rag_lauf
from rag_embeddings import EMBEDDING_MODELLE
from rag_prompt import baue_prompt
from rag_run_storage import RUN_DATABASE, list_rag_runs, load_rag_run
from rag_zitate import pruefe_zitate


app = FastAPI(title="Cosi-Lab RAG-API")

# Die Lauf-ID ist in SQLite eine vorzeichenbehaftete 64-Bit-Ganzzahl.
GROESSTE_LAUF_ID = 2**63 - 1


@app.get("/", response_class=FileResponse, include_in_schema=False)
def zeige_startseite():
    """Liefert die lokale Startseite für den Browser aus."""
    # Suche die HTML-Datei neben dem Python-Modul, unabhängig vom Startordner.
    html_datei = pathlib.Path(__file__).resolve().parent / "web" / "index.html"
    return FileResponse(html_datei, media_type="text/html")


@app.get("/rag/antwortmodelle")
def lese_antwortmodelle():
    """Gibt die Antwortmodelle aus, die die Oberfläche anbieten darf."""
    modelle = [
        {"name": "Gemini · direkt", "anbieter": "gemini", "modell": None},
        {"name": "GPT · direkt", "anbieter": "gpt", "modell": None},
    ]

    # Dieselbe Liste verwendet die API zur Prüfung der Modellwahl.
    # Ein neues OpenRouter-Modell braucht damit keinen Eintrag im HTML.
    for modell in OPENROUTER_MODELLE:
        kurzname = modell.rsplit("/", 1)[-1]
        modelle.append({
            "name": f"{kurzname} · OpenRouter",
            "anbieter": "openrouter",
            "modell": modell,
        })

    return {"modelle": modelle}


@app.get("/rag/embeddingmodelle")
def lese_embeddingmodelle():
    """Gibt die vom Suchablauf unterstützten Embedding-Modelle zurück."""
    # Beide Einträge sind auswählbar; der Katalog prüft keine Schlüssel oder Tabellen.
    return {
        "standard": "e5",
        "modelle": [
            {"id": alias, "modell": modell}
            for alias, modell in EMBEDDING_MODELLE.items()
        ],
    }


@app.get("/rag/laeufe")
def lese_rag_laeufe(limit: Annotated[int, Query(ge=1, le=100)] = 10):
    """Gibt die zuletzt gespeicherten RAG-Läufe als Übersicht zurück."""
    try:
        # limit kommt aus der URL, etwa /rag/laeufe?limit=3.
        laeufe = list_rag_runs(RUN_DATABASE, limit)
    except sqlite3.Error as fehler:
        raise HTTPException(
            status_code=500, detail="Die RAG-Läufe konnten nicht gelesen werden."
        ) from fehler

    # Auch ohne gespeicherte Läufe ist die Übersicht eine erfolgreiche Antwort.
    return {"laeufe": laeufe}


@app.get("/rag/laeufe/{lauf_id}")
def lese_rag_lauf(lauf_id: Annotated[int, Path(ge=1, le=GROESSTE_LAUF_ID)]):
    """Liest einen gespeicherten RAG-Lauf und gibt ihn als JSON zurück."""
    # Wenn es noch keine Datenbank gibt, gibt es auch keinen gespeicherten Lauf.
    if not RUN_DATABASE.exists():
        raise HTTPException(status_code=404, detail="Es gibt noch keine RAG-Läufe.")

    try:
        # Dieselbe Lesefunktion wie in show_rag_run.py öffnet SQLite schreibgeschützt.
        lauf = load_rag_run(RUN_DATABASE, lauf_id)
    except (sqlite3.Error, JSONDecodeError) as fehler:
        # Ein Lesefehler ist etwas anderes als eine unbekannte ID.
        raise HTTPException(
            status_code=500, detail="Der RAG-Lauf konnte nicht gelesen werden."
        ) from fehler

    if lauf is None:
        raise HTTPException(status_code=404, detail=f"RAG-Lauf {lauf_id} nicht gefunden.")

    # Wie in der Terminalansicht: Prüfe die Antwort gegen ihre damaligen Quellen.
    lauf["zitatpruefung"] = pruefe_zitate(lauf["response_text"], lauf["sources"])

    # FastAPI wandelt das Dictionary in eine JSON-Antwort um.
    return lauf


class VorschauAnfrage(BaseModel):
    """Beschreibt die JSON-Daten, die die Vorschau erwartet."""

    frage: str

    # Standard: drei Treffer. Die API gibt höchstens 20 Fundstellen zurück.
    top_k: int = Field(default=3, ge=1, le=20, strict=True)
    # Bestehende Clients, die kein Suchmodell senden, nutzen weiterhin E5.
    embedding: Literal["e5", "openrouter"] = "e5"
    # Die Kennungsoption ist unabhängig vom Embedding-Modell.
    kennung_vorziehen: bool = Field(default=False, strict=True)


class AntwortAnfrage(VorschauAnfrage):
    """Ergänzt Frage und Trefferzahl um die Wahl des Anbieters."""

    anbieter: Literal["gpt", "gemini", "openrouter"]
    modell: str | None = None


class WiederholungAnfrage(BaseModel):
    """Beim Wiederholen kann nur das Antwortmodell gewählt werden."""

    # Frage, Prompt und Quellen kommen aus SQLite. Weitere Felder sind ein Fehler.
    model_config = ConfigDict(extra="forbid")
    anbieter: Literal["gpt", "gemini", "openrouter"]
    modell: str | None = None


def pruefe_antwortmodell(anbieter, modell):
    """Prüft die Kombination, bevor Suche oder Modellaufruf starten."""
    if anbieter == "openrouter":
        if modell not in OPENROUTER_MODELLE:
            raise HTTPException(status_code=422, detail="Wähle ein freigegebenes OpenRouter-Modell.")
    elif modell is not None:
        raise HTTPException(status_code=422, detail="Dieser Anschluss erwartet keine Modell-ID.")


def suche_fuer_api(frage, top_k, *, kennung_vorziehen=False, embedding="e5"):
    """Ruft die gemeinsame Suche auf und meldet Fehler per HTTP."""
    # Erst hier die Suchabhängigkeiten laden. Der Abruf aus SQLite braucht sie nicht.
    from psycopg import OperationalError
    from psycopg.errors import UndefinedTable

    from rag_suche import suche_fuer_frage_mit_strategie

    try:
        # Eine OpenRouter-Suche kann bereits beim Erzeugen des Fragevektors scheitern.
        with melde_modellfehler_per_http():
            return suche_fuer_frage_mit_strategie(
                frage, top_k, kennung_vorziehen=kennung_vorziehen, embedding=embedding
            )
    except SystemExit as fehler:
        # Die bisherige Suche beendet die CLI, wenn das Datenbankpasswort fehlt.
        # Hier melden wir den Fehler per HTTP, damit der Server weiterläuft.
        raise HTTPException(
            status_code=503, detail="Prüfe RAG_POSTGRES_PASSWORD in der lokalen .env."
        ) from fehler
    except UndefinedTable as fehler:
        raise HTTPException(
            status_code=503,
            detail=(
                "Die Vektortabelle fehlt im gewählten Dokumentbestand. "
                f"Führe zuerst rag_import.py --embedding {embedding} aus."
            ),
        ) from fehler
    except OperationalError as fehler:
        raise HTTPException(
            status_code=503, detail="Die Dokumentdatenbank ist nicht erreichbar. Prüfe PostgreSQL."
        ) from fehler


def bereite_rag_anfrage_vor(anfrage):
    """Bereitet Fundstellen und Prompt für Vorschau und neue Antworten vor."""
    # Leerzeichen am Rand entfernen. Eine leere Frage soll keine Suche auslösen.
    frage = anfrage.frage.strip()
    if not frage:
        raise HTTPException(status_code=422, detail="Die Frage darf nicht leer sein.")

    # Beim Speichern des Laufs brauchen wir zusätzlich die beiden Messwerte.
    fundstellen, e5_load_ms, retrieval_ms, suchstrategie = suche_fuer_api(
        frage,
        anfrage.top_k,
        kennung_vorziehen=anfrage.kennung_vorziehen,
        embedding=anfrage.embedding,
    )

    # Ein leerer Suchbestand liefert keine Fundstellen und deshalb keinen Prompt.
    prompt = baue_prompt(frage, fundstellen) if fundstellen else None
    vorschau = {
        "frage": frage,
        "top_k": anfrage.top_k,
        "retrieval_model": EMBEDDING_MODELLE[anfrage.embedding],
        "search_strategy": suchstrategie,
        "fundstellen": fundstellen,
        "prompt": prompt,
    }
    return vorschau, e5_load_ms, retrieval_ms


@app.post("/rag/vorschau")
def erstelle_vorschau(anfrage: VorschauAnfrage):
    """Zeigt Fundstellen und Prompt, ohne ein Antwortmodell aufzurufen."""
    vorschau, _, _ = bereite_rag_anfrage_vor(anfrage)
    return vorschau


@contextmanager
def melde_modellfehler_per_http():
    """Übersetzt Modellfehler bei Embeddings und Antworten in HTTP-Antworten."""
    try:
        # An dieser Stelle führt Python den Code aus dem with-Block aus.
        yield
    except ModellschluesselFehlt as fehler:
        # Die Meldung enthält nur den Variablennamen, keinen Schlüsselwert.
        raise HTTPException(status_code=503, detail=str(fehler)) from fehler
    except ModellverbindungFehlgeschlagen as fehler:
        raise HTTPException(status_code=502, detail=str(fehler)) from fehler
    except ModellzeitUeberschritten as fehler:
        raise HTTPException(status_code=504, detail=str(fehler)) from fehler
    except OpenRouterAufrufFehlgeschlagen as fehler:
        raise HTTPException(status_code=fehler.http_status, detail=str(fehler)) from fehler


@app.post("/rag/antwort")
def erstelle_antwort(anfrage: AntwortAnfrage):
    """Beantwortet eine Frage anhand der Fundstellen und speichert den Lauf."""
    pruefe_antwortmodell(anfrage.anbieter, anfrage.modell)
    vorschau, e5_load_ms, retrieval_ms = bereite_rag_anfrage_vor(anfrage)

    # Übernimm die Vorschau und ergänze die Felder für die Modellantwort.
    # None wird im JSON als null ausgegeben.
    antwortdaten = {
        **vorschau,
        "anbieter": anfrage.anbieter,
        "modell": None,
        "antwort": None,
        "zitatpruefung": None,
        "lauf_id": None,
    }
    if not vorschau["fundstellen"]:
        # Ohne Fundstellen gibt es keinen Modellaufruf und keinen neuen Lauf.
        return antwortdaten

    # Dieselbe Funktion wie in der CLI: aufrufen, Zitate prüfen, speichern.
    with melde_modellfehler_per_http():
        ergebnis, zitatpruefung, lauf_id = beantworte_und_speichere(
            vorschau["frage"],
            vorschau["prompt"],
            vorschau["fundstellen"],
            anbieter=anfrage.anbieter,
            top_k=anfrage.top_k,
            suchmodell=vorschau["retrieval_model"],
            suchstrategie=vorschau["search_strategy"],
            e5_load_ms=e5_load_ms,
            retrieval_ms=retrieval_ms,
            database_path=RUN_DATABASE,
            modell=anfrage.modell,
        )

    # Fülle die Antwortfelder mit den Ergebnissen des gespeicherten Laufs.
    antwortdaten.update(
        modell=ergebnis["model"],
        antwort=ergebnis["text"],
        zitatpruefung=zitatpruefung,
        lauf_id=lauf_id,
    )
    return antwortdaten


@app.post("/rag/laeufe/{lauf_id}/erneut", status_code=201)
def erstelle_wiederholung(
    lauf_id: Annotated[int, Path(ge=1, le=GROESSTE_LAUF_ID)],
    anfrage: WiederholungAnfrage,
):
    """Speichert eine neue Modellantwort zum Prompt des Basislaufs."""
    pruefe_antwortmodell(anfrage.anbieter, anfrage.modell)

    try:
        with melde_modellfehler_per_http():
            wiederholung = wiederhole_rag_lauf(
                lauf_id,
                anbieter=anfrage.anbieter,
                modell=anfrage.modell,
                database_path=RUN_DATABASE,
            )
    except (sqlite3.Error, JSONDecodeError) as fehler:
        raise HTTPException(
            status_code=500,
            detail="Der Basislauf konnte nicht gelesen oder die Wiederholung nicht gespeichert werden.",
        ) from fehler

    if wiederholung is None:
        raise HTTPException(status_code=404, detail=f"RAG-Lauf {lauf_id} nicht gefunden.")

    # lauf_id aus dem URL-Pfad ist der Basislauf. Die Antwort hat eine eigene ID.
    ergebnis, zitatpruefung, neue_lauf_id = wiederholung
    return {
        "basis_lauf_id": lauf_id,
        "lauf_id": neue_lauf_id,
        "anbieter": anfrage.anbieter,
        "modell": ergebnis["model"],
        "antwort": ergebnis["text"],
        "zitatpruefung": zitatpruefung,
    }
