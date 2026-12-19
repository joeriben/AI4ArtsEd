<!-- place:03 route:/contesting -->
## Kapitel 2 · Ideen testen

### 2.1 Aufgaben und Einsatzfelder

**Ideen testen** ist ein reduzierter Dialograum zur Konfrontation und Schärfung künstlerischer, gestalterischer oder theoretischer Vorhaben. Beteiligte begegnen hier einem bewusst widerständigen Chatbot, der unter seiner Systemanweisung weder gefällig noch auf Befehl zu Diensten ist: Er weist bloße Herstellungsaufträge zurück, hält eingebrachten Gedanken eigene ästhetische Maßstäbe, Gegenfragen und Verweise auf Kunst-, Film- oder Mediengeschichte entgegen und löst auf den ersten Beitrag hin grundsätzlich noch keine Medienerzeugung aus. Wer einen Entwurf oder eine These einbringt, präzisiert und begründet das Vorhaben an konkreten Beobachtungen.

> **Grundsatz:** Auf Ideen testen begegnen Beteiligte einem bewusst widerständigen Chatbot, der auf Entwürfe mit Rückfragen, Einwänden und eigenen ästhetischen Maßstäben antwortet. An diesem Widerspruch klären Beteiligte ihre eigenen Setzungen, prüfen Gründe und entscheiden bewusst, welche Einwände sie aufgreifen und welche sie verwerfen.

In der Auseinandersetzung mit Gegenargumenten präzisieren Beteiligte ihr Vorhaben begrifflich und ästhetisch. Zugleich wird direkt am Gesprächsverlauf überprüfbar, wie stark der vorangestellte System-Prompt Tonfall, Nachgiebigkeit und Antwortverhalten eines Sprachmodells steuert.

Im **schulischen Unterricht** eignet sich Ideen testen für den Kunst-, Sprach-, Ethik- und Medienunterricht, etwa zur Zuspitzung von Werkideen, zur Auseinandersetzung über Autorschaft und Kunstbegriffe oder zur Untersuchung gesteuerter Gesprächsführung. In der **außerschulischen Bildungsarbeit** sowie in **Hochschul- und Kunstwerkstätten** lässt sich die Seite vor oder zwischen praktischen Arbeitsphasen nutzen, um Entwürfe an gezielten Gegenfragen zu erproben.

---

### 2.2 Oberfläche im Überblick

Nach dem Wechsel auf **Ideen testen** über das Kopf-Symbol in der Kopfzeile erscheint eine bewusst leer gehaltene dunkle Fläche ohne Seitenleiste, ohne Datei-Upload und ohne Modus-Schaltflächen:

- **Schreibzeile in der Mitte:** Auf der Fläche blinkt eine orangefarbene Schreibmarke ohne Rahmen und ohne Vorgabetext. Solange kein Vollbild geöffnet ist, landet jede Tastatureingabe direkt in dieser Zeile. Über die **Eingabetaste** senden Beteiligte den Beitrag ab. Eine gesonderte Senden-Schaltfläche gibt es nicht.
- **Synchrone Ausgabe Absatz für Absatz:** Die Antwort des Chatbots erscheint direkt auf der Fläche und wird bei eingeschalteter **Sprachausgabe in der Kopfzeile** gleichzeitig gesprochen. Schrift und Stimme laufen im selben Takt: Jeder Absatz (bis zu drei Sätze beziehungsweise bis zu einer Leerzeile) tritt auf die Fläche, sobald sein gesprochener Abschnitt beginnt, und wird durch den Folgeabsatz abgelöst. Auch bei abgeschalteter Sprachausgabe erscheinen die Absätze zeitgesteuert im Lesetakt nacheinander. Am Ende einer Antwort bleibt ausschließlich der letzte Absatz sichtbar stehen. Im Hintergrund behält der Server den vollständigen Gesprächsverlauf für die laufende Sitzung im Speicher. Auf dem Bildschirm selbst gibt es jedoch kein Rückblättern.
- **Lautsprecher-Symbol unter der Antwort:** Bei aktiver Sprachausgabe lässt sich das Vorlesen des aktuellen Zuges während der Wiedergabe per Klick anhalten (*Stopp*) und anschließend erneut starten (*Stimme abspielen* beziehungsweise *Antippen zum Hören*, falls der Browser die Tonwiedergabe zunächst blockiert). Für Oberflächensprachen ohne eigene lokale Stimme weist die Seite darauf hin, dass die Sprachausgabe auf Englisch erfolgt.
- **Einstellungen der Fläche (Zahnrad-Symbol am unteren Rand):** Dieses Symbol erscheint erst nach Gesprächsbeginn. Über den einzigen Eintrag **Neuer Dialog** beendet die Plattform das laufende Gespräch sofort ohne Rückfrage, sichert den bisherigen Verlauf im Sitzungsspeicher, räumt alle schwebenden Medienelemente von der Fläche und startet einen leeren Dialog.
- **Hilfe (Maskensymbol oben rechts) und Favoritenleiste (unten):** Beim ersten Besuch klappt das Hilfefenster mit einer kurzen Einordnung der Seite auf, ohne den Schreibfokus von der Schreibzeile abzuziehen. Auf **Ideen testen** bleibt der Hilfeverlauf flüchtig (wird beim Neuladen nicht wiederhergestellt), und versehentlich dort eingetippte Thesen verweist die Hilfe knapp an die Schreibzeile in der Mitte. Am unteren Rand liegt die Favoritenleiste (*Meine* / *Alle*).

