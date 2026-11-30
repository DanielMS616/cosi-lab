"""Prüft den Weg von der Modellwahl bis zum gespeicherten Lauf."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from httpx import ASGITransport, AsyncClient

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
