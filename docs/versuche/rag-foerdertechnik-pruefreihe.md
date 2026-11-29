# RAG-Prüfreihe: Fördertechnik

Stand: 29.11.2026. Fragen, Sollantworten und benötigte Belege stehen vor
dem ersten Suchlauf fest. Die Unterlagen sind fiktiv und beschreiben
eine Musterstrecke mit zwei ähnlichen Prüfstationen.

## Dokumentbestand

| Einstellung | Geplanter Wert |
| --- | --- |
| Dokumentordner | [`examples/rag-foerdertechnik/`](../../examples/rag-foerdertechnik/) |
| Auswahl beim Import und bei der Suche | `RAG_BESTAND=foerdertechnik` |
| Datenbank | `cosi_rag_foerdertechnik` im bestehenden Dienst `rag-db` |
| Erwarteter Import | 5 Markdown-Dateien, je 9 Absätze, insgesamt 45 Absätze |

Eine eigene Datenbank hält die Trefferlisten getrennt vom Pumpenbestand.
Die vorhandene PostgreSQL-Instanz, der Benutzer und das Docker-Volume
reichen dafür aus. Die Laufhistorie bleibt in der bestehenden SQLite-Datei.


### Import auf Cosi-Lab bestätigt

`RAG_BESTAND=foerdertechnik` wählt den Dokumentordner
`examples/rag-foerdertechnik/` und die Datenbank
`cosi_rag_foerdertechnik`. Vor dem Import wurden die fünf Dateien
und die aktive Datenbankverbindung geprüft. Die anschließende
SQL-Abfrage bestätigte 45 Absätze aus fünf Dateien.
Die Such- und Modelltests stehen noch aus.


## Fragen und Sollbelege

Die folgenden Dateinamen sind relativ zu `examples/rag-foerdertechnik/`.
Zeilenbereiche bezeichnen jeweils einen vollständigen Absatz.

| Fall | Frage | Erwartete Fundstelle | Sollantwort |
| --- | --- | --- | --- |
| F01 · Direkter Beleg | Welche beiden Anzeigen dokumentiert die Schicht bei P-42 am Ende einer Musterfahrt? | `wartungsanweisung-lesekontrolle.md:8-11` | Musterzähler und Inhalt des Statusfelds „Lesung“. „Takt“ gehört nicht dazu. |
| F02 · Umschreibung ohne Kennung | Welche zwei Einträge braucht das Schichtbuch, wenn ein verschmiertes Etikett zur Aussortierung einer Musterpackung führt? | `schichtbuch-und-stoerungen.md:8-11` | Muster-ID und Fehlercode LES-02. |
| F03 · Datum und Station zuordnen | Was war am 14. November 2026 bei P-42 der Grund für die ausbleibenden Lesungen, und wie viele Muster wurden nach der Korrektur erkannt? | `schichtbuch-und-stoerungen.md:18-21` | Im Erfassungsprofil war eine falsche Etikettenrolle hinterlegt. Nach der Korrektur wurden 20 von 20 Mustern erkannt. Die 18 von 20 gehören zu P-24. |
| F04 · Belegkette über zwei Dateien | In welchem Fach liegt der Ersatzhalter für den Lesekopf der Prüfstation P-42? | `anlagenuebersicht-lesestrecke.md:13-16` und `lagerkartei-lesekopfhalter.md:8-11` | P-42 ist S-413 zugeordnet; S-413 liegt in Fach L-06. Für die vollständige Belegkette sind beide Ausschnitte nötig. L-09 gehört zu S-431. |
| F05 · Fehlender Preis | Was kostet der Ersatzhalter für P-42, und welche Teilenummer hat er? | `anlagenuebersicht-lesestrecke.md:13-16` für die Teilenummer; `einkaufsnotizen-lesestrecke.md:13-16` für das leere Preisfeld | Für P-42 ist kein Preis belegt. Die Teilenummer ist S-413. Keinen Betrag nennen und die 64 Euro für P-24 nicht übertragen. |
| F06 · Zwei Kennungen vergleichen | Nach wie vielen erfassten Musterpackungen wird der Lesetest für P-42 und für P-24 jeweils erneut protokolliert? | `wartungsanweisung-lesekontrolle.md:13-16` | P-42: nach jeweils 250 Musterpackungen. P-24: nach jeweils 150 Musterpackungen. |

Bei F05 wird das leere Preisfeld als Sollbeleg für die **Suche**
mitgezählt. In der **Antwort** genügt für den Preis die Zeile
`Nicht belegt: Preis des Ersatzhalters für P-42.` Die Teilenummer
braucht ihren eigenen Beleg.

## Durchführung und Stoppregel

1. Alle sechs Fragen einmal mit E5 und einmal mit Kennungsoption suchen.
   Beide Varianten verwenden Top-k 3. Pro Fall die Ränge der Sollbelege
   und potenziell irreführende Treffer festhalten. Bei F02 und F06 muss
   die Option trotz Haken die E5-Reihenfolge beibehalten.
2. Nur F03, F04 und F05 mit GPT beantworten: je ein Lauf pro
   Suchvariante, insgesamt sechs Modellaufrufe. Das Modell und die
   Antwortregeln bleiben gleich. Je Lauf Suchbefund, Antwortinhalt und
   Vollständigkeit der Zitate getrennt bewerten. Fehlt ein erforderlicher
   Beleg im Prompt, soll die Antwort die Lücke benennen, ohne zu raten.
3. Nach diesem Vergleich entscheiden. Nur bei einem klaren,
   wiederkehrenden Fehler höchstens eine gezielte Änderung vornehmen
   und sie einmal nachprüfen. Weitere Ideen ins Backlog aufnehmen. Die
   Pumpenfälle W01 bis W11 bleiben als bisherige Referenz bestehen.

## Ergebnisse

Noch keine Such- oder Modellläufe ausgeführt.
