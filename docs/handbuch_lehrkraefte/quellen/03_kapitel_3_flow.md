<!-- place:01 route:/x2x-flow -->
## Kapitel 3 · Flow

### 3.1 Aufgaben und Einsatzfelder

Flow ist das offene multimodale Atelier der Plattform. Auf einer frei verschieb- und zoombaren Arbeitsfläche liegen eigene Texte, Fotografien, Handskizzen, PDF-Dokumente, Klänge, Videos, 3D-Objekte, Code-Elemente und frühere Ergebnisse räumlich nebeneinander. Materialien lassen sich frei kombinieren, unter wechselnden Prompt-Interceptions und Modellen weiterführen und nach eigenen Kriterien zu Werkserien ordnen.

Im **schulischen Unterricht** eignet sich Flow sowohl für kurze Einzelvorhaben als auch für mehrwöchige Werkreihen im Kunstunterricht, das Entwickeln und Überarbeiten eigener Prompt-Interceptions als präzise Sprach- und Haltungsregeln im Sprachunterricht sowie das vergleichende Gegenlesen von Bilddeutungen in Ethik, Politik und Gesellschaftslehre. In der **außerschulischen Bildungsarbeit** sowie in **Hochschul- und Kunstwerkstätten** dient die Fläche eintägigen oder mehrtägigen Atelier- und Staffelformaten über Mediengrenzen hinweg. Als Zugangsvoraussetzung genügt die reguläre Anmeldung. Einzig für Arbeiten mit selbst trainierten Stil-Adaptern wird vorab unter *LoRA Training* (Abschnitt 4.7) ein Adapter erstellt.

Gestalterisch bleibt auf Flow der gesamte Arbeitsgang auf einer Fläche sichtbar und veränderbar: Welche Materialien in einen Lauf eingehen, wird räumlich am vorhandenen Bestand entschieden. Die sprachlichen Zwischenstufen jeder Prompt-Interception landen als direkt bearbeitbare Textelemente auf der Arbeitsfläche, und unerwartete Brüche, Reibungen oder Modellabweichungen lassen sich als produktive Ausgangspunkte der weiteren Gestaltung aufgreifen (Peña & James, 2016).

### 3.2 Arbeitsfläche und Regel der Aktivzone

Auf Flow steht über der unbegrenzt verschieb- und zoombaren **Arbeitsfläche** eine schmale obere Funktionsleiste.

In der **oberen Leiste** liegen drei miteinander verbundene Stationen nebeneinander:

1. **Medien- und Modellwahl (links):** Sechs Symbole stehen für Bild, Video, Klang, 3D, Code und Text. Darunter steht der Name des für den nächsten Lauf aktiven Modells.
2. **Start und Laufanzeige (Mitte):** Im Ruhezustand zeigt das Startfeld ein Dreieck zum Auslösen des Laufs. Während eines Laufs wechselt es an derselben Stelle in einen sich drehenden Ladekreis und klappt zum Laufband mit Warteschlangenposition, aktiven Stationen, Modellnamen und Fortschritt auf. Einen begonnenen Lauf führt der Server im Hintergrund fort, wenn die Seite gewechselt wird. Auf derselben Flow-Fläche startet der nächste Lauf nach Abschluss des laufenden.
3. **Ausgabe (rechts):** Hier erscheinen während eines Bildlaufs fortlaufende Zwischenvorschauen und am Ende das fertige Ergebnis. Zugleich legt die Plattform jedes Ergebnis als eigenes nummeriertes Element auf der Arbeitsfläche ab.

<!-- figure:fig_01_detail_flow_obere_leiste -->
![Nahaufnahme der dreiteiligen oberen Funktionsleiste von Flow mit Medienwahl, Startfeld und Ausgabefeld](abbildungen/01_detail_flow_obere_leiste.png)

**Abb. 3.1 · Detail · Obere Funktionsleiste in Flow:** *Die drei verbundenen Stationen der oberen Leiste in Flow: links die sechs Mediensymbole mit aktivem Modellnamen darunter, in der Mitte das Start- und Lauffeld, rechts das Ausgabefeld mit der fertig berechneten Vorschau.*
<!-- /figure -->

Auf der **Arbeitsfläche** selbst grenzt die runde **Aktivzone** mit Griffpunkten zum Verschieben (oben) und Skalieren (rechts) den Einzugsbereich des nächsten Laufs ab. Ausnahmslos gilt:

> **Nur was innerhalb der Aktivzone liegt, geht in den nächsten Lauf ein.**  
> **Ist die Aktivzone leer, startet kein Lauf.**

Alles außerhalb der Aktivzone bleibt unberührt auf der Fläche liegen und dient als Archiv, Vergleichsfeld oder Ablage verworfener Versuche. Beim Öffnen einer frischen Arbeitsfläche liegt bereits ein leeres Textelement bereit, zunächst außerhalb der Aktivzone. Erst wenn ein beschriebenes oder hochgeladenes Element an seiner Kopfleiste in die Aktivzone gezogen wird, gibt die Plattform das Startfeld frei.

<!-- figure:fig_01_flow_aktivkreis -->
![Flow-Arbeitsfläche mit Prompt-Karte in der Aktivzone, zweiter Karte in der äußeren Ablage und erzeugtem Gewächshausbild](abbildungen/01_flow_aktivkreis.jpg)

**Abb. 3.2 · Flow mit Aktivzone und Ablage:** *Prompt-Karte zum Gewächshaus innerhalb der Aktivzone und zugehöriges Ergebnisbild `#1` rechts darunter. Die zweite Karte oben rechts liegt außerhalb der Aktivzone in der Ablage und bleibt unberücksichtigt.*
<!-- /figure -->

### 3.3 Ausgangsmaterial, Ablage und Elementansichten

Über das frei verschiebbare **grüne Plus-Symbol** lassen sich vier Arten von Ausgangsmaterial auf der Arbeitsfläche anlegen:

- **Text:** Über diesen Eintrag legt die Plattform ein frei editierbares Textfeld für Prompts, Notizen oder Entwürfe an.
- **Bild:** Hierüber öffnet die Plattform den Dateidialog für eigene Fotografien oder Bilddateien vom Gerät (hochgeladene Bilder durchlaufen beim Einbringen die Sicherheitsprüfung). Dateien lassen sich ebenso direkt aus dem Dateimanager auf die Arbeitsfläche ziehen.
- **Skizze:** Hierüber öffnet sich ein Zeichenfeld mit Stift, Radierer, drei Strichstärken sowie Rückgängigmachen und Leeren. Nach dem Bestätigen legt die Plattform die Handzeichnung als Bildelement auf die Fläche.
- **Dokument:** Beim Hochladen einer PDF-Datei bereitet der Server daraus eine strukturierte Zusammenfassung mit Gesamtprofil, Einzelabschnitten und Glossar auf. Während der Verarbeitung blendet die Plattform auf der Dokumentkarte den laufenden Teilschritt samt Ladekreis und Sekundenanzeige ein. Liegt das Dokument-Element in der Aktivzone, geht sein Profil hinter dem geschriebenen Text in den Lauf ein. Einzelne Abschnitte lassen sich per Klick als eigene Textelemente auf die Arbeitsfläche herausziehen. Solange die Aufbereitung eines in der Aktivzone liegenden Dokuments andauert, bleibt der Start gesperrt.

Jedes **Ergebnis** eines Laufs legt die Plattform nummeriert auf der Arbeitsfläche ab, sodass es unmittelbar für weitere Läufe bereitsteht. Klänge, Videos und 3D-Objekte lassen sich zusätzlich direkt aus dem Ausgabefeld oben rechts an eine gewünschte Stelle ziehen. Sämtliche Elemente werden an ihrer Kopfleiste verschoben, an der unteren Ecke skaliert oder über das Schließen-Kreuz entfernt. Durch Ziehen im freien Hintergrund verschieben Nutzende die Fläche und steuern über die Tasten `+`, `−` und `1:1` sowie das Mausrad den Zoom.

