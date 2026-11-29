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


### 29.11.2026 – F04: Einmalige Nachsuche und Abschluss

Aus dem Zuordnungsabsatz von Lauf #59 wurde die Teilenummer S-413
ermittelt. Eine zweite Suche nach dem Lagerfach dieser Teilenummer
brachte den zuvor fehlenden Lagerkarteiabsatz auf Rang 2. Der
Zuordnungsbeleg blieb auf Rang 1. Die ursprüngliche Frage, die
Antwortregeln und das Limit von drei Fundstellen blieben gleich.

- **Suche: bestanden.** Beide Sollbelege standen im Prompt:
  `anlagenuebersicht-lesestrecke.md:13-16` für P-42 → S-413 und
  `lagerkartei-lesekopfhalter.md:8-11` für S-413 → L-06.
- **Antwort: teilweise bestanden.** GPT nannte korrekt L-06, zitierte
  aber nur den Lagerfachbeleg. Die Zitatprüfung meldete keinen
  unbekannten Verweis; die Belegkette blieb unvollständig.

Damit ist die Prüfreihe abgeschlossen. Die Nachsuche wurde einmal
als Experiment ausgeführt und nicht in die Standardsuche übernommen.


### 29.11.2026 – GPT-Antwortvergleich auf Cosi-Lab

F03 bis F05 wurden mit GPT (`gpt-4o-mini`), Top-k 3 und dem
unveränderten Standardprompt geprüft. Pro Fall gab es einen Lauf
ohne und einen Lauf mit Kennungsoption.

| Fall | Ohne Kennungsoption | Mit Kennungsoption |
| --- | --- | --- |
| F03 | #57 · Teilweise bestanden. Ursache und 20 von 20 korrekt belegt; ungefragte Zusatzzeile zur Anzahl vor der Korrektur. | #58 · Teilweise bestanden. Derselbe Befund. |
| F04 | #59 · Nicht bestanden. Nennt S-413, lässt das Lagerfach offen und weist nicht auf den fehlenden Beleg hin. | #60 · Nicht bestanden. Nennt ebenfalls nur S-413. |
| F05 | #61 · Teilweise bestanden. Lässt den Preis korrekt offen. Nennt zwar S-413, aber der zitierte Lagerabsatz belegt die Zuordnung zu P-42 nicht. | #62 · Bestanden. Belegt S-413 mit der Anlagenübersicht und lässt den Preis offen, obwohl die 64 Euro für P-24 im Prompt stehen. |

Die Zitatprüfung meldete in keinem Lauf unbekannte Fundstellen.
Bei #61 stand der zitierte Absatz im Prompt, stützte aber die
behauptete Zuordnung nicht. Insgesamt erfüllte einer der sechs
Läufe alle vorab festgelegten Kriterien.


### 29.11.2026 – Suchvergleich auf Cosi-Lab

Alle sechs Fragen wurden im Fördertechnik-Bestand bei Top-k 3
einmal ohne und einmal mit Kennungsoption gesucht.

| Fall | Sollbelege ohne Haken | Sollbelege mit Haken | Befund |
| --- | --- | --- | --- |
| F01 | 1/1 | 1/1 | Sollbeleg auf Rang 1. Die Trefferreihenfolge blieb gleich, obwohl die Option ausgeführt wurde. |
| F02 | 1/1 | 1/1 | Keine Kennung: Die Option wurde übersprungen. |
| F03 | 1/1 | 1/1 | Sollbeleg auf Rang 1. Der ähnliche P-24-Vorfall vom selben Tag war in keiner Trefferliste. |
| F04 | 1/2 | 1/2 | Die Zuordnung P-42 → S-413 stand auf Rang 2. Der Lagerfachbeleg S-413 → L-06 fehlte in beiden Varianten. |
| F05 | 1/2 | 2/2 | Mit Haken stand das leere Preisfeld für P-42 auf Rang 1 und die Zuordnung zu S-413 auf Rang 2. Der Preis für P-24 rückte von Rang 1 auf Rang 3. |
| F06 | 1/1 | 1/1 | Zwei Kennungen: Die Option wurde übersprungen. |

Vollständig waren 4 von 6 Fällen ohne Haken und 5 von 6 mit Haken.
Bei F02 und F06 blieb die E5-Reihenfolge wie erwartet unverändert.
Es wurden noch keine Modellantworten angefordert.