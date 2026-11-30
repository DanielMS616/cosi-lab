"""Vergleicht zwei OpenRouter-Modelle mit dem Prompt eines gespeicherten Laufs."""

import argparse
import sqlite3
from json import JSONDecodeError

from model_openrouter import OpenRouterAufrufFehlgeschlagen
from modell_fehler import (
    ModellschluesselFehlt,
    ModellverbindungFehlgeschlagen,
    ModellzeitUeberschritten,
)
from rag_antwort import rufe_antwortmodell_auf
from rag_run_storage import RUN_DATABASE, load_rag_run
from rag_zitate import pruefe_zitate


# Genau diese beiden Modelle vergleichen wir. Weitere Freigaben lösen
# dadurch nicht automatisch zusätzliche API-Aufrufe aus.
VERGLEICHSMODELLE = ("openai/gpt-4o-mini", "openai/gpt-5-mini")
TOKEN_LIMIT = 1024


def main():
    """Liest einen Basislauf und gibt beide Antworten im Terminal aus."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lauf_id", type=int, help="ID des gespeicherten Basislaufs")
    argumente = parser.parse_args()

    if not 1 <= argumente.lauf_id <= 2**63 - 1:
        parser.error("Die Lauf-ID muss eine gültige positive SQLite-ID sein.")
    if not RUN_DATABASE.exists():
        parser.exit(1, "Hier gibt es noch keine SQLite-Datei mit RAG-Läufen.\n")

    try:
        lauf = load_rag_run(RUN_DATABASE, argumente.lauf_id)
    except (sqlite3.Error, JSONDecodeError):
        parser.exit(1, "Der gespeicherte Lauf konnte nicht gelesen werden.\n")
    if lauf is None:
        parser.exit(1, f"Lauf #{argumente.lauf_id} wurde nicht gefunden.\n")

    print(f"Basislauf #{argumente.lauf_id}: {lauf['question']}", flush=True)
    for modell in VERGLEICHSMODELLE:
        print(f"\n=== {modell} ===", flush=True)
        try:
            # Beide Modelle sehen dieselbe Frage und dieselben Ausschnitte.
            # Der Prompt liegt bereits fertig in SQLite; die Suche entfällt.
            ergebnis = rufe_antwortmodell_auf(
                lauf["prompt"],
                "openrouter",
                modell=modell,
                max_output_tokens=TOKEN_LIMIT,
            )
        except (
            ModellschluesselFehlt,
            ModellverbindungFehlgeschlagen,
            ModellzeitUeberschritten,
            OpenRouterAufrufFehlgeschlagen,
        ) as fehler:
            parser.exit(1, f"Aufruf für {modell} fehlgeschlagen: {fehler}\n")

        # Prüfe die Zitate gegen die damals übergebenen Quellen.
        zitate = pruefe_zitate(ergebnis["text"], lauf["sources"])
        print(ergebnis["text"])
        print("API-Status:", ergebnis.get("status"))
        print("Zitatprüfung:", zitate)


if __name__ == "__main__":
    main()