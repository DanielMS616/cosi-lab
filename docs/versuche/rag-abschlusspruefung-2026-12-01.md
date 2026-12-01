# RAG-Abschlussprüfung: Fördertechnik

**Datum:** 1. Dezember 2026  
**Umfang:** 6 Prüffälle, 12 Suchläufe, 30 Antwortaufrufe

## Vorgehen

Die Suchprüfung verglich E5 und OpenRouter-Embeddings bei Top-k 3
und ausgeschalteter Kennungsoption. Im getrennten Antworttest erhielten
alle fünf Anschlüsse pro Fall denselben Prompt mit denselben drei
Ausschnitten. Inhalt, Belege und Antwortformat wurden getrennt bewertet.

## Suche

| Embedding-Modell | Vollständige Fälle | Fehlende Sollbelege |
| --- | ---: | --- |
| E5 | 4/6 | F04: Lagerfach; F05: Zuordnung P-42 → S-413 |
| OpenRouter | 5/6 | F04: Lagerfach |

## Antworten

| Anschluss | Inhalt | Belege | Format | Median |
| --- | ---: | ---: | ---: | ---: |
| GPT direkt | 6/6 | 5/6 | 4/6 | 2,36 s |
| Gemini direkt | 6/6 | 4/6 | 5/6 | 0,82 s |
| GPT-4o-mini über OpenRouter | 6/6 | 5/6 | 5/6 | 1,75 s |
| GPT-5-mini über OpenRouter | 5/5 | 4/5 | 4/5 | 9,84 s |
| Qwen lokal | 5/6 | 4/6 | 3/6 | 22,85 s |

Bei F04 fehlte in beiden Suchläufen der Lagerbeleg. Mit vollständigem
Kontext nannten alle vier erhaltenen Antworten das richtige Fach L-06,
zitierten aber nur die Lagerkartei. Für die vollständige Belegkette
P-42 → S-413 → L-06 braucht es zusätzlich die Anlagenübersicht.
GPT-5-mini lieferte bei F04 am bestehenden Tokenlimit keinen sichtbaren
Text; dieser Aufruf ging nicht in die Bewertung ein.

Bei F05 übernahm kein Modell die 64 Euro der anderen Station. Unterschiede
gab es bei der Reihenfolge der Teilantworten und beim Umgang mit dem
fehlenden Preis. Alle 29 erhaltenen Antworten hatten null unbekannte
Zitate. F04 zeigt, dass dieser Check weder Vollständigkeit noch
inhaltliche Stützung garantiert.

Für die Vorführung dient F06 als lokaler Erfolgsfall und F04 als Beispiel
für die Grenzen von Suche und Zitatprüfung. Die kleine Stichprobe erlaubt
keine allgemeine Rangliste der Modelle.


## Zusatzprüfung: Treffer mit gleicher Kennung vorziehen

### Suche: Welche Sollbelege landen in den Top 3?

Die Werte zeigen die Anzahl gefundener Sollbelege **ohne → mit Haken**.
„Gleich“ bedeutet: Der Prompt blieb identisch.

| Fall | E5: ohne → mit Haken | OpenRouter-Embeddings: ohne → mit Haken |
| --- | --- | --- |
| F01 · Anzeigen bei P-42 | 1/1 → 1/1 · gleich | 1/1 → 1/1 · andere Treffer |
| F02 · Schichtbucheintrag ohne Kennung | 1/1 → 1/1 · gleich | 1/1 → 1/1 · gleich |
| F03 · Lesestörung bei P-42 | 1/1 → 1/1 · gleich | 1/1 → 1/1 · andere Treffer |
| F04 · Lagerfach für P-42 | 1/2 → 1/2 · Lagerbeleg fehlt in beiden Varianten | 1/2 → 1/2 · Lagerbeleg fehlt in beiden Varianten |
| F05 · Preis und Teilenummer für P-42 | **1/2 → 2/2 · Beleg für S-413 kommt hinzu** | 2/2 → 2/2 · gleich |
| F06 · Lesetest für P-42 und P-24 | 1/1 → 1/1 · gleich | 1/1 → 1/1 · gleich |
| K01 · Lagerfach für P-17 | **2/2 → 1/2 · Beleg für B-04 fällt weg** | Nicht messbar: Tabelle im Bestand `praxis` fehlt |

Von 13 auswertbaren Paaren blieben sieben Prompts identisch. Bei vier
weiteren änderten sich die Treffer, aber die Zahl der Sollbelege blieb
gleich. Bei F05 half der Haken, bei K01 schadete er. In den Kontrollfällen
F02 ohne Kennung und F06 mit zwei Kennungen wurde die Option übersprungen.

### Antworten: Was machen die Modelle mit den gefundenen Belegen?

