"""Sendet einen fertigen RAG-Prompt über OpenRouter an ein Textmodell."""

import os

from pathlib import Path
from contextlib import contextmanager
from math import isfinite
from dotenv import load_dotenv

from rag_embeddings import (
    OPENROUTER_EMBEDDING_DIMENSIONEN,
    OPENROUTER_EMBEDDING_MODELL,
)
from modell_fehler import (
    ModellschluesselFehlt,
    ModellverbindungFehlgeschlagen,
    ModellzeitUeberschritten,
)


# Ein Anschluss, zwei Modell-IDs. Nur diese Werte sind zunächst erlaubt.
OPENROUTER_MODELLE = ("openai/gpt-4o-mini", "openai/gpt-5-mini")


class OpenRouterAufrufFehlgeschlagen(RuntimeError):
    """Transportiert eine verständliche Fehlermeldung zur API."""

    def __init__(self, meldung, *, http_status=502):
        super().__init__(meldung)
        self.http_status = http_status


@contextmanager
def _openrouter_client():
    """Öffnet den gemeinsamen Client für Antwortmodelle und Embeddings."""
    load_dotenv(Path(__file__).with_name(".env"))
    schluessel = os.getenv("OPENROUTER_API_KEY", "").strip()
    if not schluessel:
        raise ModellschluesselFehlt("OPENROUTER_API_KEY fehlt in der lokalen .env.")

    # Das SDK wird erst geladen, wenn wirklich ein Aufruf ansteht.
    from openai import APIConnectionError, APIStatusError, APITimeoutError, OpenAI

    try:
        with OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=schluessel,
            timeout=45.0,
            max_retries=0,
        ) as client:
            # Hier wird der Code aus dem with-Block des Aufrufers ausgeführt.
            yield client
    except APITimeoutError as fehler:
        raise ModellzeitUeberschritten(
            "Zeitlimit beim OpenRouter-Aufruf überschritten."
        ) from fehler
    except APIConnectionError as fehler:
        raise ModellverbindungFehlgeschlagen(
            "Verbindung zu OpenRouter fehlgeschlagen."
        ) from fehler
    except APIStatusError as fehler:
        # Die HTTP-Nummer hilft bei der Diagnose. Der Rohtext bleibt intern.
        http_status = 429 if fehler.status_code == 429 else 502
        raise OpenRouterAufrufFehlgeschlagen(
            f"OpenRouter hat den Aufruf abgelehnt (HTTP {fehler.status_code}).",
            http_status=http_status,
        ) from None


def kodiere_openrouter_texte(texte):
    """Liefert je Text einen Vektor in der Reihenfolge der Eingabe."""
    if not isinstance(texte, list) or any(
        not isinstance(text, str) or not text.strip() for text in texte
    ):
        raise ValueError("Erwartet wird eine Liste mit nichtleeren Texten.")
    if not texte:
        return []

    # Dieses Modell bekommt den Originaltext ohne E5-Präfixe.
    with _openrouter_client() as client:
        antwort = client.embeddings.create(
            model=OPENROUTER_EMBEDDING_MODELL,
            input=texte,
            dimensions=OPENROUTER_EMBEDDING_DIMENSIONEN,
            encoding_format="float",
        )

    # Ordne jeden Vektor über seinen Index dem ursprünglichen Text zu.
    vektoren = {}
    for eintrag in getattr(antwort, "data", None) or []:
        index = getattr(eintrag, "index", None)
        if type(index) is not int or not 0 <= index < len(texte) or index in vektoren:
            raise OpenRouterAufrufFehlgeschlagen(
                "Ungültige Position im Embedding-Ergebnis."
            )

        vektor = getattr(eintrag, "embedding", None)
        if (
            not isinstance(vektor, list)
            or len(vektor) != OPENROUTER_EMBEDDING_DIMENSIONEN
            or any(type(wert) not in (float, int) or not isfinite(wert) for wert in vektor)
        ):
            raise OpenRouterAufrufFehlgeschlagen(
                "OpenRouter lieferte einen ungültigen Vektor."
            )
        vektoren[index] = vektor

    # Gib keine Teilergebnisse zurück: Sonst könnten beim Import
    # Absätze fehlen oder mit dem falschen Vektor gespeichert werden.
    if len(vektoren) != len(texte):
        raise OpenRouterAufrufFehlgeschlagen(
            "OpenRouter lieferte nicht für jeden Text einen Vektor."
        )

    return [vektoren[index] for index in range(len(texte))]


def rufe_openrouter_auf(prompt, *, modell, max_output_tokens):
    """Gibt Antworttext und Messwerte im gemeinsamen RAG-Format zurück."""
    if modell not in OPENROUTER_MODELLE:
        raise ValueError(f"Nicht freigegebene OpenRouter-Modell-ID: {modell!r}")

    with _openrouter_client() as client:
        antwort = client.chat.completions.create(
            model=modell,
            messages=[{"role": "user", "content": prompt}],
            max_completion_tokens=max_output_tokens,
        )

    # Erst nach dem gesamten try/except-Block prüfen wir die Antwort.
    if not getattr(antwort, "choices", None):
        raise OpenRouterAufrufFehlgeschlagen("OpenRouter hat keine Antwort geliefert.")

    auswahl = antwort.choices[0]
    text = auswahl.message.content
    if not text or not text.strip():
        raise OpenRouterAufrufFehlgeschlagen(
            f"OpenRouter lieferte keinen Antworttext. Grund: {auswahl.finish_reason}."
        )

    # Fehlende Tokenzahlen bleiben unbekannt statt als 0 gespeichert zu werden.
    usage = getattr(antwort, "usage", None)
    fertig = auswahl.finish_reason == "stop"
    return {
        "text": text,
        "input_tokens": usage.prompt_tokens if usage is not None else None,
        "output_tokens": usage.completion_tokens if usage is not None else None,
        "status": "completed" if fertig else "incomplete",
        "incomplete_reason": None if fertig else auswahl.finish_reason,
    }