Für angemeldete Plätze und Konten speichert der Server die Arbeitsfläche laufend automatisch und stellt Karten samt Position, Größe, Text, hochgeladenen Bildern und Dokumentkarten *(solange deren Zusammenfassung vorliegt)*, Prompt-Interceptions, Bild-Adapter sowie Lage und Größe der Aktivzone nach dem Neuladen, auf einem anderen Gerät unter demselben Code oder Konto und an späteren Tagen wieder her. Kursleitungen verfügen über je eine eigene Arbeitsfläche pro Kurs und unter *Eigene Nutzung*. Beim Kurswechsel in der Kopfzeile zeigt die Plattform unmittelbar die Fläche des gewählten Kurses. Beim Löschen eines Kurses oder Kontos sowie unter der 24-Stunden-Aufbewahrung entfernt der Server auch gespeicherte Arbeitsflächen. Auf den Stufen *Kinder* und *Jugendliche* gibt der Server keine auf einer offeneren Sicherheitsstufe gespeicherte Fläche aus. Einzelne Ergebnisse, die bereichsübergreifend weitergeführt oder unabhängig von der 24-Stunden-Frist erhalten bleiben sollen, sichern Nutzende über den Stern (*Merken*) auf der Elementrückseite unter **Meine** in der **Favoritenleiste** (und geben sie bei Bedarf über **Im Kurs teilen** unter **Alle** für den Kurs frei). Beim Herausziehen kehren sie samt allen gespeicherten Textstufen (*Original-Prompt*, *Prompt-Interception*, *Adaption* und endgültigem *Prompt*) auf die Fläche zurück. Über das Zahnrad „Einstellungen der Fläche“ lässt sich die Arbeitsfläche nach einer Bestätigung leeren. Material, Prompt-Interceptions und Adapter verschwinden damit auch aus dem gespeicherten Stand, während die letzte Ausgabe oben rechts stehen bleibt.

#### Vorderseite, Rückseite und Hinweissymbole

Beim kurzen Anklicken öffnet die Plattform ein Bild, ein 3D-Objekt (frei drehbar) oder ein Code-Ergebnis (les- und bearbeitbar) in voller Größe. Bei Klang- und Video-Elementen steuert ein einfacher Klick die Wiedergabe und ein Doppelklick öffnet die Großansicht. Unter Ton-Elementen steht bereits auf der Vorderseite der Anfang des Prompts.

Bei **langem Halten** (knapp eine halbe Sekunde) wendet die Plattform ein erzeugtes Element auf seine **Rückseite** *(auf der Oberfläche „Karte umdrehen“)*. Erneutes langes Halten dreht es zurück, sodass sich Text auf der Rückseite markieren lässt, ohne die Ansicht ungewollt zu schließen. Auf der Rückseite dokumentiert die Plattform die Entstehung des Elements vollständig:

- alle durchlaufenen Textstufen in eigener Reihenfolge (**Original-Prompt**, **Prompt-Interception**, **Adaption** und endgültiger **Prompt**), jeweils mit eigenem **Kopier-Symbol**,
- das eingesetzte Modell, verwendete Bild-Adapter samt Stärke sowie bei Medienelementen die aus der Datei ausgelesene **KI-Kennzeichnung**,
- die Schaltflächen **Merken** *(Favoriten-Stern)* und **Im Kurs teilen** *(beide für Bild, Klang, Video, Code und 3D-Objekte, nicht für reine Textkarten)*, **Herunterladen** sowie bei Bildern **Drucken** *(druckt ausschließlich das Bild, nicht die Rückseite)* und **Bildanalyse**.

In der Kopfleiste einzelner Elemente in der Aktivzone stehen bei Bedarf drei Hinweissymbole zur Verarbeitung im nächsten Lauf: **`Tt`** steht dafür, dass ein Bild, Klang oder Video für das gewählte Zielmodell zunächst sprachlich beschrieben wird und als Text in den Prompt eingeht. **`?`** steht für ein Element, das im aktuellen Lauf unberücksichtigt bleibt (etwa ein Text bei einer reinen Bildlesung oder ein Dokument bei der Vertonung eines Videos). **`!`** steht für einen fehlgeschlagenen Bildupload. Beim Ruhen des Zeigers blendet die Oberfläche kurze Erläuterungen ein. Ein kleines Halte-Zeichen am Zeiger kennzeichnet Stellen, an denen langes Drücken eine Zusatzfunktion auslöst.

<!-- figure:fig_01_detail_flow_plus_und_rueckseite -->
![Zweiteilige Nahaufnahme mit aufgeklapptem Plus-Bogen, Netz- und Punktsymbol links sowie der vollständigen Element-Rückseite mit Aktionsleiste, drei Prompt-Stufen und Modellangabe rechts](abbildungen/01_detail_flow_plus_und_rueckseite.png)

**Abb. 3.3 · Detail · Plus-Bogen, Flächensymbole und vollständige Element-Rückseite:** *Links der aufgeklappte Bogen am grünen Plus-Symbol („Dokument“, „Skizze“, „Bild“, „Text“) über dem violetten Netzsymbol für Bild-Adapter und dem gelben Punktsymbol für Prompt-Interceptions. Rechts ist die vollständige, unbeschnittene Element-Rückseite nach langem Drücken mit fünfteiliger Aktionsleiste (Favorit, Teilen, Herunterladen, Drucken, Bildanalyse), allen drei dokumentierten Prompt-Stufen („Original-Prompt“, „Interception-Ergebnis“, „Adaptionsergebnis“) samt Kopiersymbolen und der Modellangabe („sd35_large“) zu sehen.*
<!-- /figure -->

### 3.4 Auswahl, Verkettung und eigene Formulierung von Prompt-Interceptions

Über das pulsierende Punktsymbol neben dem grünen Plus-Symbol öffnet die Plattform einen runden Auswahlring mit den **Prompt-Interceptions**. In acht kreisförmigen Auswahlgruppen stehen im vollen Katalog 36 vorgegebene Haltungen sowie die freie Vorlage *Du bestimmst!* bereit: fotografische und mediale Zugänge (*Gutes Bild*, *Analogfotografie*, *Cooked Film*, *Schlechtes Bild*), kritische Haltungen (*Gegen das Modell*, *Konsumkritik*, *Eine Welt*, *Das Unausgesprochene*), kunsthistorische Bezüge (*Bauhaus*, *Renaissance*, *Literati*), poetische Formen (*Basho*, *Hoelderlin*, *Mirabai*, *Nahuatl Xochicuicatl*, *Sappho*, *Yoruba Oriki*), formale Eingriffe (*Entkitscher*, *Übertreiber!*, *Auflister*), sprachliche Verschiebungen (*Im Gegenteil!*, *Sprachspiel*, *Kettenübersetzung*, *Jugendslang*), Stimmungen (*kraftvoll*, *verrückt*, *sensibel*) sowie Zufalls- und Schreibvorlagen in der mittleren Auswahlgruppe *Freestyle* (*Zufallsperspektive*, *Zufällige Kunstform*, *Deine Geschichte*, *Du bestimmst!*). Hat die Kursleitung auf der Kursseite eine Auswahl vorgegebener Prompt-Interceptions festgelegt, erscheinen genau die dort eingeschalteten Einträge.

Beim Anklicken eines Eintrags legt die Plattform das runde Prompt-Interception-Element auf die Arbeitsfläche *(aus dem Auswahlring heraus wird geklickt, nicht gezogen)*. Bei einem Doppelklick auf eine Gruppenblase legt die Plattform die gesamte Gruppe ab. Wirksam wird eine Prompt-Interception erst, sobald sie innerhalb der Aktivzone liegt. Liegen **mehrere Prompt-Interception-Elemente** zugleich in der Aktivzone, verarbeitet der Server sie nacheinander als nummerierte Kette in der Reihenfolge des Hineinlegens.

Nach dem Start legt die Plattform den umgeschriebenen Text als eigenes editierbares Textelement (**Prompt Interception**) auf der Arbeitsfläche ab. Findet für das Zielmodell zusätzlich eine Format-Anpassung statt, tritt daneben ein zweites Textelement (**Prompt Adaption**) hinzu. Beide Zwischentexte lassen sich direkt gegen den Ausgangstext lesen, von Hand abändern und einzeln für Folgeläufe in die Aktivzone ziehen.

#### Eigene Prompt-Interceptions

