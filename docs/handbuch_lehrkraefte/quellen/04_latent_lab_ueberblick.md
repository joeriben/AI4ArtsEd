## Kapitel 4 · Latent Lab

<!-- place:05 route:/latent-lab/overview -->
### 4.1 Aufbau des Latent Lab und Seite „Überblick“

Im **Latent Lab** stehen eine interaktive Überblick-Karte und spezialisierte Vergleichs-, Mess- und Untersuchungsinstrumente bereit. Jedes Instrument ist auf genau eine technische Stufe, Modellvariable oder Datenprägung zugeschnitten, die sich unter kontrollierten Bedingungen vergleichend untersuchen lässt. Konkrete Fragestellungen der aktuellen Modellforschung stehen damit als direkt bedienbare Versuchsanordnungen bereit, ohne Programmierkenntnisse oder mathematisches Spezialwissen vorauszusetzen.

> **Grundsatz:** Das Latent Lab dient der kontrollierten experimentellen Untersuchung. Über feste Versuchsanordnungen, gezielt veränderbare Einzelparameter und das direkte Nebeneinander der Ausgaben wird prüfbar, nach welchen Rechenschritten Modelle Ergebnisse berechnen, wo strukturelle Grenzen liegen und welche Muster aus Trainingskorpora wirksam werden.

In der Praxis bewährt sich das Latent Lab besonders für gezielte Vertiefungen aus Flow oder Together heraus: Fällt in Flow eine unerwartete Bildverschiebung, eine stereotype Darstellung, eine ungewohnte Klangübersetzung oder die Wirkung eines Stil-Adapters auf, lässt sich genau dieses Phänomen im passenden Instrument des Latent Lab isoliert untersuchen. Umgekehrt führen gezielte Wege zurück in die gestalterische Weiterarbeit: Ergebnisse der Bild- und Klanginstrumente mit Favoriten-Stern (auf den Kartenrückseiten der Bildraster einschließlich *Prompt Interception Lab* und *LoRA Explorer* sowie in der Leiste **Läufe** bei den Einzelinstrumenten des *Diffusion Lab* sowie bei *Latent Audio Synth*, *MMAudio* und *ImageBind Guidance*) lassen sich über das Stern-Symbol (**Merken**) als persönlicher Zwischenspeicher in der unteren Favoritenleiste ablegen, ohne sie im Kurs teilen zu müssen, und von dort per Ziehen samt Prompt direkt auf die Arbeitsflächen von Flow und Together übernehmen. Optional gibt **Im Kurs teilen** ausgewählte Fundstücke für alle Plätze des Kurses frei. In Flow unter *Du bestimmst!* gespeicherte eigene Prompt-Interceptions stehen im *Prompt Interception Lab* für Serienvergleiche zur Verfügung, und innerhalb eines aktiven Kurses unter *LoRA Training* trainierte Stil-Adapter stehen allen Plätzen dieses Kurses in Flow bereit. Reine Text-, Sprach-, Datenschutz- und Messinstrumente sowie die beiden Audio-Ausnahmen *Stimmen-Vergleich* und *Re-enactment* (ebenso *System Prompts*, *Tokenizer*, *Bias Research 1 und 2* und *Representation Engineering*) sind dagegen bewusst geschlossene Analyseanordnungen ohne Favoriten-Stern.

#### Gemeinsame Bedienung im Latent Lab

Über das Labor-Symbol in der Kopfzeile öffnet sich das Latent Lab mit einer linken Navigationsleiste. Ganz oben liegt die Seite **Überblick**. Darunter sind die Instrumente in aufklappbare thematische Gruppen gegliedert:

1. **Cultural Knowledge & Stereotypes** (Abschnitt 4.2)
2. **Diffusion Lab** (Abschnitt 4.3)
3. **Transformers Lab** (Abschnitt 4.4)
4. **Crossmodal Lab** (Abschnitt 4.5)
5. **Prompt Interception Lab** (Abschnitt 4.6)
6. **LoRA Training** (Abschnitt 4.7)

