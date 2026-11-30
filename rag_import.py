"""Importiert Dokumentabsätze und ihre Embeddings nach PostgreSQL."""

from pathlib import Path

from pgvector import Vector
from pgvector.psycopg import register_vector
from psycopg import sql

from rag_db import (
    lade_rag_bestand,
    lade_vektortabelle,
    pruefe_vektorlaenge,
    verbinde_rag_db,
)
from rag_embeddings import E5_MODELL, kodiere_e5_absaetze, lade_e5_modell


PROJEKTORDNER = Path(__file__).resolve().parent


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
    abschnitte = []

    # Der Ordner gehört zum selben Bestand wie die Datenbankverbindung.
    dokumentordner, _ = lade_rag_bestand()
    ordner = PROJEKTORDNER / dokumentordner

    for datei in sorted(ordner.glob("*.md")):
        if datei.is_file():
            for abschnitt in lese_absaetze(datei):
                # Der relative Pfad funktioniert auch auf anderen Rechnern.
                abschnitt["dateipfad"] = datei.relative_to(PROJEKTORDNER).as_posix()
                abschnitte.append(abschnitt)

    return abschnitte


def speichere_abschnitte(abschnitte, vektoren, *, embedding_modell=E5_MODELL):
    """Ersetzt die Abschnitte in der Tabelle des gewählten Modells."""
    tabelle, dimensionen = lade_vektortabelle(embedding_modell)
    zeilen = []

    # Prüfe alle Vektoren, bevor vorhandene Abschnitte gelöscht werden.
    # strict=True meldet auch, wenn die Anzahl der Vektoren nicht passt.
    for abschnitt, vektor in zip(abschnitte, vektoren, strict=True):
        pruefe_vektorlaenge(vektor, dimensionen)
        zeilen.append((
            abschnitt["dateipfad"],
            abschnitt["startzeile"],
            abschnitt["endzeile"],
            abschnitt["text"],
            Vector(vektor),
        ))

    with verbinde_rag_db() as db:
        db.execute("CREATE EXTENSION IF NOT EXISTS vector")
        register_vector(db)

        # Tabellenname und Vektorlänge kommen aus der festen Modellzuordnung.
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

        # Löschen und Einfügen betreffen nur die gewählte Tabelle und laufen
        # in einer Transaktion. Bei einem Fehler wird beides zurückgerollt.
        db.execute(sql.SQL("DELETE FROM {tabelle}").format(tabelle=tabelle))

        with db.cursor() as cursor:
            cursor.executemany(sql.SQL("""
                INSERT INTO {tabelle}
                    (dateipfad, startzeile, endzeile, text, embedding)
                VALUES (%s, %s, %s, %s, %s)
            """).format(tabelle=tabelle), zeilen)


def main():
    """Kodiert die Absätze des gewählten Bestands mit E5 und speichert sie."""
    abschnitte = lade_abschnitte()
    if not abschnitte:
        raise SystemExit("Im gewählten Dokumentordner wurden keine Absätze gefunden.")

    # Beim Import kodieren wir Dokumentabsätze. Die Suche kodiert später Fragen.
    modell = lade_e5_modell()
    texte = [abschnitt["text"] for abschnitt in abschnitte]
    vektoren = kodiere_e5_absaetze(modell, texte)

    # Ohne Modellargument verwendet die Speicherfunktion die E5-Tabelle.
    speichere_abschnitte(abschnitte, vektoren)
    print(f"{len(abschnitte)} Absätze in PostgreSQL gespeichert.")


if __name__ == "__main__":
    main()