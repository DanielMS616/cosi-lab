"""Prüft den Importablauf ohne API-Aufrufe und ohne PostgreSQL."""

import unittest
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import call, patch

from model_openrouter import OpenRouterAufrufFehlgeschlagen
from rag_embeddings import E5_MODELL, OPENROUTER_EMBEDDING_MODELL
from rag_import import main


class RagImportTests(unittest.TestCase):
    def test_ohne_option_bleibt_e5_aktiv(self):
        abschnitte = [{"text": "Erster Absatz"}]
        vektoren = [[0.1] * 384]
        with (
            patch("rag_import.lade_abschnitte", return_value=abschnitte),
            patch("rag_import.lade_e5_modell"),
            patch("rag_import.kodiere_e5_absaetze", return_value=vektoren),
            patch("model_openrouter.kodiere_openrouter_texte") as openrouter,
            patch("rag_import.speichere_abschnitte") as speichere,
            redirect_stdout(StringIO()),
        ):
            main([])

        openrouter.assert_not_called()
        speichere.assert_called_once_with(
            abschnitte, vektoren, embedding_modell=E5_MODELL
        )

    def test_openrouter_speichert_stapel_in_eingabereihenfolge(self):
        abschnitte = [{"text": f"Absatz {nummer}"} for nummer in range(3)]
        texte = [abschnitt["text"] for abschnitt in abschnitte]
        erster_stapel = [[0.1] * 1536, [0.2] * 1536]
        zweiter_stapel = [[0.3] * 1536]

        # Mit Stapelgröße 2 reichen drei Absätze für zwei Aufrufe.
        with (
            patch("rag_import.lade_abschnitte", return_value=abschnitte),
            patch("rag_import.OPENROUTER_BATCHGROESSE", 2),
            patch("rag_import.lade_e5_modell") as e5,
            patch(
                "model_openrouter.kodiere_openrouter_texte",
                side_effect=[erster_stapel, zweiter_stapel],
            ) as kodiere,
            patch("rag_import.speichere_abschnitte") as speichere,
            redirect_stdout(StringIO()),
        ):
            main(["--embedding", "openrouter"])

        e5.assert_not_called()
        self.assertEqual(kodiere.call_args_list, [call(texte[:2]), call(texte[2:])])
        speichere.assert_called_once_with(
            abschnitte,
            erster_stapel + zweiter_stapel,
            embedding_modell=OPENROUTER_EMBEDDING_MODELL,
        )

    def test_fehler_im_spaeteren_stapel_verhindert_das_speichern(self):
        abschnitte = [{"text": "Erster Absatz"}, {"text": "Zweiter Absatz"}]
        # Der erste Stapel gelingt. Erst der zweite Aufruf schlägt fehl.
        ergebnisse = [[[0.1] * 1536], OpenRouterAufrufFehlgeschlagen("Testfehler")]
        with (
            patch("rag_import.lade_abschnitte", return_value=abschnitte),
            patch("rag_import.OPENROUTER_BATCHGROESSE", 1),
            patch("model_openrouter.kodiere_openrouter_texte", side_effect=ergebnisse),
            patch("rag_import.speichere_abschnitte") as speichere,
        ):
            with self.assertRaisesRegex(SystemExit, "OpenRouter-Import abgebrochen"):
                main(["--embedding", "openrouter"])

        speichere.assert_not_called()