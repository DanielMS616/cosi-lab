"""Prüft das Lesen und Erweitern älterer SQLite-Dateien."""

import sqlite3
import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from rag_run_storage import load_rag_run, save_rag_run


class RagRunStorageTests(unittest.TestCase):
    def test_alte_datei_bleibt_lesbar_und_speichert_neue_angaben(self):
        lauf = {
            "requested_at_utc": "2026-11-30T09:00:00Z",
            "question": "Welche Teilenummer hat der Halter?",
            "top_k": 1,
            "retrieval_model": "e5-test",
            "provider": "gpt",
            "model": "gpt-test",
            "max_output_tokens": 240,
            "prompt": "Alter Prompt mit Umlauten.",
            "response_text": "Der Halter hat die Teilenummer S-413.",
            "input_tokens": None,
            "output_tokens": None,
            "e5_load_ms": 0,
            "retrieval_ms": 0,
            "client_duration_ms": 1,
            "provider_duration_ms": None,
            "api_status": "completed",
            "incomplete_reason": None,
        }

        with TemporaryDirectory() as ordner:
            datenbank = Path(ordner) / "rag-test.sqlite3"
            basis_id = save_rag_run(datenbank, lauf, [])
            frisch_gelesen = load_rag_run(datenbank, basis_id)

            self.assertIsNone(frisch_gelesen["basis_lauf_id"])
            self.assertIsNone(frisch_gelesen["bestand"])

            # Stelle nur in dieser temporären Testdatei das alte Schema nach.
            with closing(sqlite3.connect(datenbank)) as db, db:
                db.execute("ALTER TABLE rag_runs DROP COLUMN basis_lauf_id")
                db.execute("ALTER TABLE rag_runs DROP COLUMN bestand")

            # Der alte Lauf ist schon vor der Schema-Erweiterung lesbar.
            self.assertEqual(load_rag_run(datenbank, basis_id), frisch_gelesen)

            # Beim nächsten Speichern werden die fehlenden Spalten ergänzt.
            neuer_lauf = {
                **lauf,
                "basis_lauf_id": basis_id,
                "bestand": "foerdertechnik",
            }
            neue_id = save_rag_run(datenbank, neuer_lauf, [])
            gespeichert = load_rag_run(datenbank, neue_id)

            self.assertNotEqual(neue_id, basis_id)
            self.assertEqual(gespeichert["basis_lauf_id"], basis_id)
            self.assertEqual(gespeichert["bestand"], "foerdertechnik")
            self.assertEqual(load_rag_run(datenbank, basis_id), frisch_gelesen)