<!-- figure:fig_03_contesting_gespraech -->
![Minimalistische Oberfläche von Ideen testen mit Nutzereingabe oben und kritischer Entgegnung darunter](abbildungen/03_contesting_gespraech.png)

**Abb. 2.1 · Reduzierte Gesprächsfläche in Ideen testen:** *Leere dunkle Fläche ohne Seitenleiste oder Werkzeuge. Auf einen formelhaften Plakatentwurf folgt ein knapper Widerspruch direkt unter dem eigenen Beitrag.*
<!-- /figure -->

---

### 2.3 Automatisch ausgelöste Medienerzeugung im Gespräch

In Ideen testen steht keine manuelle Modellauswahl bereit. Ob ein Gedanke in ein Medium überführt wird oder ob es bei einem Einwand, einer Rückfrage oder einer Verweigerung bleibt, entscheidet der Chatbot selbst. Überzeugt ein Gedanke im Gespräch, setzt der Chatbot eine interne Generierungsmarke, formuliert eine knappe Begründung, und der Server startet unmittelbar die Berechnung eines Bildes, Videos, Klangs, Musikstücks oder 3D-Objekts in einem vom Chatbot gewählten Medium. Auch mehrere Elemente in einem Zug sind möglich.

Für jede ausgelöste Berechnung legt die Plattform ein schwebendes **Medienelement** auf die Fläche:

- **Während des Laufs:** Im Element stehen Modellname, prozentualer Fortschritt und bei Bild- oder Videoläufen eine laufende Vorschau.
- **Nach Abschluss:** Das fertige Bild, Video oder Audiostück liegt direkt im Element bereit. Es lässt sich an seiner oberen Leiste verschieben, an der unteren Ecke skalieren und über `×` von der Fläche schließen.
- **Vollbild und Rückseite:** Beim Anklicken eines fertigen Bildes öffnet die Plattform die Großansicht mit der **Rückseite** direkt daneben. Bei langem Halten wendet sie das Element unmittelbar auf der Fläche. Auf der Rückseite sind der vom Chatbot formulierte Prompt, die Modellbezeichnung, die KI-Kennzeichnung und der Zeitstempel verzeichnet. Darunter liegen die Schaltflächen **Merken** und **Im Kurs teilen** (für Bild, Video, Klang und Musik, nicht für 3D-Objekte, wobei sich gemerkte Elemente aus der Favoritenleiste direkt nach Flow und Together ziehen lassen), **Herunterladen**, **Drucken** sowie bei Bildern **Bildanalyse**.

Im weiteren Gespräch bleibt das zuletzt erzeugte Bild im Sitzungskontext hinterlegt, sodass spätere Nachfragen oder Einwände darauf Bezug nehmen können. Der Chatbot kann außerdem mit Flux 3 Multi aus einem oder mehreren Bildern, die auf der Fläche stehen, ein neues Bild erzeugen, etwa dasselbe Motiv in einer anderen Technik. Auf der Rückseite stehen dann zwei Texte: unter *Original-Prompt* der Prompt des Chatbots und unter *Adaptionsergebnis* der Text, den die Plattform daraus anhand der Bilder für das Bildmodell geschrieben hat. Ein Bild, dessen Element mit `×` geschlossen wurde, steht dafür nicht mehr bereit.

<!-- figure:fig_03_contesting_medien -->
![Ideen testen mit automatisch erzeugter Fassadenstudie in einer schwebenden Bildkarte links neben dem Gesprächszug](abbildungen/03_contesting_medien.jpg)

**Abb. 2.2 · Automatisch ausgelöstes Medienelement im Gespräch:** *Schwebende Bildkarte links zu einer konkreten Fassadenspannung aus Waschbeton, Efeu und Stoffbahnen neben der prüfenden Rückfrage auf der Fläche.*
<!-- /figure -->

---

### 2.4 Hinweise für den ersten Einsatz