Alle fünf Antwortanschlüsse bekamen die E5-Prompts von F05 und K01
jeweils ohne und mit Haken. Bei F05 mit OpenRouter-Embeddings war der
Prompt identisch, deshalb gab es dort keine doppelten Modellaufrufe.
Die GPT-5-mini-Zeile zeigt den Erstlauf und den Nachtest getrennt.

| Antwortanschluss | F05 ohne Haken · Beleg für S-413 fehlt | F05 mit Haken · Beleg für S-413 vorhanden | K01 ohne Haken · Beleg für B-04 vorhanden | K01 mit Haken · Beleg für B-04 fehlt |
| --- | --- | --- | --- | --- |
| GPT direkt | Nennt S-413 ohne stützenden Beleg. | Nennt S-413, zitiert für die Zuordnung aber weiterhin die falsche Stelle. | Nennt B-04, zitiert nur den Lagerbeleg. | Nennt nur S-217; das Fach bleibt unbeantwortet. |
| Gemini direkt | Meldet die Teilenummer als unbelegt. | **Belegt S-413 korrekt.** | Meldet das Fach trotz vorhandenem Beleg als unbelegt. | Meldet das Fach zu Recht als unbelegt. |
| GPT-4o-mini über OpenRouter | Nennt S-413 ohne stützenden Beleg. | **Belegt S-413 korrekt.** | **Nennt B-04 und zitiert beide Glieder der Belegkette.** | Nennt nur S-217; das Fach bleibt unbeantwortet. |
| GPT-5-mini über OpenRouter | 1024: kein Text. 4096: meldet die Teilenummer als unbelegt. | 1024: kein Text. 4096: **belegt S-413 korrekt.** | 1024: abgeschnitten. 4096: **nennt B-04 mit beiden Belegen.** | Bei 1024 und 4096: meldet das Fach zu Recht als unbelegt. |
| Qwen lokal | Meldet die Teilenummer als unbelegt. | **Belegt S-413 korrekt.** | Nennt B-04, zitiert nur den Lagerbeleg. | Verwendet S-217 fälschlich als Ortsangabe. |

Bei F05 übernahm keine sichtbare Antwort die 64 Euro der anderen
Station. Der Haken brachte mit E5 erst den Beleg für die Teilenummer
in den Prompt. Vier Anschlüsse nutzten ihn korrekt, GPT-5-mini im
Nachtest. GPT direkt nannte zwar die richtige Nummer, zitierte aber
weiterhin die falsche Stelle.

Bei K01 fiel der Beleg für B-04 mit Haken aus den Top 3: Der Absatz
nennt S-217, aber nicht P-17. Ohne Haken war der Beleg vorhanden,
doch Gemini nutzte ihn trotzdem nicht. Hier sieht man den Unterschied
zwischen einem fehlenden Beleg und einem vorhandenen Beleg, den das
Modell nicht nutzt.

**Entscheidung:** Die Option bleibt verfügbar und standardmäßig
ausgeschaltet. Aus den Versuchen ergibt sich keine Regel pro
Antwortmodell. Ob der Haken hilft, hängt zuerst von der Frage, dem
Embedding-Modell und den gefundenen Absätzen ab.


## Nachtest: GPT-5-mini mit höherem Tokenlimit

Vier Aufrufe lieferten bei 1024 Tokens keinen vollständigen
Antworttext. Für den Nachtest blieben die gespeicherten Prompts und
Fundstellen unverändert; das Limit wurde auf 4096 Tokens erhöht.
K01 mit Haken wurde als Kontrolle beim selben Limit wiederholt.

| Fall | Status bei 1024 | Status bei 4096 | Ausgabetokens im Nachtest | Format im Nachtest |
| --- | --- | --- | ---: | --- |
| F04 · Abschlussprüfung | Kein Antworttext | Regulär beendet | 908 | Erfüllt |
| F05 · E5 ohne Haken | Kein Antworttext | Regulär beendet | 1.578 | Überflüssiger Hinweis auf das leere Preisfeld |
| F05 · E5 mit Haken | Kein Antworttext | Regulär beendet | 1.842 | Überflüssiger Hinweis auf das leere Preisfeld |
| K01 · E5 ohne Haken | Abgeschnitten | Regulär beendet | 1.386 | Erfüllt |
| K01 · E5 mit Haken (Kontrolle) | Regulär beendet | Regulär beendet | 470 | Erfüllt |

Bei F04 nannte GPT-5-mini L-06 und zitierte als einziges der in
diesem Fall getesteten Modelle beide Glieder der Kette
P-42 → S-413 → L-06. Der Nachtest erhält nach demselben Raster
je einen Punkt für Inhalt, Belege und Format.

Alle fünf Nachtests endeten regulär; drei verbrauchten mehr als
1024 Ausgabetokens. K01 lässt sich damit bei gleichem Limit
paarweise auswerten: ohne Haken B-04 mit beiden Belegen, mit
Haken korrekter Verzicht auf eine unbelegte Fachangabe. Die
Ergebnisse der ursprünglichen Runde bleiben separat bestehen.