Beim Anklicken von **„Du bestimmst!“** oder eines bereits abgelegten Prompt-Interception-Elements öffnet die Plattform dessen Anweisungstext zum Lesen und Umschreiben. Dort lässt sich in eigenen Worten festlegen, nach welcher Regel, Gattung oder Blickrichtung ein Ausgangstext gebrochen, verknappt oder verschoben werden soll. Unter eigenem Namen gespeichert (oder als Variante neben einer bestehenden Vorlage abgelegt), steht die eigene Prompt-Interception künftig in der mittleren Auswahlgruppe (Stiftsymbol) neben „Du bestimmst!“ bereit, gebunden an das jeweilige Konto beziehungsweise den jeweiligen Platz.

#### Quellenelemente aus Wikipedia-Abrufen

Unter einzelnen vorgegebenen Prompt-Interceptions ruft das Sprachmodell während der Umschreibung passende Wikipedia-Artikel zu Begriffen, kulturellen Praktiken oder historischen Bezügen in der jeweiligen Artikelsprache ab. Jeden Abruf legt die Plattform als eigenes **Quellenelement** mit Wikipedia-Zeichen und Suchbegriff neben die Aktivzone. Beim Anklicken öffnet die Plattform die Detailansicht (bei langem Halten wendet sie die Karte direkt auf der Fläche) mit ausgegebener Suchbegründung, Prompt-Interception-Name, Suchbegriff, Artikelsprache, Direktlink und eingelesenem Einleitungstext. Quellenelemente gehen selbst nicht als Material in die Aktivzone ein. Da Wikipedia-Auszüge ohne zusätzliche inhaltliche Prüfung übernommen werden, ist damit transparent zugänglich, welcher Quelltext in die Umschreibung eingeflossen ist.

<!-- figure:fig_01_flow_interception_ring -->
![Kreisförmiger Auswahlring der Prompt-Interceptions in Flow mit aufgeklappter Gruppe Bauhaus, Renaissance und Literati](abbildungen/01_flow_interception_ring.jpg)

**Abb. 3.4 · Auswahlring der Prompt-Interceptions:** *Geöffneter kreisförmiger Auswahlring mit den sieben Auswahlgruppen über der Arbeitsfläche. Aufgeklappt ist die kunsthistorische Gruppe mit „Bauhaus“, „Renaissance“ und „Literati“.*
<!-- /figure -->

### 3.5 Medien, Modelle, Kombinationen und Lesen

#### Bestimmung des Zielmediums

Vor dem Schreiben muss kein Ausgabemedium vorab gewählt werden. Dennoch steht das Zielmedium immer bereits **vor** dem Start fest und wird oben links über das hervorgehobene Symbol und den Modellnamen ausgewiesen. Die Festlegung folgt vier Rangstufen:

1. **Manuelle Wahl:** Über einen kurzen Klick auf eines der sechs Mediensymbole halten Nutzende dieses Medium fest. Bei **langem Halten** öffnet die Plattform die Modellliste dieses Mediums. Über den obersten Eintrag „auto“ kehrt die Auswahl zur Automatik zurück.
2. **Liedtext und Stilangabe:** Erkennt die Plattform zwei Textelemente in der Aktivzone als Liedtext und musikalische Stilbeschreibung, wählt sie das Medium Klang mit dem Musikmodell *HeartMuLa*.
3. **Elementkonstellationen in der Aktivzone:** Liegen ein auf der Plattform erzeugtes Video und ein auf der Plattform erzeugter Klang gemeinsam in der Aktivzone, gilt das Medium Video (beim Start legt der Server die Tonspur direkt unter das Video, ohne ein generatives Modell neu aufzurufen). Mit einer fotografischen Prompt-Interception oder einem Bild-Adapter in der Aktivzone wählt die Plattform das Medium Bild, mit einer Code-Interception (derzeit *Auflister*) wählt sie das Medium Code.
4. **Geschriebene Wörter:** Greift keine der drei oberen Stufen, leitet die Plattform das Medium fortlaufend aus dem Text in der Aktivzone ab. Das spätere Textelement einer Prompt-Interception verändert das vorab bestimmte Medium nicht mehr.

<!-- figure:fig_01_detail_flow_mediensymbole_modellwahl -->
![Dreiteilige Nahaufnahme der sechs Mediensymbole mit Bildmodell-Auswahlliste, den fünf Deutungsrahmen unter Text und der Leselupe an der Aktivzone](abbildungen/01_detail_flow_mediensymbole_modellwahl.png)

**Abb. 3.5 · Detail · Mediensymbole, Modellwahl, Deutungsrahmen und Leselupe:** *Steuerung des Zielmediums und der Bildlesung in Flow: links die sechs Mediensymbole (Bild, Video, Klang, 3D, Code, Text) bei manuell festgehaltenem Bild-Symbol und durch langes Halten aufgeklappter Modellliste samt oberstem Eintrag „auto“. In der Mitte ist die am Text-Symbol aufgeklappte Liste der fünf Deutungsrahmen zu sehen. Rechts ist die Leselupe am linken Rand der Aktivzone für direkte Bildbeschreibungen zu sehen.*
<!-- /figure -->

Passt ein manuell festgehaltenes Modell nicht zur Bildanzahl in der Aktivzone (etwa eine Mehrbild-Verschmelzung bei nur einem Bild), blockiert die Plattform den Lauf nicht, sondern weicht auf ein passendes Modell aus und zeigt dessen Namen im Startfeld an. Für **3D** berechnet der Server mit der Voreinstellung *TRELLIS.2* bei einem Lauf ohne Bildvorlage zunächst ein Zwischenbild und leitet daraus ein einzelnes 3D-Objekt ab. Über den zweiten Eintrag **3D-Studio** zerlegt ein Sprachmodell einen vorhandenen Prompt für den Szenenaufbau in einzelne Gegenstände, während die Plattform 3D-Objekte, Bilder und Videos der Aktivzone direkt in die Szene übernimmt (Abschnitt 3.6).

#### Sechs Ausgabemedien

- **Bild:** Für reine Texteingaben stehen *Common Canvas* (ausschließlich auf frei lizenzierten Creative-Commons-Bildern trainiert), *Stable Diffusion Turbo* (verkürzte Schrittzahl), *Stable Diffusion*, *Flux 2* und *Flux 3 Klein* bereit. Liegen ein bis zehn Bilder in der Aktivzone, übergibt die Plattform sie in der Voreinstellung als echte Bild-Referenzen an *Flux 3 Multi* (Obergrenze zehn Referenzbilder). Übersteigt die Zahl der Bilder in der Aktivzone die Referenzgrenze des gewählten Modells, werden überschüssige Bilder im Medienmodus als rein sprachlich eingelesen ausgewiesen beziehungsweise direkte Überläufe vor dem Start mit Hinweis auf die Modellgrenze abgewiesen. Alle übergebenen Referenzbilder verzeichnet das Laufprotokoll.
- **Video:** Für Text-zu-Video stehen *Wan 2.2 14B Fast* und *LTX Video* bereit, für Bild-zu-Video *Wan i2v* (ab einem Ausgangsbild). Liegen ein auf der Plattform erzeugtes Standbild und ein auf der Plattform erzeugter Klang ohne Text und ohne Prompt-Interception in der Aktivzone, verbindet der Server beide zu einem vertonten Standbild-Video. Ein auf der Plattform erzeugtes Video und einen Klang koppelt er direkt zu einem vertonten Video.
- **Klang:** *Stable Audio 3* berechnet Geräusche, Atmosphären und instrumentale Klänge zwischen 10 und 240 Sekunden Dauer *(auf Installationen mit kleineren Grafikkarten bis 120 Sekunden)*. *HeartMuLa* generiert Musikstücke aus Liedtext und Stilangaben.
- **3D:** *TRELLIS.2* berechnet aus einem Bild (oder bei reinem Text über ein automatisch vorgeschaltetes Zwischenbild) ein dreidimensionales Modell mit farbiger Oberfläche. Auf der Arbeitsfläche lässt sich das Objekt per Klick öffnen und drehen. In der Aktivzone behält es seine eingestellte Ansicht bei und geht bei manuell gewähltem Medium Bild als Bildvorlage dieser Ansicht in den Folgelauf ein. Über **Manuell bearbeiten** lassen sich 3D-Objekte, Bilder und Videos der Aktivzone im **3D-Studio** weiterbearbeiten (Abschnitt 3.6).
- **Code:** Für *p5.js* (Grafik-Vorschau auf der Arbeitsfläche) und *Tone.js* (Klangsynthese im Browser) schreibt das gewählte Sprachmodell ausführbaren JavaScript-Code. Beim Anklicken öffnet die Plattform den Quelltext neben der laufenden Vorschau zum Lesen, Umschreiben und direkten Neustarten.
- **Text (Lesen statt Erzeugen):** Solange Text in der Aktivzone liegt, wählt die Plattform das Medium Text nie automatisch vor. Ein Leselauf wird gezielt per Klick auf das Text-Symbol gewählt (ein Element in der Aktivzone wird beschrieben, zwei Elemente werden verglichen, mehrere nacheinander gelesen). Bei **langem Halten** auf dem Text-Symbol blendet die Plattform für unbewegte Bilder fünf **Deutungsrahmen** ein: *Bildungstheoretisch* (Prägung von Welt- und Selbstbildern durch Motivik, kulturellen Bezug und Inszenierung), *Kunsthistorisch* (ikonologische Einordnung von Bildmotiven und Symbolen), *Ethische Analyse* (Sichtbarkeit, Auslassungen und Machtverhältnisse), *Kritische Lesart* (nahegelegte Sehgewohnheiten und Wissensordnungen) sowie *Ausführliche Beschreibung* (nüchterne Bestandsaufnahme des Sichtbaren und Unbestimmten). Klänge und Videos beschreibt das Modell im regulären Leselauf ohne diese fünf Bildrahmen. Liegt ein Bild, Klang oder Video ganz ohne Text und ohne Prompt-Interception in der Aktivzone, schaltet die Plattform von selbst auf Lesen. Zusätzlich erscheint am linken Rand der Aktivzone stets eine **Lupe**, über die sich Medienelemente in der Aktivzone jederzeit unmittelbar und ohne Prompt-Interception beschreiben oder vergleichen lassen (Dokument-Elemente werden dabei übersprungen).

