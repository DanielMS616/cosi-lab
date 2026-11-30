"""PostgreSQL-Verbindung und Vektorsuche für die RAG-Dokumente."""

import os
import psycopg

from pathlib import Path
from psycopg import sql
from dotenv import load_dotenv
from pgvector import Vector
from pgvector.psycopg import register_vector
from psycopg.rows import dict_row

from rag_embeddings import (
    E5_DIMENSIONEN,
    E5_MODELL,
    OPENROUTER_EMBEDDING_DIMENSIONEN,
    OPENROUTER_EMBEDDING_MODELL,
)


# Jeder Bestand verbindet einen Dokumentordner mit genau einer Datenbank.
RAG_BESTAENDE = {
    "beispiele": ("examples/rag", "cosi_rag"),
    "praxis": ("examples/rag-praxis", "cosi_rag_praxis"),
    "foerdertechnik": ("examples/rag-foerdertechnik", "cosi_rag_foerdertechnik"),
}


# Innerhalb eines Dokumentbestands bekommt jedes Modell eine eigene Tabelle.
VEKTORTABELLEN = {
    E5_MODELL: ("rag_abschnitte", E5_DIMENSIONEN),
    OPENROUTER_EMBEDDING_MODELL: (
        "rag_abschnitte_openai",
        OPENROUTER_EMBEDDING_DIMENSIONEN,
    ),
}


def lade_vektortabelle(embedding_modell):
    """Liefert den SQL-Tabellennamen und die erwartete Vektorlänge."""
    if embedding_modell not in VEKTORTABELLEN:
        raise ValueError(f"Unbekanntes Embedding-Modell: {embedding_modell!r}")

    name, dimensionen = VEKTORTABELLEN[embedding_modell]
    # Der Tabellenname kommt aus unserer festen Liste, nicht aus der Anfrage.
    return sql.Identifier("public", name), dimensionen


def pruefe_vektorlaenge(vektor, dimensionen):
    """Prüft die Länge, bevor ein Vektor an die Datenbank geht."""
    if len(vektor) != dimensionen:
        raise ValueError(
            f"Erwartet: {dimensionen} Vektorwerte, erhalten: {len(vektor)}."
        )


def lade_rag_bestand():
    """Gibt Dokumentordner und Datenbankname für den gewählten Bestand zurück."""
    load_dotenv(Path(__file__).with_name(".env"))
    name = os.getenv("RAG_BESTAND", "beispiele")

    # Bei einem Tippfehler breche ab. Der Import soll dann nichts ersetzen.
    if name not in RAG_BESTAENDE:
        raise SystemExit(f"Unbekannter RAG_BESTAND: {name!r}. Erlaubt: beispiele, praxis, foerdertechnik.")

    return RAG_BESTAENDE[name]


def verbinde_rag_db():
    """Öffnet die lokale Datenbank für Import und Suche."""

    # Der Unterstrich steht für den Ordner, den die Verbindung hier nicht braucht.
    _, datenbankname = lade_rag_bestand()
    passwort = os.getenv("RAG_POSTGRES_PASSWORD")
    if not passwort:
        raise SystemExit("RAG_POSTGRES_PASSWORD fehlt in der lokalen .env.")

    return psycopg.connect(
        host="127.0.0.1", port=5433, dbname=datenbankname,
        user="cosi_rag", password=passwort, connect_timeout=5,
    )


def suche_abschnitte(fragevektor, top_k, *, embedding_modell=E5_MODELL):
    """Liefert die passenden Absätze aus der Tabelle des Embedding-Modells."""
    tabelle, dimensionen = lade_vektortabelle(embedding_modell)
    pruefe_vektorlaenge(fragevektor, dimensionen)

    with verbinde_rag_db() as db:
        register_vector(db)
        with db.cursor(row_factory=dict_row) as cursor:
            # Nur der Tabellenname wird in die Abfrage eingesetzt.
            # Vektor und Trefferlimit bleiben gebundene SQL-Parameter.
            abfrage = sql.SQL("""
                SELECT dateipfad AS datei, startzeile, endzeile, text,
                       1 - (embedding <=> %(fragevektor)s) AS wert
                FROM {tabelle}
                ORDER BY embedding <=> %(fragevektor)s, dateipfad, startzeile, endzeile
                LIMIT %(top_k)s
            """).format(tabelle=tabelle)
            cursor.execute(
                abfrage,
                {"fragevektor": Vector(fragevektor), "top_k": top_k},
            )
            return cursor.fetchall()
