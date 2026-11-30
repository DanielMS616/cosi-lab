"""Prüft den Embedding-Adapter mit simulierten OpenRouter-Antworten."""

import unittest
from types import SimpleNamespace
from unittest.mock import patch

from model_openrouter import OpenRouterAufrufFehlgeschlagen, kodiere_openrouter_texte


class OpenRouterEmbeddingsTests(unittest.TestCase):
    def test_vektoren_werden_den_richtigen_texten_zugeordnet(self):
        erster = [0.1] * 1536
        zweiter = [0.2] * 1536

        with patch("model_openrouter._openrouter_client") as verbinde:
            # __enter__ liefert das Objekt hinter "as client".
            client = verbinde.return_value.__enter__.return_value
            # Die API liefert hier absichtlich den zweiten Vektor zuerst.
            client.embeddings.create.return_value = SimpleNamespace(data=[
                SimpleNamespace(index=1, embedding=zweiter),
                SimpleNamespace(index=0, embedding=erster),
            ])

            self.assertEqual(
                kodiere_openrouter_texte(["Erster Absatz", "Zweiter Absatz"]),
                [erster, zweiter],
            )
            client.embeddings.create.assert_called_once_with(
                model="openai/text-embedding-3-small",
                input=["Erster Absatz", "Zweiter Absatz"],
                dimensions=1536,
                encoding_format="float",
            )

    def test_unbrauchbare_antworten_werden_abgewiesen(self):
        erster = SimpleNamespace(index=0, embedding=[0.1] * 1536)
        zu_kurz = SimpleNamespace(index=1, embedding=[0.2] * 384)
        nicht_endlich = SimpleNamespace(index=1, embedding=[float("nan")] * 1536)

        with patch("model_openrouter._openrouter_client") as verbinde:
            client = verbinde.return_value.__enter__.return_value
            for fall, daten in (
                ("fehlender Vektor", [erster]),
                ("doppelter Index", [erster, erster]),
                ("falsche Länge", [erster, zu_kurz]),
                ("ungültige Zahl", [erster, nicht_endlich]),
            ):
                with self.subTest(fall=fall):
                    client.embeddings.create.return_value = SimpleNamespace(data=daten)
                    with self.assertRaises(OpenRouterAufrufFehlgeschlagen):
                        kodiere_openrouter_texte(["Erster Absatz", "Zweiter Absatz"])

    def test_ohne_verwertbare_texte_entsteht_kein_api_aufruf(self):
        with patch("model_openrouter._openrouter_client") as verbinde:
            self.assertEqual(kodiere_openrouter_texte([]), [])
            with self.assertRaises(ValueError):
                kodiere_openrouter_texte(["   "])

        verbinde.assert_not_called()