#### Eigene Bild-Adapter (LoRA)

Über das Netz-über-Gitter-Symbol auf der Arbeitsfläche öffnen Nutzende die freigegebenen Bild-Adapter (*LoRA*). Kategorisierte Plattform-Adapter stehen unter ihrer Kategoriegruppe (etwa **Fotografie**), übrige Adapter nach Freigabebereich unter **Plattform**, **Kurs · ‹Kursname›** oder **Eigene Trainings** (aus *LoRA Training*, Abschnitt 4.7). Ein angeklickter Adapter liegt als rundes Element auf der Arbeitsfläche und geht in der Aktivzone in den nächsten kompatiblen Bildlauf ein: Bei reinen Texteingaben wählt die Plattform automatisch ein passendes Basismodell (für in ATELIER trainierte Adapter derzeit *Stable Diffusion 3.5 Large*), stellt bei Bedarf das zugehörige Auslösewort (*Trigger-Wort*) voran und blendet neben dem Modellnamen ein kleines Netzsymbol ein. Beim Anklicken des Adapter-Elements öffnet die Plattform den Stärkeregler zwischen 50 % und 100 % (voreingestellt 80 %) sowie Angaben zu Schlüsselwort und kompatiblen Modellen.

In Kombination mit eigenen Bildern oder Skizzen gilt: Sobald ein Bildelement in der Aktivzone liegt, wählt die Automatik *Flux 3 Multi*, das keine Stable-Diffusion-Adapter lädt. Das Adapter-Element bleibt dann ausgegraut mit einem Fragezeichen liegen. Um einen solchen Adapter gemeinsam mit einer Skizze oder Fotografie einzusetzen, wird oben links manuell *Stable Diffusion* oder *Stable Diffusion Turbo* gewählt (die Skizze geht dann über `Tt` als Bildbeschreibung ein). Auch einzelne Prompt-Interceptions (wie *Cooked Film*) enthalten bereits einen fest zugeordneten Adapter und tragen dafür das Netzsymbol am Rand.

<!-- figure:fig_01_detail_flow_lora_ring -->
![Geöffneter Auswahlring der Bild-Adapter in Flow mit aufgeklappter Gruppe Fotografie](abbildungen/01_detail_flow_lora_ring.png)

**Abb. 3.6 · Detail · Auswahlring der Bild-Adapter (LoRA):** *Über das violette Netz-über-Gitter-Symbol geöffneter Auswahlring der freigegebenen Bild-Adapter mit aufgeklappter Gruppe „Fotografie“ („19th Century Photography Landscape“, „Destroyed Negative“, „Solarization“).*
<!-- /figure -->

#### Laufanzeige und Abbruch

Über das **Dreieck** im Startfeld lösen Nutzende den Lauf aus. Während der Berechnung wechselt das Startsymbol in einen sich drehenden Ladekreis und klappt zum Laufband auf: Darin stehen Station für Station die einbezogenen Elemente, verstrichene Sekunden, Warteschlangenposition samt geschätzter Wartezeit, Modellname und Fortschrittsbalken *(die gemessene Leistungsaufnahme lokal betriebener Modelle samt geschätztem CO₂-Wert steht oben rechts in der Kopfzeile)*. Bei **langem Halten** auf dem laufenden Ladekreis (knapp eine Sekunde) bricht der Server den Durchlauf ab. Bereits an die Grafikkarte übergebene Rechenschritte laufen dort noch aus. Nach Abschluss eines Laufs blendet die Plattform beim Überfahren des ruhenden Startfelds nochmals den tatsächlich übergebenen Zielprompt ein.

<!-- figure:fig_01_detail_flow_laufband_und_hinweise -->
![Dreiteilige Nahaufnahme mit aufgeklapptem Flow-Laufband und Ladekreis oben sowie den Hinweissymbolen Tt und Fragezeichen in der Aktivzone samt Vergrößerungsausschnitten unten](abbildungen/01_detail_flow_laufband_und_hinweise.png)

**Abb. 3.7 · Detail · Aufgeklapptes Flow-Laufband und Hinweissymbole in der Aktivzone:** *Verlaufskontrolle und Eingabe-Hinweise in Flow: oben das während einer Erzeugung aufgeklappte Laufband mit allen fünf Stationen („einbezogene Elemente“, aktives „Prompt Interception“ mit Ladekreis und Sekundenzähler, „Prompt-Adaption“, „Check und Übersetzung“, „Inferenz“ mit „Flux 3 Multi“) samt Hinweis „gedrückt halten zum Stoppen“. Unten links ist das gelbe Symbol „Tt“ auf einer Bildkarte in der Aktivzone zu sehen, wenn für ein Zielmedium ohne direkte Bildverarbeitung im Lesemodus zunächst eine Versprachlichung des Bildes erfolgt (mit 2,5-fachem Ausschnitt). Unten rechts ist das Symbol „?“ auf einer Textkarte zu sehen, die im Lesemodus für Bildkarten unberücksichtigt bleibt (mit 2,5-fachem Ausschnitt).*
<!-- /figure -->

