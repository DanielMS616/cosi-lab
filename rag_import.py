"""Importiert Dokumentabsätze und ihre Embeddings nach PostgreSQL."""

import argparse
from pathlib import Path

from modell_fehler import (
    ModellschluesselFehlt,
    ModellverbindungFehlgeschlagen,
    ModellzeitUeberschritten,
)
from rag_embeddings import (
    E5_MODELL,
    OPENROUTER_EMBEDDING_MODELL,
    kodiere_e5_absaetze,
    lade_e5_modell,
)


PROJEKTORDNER = Path(__file__).resolve().parent
# Unser eigener Richtwert: So bleibt jeder einzelne API-Request klein.
OPENROUTER_BATCHGROESSE = 32


def lese_absaetze(datei):
    """Liest die Absätze einer Markdown-Datei mit ihren Zeilennummern."""
    zeilen = datei.read_text(encoding="utf-8").splitlines()
    # Eine zusätzliche Leerzeile schließt auch den letzten Absatz ab.
    zeilen.append("")

    absaetze = []
    absatzzeilen = []
    startzeile = None

    for nummer, zeile in enumerate(zeilen, start=1):
        # Überschriften und Leerzeilen gehören nicht zum Absatztext.
        if zeile.strip() and not zeile.startswith("# "):
            if not absatzzeilen:
                startzeile = nummer
            absatzzeilen.append(zeile)
        elif absatzzeilen:
            # Die Trennzeile selbst zählt nicht zum Absatz.
            absaetze.append({
                "datei": datei.name,
                "startzeile": startzeile,
                "endzeile": nummer - 1,
                "text": "\n".join(absatzzeilen),
            })
            absatzzeilen = []

    return absaetze


def lade_abschnitte():
    """Liest die Markdown-Absätze aus dem gewählten Dokumentbestand."""
    from rag_db import lade_rag_bestand

    abschnitte = []

    # Der Ordner gehört zum selben Bestand wie die Datenbankverbindung.
    dokumentordner, _ = lade_rag_bestand()
    ordner = PROJEKTORDNER / dokumentordner

    for datei in sorted(ordner.glob("*.md")):
        if datei.is_file():
            for abschnitt in lese_absaetze(datei):
                # Ein relativer Pfad funktioniert auch auf einem anderen Rechner.
                abschnitt["dateipfad"] = datei.relative_to(PROJEKTORDNER).as_posix()
                abschnitte.append(abschnitt)
    return abschnitte


def speichere_abschnitte(abschnitte, vektoren, *, embedding_modell=E5_MODELL):
    """Ersetzt die Abschnitte in der Tabelle des gewählten Modells."""
    # --help und Tests des Importablaufs brauchen keine PostgreSQL-Bibliotheken.
    from pgvector import Vector
    from pgvector.psycopg import register_vector
    from psycopg import sql

    from rag_db import lade_vektortabelle, pruefe_vektorlaenge, verbinde_rag_db

    tabelle, dimensionen = lade_vektortabelle(embedding_modell)
    # Prüfe alle Vektoren, bevor PostgreSQL die bisherigen Abschnitte löscht.
    zeilen = []
    for abschnitt, vektor in zip(abschnitte, vektoren, strict=True):
        pruefe_vektorlaenge(vektor, dimensionen)
        zeilen.append((
            abschnitt["dateipfad"], abschnitt["startzeile"], abschnitt["endzeile"],
            abschnitt["text"], Vector(vektor),
        ))

    with verbinde_rag_db() as db:
        db.execute("CREATE EXTENSION IF NOT EXISTS vector")
        register_vector(db)
        db.execute(sql.SQL("""
            CREATE TABLE IF NOT EXISTS {tabelle} (
                dateipfad TEXT NOT NULL,
                startzeile INTEGER NOT NULL,
                endzeile INTEGER NOT NULL,
                text TEXT NOT NULL,
                embedding vector({dimensionen}) NOT NULL,
                PRIMARY KEY (dateipfad, startzeile, endzeile)
            )
        """).format(tabelle=tabelle, dimensionen=sql.Literal(dimensionen)))

        # Löschen und Einfügen bilden eine Transaktion. Bei einem Fehler
        # macht der with-Block beide Änderungen rückgängig.
        db.execute(sql.SQL("DELETE FROM {tabelle}").format(tabelle=tabelle))
        with db.cursor() as cursor:
            cursor.executemany(sql.SQL("""
                INSERT INTO {tabelle} (dateipfad, startzeile, endzeile, text, embedding)
                VALUES (%s, %s, %s, %s, %s)
            """).format(tabelle=tabelle), zeilen)


def kodiere_openrouter_import(texte):
    """Sammelt die Vektoren in Eingabereihenfolge, ohne schon etwas zu speichern."""
    from model_openrouter import (
        OpenRouterAufrufFehlgeschlagen,
        kodiere_openrouter_texte,
    )

    vektoren = []
    try:
        for start in range(0, len(texte), OPENROUTER_BATCHGROESSE):
            stapel = texte[start : start + OPENROUTER_BATCHGROESSE]
            vektoren.extend(kodiere_openrouter_texte(stapel))
    except (
        ModellschluesselFehlt,
        ModellverbindungFehlgeschlagen,
        ModellzeitUeberschritten,
        OpenRouterAufrufFehlgeschlagen,
    ) as fehler:
        raise SystemExit(f"OpenRouter-Import abgebrochen: {fehler}") from None

    return vektoren


def main(argumente=None):
    """Wählt das Modell, kodiert alle Absätze und speichert sie gemeinsam."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--embedding",
        choices=("e5", "openrouter"),
        default="e5",
        help="Embedding-Modell für den Import (Standard: e5).",
    )
    optionen = parser.parse_args(argumente)

    abschnitte = lade_abschnitte()
    if not abschnitte:
        raise SystemExit("Im gewählten Dokumentordner wurden keine Absätze gefunden.")

    texte = [abschnitt["text"] for abschnitt in abschnitte]
    if optionen.embedding == "e5":
        embedding_modell = E5_MODELL
        vektoren = kodiere_e5_absaetze(lade_e5_modell(), texte)
    else:
        embedding_modell = OPENROUTER_EMBEDDING_MODELL
        vektoren = kodiere_openrouter_import(texte)

    # Erst nach allen erfolgreichen Modellaufrufen beginnt der Schreibzugriff.
    speichere_abschnitte(abschnitte, vektoren, embedding_modell=embedding_modell)
    print(f"{len(abschnitte)} Absätze mit {embedding_modell} in PostgreSQL gespeichert.")


if __name__ == "__main__":
    main()
