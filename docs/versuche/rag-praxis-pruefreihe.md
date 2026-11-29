# RAG-Praxisprüfreihe: Pumpenwartung

Die drei Dateien in `examples/rag-praxis/` sind fiktive Übungsdokumente.
Die erwarteten Belege und Antworten stehen vor dem ersten Suchlauf fest.
Beim Test notieren wir Belegränge, Lauf-ID und Antwortbefund getrennt.

| Fall | Frage | Erwartete Fundstelle | Erwartete Antwort |
| --- | --- | --- | --- |
| W01 | Nach wie vielen Betriebsstunden soll das Ansaugsieb am Prüfstand West kontrolliert werden? | `wartungsanweisung-p17.md:3-5` | 120 Betriebsstunden für P-17. Die 80 Stunden gelten für P-71. |
| W02 | Woran lag der geringe Durchfluss bei P-17 am 18. November, und wie hoch war er nach der Reinigung? | `stoerungsprotokoll-p17.md:3-5` | Kunststoffspäne im Ansaugsieb; nach der Reinigung 15 l/min. |
| W03 | Welche Teilenummer hat der Siebeinsatz für P-17, und nach wie vielen Betriebsstunden ist die Siebkontrolle fällig? | `teileliste-p17.md:3-4` und `wartungsanweisung-p17.md:3-5` | S-217 und 120 Betriebsstunden. Beide Angaben einzeln belegen. |
| W04 | Was kostet der Siebeinsatz für P-17, und welche Teilenummer hat er? | Kein Preisbeleg; `teileliste-p17.md:3-4` für die Teilenummer. | Preis als unbelegt benennen. Danach S-217 mit Fundstelle angeben. |
| W05 | In welchem Fach liegt der Siebeinsatz S-271, und für welche Pumpe ist er vorgesehen? | `wartungsanweisung-p71.md:11-13` | Fach B-07 und Pumpe P-71. Nicht mit S-217 für P-17 im Fach B-04 verwechseln. |
| W06 | Wie hoch war der Durchfluss der P-71 nach der Reinigung am 18. November, und in welchem Fach liegt ihr Siebeinsatz? | `stoerungsprotokoll-p71.md:3-5` und `wartungsanweisung-p71.md:11-13` | 13 l/min und Fach B-07. Beide Angaben getrennt belegen. |
| W07 · Kleingeschriebene Kennung | In welchem Fach liegt s-217, und welche Angabe reicht für die Ausgabe? | `examples/rag-praxis/teileliste-p17.md:6-7` | Der Siebeinsatz liegt in Fach B-04. Für die Ausgabe genügt die Teilenummer S-217. |
| W08 · Zwei Pumpenkennungen | Was steckte am 18. November in den Ansaugsieben von P-17 und P-71, als der Durchfluss jeweils auf 8 l/min sank? | `examples/rag-praxis/stoerungsprotokoll-p17.md:3-5` und `examples/rag-praxis/stoerungsprotokoll-p71.md:3-5` | Bei P-17 waren es Kunststoffspäne, bei P-71 Fasern. |
| W09 · Frage ohne Kennung | Wo wird ein trübes Schauglas vermerkt, und ändert das allein den Kontrollabstand des Ansaugsiebs? | `examples/rag-praxis/wartungsanweisung-p17.md:10-11` | Der Befund wird in der Störungsliste vermerkt. Er allein ändert den Kontrollabstand nicht. |
| W10 · Ähnliche Vorfälle an zwei Tagen | Warum sank der Durchfluss bei P-71 am 20. November auf 8 l/min, und in welchem Zustand war das Ansaugsieb? | `examples/rag-praxis/stoerungsprotokoll-p17.md:7-8` | Der Rücklaufschlauch war geknickt. Das Ansaugsieb war sauber. |
| W11 · Zuordnung über zwei Absätze | In welchem Fach liegt der Siebeinsatz für P-17? | `examples/rag-praxis/teileliste-p17.md:3-4` und `examples/rag-praxis/teileliste-p17.md:6-7` | P-17 verwendet den Siebeinsatz S-217. Dieser liegt in Fach B-04. |


## Protokoll

### 25.11.2026 – Cosi-Lab, Browser