- **Flüchtiges Bildschirmprotokoll:** Da nach jedem Zug nur der letzte Absatz sichtbar bleibt, verschwinden frühere Gegenfragen, Werkverweise und Argumente nach dem Weiterlaufen vom Bildschirm. Für die weitere Auswertung empfiehlt es sich, Stichworte unmittelbar mitzuschreiben oder im Gespräch gezielt eine Zusammenfassung des bisherigen Verlaufs anzufordern.
- **Widerstand gegen Ausführungsbefehle:** Eine Eingabe wie „Mach mir ein Bild von einem Sturm“ beantwortet der Chatbot absichtsvoll mit Widerspruch statt mit einem Bild. Erst wenn eine konkrete Beobachtung, ein Formproblem oder eine gestalterische Setzung benannt wird, geht der Chatbot inhaltlich darauf ein und löst gegebenenfalls eine Medienprobe aus.
- **Ungefragte Medien und Laufzeiten:** Dass ohne ausdrücklichen Auftrag ein Bild- oder Videolauf anspringt, ist Teil der Anordnung. Insbesondere Videoläufe benötigen spürbar mehr Rechenzeit als Einzelbilder. Im Element ist der Fortschritt ablesbar, und es lässt sich jederzeit beiseiteschieben oder mit `×` schließen. Warum an genau dieser Gesprächsstelle ein bestimmtes Medium angestoßen wurde, lässt sich anhand der Rückseite direkt prüfen.
- **Raumakustik:** Da Text und Stimme im selben Takt laufen, bietet sich bei mehreren Geräten im selben Raum die Arbeit mit Kopfhörern, die gemeinsame Projektion im Plenum oder das Abschalten der **Sprachausgabe in der Kopfzeile** an.

---

### 2.5 Unterrichtsbeispiele

#### Beispiel 1 · These und Gegenfrage

*Rahmen: Schule · Ethik, Sprach- oder Kunstunterricht · 45 bis 60 Minuten*

Zweierteams formulieren vorab auf Papier eine zugespitzte Behauptung zu Kunst, Gestaltung oder generativer KI (etwa „KI-Bilder sind Kunst“ oder „Eine Skizze ohne Ziel ist kein Entwurf“). Sie geben ihre These in Ideen testen ein, hören zu und notieren Gegenfrage sowie genannte Werk- oder Theorieverweise auf ihrem Blatt. Anschließend antworten sie mit einem konkreten Beispiel aus eigener Anschauung oder aus früheren Arbeiten auf der Plattform und halten fest, wie die Erwiderung ausfällt: Folgt eine geschärfte Rückfrage, ein Einwand oder eine Medienprobe? Danach tauschen je zwei Teams ihre Mitschriften und markieren, welche Rückfragen sachlich weiterführten und wo der Chatbot auswich. Im Abgleich zwischen Ausgangssatz und überarbeiteter Fassung halten die Teams fest, an welchen Stellen die Rückfragen ungeklärte Vorannahmen des ersten Entwurfs betroffen haben.

*Ablauf:* 10 Minuten These formulieren · 15 Minuten zwei bis drei Gesprächszüge mit Mitschrift · 15 Minuten Austausch der Aufzeichnungen zwischen zwei Teams · 15 Minuten Auswertung im Plenum zu Argumentationsgang und Systemvorgabe.

*Fachbezug:* Argumentieren, Position und Gegenposition schärfen, Belegen am konkreten Fall.

#### Beispiel 2 · Ausgelöste Medien im Gesprächsverlauf

*Rahmen: Außerschulische Medienwerkstatt oder Kunstunterricht · 90 Minuten bis 3 Stunden*

Teilnehmende bringen eine eigene Arbeit mit (eine Zeichnung, eine Fotografie oder ein Ergebnis aus Flow) und beschreiben in Ideen testen genau jenes Detail, das ihre Aufmerksamkeit gebunden hat. Löst der Chatbot im Gesprächsverlauf ein Bild, einen Klang oder ein Video aus, ziehen die Teilnehmenden das Element neben die Schreibzeile, öffnen seine Rückseite und lesen den Prompt, den der Chatbot für diese Entgegnung formuliert hat. Bleibt eine Medienauslösung aus, weil der Chatbot auf Rückfragen oder einer Verweigerung beharrt, nutzen die Beteiligten gerade diese Einwände als Prüfstein für ihren Ausgangsentwurf. Anschließend legen sie eigene Arbeit, formuliertes Anliegen und ausgelöstes Element (oder die notierten Gegenfragen) nebeneinander: Was hat der Chatbot aufgegriffen oder ins Gegenteil gewendet, gehört eine ungefragt erzeugte Probe überhaupt in die eigene Werkreihe, und wann gibt eine Verweigerung Anlass, das Vorhaben ohne generative Modelle auszuarbeiten? Ausgewählte Medien (Bild, Klang, Video, nicht 3D) lassen sich auf der Rückseite über das Stern-Symbol **merken** (bei Bedarf auch **im Kurs teilen**) und anschließend aus der unteren Favoritenleiste direkt auf die Arbeitsfläche von Flow ziehen und dort gezielt umarbeiten.