<!-- figure:fig_01_flow_interception_ergebnis -->
![Flow-Arbeitsfläche mit Bauhaus-Perspektive in der Aktivzone sowie Ausgangsbild #1 links und Bauhaus-Ergebnis #2 rechts](abbildungen/01_flow_interception_ergebnis.jpg)

**Abb. 3.8 · Wirkung einer Prompt-Interception im direkten Vergleich:** *Derselbe Gewächshaus-Prompt in der Aktivzone zusammen mit der Perspektive „Bauhaus“, dem umformulierten Text in `Prompt Interception #2` sowie dem Ausgangsbild `#1` links und dem Bauhaus-Ergebnis `#2` rechts.*
<!-- /figure -->

### 3.6 3D-Studio und Blender

Das **3D-Studio** bildet auf Flow eine kompositorische Alternative zur generativen Entrauschung als Paradigma (Texteingabe → Ausgabe eines fertigen Bildes) *insgesamt*. Während wir auf kompositorische Entscheidungen von Entrauschungsmodellen keinen direkten Einfluss nehmen können, bietet diese Kombination von klassischer 3D-Kreativsoftware (Blender), KI-gestützter agentischer Ermöglichung (im Dialog mit dem Agent gemeinsam 3D-Objekte auswählen, platzieren, eigenständig anpassen), eigenen Lebensweltbezügen (3D-Objekte mit Lidar-fähigen Kameras aus der eigenen Umgebung herstellen) und KI-generierten Bildern und Objekten (in Flow 3D-Objekte aus Bildern und Texten herstellen, die im 3D-Studio eingebunden werden können) erheblich mehr Gestaltungsmöglichkeit und auch Aufforderung zur eigenen ästhetischen Positionierung.[^1] In ATELIER generierte Objekte können hier auch in Räume eingebracht werden, als Ausstellung oder als Wand-Collage, als Architektur aus Bildern. Einschließlich der Gestaltung von Licht, Kamera und Schatten können (ähnlich wie in der In-Game-Fotografie) daraus wieder 2D-Bilder erzeugt werden, die entweder im kunstpädagogischen Prozess außerhalb von ATELIER oder auch als Ausgangspunkt für weitere Bild-zu-Bild-Generierungen verwendet werden.

#### Bauliste und Dialog

Im **3D-Studio** wird der Prompt in eine Liste von Objekten mit Maßen und Lagebezügen zerlegt (Bian et al., 2025), die einzeln oder ganz in die Szene eingefügt werden können. Im Dialog lassen sich die Objekte bewegen, neue aus der Bibliothek hinzufügen und (in Grenzen) verändern. Zudem kann der Agent aufgefordert werden, neue Objekte selbst zu erstellen (als 3D-Objektcode, nicht als Entrauschungs-Objekt).

Erreichbar ist das Fenster über langes Halten am 3D-Symbol (Eintrag **3D-Studio** neben *TRELLIS.2*) oder bei 3D-Objekten, Bildern und Videos in der Aktivzone über **Manuell bearbeiten**. Auf beiden Wegen öffnet die Plattform vorhandene Elemente dieser drei Medien gemeinsam in einer Szene, in der jedes Bild und jedes stumm in Schleife laufende Video auf einer aufrechten Tafel steht. Vor dem Einfügen lassen sich die Einträge der **Bauliste** prüfen, anpassen und einer Herkunft zuordnen (**Bibliothek**, Favoriten, Neubau oder *TRELLIS.2*).

<!-- figure:fig_01_flow_blender_studio -->
![Geöffnetes 3D-Studio mit zwei aufrechten 2D-Bildtafeln hinter einer Tischgruppe mit sechs Stühlen und vier Steinen, Werkzeugleiste oben links, Favoritenleiste und Ansichtssteuerung unten sowie Dialogspalte rechts](abbildungen/01_flow_blender_studio.png)

**Abb. 3.9 · 3D-Studio mit aufgestellten Bildtafeln, Raumobjekten und Szenendialog:** *Geöffnetes „3D-Studio“ mit zwei aufrecht im Raum aufgestellten 2D-Bildtafeln samt Bodenschatten hinter einer Sitzgruppe aus Tisch und sechs Stühlen sowie vier im Vordergrund platzierten Steinen. Oben links liegt die Werkzeugleiste mit aktivem Werkzeug „Verschieben“, unten stehen die eingeklappte Favoritenleiste und die Ansichtssteuerung, am rechten Rand die Dialogspalte mit dem Eingabefeld „Was soll sich ändern?“.*
<!-- /figure -->

#### Bibliothek, Raumaufbau und Ausgabe

Unter **Bibliothek** stehen frei lizenzierte Objekte und Bodenflächen (**Untergrund**) mit Quellen-, Urheber- und Lizenzangaben im Verlauf bereit. Über die **Favoritenleiste** lassen sich gemerkte 3D-Objekte, Bilder und stumme Videos in die Szene oder in die **Bibliothek** ziehen und ausgewählte Szenenobjekte per Stern merken. Von Hand oder unter **Maße** werden Objekte und Teile verschoben, gedreht und skaliert (Tasten unter **Bedienung**). Im voreingestellten **Festkörpermodus** durchdringen Objekte weder einander noch den Boden. Unter **Licht** sowie im Dialog werden Sonnenstand und **Bewölkung** (0 bis 100) für scharfe bis weich gestreute Schatten eingestellt. Feste Blickrichtungen stehen unter **Ansichten** bereit, und unter **Kamera** in der Ansichtsleiste wird die **Brennweite** (12 bis 200 mm wie in *Blender*) gewählt. Dort lassen sich über **Ansicht merken** zudem mehrere Kamerapositionen samt Brennweite zu einer **Kamerafahrt** (2 bis 60 Sekunden) verbinden und über **Abspielen** im Fenster prüfen. Schritte werden über **Rückgängig** zurückgenommen.

Über **Ansicht als Bildkarte** legt die Plattform den Kamerablick auf der Arbeitsfläche ab, über **Als Video speichern** unter **Kamera** entsprechend eine Kamerafahrt als Videokarte zum Herunterladen über die Kartenrückseite. Über **Mit Blender rendern** berechnet *Blender* die Ansicht bei gleicher Brennweite und Bewölkung mit Schattenwurf und Spiegelungen als Bildkarte, und über **Als Blender-Datei speichern** exportiert die Plattform eine `.blend`-Datei samt Quellenangaben, Licht- und Kameraeinstellungen sowie einer angelegten Kamerafahrt als Kamera-Animation. Beim Schließen sichert die Plattform geänderte Szenen automatisch als 3D-Karte.

<!-- figure:fig_01_flow_blender_weiterverarbeitung -->
![Flow-Arbeitsfläche mit Ausgangs-Collage oben links, abgelegter 3D-Szenenansicht oben rechts, Aktivzone mit 3D-Ansicht und Prompt-Karte unten links, gewähltem Bildmodell Flux 3 Multi oben mittig sowie dem erzeugten Ergebnisbild (#35) unten rechts](abbildungen/01_flow_blender_weiterverarbeitung.png)

**Abb. 3.10 · 3D-Szenenansicht als Vorlage für die Bild-zu-Bild-Weiterverarbeitung:** *Auf der Flow-Arbeitsfläche liegen oben links die Ausgangs-Collage und oben rechts die aus dem „3D-Studio“ abgelegte Szenenansicht mit vier Steinen vor der Sitzgruppe und dem Wandmotiv. Unten links in der Aktivzone sind diese 3D-Ansicht und eine Prompt-Karte zusammengeführt; über das im oberen Laufband gewählte Bildmodell „Flux 3 Multi“ entsteht rechts unten das Ergebnisbild (#35), das Kameraperspektive, Wandmotiv, Sitzgruppe und Steine übernimmt und in eine Szene mit vier Personen am Tisch auf Kopfsteinpflaster vor einem Bürogebäude überführt.*
<!-- /figure -->

[^1]: Wir verstehen dies auch bewusst als Alternative zu den gegenwärtigen proprietären Bilderzeugungstechnologien, die ebenfalls dialogisch eine Feinsteuerung kompletter Entrauschungsbilder im Sinne „augmentierter Komposition“ anbieten. Dass deren Ergebnisse aber immer vom Modell bestimmt werden und insofern immer einem technologischen Optimierungsdenken unterliegen, würde diese Technologie selbst dann für ATELIER uninteressant machen, wenn diese (sehr großen) Modelle verwendbar und verfügbar wären.

### 3.7 Beispiele für den Unterricht

Die sechs Beispiele umreißen unterschiedliche Fächer, Formate und Zeitrahmen. Jedes Vorhaben sollte vorab einmal auf der eigenen Installation durchgespielt werden.

#### Beispiel 1 · Ein Motiv unter drei Haltungen

*Rahmen: Schule oder außerschulische Medienwerkstatt · Fach: Kunst · 90 Minuten*

Zweierteams gehen von einer gemeinsamen gestalterischen Frage aus (etwa Schwellenräume, ein Alltagsobjekt in ungewohntem Maßstab oder Spuren im Stadtraum) und legen eine eigene Skizze (über das Zeichenfeld der Fläche oder als abfotografierte Handzeichnung) zusammen mit einem knappen Ausgangssatz in die Aktivzone. Nach einem ersten Vergleichslauf ohne Prompt-Interception erproben sie an demselben Material gezielt zwei bis drei kontrastierende Prompt-Interceptions (etwa *Analogfotografie*, *Gegen das Modell* und *Im Gegenteil!*). Noch vor der Bildbetrachtung lesen die Teams jeweils das Textelement *Prompt Interception*, markieren unerwartete Verschiebungen oder Bildklischees, greifen mindestens einmal direkt von Hand in einen Zwischentext ein und starten einen gezielten Folgelauf (drei bis vier Bildläufe je Team bleiben auf einer gemeinsamen Grafikkarte gut planbar). Anschließend ordnen die Teams ihre Arbeitsfläche räumlich nach eigenen Werkkriterien (tragfähige Fassungen im Zentrum, verworfene Versuche am Rand), sichern ihr überzeugendstes Ergebnis über das Stern-Symbol (**Merken**) und geben es über **Im Kurs teilen** unter **Alle** frei. Im abschließenden Rundgang über die geteilte Kursleiste erläutern die Teams an Werk und Elementrückseite ihre gestalterischen Auswahl- und Ausschlussgründe.

*Mögliche Zeitaufteilung für 90 Minuten:* 15 Minuten eigene Skizze, Ausgangssatz und ein Referenzlauf ohne Prompt-Interception; 40 Minuten zwei bis drei kontrastierende Prompt-Interceptions samt eigenem Eingriff im Zwischentext; 15 Minuten räumliches Ordnen auf der Arbeitsfläche, Merken und Im Kurs teilen; 20 Minuten Rundgang über die geteilten Kursfavoriten (Alle) und Werkgespräch.

*Fachbezug:* künstlerischer Arbeitsprozess, Variation und Serie, Eingriff in Zwischentexte, begründetes ästhetisches Urteil über eigene Werkreihen.

#### Beispiel 2 · Sechswöchige Werkreihe vom Skizzenbuch zur Ausstellung

*Rahmen: Schule · Fach: Kunst · 6 × 90 Minuten*

Flow dient über sechs Doppelstunden als durchgängiges Atelier im Wechsel mit analoger Praxis. In der Grundeinstellung (dauerhafte Aufbewahrung) speichert der Server die Arbeitsfläche eines angemeldeten Platzes samt Karten, Notizen, Skizzen, Prompt-Interceptions und räumlicher Anordnung über die Wochen hinweg und stellt sie beim erneuten Anmelden mit demselben Platz-Code wieder her *(auf Installationen mit 24-Stunden-Aufbewahrung löscht der Server Arbeitsflächen nach einem Tag. Weiterzuführende erzeugte Ergebnisse sichern Beteiligte dort am Sitzungsende über das Stern-Symbol **Merken** auf der Elementrückseite unter **Meine** in der Favoritenleiste und ziehen sie in der Folgewoche samt allen gespeicherten Promptstufen zurück auf die Fläche)*. Arbeiten für gemeinsame Austauschphasen geben die Beteiligten gezielt über **Im Kurs teilen** unter **Alle** frei.

- **Woche 1 (Beobachtung und Kontrastreihe):** Ausgehend von eigenen Skizzen oder Fotografien (nach Klärung von Einwilligungen und Motiven, die bewusst nicht hochgeladen werden) formulieren die Beteiligten einen Themensatz, berechnen einen Vergleichslauf ohne Prompt-Interception sowie drei kontrastierende Prompt-Interceptions (etwa *Konsumkritik*, *Im Gegenteil!* und *Gegen das Modell*). Noch vor dem Bild prüfen sie jeweils das Textelement *Prompt Interception*, markieren fremde Ergänzungen und überarbeiten einen Zwischentext von Hand.
- **Woche 2 (Eigene Haltung entwickeln):** Unter „Du bestimmst!“ verfassen und speichern die Beteiligten eine eigene Prompt-Interception für ihr Vorhaben, prüfen sie an ihrem bisherigen Bildmaterial gegen eine Plattformvorlage und schärfen die Formulierung anhand der ausgegebenen Zwischentexte nach.
- **Woche 3 (Kollektiver Materialtausch und Mehrbild-Montage):** In Dreiergruppen gibt jede Person eine ausgewählte Arbeit über **Im Kurs teilen** unter **Alle** frei. Alle ziehen die beiden fremden Bilder aus der Favoritenleiste neben das eigene Werk auf die Fläche, führen zwei oder drei Bilder über *Flux 3 Multi* zusammen und vergleichen diese digitale Verschmelzung mit einer schnellen analogen Skizzen- oder Druckmontage.
- **Woche 4 (Medienwechsel und Gegenlesart):** Zu einer tragfähigen Bildarbeit erzeugen die Teilnehmenden mit Kopfhörern eine eigene Klangspur (*Stable Audio 3*), die ohne Text in der Aktivzone mit dem Standbild zu einem vertonten Standbild-Video verbunden wird. Eigene Fotografien werden ergänzend unter den Deutungsrahmen *Ethische Analyse* und *Ausführliche Beschreibung* gegengelesen oder gezielt per Text abgewandelt (*Flux 3 Multi*).
- **Woche 5 (Analoge Ausarbeitung und bewusste Werkentscheidung):** Die Beteiligten entscheiden für ihre Serie, welche Ergebnisse ausgedruckt und von Hand weitergezeichnet, übermalt oder montiert werden und welche Teile der Werkreihe bewusst ganz ohne generative Modelle entstehen. Parallel halten sie zu jeder digitalen Arbeit anhand der Elementrückseite die späteren Werkzettel-Angaben fest.
- **Woche 6 (Kuratieren und Werkgespräch):** Für die Klassenausstellung hängen analoge Blätter, Ausdrucke und projizierte Serien aus der Kursleiste **Alle** gleichberechtigt nebeneinander. Die Werkzettel verzeichnen neben Titel und manuellen Arbeitsschritten die Angaben der Elementrückseiten (Zielprompt, Modell, KI-Kennzeichnung) und weisen bewusst analog gefertigte Arbeiten ausdrücklich als solche aus.

*Fachbezug:* mehrwöchige Werkreihe, Serienbildung, Kursteilen über Favoriten, Medienwechsel, dokumentierte Prozessreflexion.

#### Beispiel 3 · Eigene Prompt-Interception, Rückseiten-Analyse und Antwort-Arbeit

*Rahmen: Schule · Fach: Sprach- oder Kunstunterricht · 2 × 90 Minuten*

In Anlehnung an regelgeleitete Schreib- und Kunstverfahren (etwa Oulipo, Fluxus-Anweisungen oder Konkrete Poesie) entwerfen Kleingruppen unter „Du bestimmst!“ eine eigene Prompt-Interception: eine knappe, präzise Regel, nach der ein Ausgangstext stilistisch gebrochen, verknappt oder in eine andere Bild- und Sprachhaltung übersetzt wird. Am ersten Termin benennen und speichern die Gruppen ihren Entwurf am eigenen Platz, prüfen ihn an zwei kurzen Ausgangstexten gegen eine vorgegebene Prompt-Interception aus der Gruppe *Poesie* oder *Sprachliche Verschiebungen* und überarbeiten ihren Regelwortlaut anhand der ausgegebenen *Prompt-Interception*-Elemente einmal nach. Ihr aussagekräftigstes Bildergebnis sichern sie über das Stern-Symbol (**Merken**) und geben es über **Im Kurs teilen** im Reiter **Alle** für den gesamten Kurs frei. Am zweiten Termin öffnet jede Gruppe in der Favoritenleiste den Reiter **Alle**, zieht das geteilte Werk einer Nachbargruppe auf die eigene Arbeitsfläche und wendet die Karte durch langes Halten auf ihre Rückseite: Anhand der dort vollständig dokumentierten Promptstufen (*Original-Prompt* gegen *Prompt-Interception* und *Prompt*) erschließt die Gruppe das zugrunde liegende Regelprinzip, prüft, wo das Sprachmodell Manierismen oder Glättungen eingetragen hat, und entwirft daraus eine eigene Antwort-Arbeit (als entgegengesetzte Prompt-Interception auf der Fläche oder als kurze literarisch-bildnerische Kritik), die sie ebenfalls über **Im Kurs teilen** für das Abschlussgespräch bereitstellt.

*Mögliche Zeitaufteilung:* Termin 1 (90 Minuten): 20 Minuten Regelidee und Vergleichsvorlagen; 45 Minuten Regel formulieren, an zwei Texten prüfen und einmal nachschärfen; 25 Minuten Auswahl, Merken und Im Kurs teilen. Termin 2 (90 Minuten): 30 Minuten Nachbararbeit aus Alle ziehen und Rückseiten-Promptstufen analysieren; 40 Minuten Antwort-Arbeit erstellen und im Kurs teilen; 20 Minuten Vergleich von Regeln und Modellverschiebungen im Plenum.

*Fachbezug:* regelgeleitetes Schreiben (Oulipo, Fluxus, Konkrete Poesie), Register und Haltung, Rückseiten-Analyse über geteilte Kursfavoriten.

#### Beispiel 4 · Bild, Lesung, Bild

*Rahmen: Schule · Fach: Ethik oder Politik · 90 Minuten*

Jede Person oder jedes Tandem bringt eine eigene Fotografie oder ein rechtegeklärtes Pressebild auf die Arbeitsfläche *(vorab wird geklärt, für welche Aufnahmen Einwilligungen vorliegen und welche Motive bewusst nicht hochgeladen werden)*. Im ersten Lauf wird das Foto bei festgehaltenem Medium Text im Deutungsrahmen *Ethische Analyse* gelesen, im zweiten Lauf als *Ausführliche Beschreibung*. Beide Ausgaben werden gegen die eigene Bildwahrnehmung gehalten (vgl. Park, 2024): Welche Vorannahmen übernimmt das Modell in die Beschreibung, welche Bildelemente lässt es aus, welche Machtverhältnisse benennt es? Anschließend wird das Medium oben links auf **auto** (oder **Bild**) zurückgestellt, der Text der ethischen Lesung allein in die Aktivzone gezogen und daraus ein neues Bild berechnet. Für den gemeinsamen Vergleich im Plenum sichern die Teams ihr Rückübersetzungsbild über **Merken** und geben es über **Im Kurs teilen** unter **Alle** frei. Im Vergleich von Ausgangsfoto und Rückübersetzungsbild untersuchen die Beteiligten, welche Auslassungen, Normalisierungen und Bedeutungsverschiebungen bereits im Schritt der Bildbeschreibung auftreten.

*Mögliche Zeitaufteilung:* 10 Minuten Bildauswahl und Rechteklärung; 25 Minuten beide Leseläufe; 20 Minuten Abgleich mit eigener Wahrnehmung; 20 Minuten Rückstellung des Mediums, Bildlauf aus der Lesung und Im Kurs teilen; 15 Minuten Auswertung im Plenum über den Reiter Alle.

*Fachbezug:* Bildpolitik und Repräsentation, Trennung von Beschreibung und Deutung, Deutungsmacht algorithmischer Bildtexte.

#### Beispiel 5 · Klassen-Datensatz als Stil-Adapter

*Rahmen: Schule · Fach: Kunst · 3 × 90 Minuten (zuzüglich Rechenlauf zwischen Termin 1 und 2)*

Am ersten Termin stellt die Klasse im aktiven Kurs unter *LoRA Training* (Abschnitt 4.7) aus eigenen Zeichnungen ein oder zwei kuratierte Datensätze zusammen (etwa zwölf Blätter einer einzelnen Handschrift und einen breiteren Gemeinschaftsdatensatz der gesamten Klasse, vgl. Vartiainen et al., 2025), korrigiert die automatischen Bildbeschreibungen, legt eigene Kriterien dafür fest, wann ein Ergebnis gestalterisch an ihre Blätter anschließt, und klärt verbindlich, wer eigene Arbeiten für das Training freigibt. Da jeder Trainingslauf ein bis drei Stunden exklusive Rechenzeit auf der Grafikkarte benötigt, startet die Kursleitung die Berechnung gezielt **zwischen Termin 1 und Termin 2** außerhalb der Unterrichtszeit (auf knapper Hardware genügt ein einzelner gemeinsamer Klassen-Adapter, der im Vergleich zum unveränderten Grundmodell geprüft wird). Am zweiten Termin läuft in Flow derselbe Prompt (oder bei manueller Wahl von *Stable Diffusion* eine frisch auf der Fläche gezeichnete Skizze) ohne Adapter sowie mit dem kursweit freigegebenen Adapter in zwei Stärkestufen. Aussagekräftige Ergebnisse sichern die Gruppen über **Merken** und **Im Kurs teilen**. Am dritten Termin hängen ausgedruckte Ergebnisse (die Druckfunktion der Plattform druckt ausschließlich das Bild) neben kurzen handschriftlichen Objektkarten, die Zielprompt, KI-Kennzeichnung, Schlüsselwort und Adapter-Stärke von der digitalen Elementrückseite übernehmen (die vollständigen Rückseiten lassen sich ergänzend über **Alle** am Projektor aufrufen), als Grundlage für die Debatte über Handschrift, Datensatzbreite, Einwilligung, Autorschaft und bewussten Verzicht auf generative Verfahren.

*Fachbezug:* Handschrift und Stilbegriff, Datensatzwirkung, Autorschaft und Einwilligung.

#### Beispiel 6 · Intermediale Staffel (Cadavre Exquis) über vier Gruppen

*Rahmen: Außerschulische Bildungsarbeit oder Projekttag · Medienwerkstatt · 4 bis 5 Stunden*

Vier Gruppen arbeiten in einem intermedialen *Cadavre Exquis* mit Kopfhörern zeitversetzt an derselben Kursleiste. Jede Gruppe beginnt mit einem eigenen Satz, erzeugt daraus in Flow ein erstes Bild, sichert es über das Stern-Symbol (**Merken**) und gibt es über **Im Kurs teilen** im Reiter **Alle** der Favoritenleiste frei *(da reine Textkarten wie Bildlesungen keinen Favoriten-Stern tragen, erfolgt jede Gruppenübergabe gezielt über ein teilbares Medium: Bild, Klang, Code oder Video)*. Alle 45 Minuten schaltet jede Gruppe die Favoritenleiste auf **Alle**, zieht das jüngste geteilte Werk der Nachbargruppe auf die eigene Arbeitsfläche und überführt es in ein anderes Medium: ein Bild über eine kurze Klangbeschreibung in ein Klang- oder Musikstück (*Stable Audio 3* oder *HeartMuLa*), einen Klang oder ein Bild zusammen mit einer eigenen Skizze oder Textregel in ein ausführbares *p5.js*- oder *Tone.js*-Programm (dessen Quelltext die Gruppe in der Vorschau öffnet, lokal durch Parameteränderungen erprobt und bei einer gewünschten bleibenden Änderung über einen gezielten Folgelauf mit angepasstem Zwischentext neu berechnet, da direkte Eingriffe im Editor nicht im Lauf gespeichert werden), sowie ein Bild und einen Klang aus **Alle** ohne Text in der Aktivzone in ein vertontes Standbild-Video. Nach jeder Station gibt die Gruppe ihr eigenes Ergebnis erneut über **Merken** und **Im Kurs teilen** frei und vermerkt auf einer kurzen Laufkarte ihren handwerklichen Eingriff neben dem Modellschritt. Am Tagesende legen alle vier Gruppen die erarbeiteten Medienketten nebeneinander und rekonstruieren anhand der Elementrückseiten, an welcher Übergabestelle eigene Setzungen und an welcher Stelle Modellübersetzungen die Richtung verschoben haben.

*Mögliche Zeitaufteilung (4 bis 5 Stunden einschließlich Pausen):* 30 Minuten Einführung, Ausgangssatz, erstes Bild und Im Kurs teilen; 3 × 45 Minuten intermediale Staffelübergaben über Klang, Code und vertontes Standbild-Video (mit Kopfhörern und zwei 15-Minuten-Pausen zwischen den Stationen); 45 bis 60 Minuten gemeinsame Auswertung der vier Medienketten anhand der Elementrückseiten.

*Fachbezug:* kollektives Gestalten, intermediale Übersetzung, Arbeitsteilung zwischen handwerklichem Eingriff und Modelllauf.

---

### 3.8 Ästhetische Bildung und Bezugsrahmen

Auf Flow verbinden sich offene Werkpraxis und kritische Arbeit am medialen Apparat: Beim räumlichen Ausbreiten, Vergleichen, Verwerfen und Kuratieren ganzer Serien fällen Beteiligte fortlaufend eigene ästhetische Urteile, und über *Prompt Interception* bleibt die sprachliche Übersetzungsschicht zwischen Ausgangsidee und Generator als les- und umschreibbarer Zwischentext zugänglich. Kunst- und medienpädagogisch schließt diese Anlage an Bestimmungen des Interfaces als produktiven Spiel- und Differenzraums (Fritzsche, 2016) sowie an Perspektiven einer *Post Internet Art Education* (Meyer & Jörissen, 2018) an.

Durchgängig bleiben Fragen von Urheberschaft, Einwilligung und bewusster Nicht-Nutzung generativer Verfahren präsent. Anhand schulischer Wettbewerbsdebatten und manueller Nachschöpfungen arbeitet Lin (2025) heraus, dass künstlerische Tragfähigkeit innerhalb materiell-medialer Verschränkungen auf verantwortlicher Auseinandersetzung mit jeder einzelnen Werkphase beruht. Im Bildungssystem gelten die subjektzentrisch verfassten rechtlichen Vorgaben für Urheberschaft und pädagogische Verantwortung auf einer eigenen verbindlichen Ebene. Innere Modellberechnungen und systematische Verzerrungen lassen sich bei Bedarf im Latent Lab isoliert weiterverfolgen. Übergreifende gesellschaftliche, ökonomische und ökologische Bedingungen generativer Infrastruktur lassen sich nicht allein am Einzelinstrument untersuchen und werden daher begleitend (etwa ausgehend von der Leistungs- und CO₂-Anzeige in der Kopfzeile) thematisiert.

<!-- ailit-box -->
> *[AI-Literacy](https://doi.org/10.1787/65cd27d4-en):* *Create* 1–4, *Engage* 3, *Manage* 3–4, *Shape* 2–3.
<!-- /ailit-box -->

### 3.9 Weiterführende Literatur

- **Bian, Z., Ren, R., Yang, Y., & Callison-Burch, C. (2025).** HOLODECK 2.0: Vision-Language-Guided 3D World Generation with Editing. *International Conference on 3D Vision (3DV 2027)* (Vorabfassung 2025 unter *arXiv:2508.05899*). https://arxiv.org/abs/2508.05899  
  Untersuchung sprach- und bildgestützter 3D-Szenenkomposition mit geordneter Zerlegung nach Objektgröße, realen Metermaßen und gezielter Einzelbearbeitung (Hintergrund zur Bauliste im 3D-Studio).
- **Fritzsche, M. (2016).** *Interfaces – Kunstpädagogik und digitale Medien. Theoretische Grundlegung und fachspezifische Praxis.* München: kopaed.  
  Grundlagenarbeit zum Interface als Filter und Möglichkeitsraum im Kunstunterricht.
- **Lin, Y.-J. (2025).** Curious Encounters with AI: A Diffractive Understanding of Art Education Practices in an Era with Generative AI. *Visual Arts Research*, 51(1), 123–135. https://doi.org/10.5406/21518009.51.1.14  
  Fallstudie zu Urheberschaft und verantwortlicher Grenzziehung in jeder Werkphase generativer und manueller Bildproduktion (Wettbewerbsdebatte an der Fu-Hsin Trade and Arts School, Taiwan). Der Aufsatz verbindet relationale Praxisanalyse mit der im Bildungssystem subjektzentrisch verfassten Verantwortlichkeit (im Forschungsregal der Plattform).
- **Luo, J., Tang, J., Lu, R., & Zeng, G. (2026).** SceneAssistant: A Visual Feedback Agent for Open-Vocabulary 3D Scene Generation. *arXiv:2603.12238*. https://arxiv.org/abs/2603.12238  
  Nachweis, dass Sprachmodelle bei der Gesamterzeugung kompletter 3D-Szenen in einem Schritt scheitern und erst schrittweise Einzeloperationen belastbare Raumaufbauten ermöglichen (Hintergrund zur Einzelobjekt- und Einzelschritt-Regel im 3D-Studio).
- **Meyer, T., & Jörissen, B. (2018).** Post Internet Art Education. Ästhetische Bildung, Post-Digitalität und ihre Subjekte. *Kunst + Unterricht*, 425/426, 88–90.  
  Fachdidaktische Einordnung künstlerischen Arbeitens unter Bedingungen vernetzter digitaler Medien.
- **Ning, Y., Ye, J., Wu, Z., Sun, Y., Zhu, Y., Li, X., Zhang, W., & Liu, H. (2026).** VibeWorlding: Can Multimodal Agents Construct 3D Open Worlds End-to-End? *arXiv:2608.15265*. https://arxiv.org/abs/2608.15265  
  Empirische Auswertung multimodaler 3D-Agenten, der zufolge Modelle Koordinaten im Raum unzuverlässig setzen und bei Bibliotheksabrufen Objektklassen verwechseln (Hintergrund zur Berechnung räumlicher Lagebezüge durch das Fenster und zur offenen Vorschau in der Bauliste).
- **Park, Y. S. (2024).** White Default: Examining Racialized Biases Behind AI-Generated Images. *Art Education*, 77(4), 36–45. https://doi.org/10.1080/00043125.2024.2330340  
  Kunstpädagogischer Ansatz zum kritischen Lesen KI-generierter Bildserien auf unmarkierte Standardnormen („White Default“) und rassifizierte Stereotype mit Leitfragen für den Unterricht (im Forschungsregal der Plattform).
- **Peña, E., & James, K. (2016).** A Glitch Pedagogy: Exquisite Error and the Appeal of the Accidental. *Journal of the Canadian Association for Curriculum Studies*, 14(1), 108–127. https://doi.org/10.25071/1916-4467.40306  
  Beitrag dazu, wie Brüche, Abweichungen und Zufälle digitaler Verfahren in gestalterischen und bildenden Prozessen produktiv gewendet werden können (im Forschungsregal der Plattform).
- **Vartiainen, H., Kahila, J., Tedre, M., López-Pernas, S., & Pope, N. (2025).** Enhancing children's understanding of algorithmic biases in and with text-to-image generative AI. *New Media & Society*, 27(9), 5342–5368. https://doi.org/10.1177/14614448241252820  
  Empirische Unterrichtsstudie mit Schülerinnen und Schülern zu Text-zu-Bild-Generatoren und zum Verstehen datenbedingter Verzerrungen (im Forschungsregal der Plattform).
- **Xu, R., Zhu, X., Ying, J., Dong, D., Ji, Y., & Tan, X. (2026).** MUSE: Agentic 3D Scene Authoring via Memory-Grounded Incremental Requirement Satisfaction. *arXiv:2606.14168*. https://arxiv.org/abs/2606.14168  
  Untersuchung mehrstufiger 3D-Szenenbearbeitung, in der spätere Agentenschritte frühere Ergebnisse ohne streng inkrementelle Begrenzung beschädigen (Hintergrund zum additiven Listenaufbau und zum Einzelschritt-Dialog im 3D-Studio).
- **Yang, Y., Sun, F.-Y., Weihs, L., VanderBilt, E., Herrasti, A., Han, W., Wu, J., Haber, N., Krishna, R., Liu, L., Callison-Burch, C., Yatskar, M., Kembhavi, A., & Clark, C. (2024).** Holodeck: Language Guided Generation of 3D Embodied AI Environments. *Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR 2024)*. https://arxiv.org/abs/2312.09067  
  Systemstudie zur sprachgesteuerten 3D-Raumerzeugung, deren Anhang kulturelle Stereotyp-Ergänzungen bei automatischer Prompt-Zerlegung dokumentiert (Hintergrund zum Verbot ungefragter Ausschmückungen und zur offenen Prüfung der Bauliste vor dem Laden).

---
<!-- /place:01 -->
