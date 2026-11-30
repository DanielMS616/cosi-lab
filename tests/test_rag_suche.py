"""Prüft die Wahl von Fragevektor und Vektortabelle ohne API oder Datenbank."""

import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from rag_embeddings import E5_MODELL, OPENROUTER_EMBEDDING_MODELL
from rag_suche import suche_fuer_frage_mit_strategie


class RagSucheTests(unittest.TestCase):
    def test_ohne_auswahl_geht_der_e5_vektor_an_die_e5_tabelle(self):
        vektor = [0.1] * 384
        db_suche = Mock(return_value=[{"text": "Ein Treffer"}])
        with (
            patch.dict(os.environ, {"RAG_BESTAND": "beispiele"}),
            patch("rag_bestaende.load_dotenv"),
            patch.dict(sys.modules, {"rag_db": SimpleNamespace(suche_abschnitte=db_suche)}),
            patch("rag_suche.lade_e5_modell"),
            patch("rag_suche.kodiere_e5_frage", return_value=vektor),
            patch("model_openrouter.kodiere_openrouter_texte") as openrouter,
        ):
            _, _, _, strategie = suche_fuer_frage_mit_strategie("Welche Halterung?", 1)

        db_suche.assert_called_once_with(
            vektor, 1, embedding_modell=E5_MODELL, bestand="beispiele"
        )
        openrouter.assert_not_called()
        self.assertEqual(strategie, "e5")

    def test_openrouter_vektor_und_kennungssortierung(self):
        vektor = [0.2] * 1536
        fundstelle = {"text": "Zu P-42 gehört S-413."}
        db_suche = Mock(return_value=[{"text": "Eine andere Station"}, fundstelle])
        frage = "Welcher Halter gehört zu P-42?"
        with (
            patch.dict(sys.modules, {"rag_db": SimpleNamespace(suche_abschnitte=db_suche)}),
            patch("rag_suche.lade_e5_modell") as e5,
            patch("model_openrouter.kodiere_openrouter_texte", return_value=[vektor]) as kodiere,
        ):
            treffer, e5_load_ms, _, strategie = suche_fuer_frage_mit_strategie(
                frage, 1, kennung_vorziehen=True, embedding="openrouter",
                bestand="foerdertechnik",
            )

        e5.assert_not_called()
        kodiere.assert_called_once_with([frage])
        db_suche.assert_called_once_with(
            vektor, 5, embedding_modell=OPENROUTER_EMBEDDING_MODELL,
            bestand="foerdertechnik",
        )
        self.assertEqual(treffer, [fundstelle])
        self.assertEqual(e5_load_ms, 0)
        self.assertEqual(strategie, "openrouter_kennung")

    def test_bestandswahl_gilt_nur_fuer_einen_suchaufruf(self):
        vektor = [0.1] * 384
        db_suche = Mock(return_value=[])
        fake_db = SimpleNamespace(suche_abschnitte=db_suche)
        with (
            patch.dict(os.environ, {"RAG_BESTAND": "praxis"}),
            patch("rag_bestaende.load_dotenv"),
            patch.dict(sys.modules, {"rag_db": fake_db}),
            patch("rag_suche.lade_e5_modell") as e5,
            patch("rag_suche.kodiere_e5_frage", return_value=vektor),
            patch("model_openrouter.kodiere_openrouter_texte") as openrouter,
        ):
            # Bei einem Tippfehler wird weder gesucht noch ein Modell geladen.
            with self.assertRaisesRegex(ValueError, "Unbekannter RAG-Bestand"):
                suche_fuer_frage_mit_strategie(
                    "Welche Halterung?", 1, embedding="openrouter", bestand="unbekannt"
                )
            openrouter.assert_not_called()
            e5.assert_not_called()
            db_suche.assert_not_called()

            suche_fuer_frage_mit_strategie("Welche Halterung?", 1, bestand="foerdertechnik")
            db_suche.assert_called_with(
                vektor, 1, embedding_modell=E5_MODELL, bestand="foerdertechnik"
            )

            suche_fuer_frage_mit_strategie("Welche Halterung?", 1)
            db_suche.assert_called_with(
                vektor, 1, embedding_modell=E5_MODELL, bestand="praxis"
            )
            self.assertEqual(os.environ["RAG_BESTAND"], "praxis")