Die einzelnen Seiten folgen weitgehend einer zweispaltigen Grundgliederung: Links stehen Eingabefelder, Modellwahl und Einstellungen (über einen schmalen Pfeil am Spaltenrand einklappbar), rechts erscheint das Vergleichsraster, das spielbare Klangwerkzeug, die Bildwand oder das Messdiagramm. Oben in der Mitte der Leiste liegt bei fast allen Instrumenten der runde Startknopf: Im Ruhezustand zeigt er ein Start-Dreieck, während eines Laufs wechselt er an derselben Stelle in einen sich drehenden Ladekreis mit zentriertem Stopp-Quadrat (bei nummerierten Start-Dreiecken wechselt die Ziffer beim Überfahren, bei Tastaturfokus oder auf Touch-Geräten zum Stopp-Quadrat) samt laufender Schritt- oder Bildzählung (etwa *Schritt 12 / 25* oder *Bild 2 / 6*). Ein erneuter Klick auf den laufenden Ladekreis bricht den Lauf ab und beendet laufende Berechnungen auch auf der Grafikkarte. Sobald bei Bildläufen das Entrauschen abgeschlossen ist, erscheint kurz *Warte auf Übertragung*. Bis zu fünf Läufe je angemeldetem Gerät können parallel aktiv sein. Ein Teil der Promptfelder trägt zusätzlich ein kleines Perspektiven-Symbol, über das bei Bedarf eine Prompt-Interception aus dem Katalog der Plattform vorgeschaltet werden kann. Für unverfälschte Modell- und Sprachvergleiche bleibt dieses Feld außerhalb des *Prompt Interception Lab* im Regelfall unberührt. In ausgewählten Einzelinstrumenten (im *Diffusion Lab* ohne die Drei-Achsen-Matrix *Encoder Fusion Workbench* sowie in *Latent Audio Synth*, *MMAudio* und *ImageBind Guidance*) sammelt die Plattform sämtliche Durchläufe der laufenden Sitzung in einer ausklappbaren Leiste **Läufe** am unteren Rand. Von dieser sitzungsgebundenen Verlaufsleiste zu unterscheiden ist die plattformweite **Favoritenleiste** direkt darunter: Erst über den **Favoriten-Stern** (*Merken*) in **Läufe** oder direkt auf den Kacheln der Rasterinstrumente (einschließlich *Mean Images*, *Encoder Fusion Workbench*, *Prompt Interception Lab* und *LoRA Explorer*) gelangen ausgewählte Ergebnisse dauerhaft in die Favoritenleiste und lassen sich von dort auf die Arbeitsflächen von Flow und Together ziehen. Auf zahlreichen Vergleichsseiten tritt zudem am Maskensymbol der Hilfe oben rechts nach dem ersten Lauf die Schaltfläche **Interpretationshilfe** für eine kontextbezogene Deutungshilfe hinzu. Über dasselbe Maskensymbol sind auf jeder Seite Kurzbeschreibung und Forschungsregal zugänglich.

<!-- figure:fig_05_detail_latent_lab_bedienelemente -->
![Vierteilige Nahaufnahme im Latent Lab mit aktiver Instrumentleiste oben, Promptfeld und Fahne Interpretationshilfe unten links sowie Schublade Läufe unten rechts](abbildungen/05_detail_latent_lab_bedienelemente.png)

**Abb. 4.1 · Detail · Wiederkehrende Bedienelemente im Latent Lab:** *Vier wiederkehrende Steuerungselemente der Latent-Lab-Instrumente: oben die Instrumentleiste während eines aktiven Laufs mit Seitenleisten-Schalter, Instrumententitel („Modell-Vergleich“), aktivem Ladekreis und Fortschrittszählung („Bild 0 / 3“). Unten links liegt das einheitliche Promptfeld mit den kleinen Symbolen in der oberen rechten Ecke (Kopieren, Einfügen, gelbes Perspektiven-Symbol, Übersetzungsflagge, Leeren) über der nach abgeschlossenen Läufen am blauen Maskensymbol eingeblendeten Fahne „Interpretationshilfe“. Unten rechts steht die ausklappbare Schublade „Läufe“ mit abgeschlossenen Sitzungsergebnissen.*
<!-- /figure -->