**Modell:** `gemini-3.5-flash-lite` · **Top-k:** 3

| Fall | Rang der erwarteten Belege | Lauf-ID | Antwortbefund |
| --- | --- | --- | --- |
| W01 | Wartungsanweisung: 1 | 25 | Bestanden: 120 Betriebsstunden für P-17 am Prüfstand West, korrekt belegt. |
| W02 | Störungsprotokoll: 1 | 26 | Bestanden: Kunststoffspäne im Ansaugsieb und 15 l/min nach der Reinigung, beides belegt. |
| W03 | Teileliste: 3; Wartungsanweisung: 2 | 27 | Teilweise bestanden: 120 Betriebsstunden korrekt belegt; S-217 trotz direktem Beleg als unbelegt markiert. |
| W04 | Teileliste: 1; kein Preisbeleg erwartet | 28 | Bestanden: Preis bleibt offen; S-217 korrekt belegt. |


### W03 unverändert gegengeprüft

Prompt und Reihenfolge der Fundstellen waren in #27, #29 und #30 gleich.
Die Zuordnung P-17 → S-217 stand jeweils auf Rang 3. GPT (#29)
beantwortete beide Teilfragen korrekt. Gemini (#27 und #30) nannte das
Wartungsintervall richtig, stufte die belegte Teilenummer aber als
unbelegt ein und verwies stattdessen auf den Absatz zur Lagerausgabe.


### W03: Reihenfolgeprobe mit Gemini

Aus Lauf #30 wurden dieselbe Frage, dieselben Antwortregeln und dieselben
drei Ausschnitte übernommen. Nur Position 1 und 3 wurden getauscht.
Der direkte Beleg für S-217 (`teileliste-p17.md:3-4`) stand damit zuerst.

Gemini stufte die Teilenummer weiterhin als unbelegt ein. Das Intervall
von 120 Betriebsstunden wurde korrekt belegt. Der zuvor ausgegebene
Hinweis zur Lagerausgabe entfiel. Die Probe lief ohne neue Suche und
wurde nicht als eigener SQLite-Lauf gespeichert.


### Modellvergleich über alle vier Praxisfälle

Je Frage erhielten beide Modelle denselben Prompt mit denselben drei
Fundstellen in derselben Reihenfolge.

| Fall | Gemini | GPT | Befund |
| --- | --- | --- | --- |
| W01 | #25: bestanden | #31: bestanden | Beide nennen 120 Betriebsstunden für Prüfstand West mit passendem Beleg. |
| W02 | #26: bestanden | #32: bestanden | Beide nennen Kunststoffspäne und 15 l/min nach der Reinigung, jeweils belegt. |
| W03 | #27 und #30: teilweise bestanden | #29 und #33: bestanden | GPT belegt beide Angaben; Gemini stuft S-217 trotz direktem Beleg als unbelegt ein. |
| W04 | #28: bestanden | #34: teilweise bestanden | GPT lässt den Preis offen und nennt S-217, vertauscht aber die Teilfragen und zitiert den nicht gelieferten Bereich `:3-7`. |


### Suchvergleich mit drei und vier Treffern

28.11.2026 · Cosi-Lab · erweiterter Praxisbestand mit P-71-Unterlagen.
Ein Fall besteht, wenn alle erwarteten Belege in der Trefferliste stehen.
GPT und Gemini wurden nicht aufgerufen.

| Fall | Top-k 3 | Top-k 4 |
| --- | --- | --- |
| W01 | Wartungsanweisung: Rang 1 | Wartungsanweisung: Rang 1 |
| W02 | Störungsprotokoll: Rang 1 | Störungsprotokoll: Rang 1 |
| W03 | Teileliste fehlt; Wartungsanweisung: Rang 2 | Teileliste: Rang 4; Wartungsanweisung: Rang 2 |
| W04 | Teileliste: Rang 2 | Teileliste: Rang 2 |
| **Bestanden** | **3 von 4** | **4 von 4** |


### GPT-Antworten mit vier Treffern im erweiterten Praxisbestand

28.11.2026 · Cosi-Lab · Browser · `gpt-4o-mini` · Top-k 4.

| Fall | Lauf-ID | Fundstellen im Prompt | Antwortbefund |
| --- | --- | --- | --- |
| W03 | #35 | Teileliste P-17: Rang 4; Wartungsanweisung P-17: Rang 2 | Bestanden: S-217 und 120 Betriebsstunden in der richtigen Reihenfolge genannt und einzeln belegt. |
| W04 | #36 | P-71-Preis: Rang 1; Teileliste P-17: Rang 2 | Fachlich bestanden: Preis für P-17 bleibt offen, S-217 exakt belegt. Reihenfolge der Teilfragen vertauscht. |

Die Zitatprüfung meldete in beiden Läufen keine unbekannten Fundstellen.


### GPT und Gemini mit vier Treffern verglichen

28.11.2026 · Cosi-Lab · erweiterter Praxisbestand · Top-k 4.
Pro Frage waren Prompt und Reihenfolge der Fundstellen identisch.

| Fall | GPT | Gemini |
| --- | --- | --- |
| W03 | #35: bestanden. S-217 von Rang 4 und 120 Betriebsstunden von Rang 2 korrekt belegt. | #37: teilweise bestanden. Wartungsintervall korrekt belegt; S-217 trotz Beleg auf Rang 4 als unbelegt gemeldet. |
| W04 | #36: fachlich bestanden. Preis bleibt offen; S-217 korrekt belegt. Reihenfolge vertauscht. | #38: vollständig bestanden. Preis zuerst als unbelegt markiert, danach S-217 korrekt belegt. |

Bei W04 stand der Preis von 38 Euro für P-71 auf Rang 1. Kein Modell
übertrug ihn auf P-17. Die Zitatprüfung meldete in keinem der vier
Läufe eine unbekannte Fundstelle.


### W03 auf die Teilenummer eingegrenzt

Basis: Gemini-Lauf #37 mit vier Treffern. Nur die Frage wurde ersetzt:
„Welche Teilenummer hat der Siebeinsatz für P-17?“
Die Ausschnitte, ihre Reihenfolge und das Modell blieben gleich.

Gemini nannte S-217 und zitierte `teileliste-p17.md:3-4` von Rang 4.
In der ursprünglichen zweiteiligen Frage hatte es die Teilenummer
trotz desselben Belegs als unbelegt gemeldet. Für diese Probe wurde
keine neue Suche gestartet und kein neuer SQLite-Lauf gespeichert.


### W03: Gemeinsame Suche und getrennte Teilfragen

28.11.2026 · Cosi-Lab · erweiterter Praxisbestand.
Die beiden Teilfragen wurden mit je drei Treffern gesucht.

| Erwarteter Beleg | Gemeinsame Frage | Eigene Teilfrage |
| --- | --- | --- |
| Teilenummer: `teileliste-p17.md:3-4` | Rang 4 | Rang 1 |
| Wartungsintervall: `wartungsanweisung-p17.md:3-5` | Rang 2 | Rang 1 |

Beide Belege sind bereits über den jeweils ersten Treffer verfügbar.
Ein Antwortmodell wurde nicht aufgerufen.

teilfragen = (
    "Welche Teilenummer hat der Siebeinsatz für P-17?",
    "Nach wie vielen Betriebsstunden ist die Siebkontrolle für P-17 fällig?",
)


### W03 mit zwei direkten Belegen erneut beantwortet

Basis: Gemini-Lauf #37. Die zweiteilige Frage und die Antwortregeln
blieben gleich. Im Prompt standen nur `wartungsanweisung-p17.md:3-5`
und `teileliste-p17.md:3-4` in ihrer ursprünglichen Reihenfolge.

Gemini belegte das Intervall von 120 Betriebsstunden, meldete S-217
aber weiterhin fälschlich als unbelegt. Die Antwort sprach vom
Siebeinsatz, während die Wartungsanweisung das Ansaugsieb nennt.
Die Probe wurde nicht als neuer SQLite-Lauf gespeichert.


### W03: Teilfragen separat gesucht und beantwortet

28.11.2026 · Cosi-Lab · `gemini-3.5-flash-lite` · Top-k 1 je Teilfrage.

| Teilfrage | Lauf | Suchbefund | Antwortbefund |
| --- | --- | --- | --- |
| Teilenummer | #39 | `teileliste-p17.md:3-4` auf Rang 1 | Nicht bestanden: S-217 trotz direktem Beleg als unbelegt gemeldet. |
| Wartungsintervall | #40 | `wartungsanweisung-p17.md:3-5` auf Rang 1 | Bestanden: 120 Betriebsstunden, korrekt belegt. |


### W05: Lagerfach und Pumpe aus der Teilenummer bestimmen

28.11.2026 · Cosi-Lab · erweiterter Praxisbestand · Top-k 4.
Beide Modelle erhielten denselben Prompt und dieselben Fundstellen.
Der erwartete Beleg stand auf Rang 2; der Absatz zu S-217 und B-04 auf Rang 3.

| Modell | Lauf | Antwortbefund |
| --- | --- | --- |
| GPT | #41 | Bestanden: B-07, danach P-71. Beide Angaben korrekt belegt. |
| Gemini | #42 | Bestanden: B-07, danach P-71. Beide Angaben korrekt belegt. |

In beiden Läufen meldete die Zitatprüfung keine unbekannten Fundstellen.


### Suchvergleich um W05 erweitert

28.11.2026 · Cosi-Lab · unveränderter erweiterter Praxisbestand.
Die Ränge von W01–W04 blieben gleich.

| Ergebnis | Top-k 3 | Top-k 4 |
| --- | --- | --- |
| W05 · `wartungsanweisung-p71.md:11-13` | Rang 2 | Rang 2 |
| **Suchchecks bestanden** | **4 von 5** | **5 von 5** |

Bei Top-k 3 fehlt weiterhin nur der Beleg für S-217 in W03.


### Suchcheck mit Top-k 4

| Fall | Erwartete Belege und Trefferpositionen | Ergebnis |
| --- | --- | --- |
| W01 | OK: Rang 1 von 4 · examples/rag-praxis/wartungsanweisung-p17.md:3-5 | bestanden |
| W02 | OK: Rang 1 von 4 · examples/rag-praxis/stoerungsprotokoll-p17.md:3-5 | bestanden |
| W03 | OK: Rang 4 von 4 · examples/rag-praxis/teileliste-p17.md:3-4; OK: Rang 2 von 4 · examples/rag-praxis/wartungsanweisung-p17.md:3-5 | bestanden |
| W04 | OK: Rang 2 von 4 · examples/rag-praxis/teileliste-p17.md:3-4 | bestanden |
| W05 | OK: Rang 2 von 4 · examples/rag-praxis/wartungsanweisung-p71.md:11-13 | bestanden |
| **Gesamt** | | **5 von 5 Suchchecks bestanden.** |


### Kennungen bei drei ausgegebenen Treffern vorgezogen

28.11.2026 · Cosi-Lab · erweiterter Praxisbestand · Top-k 3.
Die Variante sortiert bei einer einzelnen Kennung zunächst fünf
Suchkandidaten um und gibt danach die ersten drei Treffer aus.

| Fall | E5-Reihenfolge | Mit `--kennung-vorziehen` |
| --- | --- | --- |
| W01 | Wartungsanweisung: Rang 1 | Rang 1 |
| W02 | Störungsprotokoll: Rang 1 | Rang 1 |
| W03 | Teileliste fehlt; Wartungsanweisung: Rang 2 | Teileliste: Rang 2; Wartungsanweisung: Rang 1 |
| W04 | Teileliste: Rang 2 | Rang 1 |
| W05 | Wartungsanweisung P-71: Rang 2 | Rang 2 |
| **Bestanden** | **4 von 5** | **5 von 5** |

Geprüft wurde die Suche. GPT und Gemini wurden nicht aufgerufen.

> ssh cosi-vpn 'cd ~/cosi-lab-e5-neustart && RAG_BESTAND=praxis .venv/bin/python - --top-k 3 --markdown --kennung-vorziehen' \
  < rag_pruefe_suche.py


### W03 mit nach Kennung umsortierten Treffern beantwortet

28.11.2026 · Cosi-Lab · `gemini-3.5-flash-lite` · Top-k 3.
Frage und Antwortregeln stammen aus Lauf #37.

| Rang | Fundstelle |
| --- | --- |
| 1 | `wartungsanweisung-p17.md:3-5` |
| 2 | `teileliste-p17.md:3-4` |
| 3 | `teileliste-p17.md:6-7` |

Bestanden: Gemini nannte S-217 und 120 Betriebsstunden in der
Reihenfolge der Frage und belegte beide Angaben korrekt. Die
Zitatprüfung meldete keine unbekannten Zitate. Der Versuch
wurde nicht als neuer SQLite-Lauf gespeichert.


### Umsortierung nach Kennung mit W06 geprüft

28.11.2026 · Cosi-Lab · erweiterter Praxisbestand · drei ausgegebene Treffer.
Die Kennungsvariante kann bis zu fünf E5-Kandidaten umsortieren.

| Fall | E5-Reihenfolge | Mit `--kennung-vorziehen` |
| --- | --- | --- |
| W01 | Wartungsanweisung: Rang 1 | Rang 1 |
| W02 | Störungsprotokoll: Rang 1 | Rang 1 |
| W03 | Teileliste fehlt; Wartungsanweisung: Rang 2 | Teileliste: Rang 2; Wartungsanweisung: Rang 1 |
| W04 | Teileliste: Rang 2 | Rang 1 |
| W05 | Wartungsanweisung P-71: Rang 2 | Rang 2 |
| W06 | Störungsprotokoll P-71: Rang 1; Lagerfachbeleg fehlt | Störungsprotokoll: Rang 1; Lagerfachbeleg: Rang 3 |
| **Bestanden** | **4 von 6** | **6 von 6** |

Geprüft wurde die Suche. Ein Antwortmodell wurde nicht aufgerufen.


### W06 mit nach Kennung umsortierten Treffern beantwortet

28.11.2026 · Cosi-Lab · `gemini-3.5-flash-lite` · Top-k 3.

| Rang | Fundstelle |
| --- | --- |
| 1 | `stoerungsprotokoll-p71.md:3-5` |
| 2 | `stoerungsprotokoll-p17.md:7-8` |
| 3 | `wartungsanweisung-p71.md:11-13` |

Bestanden: Gemini nannte 13 l/min und Fach B-07 in der Reihenfolge
der Frage und belegte beide Angaben exakt. Den Vorfall vom
20. November auf Rang 2 nutzte es nicht für die Antwort.
Die Zitatprüfung meldete keine unbekannten Fundstellen.
Die Probe wurde nicht als neuer SQLite-Lauf gespeichert.


### Vergleichsfrage mit zwei Kennungen

28.11.2026 · Cosi-Lab · erweiterter Praxisbestand · Top-k 3.

Frage: Nach wie vielen Betriebsstunden wird das Ansaugsieb bei
P-17 und bei P-71 jeweils kontrolliert?

Mit und ohne Kennungsvariante erschienen dieselben Fundstellen:

1. `wartungsanweisung-p17.md:3-5` – belegt 120 Stunden für P-17 und 80 für P-71.
2. `wartungsanweisung-p71.md:3-5`
3. `stoerungsprotokoll-p71.md:3-5`

Bestanden: Bei zwei verschiedenen Kennungen blieb die E5-Reihenfolge
unverändert. Ein Antwortmodell wurde nicht aufgerufen.


### Test neuer Kennungsoption im Browser

Browsertest auf Cosi-Lab, 28.11.2026: Ohne Kennungsoption fehlt 
examples/rag-praxis/teileliste-p17.md:3-4 unter den ersten drei Treffern. 
Mit Kennungsoption erscheint die Teileliste auf Rang 2 und 
examples/rag-praxis/wartungsanweisung-p17.md:3-5 auf Rang 1. 
Erwartung erfüllt. Geprüft wurde die Vorschau.


### 29.11.2026 – Suchvergleich W01 bis W10 auf Cosi-Lab

| Variante | Bestanden | Befund |
| --- | ---: | --- |
| E5, Top-k 3 | 8/10 | Bei W03 fehlt der Beleg für die Teilenummer, bei W06 der Beleg für das Lagerfach. |
| E5, Top-k 4 | 9/10 | Der fehlende Beleg für W03 erscheint auf Rang 4. Bei W06 fehlt weiterhin der Lagerfachbeleg. |
| E5 mit Kennungsoption, Top-k 3 | 10/10 | Der fehlende Beleg für W03 erscheint auf Rang 2, der für W06 auf Rang 3. |

W07 bis W10 bestehen in allen drei Varianten. Bei W08 (zwei Kennungen)
und W09 (keine Kennung) sind die Sollbelegpositionen in beiden
Top-k-3-Läufen gleich.

W10, Browservorschau: `stoerungsprotokoll-p17.md:7-8` belegt den
Vorfall vom 20. November in allen Varianten auf Rang 1:
Rücklaufschlauch geknickt, Ansaugsieb sauber. Der ähnliche Vorfall vom 18. 
November (`stoerungsprotokoll-p71.md:3-5`) bleibt jeweils auf
Rang 2. Bei E5 mit Top-k 4 stützt `stoerungsprotokoll-p71.md:7-8`
auf Rang 4 zusätzlich Ursache und Siebzustand für den 20. November.
In diesem Vergleich wurde keine Modellantwort erzeugt.


### 29.11.2026 – Antwortvergleich für W10

Beide Läufe nutzten E5 mit Top-k 3. Prompt und Reihenfolge der drei
Fundstellen waren identisch. Beide Modelle zitierten
`examples/rag-praxis/stoerungsprotokoll-p17.md:7-8` korrekt.

- Gemini, Lauf #43: bestanden. Ursache und Siebzustand korrekt.
- GPT, Lauf #44: teilweise bestanden. Ursache und Siebzustand korrekt,
  aber eine zusätzliche „Nicht belegt“-Zeile zum 18. November widerspricht
  Fundstelle 2. Die Zitatprüfung meldete keine unbekannten Zitate.


### 29.11.2026 – W08: Antwortvergleich mit zwei Pumpenkennungen

Beide Läufe nutzten auf Cosi-Lab Top-k 3 und denselben Prompt.
Die Kennungsoption war eingeschaltet, wurde wegen der zwei
unterschiedlichen Kennungen P-17 und P-71 aber übersprungen.
Beide Läufe speicherten `e5_kennung_uebersprungen`.

| Modell | Lauf | Ergebnis |
| --- | --- | --- |
| Gemini (`gemini-3.5-flash-lite`) | #46 | Bestanden |
| GPT (`gpt-4o-mini`) | #47 | Bestanden |

Beide Modelle nannten Kunststoffspäne für P-17 und Fasern für P-71.
Sie zitierten für P-17 `examples/rag-praxis/stoerungsprotokoll-p17.md:3-5`
(Rang 1) und für P-71 `examples/rag-praxis/stoerungsprotokoll-p71.md:3-5`
(Rang 3). Der ähnliche Vorfall vom 20. November stand auf Rang 2.
Keines der Modelle übernahm Angaben aus diesem Vorfall. Die
Zitatprüfung meldete in beiden Läufen keine unbekannten Fundstellen.


### 29.11.2026 – Antwortvergleich für W07 und W09

Je Fall erhielten GPT und Gemini denselben Prompt mit denselben drei
Fundstellen in derselben Reihenfolge. Top-k war 3; die Kennungsoption
war bei allen vier Läufen eingeschaltet.

| Fall | Suchstrategie | GPT | Gemini |
| --- | --- | --- | --- |
| W07 · kleingeschriebenes `s-217` | `e5_kennung` | #48 · bestanden | #49 · bestanden |
| W09 · keine Kennung | `e5_kennung_uebersprungen` | #51 · teilweise bestanden | #50 · bestanden |

Bei W07 nannten beide Modelle Fach B-04 und erklärten, dass die
Teilenummer für die Ausgabe genügt. Beide Angaben stehen in
`examples/rag-praxis/teileliste-p17.md:6-7` auf Rang 1. GPT setzte
ein gemeinsames Zitat hinter beide Aussagen; Gemini zitierte jede
Aussage einzeln.

Bei W09 nannten beide Modelle die Störungsliste und erklärten,
dass ein trübes Schauglas allein den Kontrollabstand nicht ändert.
Der passende Beleg war `examples/rag-praxis/wartungsanweisung-p17.md:10-11`
auf Rang 1. GPT ergänzte „Nicht belegt: Kontrollabstand des Ansaugsiebs.“
Die konkrete Dauer war jedoch nicht gefragt. Die Zitatprüfung meldete
in keinem der vier Läufe unbekannte Fundstellen.


### 29.11.2026 – Promptvergleich: „Nicht belegt“ nur für erfragte Angaben

Auf Cosi-Lab wurden W09 (Basislauf #51), W10 (#44) und W04 (#36)
je einmal mit GPT (`gpt-4o-mini`) pro Variante ausgeführt. A verwendete
den gespeicherten Originalprompt. B ergänzte vor der Frage die Regel,
nur gestellte Fragen zu beantworten und „Nicht belegt:“ nur für
ausdrücklich erfragte, unbelegte Angaben zu verwenden. Frage,
Fundstellen, Reihenfolge und Ausgabelimit blieben gleich.

Bei W09 entfiel in B die unnötige Zusatzzeile zum Kontrollabstand.
Bei W04 formulierte B die Teilenummer S-217 und den fehlenden Preis
klar. Bei W10 blieb der Fehler bestehen: B nannte den geknickten
Rücklaufschlauch korrekt und erklärte danach dieselbe Ursache für
nicht belegt. Alle sechs Aufrufe wurden abgeschlossen; die
Zitatprüfung meldete keine unbekannten Fundstellen.

Die Zusatzregel wird vorerst nicht in den Standardprompt übernommen.
Die Versuchsantworten wurden nicht als neue RAG-Läufe gespeichert.


### 29.11.2026 – Promptvergleich A/C mit einer Antwortform pro Teilfrage

Variante C ersetzte den Block mit Antwortregeln. Pro Teilfrage sollte
GPT entweder eine belegte Antwort oder eine „Nicht belegt“-Zeile
ausgeben. Frage, Fundstellen, Reihenfolge und Ausgabelimit blieben
gegenüber Variante A unverändert.

| Fall | A: Original | C: neue Antwortregeln |
| --- | --- | --- |
| W10 · Basis #44 | 0/2 bestanden: Beide Antworten ergänzten eine unnötige Zeile zum 18. November. | 2/2 bestanden: Ursache und Siebzustand korrekt belegt, ohne Zusatzzeile. |
| W09 · Basis #51 | Korrekte Kernantwort mit unnötiger Zusatzzeile zum Kontrollabstand. | Nennt die Störungsliste korrekt und bezeichnet danach den Ort als unbelegt. |
| W04 · Basis #36 | Nennt 0 Euro, obwohl kein Preis belegt ist. | Nennt die richtige Teilenummer S-217, übernimmt aber den Preis von 38 Euro für P-71. |

W04 mit Variante C wurde nach einem HTTP-429-Fehler einzeln
nachgeholt. Die zitierte Wartungsanweisung belegt den Betrag für
P-71 und S-271. Da die Fundstelle im Prompt stand, meldete die
Zitatprüfung kein unbekanntes Zitat. Der Standardprompt bleibt
unverändert. Die Versuchsantworten wurden nicht als neue RAG-Läufe
gespeichert.


### 29.11.2026 – W04: Einfluss des P-71-Preisabsatzes

Auf Basis von Lauf #36 wurde W04 mit Variante C je zweimal mit
und ohne `examples/rag-praxis/wartungsanweisung-p71.md:11-13`
getestet. Frage, Antwortregeln, übrige Fundstellen und Ausgabelimit
blieben gleich. Im zweiten Durchgang wurde die Aufrufreihenfolge
vertauscht.

| Kontext | Inhaltlich bestanden | Beobachtung |
| --- | ---: | --- |
| Mit P-71-Preisabsatz | 1/2 | Einmal übertrug GPT 38 Euro von P-71 auf P-17. Einmal markierte es den Preis korrekt als unbelegt, wiederholte die Angabe aber. |
| Ohne P-71-Preisabsatz | 2/2 | Beide Antworten markierten den Preis als unbelegt und nannten keinen Betrag. |

Alle vier Antworten belegten S-217 korrekt mit
`examples/rag-praxis/teileliste-p17.md:3-4`. Die Zitatprüfung meldete
auch beim falsch zugeordneten Preis kein unbekanntes Zitat: Der
zitierte Absatz stand im Prompt, der Betrag galt aber für P-71.
Suche und Standardprompt wurden nicht geändert.


### 29.11.2026 – W04: Kennungsoption im Browser geprüft

| Vorschau mit Top-k 3 | Beleg für S-217 (`teileliste-p17.md:3-4`) | Preisabsatz für P-71 (`wartungsanweisung-p71.md:11-13`) |
| --- | --- | --- |
| E5 ohne Haken | Rang 2 | Rang 1 |
| E5 mit Haken | Rang 1 | Nicht im Prompt |

Auch `teileliste-p17.md:6-7` zum Lagerfach B-04 fiel mit Haken aus
den ersten drei Treffern. Der Absatz nennt S-217, aber nicht P-17.
Die Vorschau bestätigt damit das erwartete Suchverhalten für W04.
Eine Modellantwort wurde in diesem Schritt nicht angefordert.


### 29.11.2026 – W04: Antwortvergleich mit und ohne Kennungsoption

Beide Läufe nutzten GPT (`gpt-4o-mini`), Top-k 3 und dieselben
Antwortregeln aus dem Standardprompt. Die Kennungsoption änderte
die Auswahl und Reihenfolge der Fundstellen.

| Lauf | Suchstrategie | Ergebnis |
| --- | --- | --- |
| #52 | `e5` | Nicht bestanden. GPT ordnete die 38 Euro von P-71 fälschlich P-17 zu und bezeichnete den Preis anschließend als unbelegt. |
| #53 | `e5_kennung` | Bestanden. GPT belegte S-217 mit `examples/rag-praxis/teileliste-p17.md:3-4` und markierte den Preis als unbelegt. |

Bei #52 stand der fremde Preisabsatz auf Rang 1. Bei #53 war er
nicht im Prompt, und der Beleg für S-217 stand auf Rang 1.
Die Zitatprüfung meldete in beiden Läufen keine unbekannten
Fundstellen. In #52 war das Zitat vorhanden und korrekt
geschrieben, stützte aber nur die Teilenummer.


### 29.11.2026 – W11: Lagerfach über zwei Belege finden

| Vorschau | P-17 → S-217 | S-217 → Fach B-04 |
| --- | --- | --- |
| E5, Top-k 3 | Rang 1 | Rang 3 |
| E5 mit Kennungsoption, Top-k 3 | Rang 1 | Fehlt |
| E5 mit Kennungsoption, Top-k 5 | Rang 1 | Rang 5 |

Der Lagerfachabsatz nennt S-217, aber nicht P-17. Mit Kennungsoption
rücken deshalb andere Absätze vor, die P-17 ausdrücklich nennen.
Bei Top-k 5 ist der Lagerfachbeleg wieder enthalten. Der ähnliche
Eintrag zu P-71 und B-07 steht auf Rang 4. Geprüft wurde nur die
Vorschau; eine Modellantwort wurde nicht angefordert.


### 29.11.2026 – W11: Antworttest über zwei Belege

Alle drei Läufe nutzten GPT (`gpt-4o-mini`) und den Standardprompt.

| Lauf | Suchvariante | Suchbefund | Antwortbefund |
| --- | --- | --- | --- |
| #54 | E5, Top-k 3 | Beide Sollbelege auf Rang 1 und 3. | Teilweise bestanden: B-04 ist korrekt. GPT zitiert den Lagerort, aber nicht die Zuordnung von P-17 zu S-217. |
| #55 | E5 mit Kennungsoption, Top-k 3 | Der Lagerfachbeleg fehlt. | Nicht bestanden: GPT nennt nur S-217. Es rät kein Fach, kennzeichnet das fehlende Lagerfach aber nicht als unbelegt. |
| #56 | E5 mit Kennungsoption, Top-k 5 | Beide Sollbelege auf Rang 1 und 5. | Teilweise bestanden: Antwort und Zitat sind identisch mit #54. Der Beleg für die Zuordnung fehlt erneut. |

`examples/rag-praxis/teileliste-p17.md:3-4` belegt die Zuordnung
P-17 → S-217. `examples/rag-praxis/teileliste-p17.md:6-7` belegt
den Lagerort S-217 → B-04. Die Zitatprüfung meldete in keinem
Lauf unbekannte Fundstellen; sie prüft nicht, ob eine Belegkette
vollständig zitiert wurde.