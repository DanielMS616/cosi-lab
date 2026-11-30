"""Wählt das Antwortmodell und führt den Aufruf für RAG aus."""

from datetime import datetime, timezone
from time import perf_counter


def _waehle_antwort_adapter(anbieter):
    """Gibt die Modell-ID und die passende Aufruffunktion zurück."""
    # Lade den Anbieter erst, wenn er wirklich ausgewählt wurde.
    # So muss z. B. bei einer GPT-Anfrage das Gemini-SDK nicht geladen werden.
    if anbieter == "gpt":
        from model_gpt import GPT_MODEL, generate_gpt_report

        # Ohne Klammern geben wir die Funktion zurück, statt sie aufzurufen.
        return GPT_MODEL, generate_gpt_report

    if anbieter == "gemini":
        from model_gemini import GEMINI_MODEL, generate_gemini_report

        return GEMINI_MODEL, generate_gemini_report

    # Unbekannte Werte sollen nicht still ein anderes Modell auswählen.
    raise ValueError(f"Unbekannter Modellanbieter: {anbieter}")


def rufe_antwortmodell_auf(prompt, anbieter, *, max_output_tokens):
    """Ruft das gewählte Modell auf und ergänzt gemeinsame Laufdaten."""
    modell_id, sende_prompt = _waehle_antwort_adapter(anbieter)

    # Miss den eigentlichen Aufruf. Die Auswahl und der Import liegen davor.
    requested_at_utc = datetime.now(timezone.utc).isoformat(timespec="milliseconds")
    api_start = perf_counter()
    ergebnis = sende_prompt(prompt, max_output_tokens=max_output_tokens)
    client_duration_ms = round((perf_counter() - api_start) * 1_000)

    # Ergänze das Ergebnis des Adapters um die Daten für die Laufhistorie.
    return {
        **ergebnis,
        "model": modell_id,
        "requested_at_utc": requested_at_utc,
        "client_duration_ms": client_duration_ms,
    }