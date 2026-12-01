"""Wählt das Antwortmodell und führt den Aufruf für RAG aus."""

from time import perf_counter
from functools import partial
from datetime import datetime, timezone


def _waehle_antwort_adapter(anbieter, modell=None):
    """Gibt die Modell-ID und die passende Aufruffunktion zurück."""
    if anbieter == "openrouter":
        from model_openrouter import OPENROUTER_MODELLE, rufe_openrouter_auf

        if modell not in OPENROUTER_MODELLE:
            raise ValueError(f"Wähle eine freigegebene OpenRouter-Modell-ID: {modell!r}")

        # partial merkt sich die Modell-ID. Es sendet noch keine Anfrage.
        # Beim späteren Aufruf fehlen nur noch der Prompt und das Tokenlimit.
        return modell, partial(rufe_openrouter_auf, modell=modell)

    if modell is not None:
        raise ValueError("Für diesen Anschluss wird keine Modell-ID übergeben.")

    if anbieter == "lokal":
        from model_lokal import LOKALES_MODELL, rufe_lokales_modell_auf

        # Wie bei GPT und Gemini gibt dieser Zweig die Funktion zum Aufrufen zurück.
        return LOKALES_MODELL, rufe_lokales_modell_auf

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


def rufe_antwortmodell_auf(prompt, anbieter, *, max_output_tokens, modell=None):
    """Ruft das gewählte Modell auf und ergänzt gemeinsame Laufdaten."""
    modell_id, sende_prompt = _waehle_antwort_adapter(anbieter, modell)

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