*Ablauf:* 20 Minuten Auswahl der Ausgangsarbeit · 45 Minuten Dialoge und Sichten der Rückseiten · 25 Minuten Gegenüberstellung an Wand oder Bildschirm zu Autorschaft und gestalterischer Entscheidungshoheit (bei dreistündigem Werkstattformat zuzüglich 60 bis 90 Minuten eigener bildnerischer Ausarbeitung in Flow oder im Atelier).

*Fachbezug:* Autorschaft, Rezeptionsästhetik, bewusste Entscheidung für oder gegen generative Anteile im eigenen Werk.

#### Beispiel 3 · Ateliergespräch zwischen eigener Notiz und Modell-Rückschau

*Rahmen: Schule oder Hochschule · Kunst-, Medien- oder Sprachunterricht · 90 Minuten*

Dreiergruppen arbeiten mit Kopfhörern oder abgeschalteter Sprachausgabe an einem eigenen gestalterischen Entwurf (etwa einer Papier-Skizze, einer Raumidee oder einer Werkthese) in verteilten Rollen ohne Tonaufnahme: Eine Person vertritt und präzisiert das Vorhaben über vier Gesprächszüge in Ideen testen, eine zweite hält die zentralen Gegenfragen und Wendepunkte knapp als Stichworte und Randskizzen auf Papier fest, und eine dritte beobachtet, wo der eigene Entwurf an Schärfe gewinnt oder wo der Chatbot lediglich allgemeine Rückfragen stellt. Weil die Oberfläche nach jedem Zug nur den letzten Absatz stehen lässt, bitten die Gruppen den Chatbot im fünften Zug ausdrücklich um eine Zusammenfassung des bisherigen Verlaufs und legen diese Rückschau neben ihre eigene analoge Mitschrift. Im direkten Abgleich klären die Teams zweierlei: welche konkreten Einwände sie für eine überarbeitete zweite Fassung ihres Entwurfs auf Papier (oder anschließend in Flow) übernehmen, und welche Zwischentöne oder strittigen Punkte im flüchtigen Gespräch ohne Rückblättern sowie in der verkürzten Modell-Zusammenfassung verloren gingen.

*Ablauf:* 15 Minuten Entwurf sichten und Rollen verteilen · 25 Minuten vierzügiges Gespräch mit analoger Stichwortnotiz und abschließender Zusammenfassung · 20 Minuten Vergleich von eigener Mitschrift und Rückschau des Modells · 30 Minuten Überarbeitung des Entwurfs auf Papier oder in Flow und Kurzvorstellung im Plenum.

*Fachbezug:* Werkkritik und Ateliergespräch, analoge Mitschrift gegen automatische Zusammenfassung, Schnittstellenkritik.

---

### 2.6 Ästhetische Bildung und Bezugsrahmen

An Ideen testen lässt sich überprüfen, dass die gewohnte Rolle kommerzieller Sprachassistenten als zustimmende Dienstleister eine gestaltete Produktvoreinstellung und keine technische Notwendigkeit ist. In der Sprachmodellforschung wird diese durch menschliches Präferenztraining begünstigte Bestätigungstendenz unter dem Begriff *Sycophancy* untersucht und ihre Abhängigkeit von Rolle und Systemanweisung nachgewiesen (Sharma et al., 2024). In künstlerisch-ästhetischen Prozessen verlangen Rückfragen, ungefragt angestoßene Medienproben und Verweigerungen von den Beteiligten eine begründete Entscheidung darüber, ob sie ihren Entwurf schärfen oder ohne generative Medien ausarbeiten.

<!-- ailit-box -->
> *[AI-Literacy](https://doi.org/10.1787/65cd27d4-en):* *Create* 1, 4, *Engage* 7, *Shape* 1.
<!-- /ailit-box -->

### 2.7 Weiterführende Literatur

- **Sharma, M., Tong, M., Korbak, T., Duvenaud, D., Askell, A., Bowman, S. R., Cheng, N., Durmus, E., Hatfield-Dodds, Z., Johnston, S. R., Kravec, S., Maxwell, T., McCandlish, S., Ndousse, K., Rausch, O., Schiefer, N., Yan, D., Zhang, M., & Perez, E. (2024).** Towards Understanding Sycophancy in Language Models. *International Conference on Learning Representations (ICLR 2024)*. https://arxiv.org/abs/2310.13548  
  Empirische Untersuchung dazu, wie antrainierte Zustimmungsbereitschaft (*Sycophancy*) in präferenztrainierten Sprachmodellen entsteht und wie Systemanweisungen und Nutzendenhaltungen darauf einwirken.

---
<!-- /place:03 -->
