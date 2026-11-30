"""Prüft den Weg von der Modellwahl bis zum gespeicherten Lauf."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from httpx import ASGITransport, AsyncClient

from rag_embeddings import E5_MODELL, OPENROUTER_EMBEDDING_MODELL
from model_openrouter import OPENROUTER_MODELLE, OpenRouterAufrufFehlgeschlagen
from rag_api import app


FRAGE = "Welche Teilenummer ist für P-42 hinterlegt?"
FUNDSTELLEN = [{
    "datei": "examples/rag-foerdertechnik/anlagenuebersicht-lesestrecke.md",
    "startzeile": 13,
    "endzeile": 16,
    "text": "Zu P-42 gehört S-413.",
    "wert": 0.9,
}]


class ModellwahlTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        ordner = TemporaryDirectory()
        self.addCleanup(ordner.cleanup)
        self.datenbank = Path(ordner.name) / "model_runs.sqlite3"
        self.client = AsyncClient(transport=ASGITransport(app=app), base_url="http://test")
        self.addAsyncCleanup(self.client.aclose)

    async def test_modell_kommt_beim_adapter_an_und_wird_gespeichert(self):
        # Suche und Modell sind simuliert, SQLite schreibt tatsächlich.
        with (
            patch("rag_api.RUN_DATABASE", self.datenbank),
            patch("rag_api.suche_fuer_api", return_value=(FUNDSTELLEN, 0, 12, "e5")),
            patch("rag_ablauf.rufe_antwortmodell_auf") as aufruf,
        ):
            for modell in OPENROUTER_MODELLE:
                with self.subTest(modell=modell):
                    aufruf.return_value = {
                        "text": "S-413",
                        "model": modell,
                        "requested_at_utc": "2026-11-30T09:00:00+00:00",
                        "client_duration_ms": 24,
                    }
                    post = await self.client.post(
                        "/rag/antwort",
                        json={"frage": FRAGE, "anbieter": "openrouter", "modell": modell},
                    )
                    self.assertEqual(post.status_code, 200, post.text)
                    daten = post.json()
                    aufruf.assert_called_with(
                        daten["prompt"], "openrouter",
                        max_output_tokens=1024, modell=modell,
                    )
                    get = await self.client.get(f"/rag/laeufe/{daten['lauf_id']}")
                    self.assertEqual(get.status_code, 200, get.text)
                    self.assertEqual(get.json()["model"], modell)
                    self.assertEqual(get.json()["provider"], "openrouter")
                    self.assertEqual(get.json()["max_output_tokens"], 1024)

    async def test_nicht_freigegebenes_modell_loest_keine_suche_aus(self):
        with patch("rag_api.suche_fuer_api") as suche:
            antwort = await self.client.post(
                "/rag/antwort",
                json={"frage": FRAGE, "anbieter": "openrouter", "modell": "nicht-freigegeben"},
            )
        self.assertEqual(antwort.status_code, 422)
        suche.assert_not_called()

    async def test_minutenlimit_bleibt_429_und_speichert_keinen_lauf(self):
        with (
            patch("rag_api.RUN_DATABASE", self.datenbank),
            patch("rag_api.suche_fuer_api", return_value=(FUNDSTELLEN, 0, 12, "e5")),
            patch(
                "rag_ablauf.rufe_antwortmodell_auf",
                side_effect=OpenRouterAufrufFehlgeschlagen("Anfragelimit", http_status=429),
            ),
        ):
            antwort = await self.client.post(
                "/rag/antwort",
                json={"frage": FRAGE, "anbieter": "openrouter", "modell": OPENROUTER_MODELLE[0]},
            )
        self.assertEqual(antwort.status_code, 429)
        self.assertEqual(antwort.json()["detail"], "Anfragelimit")
        self.assertFalse(self.datenbank.exists())

    async def test_wiederholung_speichert_neuen_lauf_ohne_suche(self):
        modell = OPENROUTER_MODELLE[-1]
        modellantwort = {
            "text": "S-413",
            "model": "gpt-test",
            "requested_at_utc": "2026-11-30T09:00:00+00:00",
            "client_duration_ms": 24,
        }
        with (
            patch("rag_api.RUN_DATABASE", self.datenbank),
            patch(
                "rag_api.suche_fuer_api", return_value=(FUNDSTELLEN, 0, 12, "e5")
            ) as suche,
            patch("rag_ablauf.rufe_antwortmodell_auf", return_value=modellantwort) as aufruf,
        ):
            erster_post = await self.client.post(
                "/rag/antwort", json={"frage": FRAGE, "anbieter": "gpt"}
            )
            self.assertEqual(erster_post.status_code, 200, erster_post.text)
            basis = erster_post.json()
            basis_id = basis["lauf_id"]

            # Ab hier zählen nur die Aufrufe für die Wiederholung.
            suche.reset_mock()
            aufruf.reset_mock()
            aufruf.return_value = {**modellantwort, "model": modell}
            wiederholung = await self.client.post(
                f"/rag/laeufe/{basis_id}/erneut",
                json={"anbieter": "openrouter", "modell": modell},
            )

            self.assertEqual(wiederholung.status_code, 201, wiederholung.text)
            daten = wiederholung.json()
            self.assertEqual(daten["basis_lauf_id"], basis_id)
            self.assertNotEqual(daten["lauf_id"], basis_id)
            suche.assert_not_called()
            aufruf.assert_called_once_with(
                basis["prompt"], "openrouter", max_output_tokens=1024, modell=modell
            )

            detail = await self.client.get(f"/rag/laeufe/{daten['lauf_id']}")
            self.assertEqual(detail.status_code, 200, detail.text)
            self.assertEqual(detail.json()["basis_lauf_id"], basis_id)
            self.assertEqual(detail.json()["model"], modell)

    async def test_wiederholung_lehnt_ungueltige_anfragen_ab(self):
        pfad = "/rag/laeufe/62/erneut"
        with (
            patch("rag_api.RUN_DATABASE", self.datenbank),
            patch("rag_ablauf.rufe_antwortmodell_auf") as aufruf,
        ):
            for eingabe, status in (
                ({"anbieter": "gpt", "prompt": "Andere Frage"}, 422),
                ({"anbieter": "openrouter", "modell": "nicht-freigegeben"}, 422),
                ({"anbieter": "gpt"}, 404),
            ):
                with self.subTest(eingabe=eingabe):
                    antwort = await self.client.post(pfad, json=eingabe)
                    self.assertEqual(antwort.status_code, status, antwort.text)

        aufruf.assert_not_called()
        self.assertFalse(self.datenbank.exists())

    async def test_embedding_katalog_und_vorschau_standard(self):
        katalog = await self.client.get("/rag/embeddingmodelle")
        self.assertEqual(katalog.status_code, 200, katalog.text)
        self.assertEqual(katalog.json()["standard"], "e5")
        self.assertIn(
            {"id": "openrouter", "modell": OPENROUTER_EMBEDDING_MODELL},
            katalog.json()["modelle"],
        )

        with patch(
            "rag_api.suche_fuer_api", return_value=(FUNDSTELLEN, 0, 12, "e5")
        ) as suche:
            vorschau = await self.client.post("/rag/vorschau", json={"frage": FRAGE})

        self.assertEqual(vorschau.status_code, 200, vorschau.text)
        self.assertEqual(vorschau.json()["retrieval_model"], E5_MODELL)
        suche.assert_called_once_with(
            FRAGE, 3, kennung_vorziehen=False, embedding="e5"
        )

    async def test_antwort_speichert_embedding_unabhaengig_vom_antwortmodell(self):
        modellantwort = {
            "text": "S-413",
            "model": "gpt-test",
            "requested_at_utc": "2026-11-30T09:00:00+00:00",
            "client_duration_ms": 24,
        }
        # Die Suche und die Antwort sind simuliert. SQLite speichert den Lauf echt.
        with (
            patch("rag_api.RUN_DATABASE", self.datenbank),
            patch(
                "rag_api.suche_fuer_api",
                return_value=(FUNDSTELLEN, 0, 12, "openrouter"),
            ) as suche,
            patch("rag_ablauf.rufe_antwortmodell_auf", return_value=modellantwort),
        ):
            antwort = await self.client.post(
                "/rag/antwort",
                json={"frage": FRAGE, "embedding": "openrouter", "anbieter": "gpt"},
            )
            self.assertEqual(antwort.status_code, 200, antwort.text)
            daten = antwort.json()
            self.assertEqual(daten["retrieval_model"], OPENROUTER_EMBEDDING_MODELL)

            detail = await self.client.get(f"/rag/laeufe/{daten['lauf_id']}")
            self.assertEqual(detail.status_code, 200, detail.text)
            self.assertEqual(detail.json()["retrieval_model"], OPENROUTER_EMBEDDING_MODELL)
            self.assertEqual(detail.json()["model"], "gpt-test")

        suche.assert_called_once_with(
            FRAGE, 3, kennung_vorziehen=False, embedding="openrouter"
        )

    async def test_unbekanntes_embedding_startet_keine_suche(self):
        with patch("rag_api.suche_fuer_api") as suche:
            antwort = await self.client.post(
                "/rag/vorschau",
                json={"frage": FRAGE, "embedding": "unbekannt"},
            )

        self.assertEqual(antwort.status_code, 422, antwort.text)
        suche.assert_not_called()