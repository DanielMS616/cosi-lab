"""Prüft die Wiederholung gespeicherter RAG-Läufe ohne echten Modellaufruf."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from rag_ablauf import beantworte_und_speichere, wiederhole_rag_lauf
from rag_run_storage import load_rag_run


class RagWiederholungTests(unittest.TestCase):
    def test_wiederholung_uebernimmt_prompt_und_bestand_des_basislaufs(self):
        frage = "Welche Teilenummer ist belegt?"
        # Auch der Zeilenumbruch am Ende muss unverändert bleiben.
        prompt = "Gespeicherte Frage und Fundstellen mit Umlauten äöü.\n"
        fundstellen = [
            {
                "datei": "examples/rag/halter.md",
                "startzeile": 7,
                "endzeile": 9,
                "text": "Der Halter hat die Teilenummer S-413.",
                "wert": 0.93,
            },
            {
                "datei": "examples/rag/halter.md",
                "startzeile": 2,
                "endzeile": 3,
                "text": "Es gibt mehrere Halter.",
                "wert": 0.81,
            },
        ]
        alte_antwort = {
            "text": "Erste Antwort.",
            "model": "gpt-test",
            "requested_at_utc": "2026-11-30T08:00:00Z",
            "client_duration_ms": 50,
        }
        neue_antwort = {
            **alte_antwort,
            "text": "S-413 (Fundstelle: examples/rag/halter.md:7-9).",
            "model": "openai/gpt-5-mini",
            "requested_at_utc": "2026-11-30T08:01:00Z",
        }

        with TemporaryDirectory() as ordner:
            datenbank = Path(ordner) / "rag-test.sqlite3"

            # Lege den Basislauf über den normalen Antwortablauf an.
            with patch(
                "rag_ablauf.rufe_antwortmodell_auf", return_value=alte_antwort
            ):
                _, _, basis_id = beantworte_und_speichere(
                    frage,
                    prompt,
                    fundstellen,
                    anbieter="gpt",
                    top_k=2,
                    suchmodell="e5-test",
                    suchstrategie="e5_kennung",
                    bestand="foerdertechnik",
                    e5_load_ms=40,
                    retrieval_ms=8,
                    database_path=datenbank,
                )
            basis_vorher = load_rag_run(datenbank, basis_id)

            # Simuliere einen anderen Standard zur Zeit der Wiederholung.
            # Nur der Modellaufruf ist ersetzt; SQLite und Zitatprüfung laufen echt.
            with (
                patch.dict("os.environ", {"RAG_BESTAND": "praxis"}),
                patch(
                    "rag_ablauf.rufe_antwortmodell_auf", return_value=neue_antwort
                ) as modellaufruf,
            ):
                antwort, zitate, neue_id = wiederhole_rag_lauf(
                    basis_id,
                    anbieter="openrouter",
                    modell="openai/gpt-5-mini",
                    database_path=datenbank,
                )

            modellaufruf.assert_called_once_with(
                prompt,
                "openrouter",
                modell="openai/gpt-5-mini",
                max_output_tokens=1024,
            )

            # Die Wiederholung erhält eine eigene ID und ändert den Basislauf nicht.
            self.assertNotEqual(neue_id, basis_id)
            self.assertEqual(load_rag_run(datenbank, basis_id), basis_vorher)
            wiederholung = load_rag_run(datenbank, neue_id)

        self.assertEqual(wiederholung["basis_lauf_id"], basis_id)
        self.assertEqual(wiederholung["bestand"], "foerdertechnik")
        for feld in (
            "question",
            "prompt",
            "sources",
            "top_k",
            "retrieval_model",
            "search_strategy",
        ):
            self.assertEqual(wiederholung[feld], basis_vorher[feld], feld)

        # Die Suchangaben stammen aus dem Basislauf. Neu gesucht wurde nicht.
        self.assertEqual(wiederholung["e5_load_ms"], 0)
        self.assertEqual(wiederholung["retrieval_ms"], 0)
        self.assertEqual(wiederholung["provider"], "openrouter")
        self.assertEqual(wiederholung["model"], "openai/gpt-5-mini")
        self.assertEqual(wiederholung["response_text"], neue_antwort["text"])
        self.assertEqual(antwort["text"], neue_antwort["text"])
        self.assertEqual(
            zitate,
            {"erkannt": ["examples/rag/halter.md:7-9"], "unbekannt": []},
        )

    def test_fehlender_basislauf_loest_keinen_modellaufruf_aus(self):
        with TemporaryDirectory() as ordner:
            datenbank = Path(ordner) / "rag-test.sqlite3"

            with patch("rag_ablauf.rufe_antwortmodell_auf") as modellaufruf:
                # Eine fehlende Datenbank wird nicht angelegt.
                self.assertIsNone(
                    wiederhole_rag_lauf(62, anbieter="gpt", database_path=datenbank)
                )
                self.assertFalse(datenbank.exists())

                # Eine vorhandene Datei ohne den gesuchten Lauf reicht auch nicht.
                datenbank.touch()
                self.assertIsNone(
                    wiederhole_rag_lauf(62, anbieter="gpt", database_path=datenbank)
                )

            modellaufruf.assert_not_called()