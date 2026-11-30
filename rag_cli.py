"""Terminalprogramm für die Dokusuche und optionale Modellantworten."""

import argparse

from model_openrouter import OpenRouterAufrufFehlgeschlagen
from modell_fehler import (
    ModellschluesselFehlt,
    ModellverbindungFehlgeschlagen,
    ModellzeitUeberschritten,
)
from rag_ablauf import beantworte_und_speichere
from rag_bestaende import RAG_BESTAENDE, lade_rag_bestandsname
from rag_embeddings import EMBEDDING_MODELLE
from rag_prompt import baue_prompt
from rag_suche import suche_fuer_frage_mit_strategie


def main():
    parser = argparse.ArgumentParser(
        description="Durchsucht den gewählten Dokumentbestand."
    )
    parser.add_argument("frage", help="Suchfrage in Anführungszeichen")
    parser.add_argument(
        "--bestand",
        choices=RAG_BESTAENDE,
        help="Dokumentbestand für diese Suche (Standard: RAG_BESTAND).",
    )
    parser.add_argument(
        "--embedding",
        choices=EMBEDDING_MODELLE,
        default="e5",
        help="Embedding-Modell für die Suche (Standard: e5).",
    )
    parser.add_argument(
        "--show-text",
        action="store_true",
        help="Zeigt den Originaltext des besten Treffers.",
    )
    parser.add_argument(
        "--top-k",
        type=int,
        metavar="ANZAHL",
        help="Zeigt höchstens ANZAHL Treffer. Ohne Schalter erscheinen alle.",
    )
    parser.add_argument(
        "--show-prompt",
        action="store_true",
        help="Zeigt den Prompt mit den ausgewählten Fundstellen.",
    )

    # Pro Aufruf kann höchstens ein Antwortmodell gewählt werden.
    modellschalter = parser.add_mutually_exclusive_group()
    modellschalter.add_argument(
        "--gpt",
        action="store_true",
        help="Sendet den Prompt an GPT und zeigt die Antwort.",
    )
    modellschalter.add_argument(
        "--gemini",
        action="store_true",
        help="Sendet den Prompt an Gemini und zeigt die Antwort.",
    )
    args = parser.parse_args()

    frage = args.frage.strip()
    if not frage:
        parser.error("Die Frage darf nicht leer sein.")

    # Ohne --top-k ist der Wert None. Nur angegebene Zahlen müssen wir prüfen.
    if args.top_k is not None and args.top_k < 1:
        parser.error("--top-k muss mindestens 1 sein.")

    # Einmal auflösen, damit Suche, Anzeige und Speicherung dasselbe Ziel verwenden.
    bestandsname = lade_rag_bestandsname(args.bestand)
    suchmodell = EMBEDDING_MODELLE[args.embedding]
    importbefehl = (
        f"RAG_BESTAND={bestandsname} .venv/bin/python rag_import.py "
        f"--embedding {args.embedding}"
    )

    # Für --help werden die PostgreSQL-Bibliotheken noch nicht gebraucht.
    from psycopg.errors import UndefinedTable

    try:
        sichtbare_treffer, e5_load_ms, retrieval_ms, suchstrategie = (
            suche_fuer_frage_mit_strategie(
                frage,
                args.top_k,
                embedding=args.embedding,
                bestand=bestandsname,
            )
        )
    except UndefinedTable:
        raise SystemExit(
            f"Die Vektortabelle fehlt im Dokumentbestand {bestandsname}. "
            f"Führe zuerst {importbefehl} aus."
        ) from None
    except (
        ModellschluesselFehlt,
        ModellverbindungFehlgeschlagen,
        ModellzeitUeberschritten,
        OpenRouterAufrufFehlgeschlagen,
    ) as fehler:
        raise SystemExit(f"Suche abgebrochen: {fehler}") from None

    if not sichtbare_treffer:
        print(
            f"Keine Absätze im Dokumentbestand {bestandsname} gefunden. "
            f"Führe bei Bedarf {importbefehl} aus."
        )
        return

    print(f"Frage: {frage}")
    print(f"Dokumentbestand: {bestandsname}")
    print(f"Suchmodell: {suchmodell}")
    print(f"Treffer aus PostgreSQL: {len(sichtbare_treffer)}")
    for rang, eintrag in enumerate(sichtbare_treffer, start=1):
        fundstelle = (
            f"{eintrag['datei']}:{eintrag['startzeile']}-{eintrag['endzeile']}"
        )
        print(f"{rang}. {fundstelle}  {eintrag['wert']:.3f}")

    if args.show_text:
        bester_treffer = sichtbare_treffer[0]
        print("\nOriginaltext zu Platz 1:")
        print(bester_treffer["text"])

    # Baue den Prompt einmal für die Vorschau und die optionale Antwort.
    mit_antwort = args.gpt or args.gemini
    if args.show_prompt or mit_antwort:
        prompt = baue_prompt(frage, sichtbare_treffer)

        if args.show_prompt:
            print("\nPromptvorschau:")
            print(prompt)

        if mit_antwort:
            # Das Suchmodell und der Anbieter für die Antwort sind unabhängig.
            anbieter = "GPT" if args.gpt else "Gemini"
            ergebnis, zitatpruefung, lauf_id = beantworte_und_speichere(
                frage,
                prompt,
                sichtbare_treffer,
                anbieter=anbieter.lower(),
                top_k=args.top_k,
                suchmodell=suchmodell,
                bestand=bestandsname,
                suchstrategie=suchstrategie,
                e5_load_ms=e5_load_ms,
                retrieval_ms=retrieval_ms,
            )

            print(f"\n{anbieter}-Antwort:")
            print(ergebnis["text"])

            # Warne bei Zitaten, die keiner übergebenen Fundstelle entsprechen.
            if zitatpruefung["unbekannt"]:
                print("\nZitatwarnung: Diese Fundstellen standen nicht im Prompt:")
                for zitat in zitatpruefung["unbekannt"]:
                    print(f"- {zitat}")

            if args.gpt:
                print(f"\nAPI-Status: {ergebnis['status']}")
                if ergebnis["incomplete_reason"]:
                    print(f"Grund: {ergebnis['incomplete_reason']}")

            print(f"RAG-Lauf gespeichert: ID {lauf_id}")


if __name__ == "__main__":
    main()