Zu jedem Instrument steht direkt am jeweiligen Eintrag ein eigenes Unterrichtsbeispiel bereit. Einzig die beiden methodisch zusammengehörigen Prüfinstrumente *Bias Research 1* und *Bias Research 2* werden in einem gemeinsamen Beispiel gegenübergestellt. Wo sich aus einem Instrument heraus ein Übergang in andere Arbeitsbereiche der Plattform anbietet (etwa nach *Flow*, *Together* oder *Ideen testen*), ist dieser Weg direkt am Beispiel vermerkt.

#### Seite „Überblick“

Vor dem ersten Experiment sind auf der Seite **Überblick** drei Modellarchitekturen als grafische Überblickskarte in drei parallelen Spalten ohne langen Fließtext dargestellt:

1. **Diffusion** (Untertitel auf der Oberfläche: „Verändere wie Bilder & Medien bei einer KI entstehen!“): vier Stationen von oben nach unten, nämlich **Prompt** (Übersetzung und Medienanpassung), **Embedding-Prozess** (Zerlegung in Token und Umrechnung in Zahlenvektoren durch vorgelagerte Text-Encoder), **Denoiser und Scheduler** (schrittweises Entrauschen im latenten Raum nach festem Schrittplan) und **VAE** (Rückübersetzung der latenten Darstellung in Bild, Klang, Video oder 3D-Objekt).
2. **Transformer** (Untertitel auf der Oberfläche: „Erforsche wie Text-KIs funktionieren und ob sie Vorurteile weitergeben!“): vier Stationen von oben nach unten, nämlich **Prompt** (eigene Eingabe, unsichtbarer System-Prompt des Anbieters und vorgeschaltete Prüfung), **Tokenisierung und Embedding** (Zerlegung in Wortstücke mit Sprachvergleich über alle elf Plattformsprachen am Modell *Qwen3-4B* samt echten gemessenen Zahlenreihen), **Attention** (schrittweise Neuberechnung der Wortbedeutung aus dem Satzzusammenhang über 36 Schichten, veranschaulicht am doppeldeutigen Wort „Bank“) und **Sampling** (Wahrscheinlichkeitsverteilung über alle 151.669 Token des Wortschatzes und Einfluss der Einstellung *Temperatur*, mit dem Hinweis: „Wahrscheinlich heißt: Es passt zu allem davor. Es heißt nicht: Es stimmt.“).
3. **Crossmodale Wege** (Untertitel auf der Oberfläche: „Ketten aus mehreren KIs“): drei unabhängige Stationen für Übergänge zwischen Medien, nämlich **Bild zu Text**, **Bild zu Klang** und **Klang zu Text zu Klang** (fünf Schritte von *Analyse* über *Spracherkennung*, *Sprachsynthese* und *Schrift* bis zu *Klang* über vier Klanggeneratoren).

<!-- figure:fig_05_ueberblick_karte -->
![Dreispaltige Überblick-Karte des Latent Lab mit interaktiven Kacheln und linker Navigationsleiste](abbildungen/05_ueberblick_karte.png)

**Abb. 4.2 · Seite „Überblick“:** *Dreispaltige Überblickskarte („Überblick“) zu Diffusion, Transformern und Crossmodalen Wegen samt der Kachel „Modellwahl & Prägungen“ neben den sechs Instrumentengruppen in der linken Navigationsleiste.*
<!-- /figure -->

