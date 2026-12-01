"""Prüft den Weg von der Modell- und Bestandswahl zum gespeicherten Lauf."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import call, patch

from httpx import ASGITransport, AsyncClient

from model_openrouter import OPENROUTER_MODELLE, OpenRouterAufrufFehlgeschlagen
from rag_api import app
from rag_embeddings import E5_MODELL, OPENROUTER_EMBEDDING_MODELL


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

    async def test_embedding_katalog_und_vorschau_standard(self):
        katalog = await self.client.get("/rag/embeddingmodelle")
        self.assertEqual(katalog.status_code, 200, katalog.text)
        self.assertEqual(katalog.json()["standard"], "e5")
        self.assertIn(
            {"id": "openrouter", "modell": OPENROUTER_EMBEDDING_MODELL},
            katalog.json()["modelle"],
        )

        # Die Auswahl für eine Anfrage darf den Serverstandard nicht ändern.
        with (
            patch.dict("os.environ", {"RAG_BESTAND": "praxis"}),
            patch("rag_bestaende.load_dotenv"),
            patch(
                "rag_api.suche_fuer_api", return_value=(FUNDSTELLEN, 0, 12, "e5")
            ) as suche,
        ):
            bestaende = await self.client.get("/rag/bestaende")
            explizit = await self.client.post(
                "/rag/vorschau",
                json={"frage": FRAGE, "bestand": "foerdertechnik"},
            )
            vorschau = await self.client.post("/rag/vorschau", json={"frage": FRAGE})

        self.assertEqual(bestaende.status_code, 200, bestaende.text)
        self.assertEqual(bestaende.json()["standard"], "praxis")
        self.assertIn("foerdertechnik", bestaende.json()["bestaende"])
        self.assertEqual(explizit.status_code, 200, explizit.text)
        self.assertEqual(explizit.json()["bestand"], "foerdertechnik")
        self.assertEqual(vorschau.status_code, 200, vorschau.text)
        self.assertEqual(vorschau.json()["retrieval_model"], E5_MODELL)
        self.assertEqual(vorschau.json()["bestand"], "praxis")
        self.assertEqual(suche.call_args_list, [
            call(
                FRAGE, 3, kennung_vorziehen=False,
                embedding="e5", bestand="foerdertechnik",
            ),
            call(
                FRAGE, 3, kennung_vorziehen=False,
                embedding="e5", bestand="praxis",
            ),
        ])

    async def test_antwort_speichert_embedding_unabhaengig_vom_antwortmodell(self):
        modellantwort = {
            "text": "S-413",
            "model": "gpt-test",
            "requested_at_utc": "2026-11-30T09:00:00+00:00",
            "client_duration_ms": 24,
        }
        # Suche und Modell sind simuliert. SQLite speichert den Lauf tatsächlich.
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
                json={
                    "frage": FRAGE,
                    "embedding": "openrouter",
                    "anbieter": "gpt",
                    "bestand": "foerdertechnik",
                },
            )
            self.assertEqual(antwort.status_code, 200, antwort.text)
            daten = antwort.json()
            self.assertEqual(daten["retrieval_model"], OPENROUTER_EMBEDDING_MODELL)
            self.assertEqual(daten["bestand"], "foerdertechnik")

            detail = await self.client.get(f"/rag/laeufe/{daten['lauf_id']}")
            self.assertEqual(detail.status_code, 200, detail.text)
            self.assertEqual(detail.json()["retrieval_model"], OPENROUTER_EMBEDDING_MODELL)
            self.assertEqual(detail.json()["model"], "gpt-test")
            self.assertEqual(detail.json()["bestand"], "foerdertechnik")

        suche.assert_called_once_with(
            FRAGE, 3, kennung_vorziehen=False,
            embedding="openrouter", bestand="foerdertechnik",
        )

    async def test_unbekannter_bestand_startet_keine_suche(self):
        with patch("rag_api.suche_fuer_api") as suche:
            antwort = await self.client.post(
                "/rag/vorschau", json={"frage": FRAGE, "bestand": "unbekannt"}
            )

        self.assertEqual(antwort.status_code, 422, antwort.text)
        suche.assert_not_called()

    async def test_unbekanntes_embedding_startet_keine_suche(self):
        with patch("rag_api.suche_fuer_api") as suche:
            antwort = await self.client.post(
                "/rag/vorschau", json={"frage": FRAGE, "embedding": "unbekannt"}
            )

        self.assertEqual(antwort.status_code, 422, antwort.text)
        suche.assert_not_called()

    async def test_modell_kommt_beim_adapter_an_und_wird_gespeichert(self):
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
                        daten["prompt"],
                        "openrouter",
                        max_output_tokens=1024,
                        modell=modell,
                    )
                    detail = await self.client.get(f"/rag/laeufe/{daten['lauf_id']}")
                    self.assertEqual(detail.status_code, 200, detail.text)
                    self.assertEqual(detail.json()["model"], modell)
                    self.assertEqual(detail.json()["provider"], "openrouter")
                    self.assertEqual(detail.json()["max_output_tokens"], 1024)

    async def test_nicht_freigegebenes_modell_loest_keine_suche_aus(self):
        with patch("rag_api.suche_fuer_api") as suche:
            antwort = await self.client.post(
                "/rag/antwort",
                json={
                    "frage": FRAGE,
                    "anbieter": "openrouter",
                    "modell": "nicht-freigegeben",
                },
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
                json={
                    "frage": FRAGE,
                    "anbieter": "openrouter",
                    "modell": OPENROUTER_MODELLE[0],
                },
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
            patch(
                "rag_ablauf.rufe_antwortmodell_auf", return_value=modellantwort
            ) as aufruf,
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
                basis["prompt"],
                "openrouter",
                max_output_tokens=1024,
                modell=modell,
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
                ({"anbieter": "gpt", "bestand": "praxis"}, 422),
                ({"anbieter": "openrouter", "modell": "nicht-freigegeben"}, 422),
                ({"anbieter": "gpt"}, 404),
            ):
                with self.subTest(eingabe=eingabe):
                    antwort = await self.client.post(pfad, json=eingabe)
                    self.assertEqual(antwort.status_code, status, antwort.text)

        aufruf.assert_not_called()
        self.assertFalse(self.datenbank.exists())

    async def test_lokales_modell_beantwortet_und_wiederholt(self):
        katalog = await self.client.get("/rag/antwortmodelle")
        self.assertEqual(katalog.status_code, 200, katalog.text)
        self.assertIn(
            {"name": "Qwen3 4B · lokal", "anbieter": "lokal", "modell": None},
            katalog.json()["modelle"],
        )

        # FastAPI, Adapterwahl und SQLite bleiben echt. Nur die Suche
        # und der HTTP-Aufruf an den Modellserver werden ersetzt.
        with (
            patch("rag_api.RUN_DATABASE", self.datenbank),
            patch(
                "rag_api.suche_fuer_api", return_value=(FUNDSTELLEN, 0, 12, "e5")
            ) as suche,
            patch(
                "model_lokal.rufe_lokales_modell_auf", return_value={"text": "S-413"}
            ) as modell,
        ):
            neu = await self.client.post(
                "/rag/antwort",
                json={"frage": FRAGE, "anbieter": "lokal", "bestand": "foerdertechnik"},
            )
            self.assertEqual(neu.status_code, 200, neu.text)
            basis = neu.json()

            erneut = await self.client.post(
                f"/rag/laeufe/{basis['lauf_id']}/erneut",
                json={"anbieter": "lokal"},
            )
            self.assertEqual(erneut.status_code, 201, erneut.text)
            neue_id = erneut.json()["lauf_id"]
            self.assertNotEqual(neue_id, basis["lauf_id"])

            detail = await self.client.get(f"/rag/laeufe/{neue_id}")
            self.assertEqual(detail.status_code, 200, detail.text)

        # Nur die erste Anfrage sucht. Beide Modellaufrufe erhalten denselben Prompt.
        suche.assert_called_once()
        self.assertEqual(
            modell.call_args_list, [call(basis["prompt"], max_output_tokens=240)] * 2
        )
        lauf = detail.json()
        self.assertEqual(lauf["provider"], "lokal")
        self.assertEqual(lauf["model"], "qwen3-4b-instruct")
        self.assertEqual(lauf["basis_lauf_id"], basis["lauf_id"])