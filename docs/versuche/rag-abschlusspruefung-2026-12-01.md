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