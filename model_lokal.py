"""Ruft das lokale Antwortmodell über den llama.cpp-Server auf."""

from modell_fehler import ModellverbindungFehlgeschlagen, ModellzeitUeberschritten


LOKALES_MODELL = "qwen3-4b-instruct"
LLAMA_BASE_URL = "http://127.0.0.1:8081/v1"


class LokalerModellaufrufFehlgeschlagen(RuntimeError):
    """Der Modellserver hat die Anfrage abgelehnt oder keinen Text geliefert."""


def rufe_lokales_modell_auf(prompt, *, max_output_tokens):
    """Liefert Antworttext, Tokenzahlen und Status im gemeinsamen RAG-Format."""
    # Das SDK wird erst gebraucht, wenn das lokale Modell gewählt wurde.
    from openai import APIConnectionError, APIStatusError, APITimeoutError, OpenAI

    try:
        # base_url zeigt auf denselben Rechner, auf dem Python läuft.
        # "lokal" ist ein Platzhalter für das SDK; llama.cpp prüft hier keinen Key.
        # Die CPU bekommt bis zu 120 Sekunden. Bei einem Fehler wiederholen wir
        # den Aufruf nicht automatisch, damit er nicht doppelt Rechenzeit kostet.
        with OpenAI(
            base_url=LLAMA_BASE_URL,
            api_key="lokal",
            timeout=120.0,
            max_retries=0,
        ) as client:
            antwort = client.chat.completions.create(
                model=LOKALES_MODELL,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=max_output_tokens,
                temperature=0,
            )
    except APITimeoutError as fehler:
        raise ModellzeitUeberschritten("Das lokale Modell hat zu lange gebraucht.") from fehler
    except APIConnectionError as fehler:
        raise ModellverbindungFehlgeschlagen(
            "Der lokale Modellserver auf Port 8081 ist nicht erreichbar."
        ) from fehler
    except APIStatusError as fehler:
        raise LokalerModellaufrufFehlgeschlagen(
            f"Der lokale Modellserver hat die Anfrage abgelehnt (HTTP {fehler.status_code})."
        ) from None

    if not antwort.choices:
        raise LokalerModellaufrufFehlgeschlagen("Das lokale Modell hat keine Antwort geliefert.")

    auswahl = antwort.choices[0]
    text = auswahl.message.content
    if not text or not text.strip():
        raise LokalerModellaufrufFehlgeschlagen("Das lokale Modell hat keinen Antworttext geliefert.")

    # „stop“ bedeutet regulär beendet; „length“ bedeutet am Tokenlimit gekürzt.
    fertig = auswahl.finish_reason == "stop"
    usage = antwort.usage
    return {
        "text": text,
        "input_tokens": usage.prompt_tokens if usage is not None else None,
        "output_tokens": usage.completion_tokens if usage is not None else None,
        "status": "completed" if fertig else "incomplete",
        "incomplete_reason": None if fertig else auswahl.finish_reason,
    }