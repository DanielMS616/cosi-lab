# Cosi-Lab – RAG-Modellauswahl für technische Dokumente

Cosi-Lab untersucht, wie zuverlässig KI-Modelle Fragen zu fiktiven
technischen Unterlagen beantworten. Zwei ähnlich benannte Förderstationen
machen die Aufgabe greifbar: Findet die Suche die richtige Anweisung für
P-42? Erkennt das Antwortmodell, wenn eine Angabe nur für P-24 belegt ist?

Im Browser lassen sich die gefundenen Absätze und der daraus gebaute
Prompt ansehen. Ein gespeicherter Lauf kann mit einem anderen Antwortmodell
wiederholt werden. Beide Modelle erhalten dabei denselben Prompt mit
denselben Fundstellen in derselben Reihenfolge.

Die Temperaturauswertung aus CSV-Dateien ist der Vorläufer der Dokusuche
und weiterhin im Projekt enthalten.

**Funktionsstand vom 1. Dezember 2026 · Branch `rag-modellauswahl`**

[Dokusuche starten](#dokusuche-starten) ·
[Browser bedienen](#dokusuche-im-browser) ·
[Ergebnisse der Fördertechnik-Prüfung](docs/versuche/rag-abschlusspruefung-2026-12-01.md) ·
[Lernjournal](docs/journal/)

## So arbeitet die Dokusuche

Die Dokusuche verwendet **RAG** (*Retrieval-Augmented Generation*): Erst
sucht sie passende Absätze. Daraus baut sie einen Prompt mit Frage und
Fundstellen. Wer eine Antwort anfordert, lässt diesen Prompt von einem
Antwortmodell bearbeiten.

| Auswahl | Was sie bestimmt |
| --- | --- |
| Dokumentbestand | Die PostgreSQL-Datenbank mit den Dokumenten für diese Suche. |
| Suchmodell (Embedding) | Wie der Fragevektor erzeugt wird und welche Vektortabelle durchsucht wird. |
| Antwortmodell | Welcher Anbieter und welches Modell den fertigen Prompt erhalten. |

Der Import liest die Markdown-Absätze und erzeugt ihre Vektoren. Die
Suche erzeugt nur den Fragevektor und vergleicht ihn mit den bereits
gespeicherten Absatzvektoren desselben Modells. Die Laufhistorie speichert
eine Kopie der damaligen Fundstellen. Ein Neuimport ändert alte Läufe nicht.

## Schnellstart

Führe die Befehle im Projektordner aus. Verwende für dieses Projekt Python
3.14. Für die Dokusuche einschließlich Browser brauchst du außerdem
Docker mit Compose auf dem Rechner, der die Suche ausführt.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install \
  -r requirements.txt -r requirements-rag.txt -r requirements-api.txt
```

Trage die benötigten Werte in die lokale `.env` ein. Entferne das
führende `#` nur bei den Einstellungen, die du verwenden möchtest:

```dotenv
RAG_POSTGRES_PASSWORD=hier_eigenes_passwort_eintragen

# RAG_BESTAND=beispiele
# OPENAI_API_KEY=hier_eigenen_schluessel_eintragen
# GEMINI_API_KEY=hier_eigenen_schluessel_eintragen
# OPENROUTER_API_KEY=hier_eigenen_schluessel_eintragen
```

Die E5-Vorschau braucht keinen Anbieter-Schlüssel. Beim ersten Gebrauch
kann Sentence Transformers das Modell herunterladen. Für direkte GPT-
oder Gemini-Aufrufe gilt der jeweilige Schlüssel. OpenRouter-Embeddings
und OpenRouter-Antworten verwenden `OPENROUTER_API_KEY`. Die `.env`
bleibt lokal und wird von Git ignoriert.

## Dokusuche starten

```bash
docker compose -f compose.rag.yaml up -d --wait
RAG_BESTAND=beispiele .venv/bin/python rag_import.py --embedding e5
.venv/bin/python -m uvicorn rag_api:app --host 127.0.0.1 --port 8010
```

Öffne [http://127.0.0.1:8010/](http://127.0.0.1:8010/). Die
[Compose-Datei](compose.rag.yaml) startet PostgreSQL 17 mit pgvector.
Die Anwendung verbindet sich über `127.0.0.1:5433` als `cosi_rag`.
Der Import ist beim ersten Start und nach Änderungen am jeweiligen
Dokumentbestand nötig. Ein Neustart behält die Daten im Docker-Volume.

### Dokumentbestände und Import

| Bestand | Markdown-Ordner | PostgreSQL-Datenbank |
| --- | --- | --- |
| `beispiele` (Voreinstellung) | `examples/rag/` | `cosi_rag` |
| `praxis` | `examples/rag-praxis/` | `cosi_rag_praxis` |
| `foerdertechnik` | `examples/rag-foerdertechnik/` | `cosi_rag_foerdertechnik` |

`RAG_BESTAND` wählt beim Import Ordner und Datenbank und legt den
Suchstandard fest. Browser, API und Terminal können für eine einzelne
Suche einen anderen Bestand wählen. Ein Wechsel zwischen bereits
importierten Beständen braucht keinen Serverneustart.

Lege zusätzliche Datenbanken einmalig im laufenden Container an.
Überspringe den jeweiligen Befehl, wenn die Datenbank schon existiert.
Falls dein Benutzer auf Cosi-Lab Docker nicht direkt ausführen darf,
verwende dort `sudo docker …`.

```bash
docker compose -f compose.rag.yaml exec -T rag-db \
  createdb -U cosi_rag cosi_rag_praxis
docker compose -f compose.rag.yaml exec -T rag-db \
  createdb -U cosi_rag cosi_rag_foerdertechnik

RAG_BESTAND=praxis .venv/bin/python rag_import.py --embedding e5
RAG_BESTAND=foerdertechnik .venv/bin/python rag_import.py --embedding e5
```

| Suchmodell | Option | Tabelle im jeweiligen Bestand | Dimensionen |
| --- | --- | --- | ---: |
| `intfloat/multilingual-e5-small` · lokal, Standard | `--embedding e5` | `public.rag_abschnitte` | 384 |
| `openai/text-embedding-3-small` · über OpenRouter | `--embedding openrouter` | `public.rag_abschnitte_openai` | 1536 |

Der Import übernimmt Absätze mit relativem Dateipfad und Zeilenbereich.
Leerzeilen trennen Absätze; Hauptüberschriften mit `# ` werden nicht als
eigener Abschnitt gespeichert. Die Suche verwendet nur die Dokumente des
gewählten Bestands. Die README selbst gehört zu keinem Suchbestand.

Wenn du OpenRouter als Suchmodell nutzen willst, befülle für diesen
Bestand auch dessen Tabelle. Der Import sendet die Absätze an OpenRouter;
bei der späteren Suche geht die Frage zur Vektorisierung an OpenRouter.

```bash
RAG_BESTAND=foerdertechnik .venv/bin/python rag_import.py --embedding openrouter
```

Der Import schreibt erst nach erfolgreicher Kodierung. Er ersetzt nur
die gewählte Tabelle in einer Transaktion. Schlägt das Schreiben fehl,
bleibt der vorherige Inhalt erhalten. Auf Cosi-Lab wurden für
`foerdertechnik` in beiden Tabellen je 45 Absätze geprüft.

### Dokusuche im Browser

Wenn Uvicorn auf demselben Rechner wie der Browser läuft, verwende Port
`8010`. Für den Zugriff **vom Mac auf Cosi-Lab** starte Uvicorn auf
Cosi-Lab und öffne im Mac-Terminal den SSH-Tunnel:

```bash
ssh -N -o ExitOnForwardFailure=yes \
  -L 127.0.0.1:8011:127.0.0.1:8010 cosi-vpn
```

Öffne dann [http://127.0.0.1:8011/](http://127.0.0.1:8011/). Der Alias
setzt den eingerichteten [Fernzugriff](docs/aufbau-fernzugriff.md) voraus.
Pakete, `.env`, PostgreSQL und SQLite liegen auf dem Rechner, auf dem
Uvicorn läuft. Mac und Cosi-Lab führen getrennte Laufhistorien.

1. Wähle unter **Suche** Bestand, Suchmodell und Trefferzahl. Mit
   **Vorschau laden** siehst du Fundstellen und Prompt. Es wird kein
   Antwortmodell aufgerufen und kein neuer Lauf gespeichert.
2. Wähle unter **Antwort** einen der fünf Anschlüsse: GPT oder Gemini
   direkt, GPT-4o-mini oder GPT-5-mini über OpenRouter oder
   **Qwen3 4B · lokal**. Mit **Antwort anfordern** erhält das gewählte
   Modell den Prompt mit Frage und Fundstellen. Für Qwen muss auf dem
   Rechner der RAG-Anwendung der `llama.cpp`-Server unter
   `127.0.0.1:8081` laufen. Mit E5 als Suchmodell und Qwen als
   Antwortmodell werden Suche und Antwort lokal verarbeitet.
3. Öffne den Lauf in der Historie und wähle **Mit anderem Modell
   wiederholen**. Die neue Antwort erhält eine eigene Lauf-ID.
   Prompt, Fundstellen, Dokumentbestand und Suchmodell stammen weiter aus
   dem Basislauf. Der Link zum Basislauf bleibt erhalten. Die Suche wird
   übersprungen, auch wenn oben inzwischen ein anderer Bestand ausgewählt ist.

Zum Einstieg: **Beispiele · E5 · 3 Treffer**, Frage
„Wie breit soll die Halterung H-12 sein?“. Die passende Fundstelle
`masspruefung-h12.md:6-7` verweist auf eine separate Zeichnung; sie
nennt kein Sollmaß.

**Beispiel F06 aus der Fördertechnik-Prüfung.** Wähle den importierten
Bestand `foerdertechnik`, das Suchmodell E5 und drei Treffer. Lass
„Treffer mit gleicher Kennung vorziehen“ ausgeschaltet. Frage:
„Nach wie vielen erfassten Musterpackungen wird der Lesetest für P-42
und für P-24 jeweils erneut protokolliert?“

Öffne zuerst die Vorschau. In `wartungsanweisung-lesekontrolle.md:13-16`
stehen beide Sollwerte: **250 Musterpackungen für P-42** und **150 für
P-24**. Fordere anschließend eine Antwort an und prüfe, ob das Modell
beide Werte der richtigen Station zuordnet und den passenden Absatz zitiert.

### Treffer mit gleicher Kennung vorziehen

Die Kennungsoption ist standardmäßig aus. Bei genau einer eindeutigen
Kennung wie `P-17` holt sie mindestens fünf Kandidaten, sofern so viele
Abschnitte vorliegen, und erhöht das Kandidatenlimit bei einem größeren
Top-k entsprechend. Sie zieht Treffer mit der Kennung im Absatztext
vor und kürzt auf Top-k. Innerhalb jeder Gruppe bleibt die ursprüngliche
Reihenfolge erhalten. Bei keiner oder mehreren verschiedenen Kennungen
bleibt die Reihenfolge unverändert. Eine passende Kennung ersetzt keine
inhaltliche Prüfung der Fundstelle.

### Dokusuche im Terminal

```bash
.venv/bin/python rag_cli.py \
  "Was kostet der Ersatzhalter für P-42, und welche Teilenummer hat er?" \
  --bestand foerdertechnik --embedding e5 --top-k 3 --show-prompt
```

| Option | Wirkung |
| --- | --- |
| `--bestand` | Wählt den Dokumentbestand für diesen Aufruf. Ohne Angabe gilt `RAG_BESTAND`. |
| `--embedding e5\|openrouter` | Wählt Suchmodell und Vektortabelle. Standard ist `e5`. |
| `--top-k ANZAHL` | Begrenzt die Treffer. Ohne Angabe zeigt die CLI alle Treffer. |
| `--show-text` / `--show-prompt` | Zeigt den besten Absatz im Wortlaut oder den gebauten Prompt. |
| `--gpt` / `--gemini` | Fordert eine Antwort über einen Direktzugang an und speichert den Lauf. Beide Schalter schließen sich gegenseitig aus. |

Auch mit `--embedding openrouter` bleiben `--gpt` und `--gemini`
Direktzugänge für die Antwort. OpenRouter als **Antwortanbieter** ist
über Browser und API wählbar. Die angezeigte Kosinusähnlichkeit hilft
beim Vergleich von Treffern innerhalb derselben Suche.

### API und Laufhistorie

Die interaktive API-Dokumentation steht unter `/docs`.

| Endpunkt | Zweck |
| --- | --- |
| `GET /` | Browseroberfläche laden. |
| `GET /rag/bestaende` | Verfügbare Bestandsnamen und Serverstandard lesen. |
| `GET /rag/embeddingmodelle`, `GET /rag/antwortmodelle` | Auswahllisten für Suche und Antwort lesen. |
| `POST /rag/vorschau` | `frage` und optional `bestand`, `embedding`, `top_k`, `kennung_vorziehen` senden. Der Standard für `top_k` ist 3; erlaubt sind 1 bis 20. |
| `POST /rag/antwort` | Dieselbe Suchanfrage mit `anbieter` beantworten. Bei `openrouter` ist zusätzlich `modell` erforderlich. |
| `GET /rag/laeufe?limit=10` | Die letzten gespeicherten Läufe lesen. |
| `GET /rag/laeufe/{lauf_id}` | Details eines Laufs einschließlich Prompt, Fundstellen und Messwerten lesen. |
| `POST /rag/laeufe/{lauf_id}/erneut` | Den gespeicherten Prompt mit `anbieter` und bei OpenRouter mit `modell` wiederholen. |

```bash
.venv/bin/python show_rag_run.py 1
```

Ersetze `1` durch die angezeigte Lauf-ID. Die RAG-Historie in
`data/model_runs.sqlite3` speichert den tatsächlichen Prompt, seine
Ausschnitte in Trefferreihenfolge, Antwort, Anbieter, Modelle,
Dokumentbestand, Suchstrategie und verfügbare Messwerte. Bei einer
Wiederholung kommt `basis_lauf_id` hinzu. Fehlende Angaben in alten Läufen
bleiben unbekannt. Das Lesen braucht weder PostgreSQL noch einen Modellaufruf.

Die Zitatprüfung vergleicht Pfad und Zeilenbereich mit den Fundstellen
im Prompt. Sie prüft nicht, ob eine Aussage inhaltlich daraus folgt.
Auch `completed` beschreibt nur den technischen Status. Das
Ausgabelimit beträgt für direkte RAG-Antworten 240 Tokens, über
OpenRouter 1024. Bei GPT-5-mini kann dieses Limit erreicht werden,
bevor sichtbarer Antworttext entsteht; das trat im Prüffall F05 auf.

## Temperaturdaten auswerten

```bash
.venv/bin/python temperature_cli.py examples/temperature_sample.csv
.venv/bin/python temperature_cli.py examples/temperature_sample.csv \
  --threshold 65 --show-temperatures --show-prompt
.venv/bin/python temperature_cli.py examples/temperature_sample.csv --gpt
```

Die CSV muss eine Spalte `temperature_c` enthalten. Leere Felder zählen
als fehlend. Nur Werte **strikt über** dem Grenzwert zählen als
Überschreitung. Das reine Auswerten benötigt weder PostgreSQL noch ein
Modell. Für einen Bericht kannst du `--gpt` oder `--gemini` wählen.

```bash
.venv/bin/python show_temperature_run.py 1
.venv/bin/python show_temperature_run.py 1 --export
```

Ersetze `1` durch die Temperatur-Lauf-ID. Der Export zeigt den Bericht
vor dem Schreiben an und fragt nach Bestätigung. Temperaturberichte
liegen in der SQLite-Tabelle `model_runs`, Dokufragen in `rag_runs`.
Dieselbe numerische ID kann daher in beiden Tabellen vorkommen.
Siehe [Exportanleitung](docs/anleitung-berichtsexport.md).

Alternativ läuft die Beispielauswertung im Docker-Dienst `temperature`:

```bash
mkdir -p data reports
COSI_UID="$(id -u)" COSI_GID="$(id -g)" docker compose run --rm --build temperature
```

## Prüfen und reproduzieren

```bash
.venv/bin/python -m pip install -r requirements-api-test.txt
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m unittest discover -s tests/api -v
```

Die Tests nutzen simulierte Suchen und Modellantworten sowie temporäre
SQLite-Dateien. Sie brauchen keinen API-Schlüssel, keinen E5-Download und
keine laufende PostgreSQL-Instanz.

- [RAG-Prüfreihe](docs/versuche/rag-pruefreihe.md) und
  [Praxisprüfreihe](docs/versuche/rag-praxis-pruefreihe.md): Fragen,
  Sollbelege und dokumentierte Läufe.
- [Fördertechnik-Prüfreihe](docs/versuche/rag-foerdertechnik-pruefreihe.md):
  Prüffälle für ähnlich benannte Stationen, getrennte Belege und fehlende
  Angaben. Bei F05 fand OpenRouter zwei Sollbelege in den ersten drei
  Treffern; E5 fand einen. Der Befund gilt nur für diesen Prüffall.
- [Journal vom 30.11.2026](docs/journal/2026-11-30.md): Modellvergleich,
  separater Vektorimport und Abnahme des Browserablaufs.

## Orientierung im Code

| Dateien | Aufgabe |
| --- | --- |
| [`rag_api.py`](rag_api.py), [`web/index.html`](web/index.html), [`rag_cli.py`](rag_cli.py) | Bedienung im Browser und Terminal. |
| [`rag_bestaende.py`](rag_bestaende.py), [`rag_db.py`](rag_db.py) | Bestände auflösen, Vektortabellen wählen und PostgreSQL abfragen. |
| [`rag_import.py`](rag_import.py), [`rag_embeddings.py`](rag_embeddings.py), [`rag_suche.py`](rag_suche.py) | Absätze importieren, Vektoren erzeugen und Fundstellen sammeln. |
| [`model_openrouter.py`](model_openrouter.py), [`model_gpt.py`](model_gpt.py), [`model_gemini.py`](model_gemini.py) | Anbieteradapter für Embeddings beziehungsweise Modellantworten. |
| [`model_lokal.py`](model_lokal.py) | Sendet den fertigen Prompt an Qwen auf dem lokalen llama.cpp-Server und liest Antworttext, Status und Tokenzahlen aus. |
| [`rag_prompt.py`](rag_prompt.py), [`rag_zitate.py`](rag_zitate.py) | Prompt bauen und Zitate abgleichen. |
| [`rag_antwort.py`](rag_antwort.py), [`rag_ablauf.py`](rag_ablauf.py), [`rag_run_storage.py`](rag_run_storage.py) | Modellaufruf, Wiederholung und SQLite-Historie. |
| [`temperature_cli.py`](temperature_cli.py), [`show_temperature_run.py`](show_temperature_run.py) | Temperaturdaten auswerten, Berichte lesen und exportieren. |
| [Hardwareaufbau](docs/aufbau-hardware.md), [Fernzugriff](docs/aufbau-fernzugriff.md) | Aufbau und Zugriff auf Cosi-Lab. |

Quellcode und Beispieldokumente liegen in Git. `.env`, SQLite-Läufe und
Berichtsexporte bleiben lokal. Die Vektortabellen liegen im PostgreSQL-Volume
und werden aus den Markdown-Dateien aufgebaut.