Unterhalb der drei crossmodalen Stationen steht in der rechten Spalte im gestrichelten Rahmen **Modellfamilien & Prägungen** die Kachel **Modellwahl & Prägungen**: Sie bündelt die Vergleichsinstrumente für Bild-, Seh-, Stimmen-, Dialog- und Schreibmodelle (einschließlich *Modell-Vergleich* im *Transformers Lab* sowie *Sprachmodell-Vergleich*, *Wirkungsvergleich* und *Ästhetische Pole* im *Prompt Interception Lab*), sodass alle Instrumente des Latent Lab über die Überblickskarte verknüpft sind.

Beim Anklicken einer Kachel öffnet die Plattform das zugehörige Schaubild im Detail. Über **Schließen** kehren Nutzende zur Gesamtansicht zurück. Auf den Zeichnungen sitzen kleine Markierungspunkte genau an den Stellen, auf die sich einzelne Instrumente des Latent Lab beziehen. Ruht der Mauszeiger auf einer Kachel oder einem Punkt, hebt die Plattform die zugehörigen Instrumente links in der Navigationsleiste farblich hervor (beim Verlassen der Kachel erlischt die Hervorhebung). Innerhalb einer geöffneten Detailansicht wechselt die Plattform beim Anklicken eines Markierungspunkts direkt in das zugeordnete Instrument, wenn genau eines hinterlegt ist. Sind mehrere Instrumente zugeordnet, klappt sie die linke Navigationsleiste an der passenden Gruppe auf.

<!-- figure:fig_05_ueberblick_station_embedding -->
![Geöffnetes Stationsdetail Embedding-Prozess mit Token-Vektoren und grüner Hervorhebung in der Seitenleiste](abbildungen/05_ueberblick_station_embedding.png)

**Abb. 4.3 · Geöffnetes Stationsdetail „Embedding-Prozess“:** *Zerlegung des Beispielsatzes über CLIP-L, CLIP-G und T5 in Token- und Satzvektoren bei gleichzeitiger grüner Hervorhebung der fünf zugeordneten Instrumente in der Seitenleiste.*
<!-- /figure -->

#### Einstiegsbeispiel · Orientierung auf der Überblick-Karte

*Rahmen: Schule oder Bildungsarbeit · Kunst-, Informatik- oder Medienunterricht · 20 bis 30 Minuten (als direkter Einstieg vor einem Einzelinstrument)*

Ausgehend von einem konkreten Ausgangssatz oder einem bereits in **Flow** erzeugten Bild öffnen Zweierteams die Seite **Überblick** als kompakte Orientierung unmittelbar vor ihrem ersten Experiment. Gemeinsam am Projektor verfolgt die Gruppe zunächst an den Kacheln der Überblickskarte, welche Stationen genau dieser Beispielsatz in der Spalte *Diffusion* oder *Transformer* durchläuft und wie das Ruhen auf einer Kachel oder einem Markierungspunkt die zugehörigen Instrumente links in der Navigationsleiste hervorhebt. Anschließend klappt jedes Zweierteam genau eine Station auf, formuliert in zwei eigenen Sätzen ohne Vermenschlichung, welcher Rechenschritt dort am Beispielsatz ansetzt, notiert eine eigene Untersuchungsfrage und wechselt per Klick auf den zugehörigen Markierungspunkt unmittelbar in das ausgewählte Instrument für den ersten praktischen Versuch. *Ablauf:* 5 Minuten Beispielsatz gemeinsam an den Kacheln der Überblickskarte verfolgen · 15 Minuten eine Station aufklappen, zwei Sätze ohne Vermenschlichung und eine Untersuchungsfrage notieren · 5 bis 10 Minuten per Markierungspunkt direkt in das gewählte Instrument wechseln. *Typischer Stolperstein:* Die Hervorhebung links in der Navigationsleiste wird auf breiten Bildschirmen leicht übersehen. Der kurze gemeinsame Blick am Projektor klärt das Zusammenspiel von Karte und Seitenleiste vorab.

---
<!-- /place:05 -->
