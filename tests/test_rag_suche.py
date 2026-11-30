"""Prüft die Wahl von Fragevektor und Vektortabelle ohne API oder Datenbank."""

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
        fake_db = SimpleNamespace(suche_abschnitte=db_suche)

        with (
            patch.dict(sys.modules, {"rag_db": fake_db}),
            patch("rag_suche.lade_e5_modell"),
            patch("rag_suche.kodiere_e5_frage", return_value=vektor),
            patch("model_openrouter.kodiere_openrouter_texte") as openrouter,
        ):
            _, _, _, strategie = suche_fuer_frage_mit_strategie("Welche Halterung?", 1)

        db_suche.assert_called_once_with(vektor, 1, embedding_modell=E5_MODELL)
        openrouter.assert_not_called()
        self.assertEqual(strategie, "e5")

    def test_openrouter_vektor_und_kennungssortierung(self):
        vektor = [0.2] * 1536
        fundstelle = {"text": "Zu P-42 gehört S-413."}
        db_suche = Mock(return_value=[{"text": "Eine andere Station"}, fundstelle])
        fake_db = SimpleNamespace(suche_abschnitte=db_suche)
        frage = "Welcher Halter gehört zu P-42?"

        with (
            patch.dict(sys.modules, {"rag_db": fake_db}),
            patch("rag_suche.lade_e5_modell") as e5,
            patch("model_openrouter.kodiere_openrouter_texte", return_value=[vektor]) as kodiere,
        ):
            treffer, e5_load_ms, _, strategie = suche_fuer_frage_mit_strategie(
                frage, 1, kennung_vorziehen=True, embedding="openrouter"
            )

        e5.assert_not_called()
        kodiere.assert_called_once_with([frage])
        db_suche.assert_called_once_with(
            vektor, 5, embedding_modell=OPENROUTER_EMBEDDING_MODELL
        )
        self.assertEqual(treffer, [fundstelle])
        self.assertEqual(e5_load_ms, 0)
        self.assertEqual(strategie, "openrouter_kennung")