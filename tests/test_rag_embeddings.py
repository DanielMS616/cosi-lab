"""Prüft E5-Eingaben und Vektorgrößen ohne Modell-Download."""

import unittest
from unittest.mock import Mock

from rag_embeddings import kodiere_e5_absaetze, kodiere_e5_frage


class RagEmbeddingsTests(unittest.TestCase):
    def test_frage_verwendet_query_praefix(self):
        vektor = [0.1] * 384
        modell = Mock()
        modell.encode.return_value = vektor

        self.assertIs(kodiere_e5_frage(modell, "Welcher Halter?"), vektor)
        modell.encode.assert_called_once_with(
            "query: Welcher Halter?", normalize_embeddings=True
        )

    def test_absaetze_verwenden_passage_praefixe_in_originalreihenfolge(self):
        vektoren = [[0.1] * 384, [0.2] * 384]
        modell = Mock()
        modell.encode.return_value = vektoren

        self.assertIs(kodiere_e5_absaetze(modell, ["Erster", "Zweiter"]), vektoren)
        modell.encode.assert_called_once_with(
            ["passage: Erster", "passage: Zweiter"], normalize_embeddings=True
        )

    def test_falsche_dimension_wird_bei_frage_und_absatz_abgewiesen(self):
        modell = Mock()
        falscher_vektor = [0.1] * 1536

        modell.encode.return_value = falscher_vektor
        with self.assertRaisesRegex(ValueError, "384.*1536"):
            kodiere_e5_frage(modell, "Welcher Halter?")

        # Auch ein falscher Vektor mitten in einem Import muss auffallen.
        modell.encode.return_value = [[0.1] * 384, falscher_vektor]
        with self.assertRaisesRegex(ValueError, "384.*1536"):
            kodiere_e5_absaetze(modell, ["Erster", "Zweiter"])