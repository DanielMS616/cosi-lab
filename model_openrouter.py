"""Sendet einen fertigen RAG-Prompt über OpenRouter an ein Textmodell."""

import os
from pathlib import Path

from dotenv import load_dotenv

from modell_fehler import (
    ModellschluesselFehlt,
    ModellverbindungFehlgeschlagen,
    ModellzeitUeberschritten,
)


# Ein Anschluss, zwei Modell-IDs. Nur diese Werte sind zunächst erlaubt.
OPENROUTER_MODELLE = ("openai/gpt-4o-mini", "openai/gpt-5-mini")


def rufe_openrouter_auf(prompt, *, modell, max_output_tokens):
    """Gibt Antworttext und Messwerte im gemeinsamen RAG-Format zurück."""

    if modell not in OPENROUTER_MODELLE:
        raise ValueError(f"Nicht freigegebene OpenRouter-Modell-ID: {modell!r}")

    # Verwende die .env neben dieser Datei, unabhängig vom Startordner.
    load_dotenv(Path(__file__).with_name(".env"))
    schluessel = os.getenv("OPENROUTER_API_KEY", "").strip()
    if not schluessel:
        raise ModellschluesselFehlt("OPENROUTER_API_KEY fehlt in der lokalen .env.")

    # Das SDK wird erst gebraucht, wenn tatsächlich ein Aufruf ansteht.
    from openai import APIConnectionError, APIStatusError, APITimeoutError, OpenAI

    try:
        # base_url bestimmt, wohin das SDK die Anfrage schickt.
        # Der with-Block schließt den Client nach dem Aufruf.
        with OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=schluessel,
            timeout=45.0,
            max_retries=0,
        ) as client:
            antwort = client.chat.completions.create(
                model=modell,
                messages=[{"role": "user", "content": prompt}],
                max_completion_tokens=max_output_tokens,
            )
    except APITimeoutError as fehler:
        raise ModellzeitUeberschritten(
            "Zeitlimit beim OpenRouter-Aufruf überschritten."
        ) from fehler
    except APIConnectionError as fehler:
        raise ModellverbindungFehlgeschlagen(
            "Verbindung zu OpenRouter fehlgeschlagen."
        ) from fehler
    except APIStatusError as fehler:
        # Die HTTP-Nummer hilft bei der Diagnose. Die rohe Antwort geben wir nicht aus.
        raise RuntimeError(
            f"OpenRouter hat den Aufruf abgelehnt (HTTP {fehler.status_code})."
        ) from None

    if not antwort.choices:
        raise RuntimeError("OpenRouter hat keine Antwort geliefert.")

    auswahl = antwort.choices[0]
    text = auswahl.message.content
    if not text or not text.strip():
        raise RuntimeError(
            f"OpenRouter lieferte keinen Antworttext. Grund: {auswahl.finish_reason}."
        )

    # Übersetze die Antwort in dieselben Felder, die RAG schon verwendet.
    # Fehlende Tokenzahlen bleiben unbekannt statt als 0 gespeichert zu werden.
    usage = antwort.usage
    fertig = auswahl.finish_reason == "stop"
    return {
        "text": text,
        "input_tokens": usage.prompt_tokens if usage is not None else None,
        "output_tokens": usage.completion_tokens if usage is not None else None,
        "status": "completed" if fertig else "incomplete",
        "incomplete_reason": None if fertig else auswahl.finish_reason,
    }