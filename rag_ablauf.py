"""Verbindet Modellaufruf, Zitatprüfung und Speicherung eines RAG-Laufs."""

from pathlib import Path

from rag_antwort import rufe_antwortmodell_auf
from rag_run_storage import RUN_DATABASE, load_rag_run, save_rag_run
from rag_zitate import pruefe_zitate


# Das * bedeutet: Ab anbieter werden die Argumente mit ihrem Namen übergeben.
# So sieht man beim Aufruf, welche Zahl die Ladezeit und welche die Suchdauer ist.
def beantworte_und_speichere(
    frage,
    prompt,
    fundstellen,
    *,
    anbieter,
    top_k,
    suchmodell,
    e5_load_ms,
    retrieval_ms,
    suchstrategie=None,
    modell=None,
    basis_lauf_id=None,
    bestand=None,
    database_path=RUN_DATABASE,
):
    """Gibt Modellantwort, Ergebnis der Zitatprüfung und SQLite-Lauf-ID zurück."""

    # 1. Sende den vorbereiteten Prompt an das gewählte Antwortmodell.
    # Beide OpenRouter-Modelle bekommen dasselbe Limit.
    # Die bisherigen Direktzugänge behalten ihr bisheriges Budget.
    token_limit = 1024 if anbieter == "openrouter" else 240

    # Dieses Dictionary enthält die benannten Argumente für den Aufruf.
    # Ohne explizite Modellwahl bleibt der bisherige Aufruf unverändert.
    aufrufoptionen = {"max_output_tokens": token_limit}
    if modell is not None:
        aufrufoptionen["modell"] = modell

    ergebnis = rufe_antwortmodell_auf(prompt, anbieter, **aufrufoptionen)

    # 2. Prüfe Zitate nur gegen die Ausschnitte, die im Prompt standen.
    zitatpruefung = pruefe_zitate(ergebnis["text"], fundstellen)

    # 3. Halte fest, was wir gesendet und was wir zurückbekommen haben.
    # .get() liefert None für Angaben, die der Anbieter nicht meldet.
    # In SQLite erscheinen diese Angaben dann als NULL.
    lauf = {
        "requested_at_utc": ergebnis["requested_at_utc"],
        "question": frage,
        "top_k": top_k,
        "retrieval_model": suchmodell,
        "search_strategy": suchstrategie,
        "basis_lauf_id": basis_lauf_id,
        "bestand": bestand,
        "provider": anbieter,
        "model": ergebnis["model"],
        "max_output_tokens": token_limit,
        "prompt": prompt,
        "response_text": ergebnis["text"],
        "input_tokens": ergebnis.get("input_tokens"),
        "output_tokens": ergebnis.get("output_tokens"),
        "e5_load_ms": e5_load_ms,
        "retrieval_ms": retrieval_ms,
        "client_duration_ms": ergebnis["client_duration_ms"],
        "provider_duration_ms": ergebnis.get("processing_ms"),
        "api_status": ergebnis.get("status"),
        "incomplete_reason": ergebnis.get("incomplete_reason"),
    }
    lauf_id = save_rag_run(database_path, lauf, fundstellen)

    # CLI und API entscheiden selbst, wie sie das Ergebnis ausgeben.
    return ergebnis, zitatpruefung, lauf_id


def wiederhole_rag_lauf(
    basis_lauf_id, *, anbieter, modell=None, database_path=RUN_DATABASE
):
    """Speichert eine neue Antwort zum alten Prompt oder gibt None zurück."""
    # Ohne Datenbank oder ohne passenden Lauf gibt es keinen Modellaufruf.
    if not Path(database_path).exists():
        return None

    basis = load_rag_run(database_path, basis_lauf_id)
    if basis is None:
        return None

    # Prompt und Ausschnitte kommen unverändert aus dem Basislauf.
    # Bestand, Suchmodell und Top-k beschreiben deren Herkunft.
    # Die Suchzeiten sind hier 0, weil keine neue Suche stattfindet.
    return beantworte_und_speichere(
        basis["question"],
        basis["prompt"],
        basis["sources"],
        anbieter=anbieter,
        modell=modell,
        top_k=basis["top_k"],
        suchmodell=basis["retrieval_model"],
        suchstrategie=basis["search_strategy"],
        e5_load_ms=0,
        retrieval_ms=0,
        basis_lauf_id=basis_lauf_id,
        bestand=basis["bestand"],
        database_path=database_path,
    )