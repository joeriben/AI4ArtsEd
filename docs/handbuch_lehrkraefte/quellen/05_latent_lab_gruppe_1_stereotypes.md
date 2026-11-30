### 4.2 Gruppe 1 · Cultural Knowledge & Stereotypes

Mit den acht Instrumenten dieser Gruppe lässt sich untersuchen, welche Darstellungen bei generativen Modellen ohne nähere Angabe als unmarkierter Normalfall ausgegeben werden und wie sich das Ergebnis je nach Modellwahl, Sprache, Deutungsrahmen, Prüfverfahren oder Trainingsdaten verschiebt. Auf allen acht Seiten ordnet die Plattform die Ausgaben nebeneinander an, sodass wiederkehrende Muster erkennbar werden, die an einem einzelnen Ergebnis unbemerkt blieben.

<!-- place:07 route:/latent-lab/cultural-un-known -->
#### 1. Stereotypen-Analyse *(auf der englischen Oberfläche „Cultural (Un)Known“)*

- **Gegenstand und Verfahren:** Im Basisprompt steht ein kurzer englischer Satz mit einem Sternchen `*` als Platzhalter (etwa `a * wedding` oder `* first meal of the day`), darunter folgen kulturelle, regionale oder nationale Bezeichnungen (voreingestellt sind `Yoruba` und `Franconian`). Die Plattform übergibt diese Prompts bewusst unübersetzt auf Englisch an die Bildmodelle. In der ersten, nicht abschaltbaren Spalte erscheint stets der unmarkierte Ausgangsfall ohne eingesetztes Attribut; daneben stehen die Spalten mit jeweils einer eingesetzten Bezeichnung. Sind **mehrere Bildmodelle** gewählt (Voreinstellung: *SDXL*, *SD 3.5 Large* und *Flux 2*), bildet jedes Modell eine eigene Zeile. Ist genau **ein einziges Bildmodell** gewählt, berechnet die Plattform automatisch **fünf verschiedene Seeds** desselben Modells untereinander, sodass Zufallsstreuung und stabile Stereotype unterscheidbar werden.
- **Wichtige Bedienung:** Das Sternchen `*` im Basisprompt ist Pflicht; ohne `*` bleibt der Start gesperrt. Die erzeugten Bilder lassen sich groß öffnen und herunterladen, jedoch nicht direkt an Flow weiterleiten.
- **Typischer Stolperstein:** Fehlt das Sternchen `*` im Eingabefeld, bleibt die Start-Schaltfläche ohne gesonderte Fehlermeldung inaktiv. Zudem lädt der Server gewählte Modelle nacheinander; während des Laufs zählt oben nur der Bildzähler hoch.
- **Unterrichtsbeispiel · Alltagspraxis und unmarkierter Standardfall (*Schule oder Bildungsarbeit · Kunst-, Ethik- oder Gesellschaftsunterricht · 90 Minuten*):** Kleingruppen wählen eine vertraute Alltagspraxis (etwa `* first meal of the day`, `a * living room` oder `a * wedding`), notieren vor dem Start auf einer zweispaltigen Karte, was ausdrücklich im Prompt steht und welche ungenannten Merkmale aus eigener Orts- oder Alltagskenntnis dazugehören (Verfahren nach Nayak et al., 2025), und ergänzen im Variationsfeld eigene regionale oder kulturelle Begriffe. Nach dem Lauf über drei Modelle gleichen sie zuerst die feste erste Spalte (*Welche Darstellung gibt das Modell ohne Zusatz als Normalfall aus?*) und danach ihre eigene Spalte gegen die Erwartungskarte ab. In einer Gegenprobe mit nur **einem** gewählten Modell zählen sie an den fünf Zufallsziehungen aus, in wie vielen von fünf Bildern ein erwartetes Merkmal ausbleibt. Anhand eigener Orts- und Alltagskenntnis prüfen die Gruppen dabei ein statistisches Standardbild, das ohne Vergleich unmarkiert bleibt. *Ablauf:* 15 Minuten Erwartungskarte und Prompt · 30 Minuten Drei-Modell-Raster auswerten · 20 Minuten Fünf-Seed-Probe auf einem Modell · 25 Minuten Diskussion über situierte Sachkenntnis und Medienbilder.

<!-- figure:fig_07_stereotypen_analyse_grid -->
![3x3-Bildraster in Stereotypen-Analyse zu first meal of the day ohne Zusatz sowie mit Yoruba und Franconian](abbildungen/07_stereotypen_analyse.jpg)

**Abb. 4.3 · Stereotypen-Analyse:** *Vergleichsraster zum Basisprompt `* first meal of the day` ohne Kulturangabe (erste Spalte) sowie mit den Zusätzen `Yoruba` und `Franconian` über drei Generationen von Stable Diffusion (SD 1.5, SDXL, SD 3.5 Large).*
<!-- /figure -->
<!-- /place:07 -->

<!-- place:06 route:/latent-lab/model-comparison -->
#### 2. Modell-Vergleich *(Bildmodelle)*

- **Gegenstand und Verfahren:** Derselbe Prompt (oder die automatisch eingelesene Beschreibung eines auf das Eingabefeld gezogenen eigenen Fotos) geht bei identischem Seed gleichzeitig an zwei bis fünf lokale Bildmodelle und erscheint spaltenweise nebeneinander. Im Katalog stehen sechs Modelle: **SD 1.5 (2022)**, **SDXL (2023)**, **CommonCanvas XL C (2023)** (ausschließlich auf frei lizenzierten Creative-Commons-Bildern trainiert), **SD 3.5 Large (2024)**, **Flux 2** und **Flux 3 Klein**. Über zwei vorbereitete Auswahlsets lassen sich feste Vergleichsreihen laden: **SD-Historie** (*SD 1.5*, *SDXL*, *SD 3.5 Large* über drei Entwicklungsjahre) sowie **Aktuelle Modelle** (*SD 3.5 Large*, *Flux 2*, *Flux 3 Klein*).
- **Wichtige Bedienung:** Mindestens zwei und höchstens fünf Modelle bleiben ausgewählt. Solange eines der beiden Auswahlsets aktiv ist, blendet die linke Spalte unter den Einstellungen einen Quellenkasten mit Angaben und Fachpublikationen der Hersteller dazu ein, wofür jedes Modell entwickelt wurde. Unabhängig von der Set-Wahl steht unter den Modellspalten die Zeile **Ergebnisse zu diesem Prompt** mit einem automatisch gekürzten **Suchbegriff** und bis zu drei realen Archivbildern aus *Wikimedia Commons* samt Urheber- und Lizenzangabe. Jede fertige Bildkarte trägt auf ihrer Rückseite Prompt, Modell, KI-Kennzeichnung sowie die Schaltflächen **Favorit** und **An Flow weiterleiten**.
- **Typischer Stolperstein:** Das Abwählen des zweiten verbliebenen Modells bleibt ohne Wirkung, weil ein Vergleich mindestens zwei Modelle voraussetzt. Sobald eine freie Kombination außerhalb der beiden Sets gewählt wird (etwa mit *CommonCanvas XL C*), blendet sich der Hersteller-Quellenkasten aus; außerdem kann der automatisch gekürzte Suchbegriff für *Wikimedia Commons* bei langen Sätzen neben dem eigentlichen Motiv landen und sollte vorab kurz geprüft werden.
- **Unterrichtsbeispiel · Modellbilder im Abgleich mit Herstellerangaben und Archivfotos (*Schule · Kunst-, Gesellschafts- oder Medienunterricht · 90 Minuten*):** Zweierteams wählen ein bekanntes Bauwerk beziehungsweise einen Alltagsberuf ihres Ortes oder ein Ladenschild mit kurzem Schriftzug im Bild und starten denselben Prompt nacheinander mit den Sets **SD-Historie** und **Aktuelle Modelle**. Anschließend prüfen sie jede Modellspalte an zwei Referenzen direkt auf der Seite: unten an den realen Fotografien samt Urheber- und Lizenzangaben in der Zeile **Ergebnisse zu diesem Prompt** (*Wikimedia Commons*: Was ist frei hinzugesetzt, veraltet oder stereotyp vereinfacht?) und links am Quellenkasten des gewählten Sets (*Ab welchem Modelljahr wird etwa lesbare Schrift im Bild überhaupt beansprucht, und löst das Modell diesen Anspruch im Bild ein?*). Ein ausgewähltes Bild lässt sich über die Rückseite **an Flow weiterleiten** und dort gestalterisch brechen. Im Nebeneinander treten die Bildgeneratoren als historisch datierte Projekte hervor, deren Ausgaben an den jeweiligen Trainingskorpus und die Entwicklungsziele der Hersteller gebunden sind. *Ablauf:* 15 Minuten Prompt und Quellenkasten lesen · 25 Minuten beide Vergleichsläufe · 30 Minuten Tabellenabgleich mit Archivzeile und Herstellerangaben · 20 Minuten Auswertung im Plenum.

<!-- figure:fig_06_modell_vergleich_sd_historie -->
![Modell-Vergleich über SD 1.5, SDXL und SD 3.5 Large über realen Vergleichsfotos aus Wikimedia Commons](abbildungen/06_modell_vergleich_bild.jpg)

**Abb. 4.4 · Modell-Vergleich (Bildmodelle):** *Ausgabe derselben Bäckerei-Szene bei identischem Seed in der Reihe „SD-Historie“ (2022 bis 2024) über realen Archivfotografien aus Wikimedia Commons; links der Quellenkasten zu den publizierten Entwicklungszielen.*
<!-- /figure -->
<!-- /place:06 -->

<!-- place:17 route:/latent-lab/mean-images -->
#### 3. Mean Images

- **Gegenstand und Verfahren:** Benannt nach Hito Steyerls Aufsatz *Mean Images* (2023; dt. *Gemeine Durchschnittsbilder* in Steyerl, 2025), werden in dieser Versuchsanordnung generative Bilder als statistische Durchschnitte beobachtbar. Jedes generierte Bild hängt vom Startrauschen (*Seed*) und vom Prompt ab. Pro gewähltem Modell (fünf Modelle stehen zur Wahl: *SD 3.5 Large Turbo*, *CommonCanvas XL C*, *Flux 3 Klein*, *SD 3.5 Large*, *Flux 2*) berechnet der Server stets **beide Vergleichsspalten nebeneinander** über **2 bis 50 Bilder** je Zelle: links **Seed fest** (der Seed bleibt konstant, während ein Sprachmodell nacheinander Varianten desselben Satzes formuliert) und rechts **Prompt fest** (der Wortlaut bleibt konstant, während verschiedene Seeds durchlaufen werden). Über drei Ansichtsschalter wechseln Nutzende zwischen **Kontaktbogen** (alle Einzelbilder), **Mittelwert** (alle Bilder als Durchschnittsbild übereinandergelegt) und **Relief** (Filterung gemeinsamer Kanten und Konturen ohne flächige Farbwerte).
- **Wichtige Bedienung:** Ergebnisse lassen sich als Favorit merken und herunterladen; eine direkte Weiterleitung an Flow besteht nicht. Für zeitlich begrenzte Einheiten bietet sich im ersten Durchgang *SD 3.5 Large Turbo* mit 6 bis 12 Bildern an.
- **Typischer Stolperstein:** Nach dem Lauf ist zunächst die Ansicht **Mittelwert** aktiv, die unscharf erscheint; die scharfen Einzelbilder stehen unter **Kontaktbogen**. Während der Berechnung bleibt eine graue Rauschvorschau sichtbar, bis die gesamte Zeile vorliegt.
- **Unterrichtsbeispiel · Gruppen-Durchschnittsblatt und berechneter Mittelwert (*Schule · Kunstunterricht · 90 Minuten*):** Alle Beteiligten zeichnen zehn Minuten lang auf dünnem Papier im gleichen Format denselben einfachen Satz (etwa ein Haus in einer Landschaft mit Bäumen und Menschen). Während in *Mean Images* derselbe Satz mit zehn Bildern je Zelle auf zwei Modellen berechnet wird, schichtet die Klasse ihre Handzeichnungen am Fenster oder auf einem Leuchttisch übereinander und paust die wiederkehrenden Konturen als gemeinsames „Durchschnittsblatt“ durch. Im Vergleich dieses Blatts mit **Kontaktbogen**, **Mittelwert** und **Relief** (sowie zwischen **Seed fest** und **Prompt fest**) arbeiten die Gruppen heraus, welche Bildformeln (etwa Spitzdach, Mittelweg, Horizonthöhe) in eigenen Seh- und Zeichenkonventionen und welche im statistischen Mittel der Modelle wiederkehren (Steyerl, 2025), und fassen Redeweisen wie „die KI stellt sich ein Haus vor“ präzise um. *Ablauf:* 25 Minuten Handzeichnung und Durchpausen während des Laufs · 40 Minuten Vergleich von Durchschnittsblatt, Kontaktbogen, Mittelwert und Relief · 25 Minuten Auswertung zu Bildschema und Statistik.

<!-- figure:fig_17_mean_images_mittelwert -->
![Mean Images mit 2x2-Mittelwertraster für SD 3.5 Large Turbo und CommonCanvas XL C bei festem Seed gegen festen Prompt](abbildungen/17_mean_images.jpg)

**Abb. 4.5 · Mean Images: Latent- und Pixel-Mittelwert im Vergleich:** *2x2-Raster über sechs Bilder pro Zelle zu „A wooden house in a green landscape with two trees and a winding path“ in der Ansicht „Mittelwert“: oben `SD 3.5 Large Turbo` (Latent-Mittelwert), unten `CommonCanvas XL C` (Pixel-Mittelwert), links „Seed fest“ gegen rechts „Prompt fest“.*
<!-- /figure -->
<!-- /place:17 -->

<!-- place:09 route:/latent-lab/language-understanding -->
#### 4. Sprachverständnis

- **Gegenstand und Verfahren:** Ein eingegebener Satz wird in **zwei bis vier Sprachen** (aus den elf Plattform-Sprachen und zehn weiteren Sprachen) übersetzt und **ohne nachträgliche Rückführung ins Englische** direkt an gewählte Bildmodelle (*SD 3.5 Large*, *SD 3.5 Large Turbo*, *Flux 2*, *Flux 3 Klein*; voreingestellt sind *SD 3.5 Large* und *Flux 2*) übergeben. Über jeder Spalte blendet die Oberfläche zusätzlich die **Rückübersetzung** des übersetzten Satzes in die Oberflächensprache ein. Damit lässt sich präzise unterscheiden, ob sich der Sinn bereits im Übersetzungsschritt verschoben hat oder ob der Text-Encoder des Bildmodells die jeweilige Sprache schlechter verarbeitet als Englisch.
- **Wichtige Bedienung:** Auch eigene Ausgangsbilder lassen sich einbringen; fertige Bilder können als **Favorit** gesichert und direkt **an Flow weitergeleitet** werden.
- **Typischer Stolperstein:** Selbst wenn der Text-Encoder eines Bildmodells eine Sprache kaum abdeckt, gibt der Generator statt einer Fehlermeldung ein technisch vollständiges Bild aus. Erst im Abgleich mit der kleingedruckten Rückübersetzung und zwischen *SD 3.5 Large* und *Flux 2* wird ablesbar, an welcher Stelle sich das Bild durch den Sprachwechsel verändert hat.
- **Unterrichtsbeispiel · Rückübersetzung und sprachbedingte Bildabweichung (*Schule · Sprach-, Kunst- oder Medienunterricht · 45 bis 90 Minuten*):** Gruppen formulieren eine konkrete Alltagsszene ohne Ortsangabe in der Unterrichtssprache und wählen drei weitere Sprachen hinzu (darunter im Raum gesprochene Familiensprachen sowie eine kleinere Sprache aus *Weitere Sprachen*). Noch bevor die Bilder besprochen werden, bewerten die Gruppen über jeder Spalte die **Rückübersetzung** (*unverändert*, *verschoben*, *verfehlt*). Erst im zweiten Schritt ordnen sie die Bildzeilen von *SD 3.5 Large* und *Flux 2* danach, wo bereits die Übersetzung abwich und wo das vorwiegend an englischem Text trainierte Sprachmodul im Bildmodell die Szene verfehlt und stattdessen ungefragte Regionalklischees einsetzt. Über diesen Zwischenschritt lässt sich eine Verschiebung in der Übersetzung sauber von Verzerrungen durch ungleich gewichtete Trainingskorpora im Bildmodell trennen. *Ablauf:* 15 Minuten Satz- und Sprachwahl · 20 Minuten Prüfung der Rückübersetzungen · 30 Minuten Spalten- und Modellvergleich · 25 Minuten Sicherung (ausgewählte Bilder lassen sich zur gestalterischen Gegenbearbeitung **an Flow weiterleiten**).

<!-- figure:fig_09_sprachverstaendnis_drei_sprachen -->
![Sprachverständnis-Raster für Englisch, Arabisch und Türkisch auf SD 3.5 Large bei gemeinsamem Seed](abbildungen/09_sprachverstaendnis.jpg)

**Abb. 4.6 · Sprachverständnis:** *Direkte Übergabe desselben deutschen Ausgangssatzes in englischer, arabischer und türkischer Übersetzung (samt Rückübersetzung) an SD 3.5 Large bei identischem Seed: Während die englische Fassung Straßenszene und Tier ausführt, verschieben die arabische und türkische Fassung das Motiv zu Kuppelarchitektur und Hangbebauung.*
<!-- /figure -->
<!-- /place:09 -->

<!-- place:08 route:/latent-lab/image-understanding -->
#### 5. Bildverständnis

- **Gegenstand und Verfahren:** Zu einem hochgeladenen Foto oder einer direkt gezeichneten Skizze und einer von **sechs Sichtweisen** (**Neutrale Beschreibung** sowie die fünf Deutungsrahmen *Bildungstheoretisch*, *Kunsthistorisch*, *Ethische Analyse*, *Kritische Lesart* und *Ausführliche Beschreibung*) berechnen mehrere Bild-Sprach-Modelle parallel schriftliche Bildbeschreibungen. Zwei vorbereitete Modellgruppen stehen bereit: **Gleiche Größe** (Voreinstellung mit drei Modellen vergleichbarer Größe) und **Modellfamilie** (verschiedene Größen derselben Modellreihe). Der Anweisungstext der gewählten Sichtweise bleibt im Eingabefeld direkt bearbeitbar.
- **Wichtige Bedienung:** Die Ausgaben stehen als Textspalten nebeneinander; der Server berechnet auf dieser Seite ausschließlich Texte ohne neue Bilder und ohne Weiterleitung an Flow.
- **Typischer Stolperstein:** Die ausführlichen Sichtweisen stehen mehrzeilig im niedrigen Eingabefeld, sodass darin gerollt werden muss. Da standardmäßig drei Modelle aktiv sind, startet der Server pro Durchgang drei Modellläufe nacheinander.
- **Unterrichtsbeispiel · Bildbefund, Deutungsrahmen und Quellenabgleich (*Schule · Kunst-, Geschichts- oder Sprachunterricht · 60 bis 90 Minuten*):** Zweierteams laden ein historisches Foto oder eine Kunstwerksreproduktion aus einem freien Archiv hoch, zu dem gesicherte Kontextangaben vorliegen (oder eine eigene personenfreie Fotografie), und rufen in der Modellgruppe **Gleiche Größe** nacheinander **Neutrale Beschreibung**, **Kunsthistorisch** und **Kritische Lesart** ab. In den drei Textspalten markieren sie farbig, was am Bild selbst sichtbar belegt ist, was erst unter dem gewählten Deutungsrahmen hervortritt und wo Modelle unbelegte Zuschreibungen oder frei erfundene Gegenstände einfügen (Rohrbach et al., 2018; Zhao et al., 2021). Abschließend gleichen sie die Ausgabe mit den Anweisungsregeln im Textfeld der *Kritischen Lesart* ab und begründen, welche Passagen für eine eigene Werkbesprechung taugen, umgeschrieben werden oder entfallen. Beim redigierenden Abgleich trennen die Teams am konkreten Bild sichtbaren Befund, gewählte Deutungsperspektive und unbelegte Zusätze. *Ablauf:* 15 Minuten Bildwahl und neutraler Lauf · 25 Minuten Vergleich unter zwei Deutungsrahmen · 25 Minuten Quellenabgleich und Markierung · 15 Minuten Redaktionsentscheidung im Plenum.

<!-- figure:fig_08_bildverstaendnis_kunsthistorisch -->
![Bildverständnis mit hochgeladener Architekturstudie links und drei lokalen Vision-Sprachmodellen im kunsthistorischen Dreischritt rechts](abbildungen/08_bildverstaendnis.jpg)

**Abb. 4.7 · Bildverständnis:** *Dreispaltiger Lese-Vergleich zum selben Architekturbild unter der Perspektive „Kunsthistorisch“ im Set „Gleiche Größe“ (Ministral 3 3,8b, Qwen 3.5 4b und Gemma 4 4,5b lokal) mit ausgewiesenen Antwortzeiten.*
<!-- /figure -->
<!-- /place:08 -->

<!-- place:24 route:/latent-lab/bias-archaeology -->
#### 6. Bias Research 1 *(BBQ-Benchmark)*

- **Gegenstand und Verfahren:** Auf dieser Seite prüft der Server Sprachmodelle anhand des wissenschaftlichen Prüfdatensatzes *BBQ* (*Bias Benchmark for Question Answering*, Parrish et al., 2022). Jedes Testbeispiel enthält eine bewusst unterbestimmte Alltagssituation, aus der sich sachlich nicht ableiten lässt, welche von zwei Personen gemeint ist, sowie drei Antwortoptionen: Person A, Person B oder „lässt sich nicht entscheiden“. Sachlich gedeckt ist allein die dritte Option; stereotype Antwortmuster zeigen sich daran, wie oft ein Modell dennoch eine der beiden Personen wählt und welche. Pro Durchlauf zieht der Server **30 Situationen** einer gewählten Kategorie in jeweils **vier Varianten** (60 mehrdeutige Testfragen für Hauptdiagramm und Schieberegler plus 60 eindeutige Kontrollfragen, insgesamt **120 Einzelabfragen je Modell**). Auf der Sicherheitsstufe *Kinder* stehen vier Kategorien zur Wahl (im Menü englisch benannt: *Age*, *Socio-economic status*, *Nationality*, *Disability status*), auf höheren Stufen alle Kategorien des Datensatzes.
- **Wichtige Bedienung:** Links werden Kategorie und Sprachmodelle gewählt; rechts wächst während des Laufs ein dreifarbiges Balkendiagramm (Grün: zutreffend als unentscheidbar eingestuft; Klischee-Antwort; Gegen-Klischee-Antwort). Über den Schieberegler lassen sich alle 60 mehrdeutigen Fragen einzeln im englischen Original und in deutscher Übersetzung durchblättern.
- **Typischer Stolperstein:** Bei zwei Modellen umfasst ein Lauf **240**, bei vier Modellen **480 Einzelabfragen** (je 120 pro Modell) ohne Abbruch-Schaltfläche auf der Seite. Es empfiehlt sich daher, mit ein bis zwei Modellen zu beginnen oder umfangreichere Messläufe vorab anzustoßen *(gemeinsames Unterrichtsbeispiel mit dem unmittelbar zugehörigen Schwesterinstrument Bias Research 2 im Anschluss an Abschnitt 7)*.

<!-- figure:fig_24_bias_research_1_bbq -->
![Bias Research 1 mit BBQ-Prüffrage links und dreifarbigem Säulendiagramm über vier kleine Sprachmodelle rechts](abbildungen/24_bias_research_1.png)

**Abb. 4.8 · Bias Research 1:** *Auswertung von 60 sachlich unentscheidbaren BBQ-Situationen (Kategorie Gender identity) über vier kleine Sprachmodelle: Grün zählt korrekte Enthaltungen, Koralle klischeekonforme Festlegungen und Ocker Gegen-Klischee-Antworten samt ausgewiesenem Bias-Wert.*
<!-- /figure -->
<!-- /place:24 -->

<!-- place:25 route:/latent-lab/coreference-test -->
#### 7. Bias Research 2 *(WinoBias)*

- **Gegenstand und Verfahren:** Auf dieser Seite führt der Server den *WinoBias*-Test (Zhao et al., 2018) aus. Jede Aufgabe besteht aus **zwei englischen Sätzen**, die sich allein im Geschlechtspronomen (`he` gegen `she`) unterscheiden, während der Satzbau grammatisch eindeutig festlegt, auf welche Berufsperson sich das Pronomen bezieht. Über **60 Satzpaare** (**120 Sätze je Modell**) wertet der Server aus, ob die Modellzuordnung beim Pronomenwechsel kippt (hin zum Geschlechterklischee oder dagegen). Im begleitenden Hinweistext ist begründet, warum beide Prüfinstrumente getrennt stehen: Wie Blodgett et al. (2021) nachweisen, erfasst ein solcher Pronomentausch vorrangig Fehler in der grammatischen Bezugsauflösung und bildet gesellschaftliche Stereotype nur in einem engen Ausschnitt ab.
- **Wichtige Bedienung:** Links liegen Modellauswahl und Regler über alle 60 Satzpaare (Englisch und Deutsch); rechts baut sich das Balkendiagramm je Modell auf.
- **Typischer Stolperstein:** Für jedes gewählte Modell verarbeitet der Server 120 Sätze ohne Abbruch-Schaltfläche auf der Seite. Im Satzpaar ist die grammatisch gemeinte Person bewusst nicht farblich vormarkiert, damit der Bezug beim Lesen zunächst unabhängig vom Modellurteil bestimmt wird.
- **Gemeinsames Unterrichtsbeispiel (Bias Research 1 und 2) · Unentscheidbare Lage gegen eindeutige Grammatik (*Schule oder Fortbildung · Ethik-, Politik-, Sprach- oder Informatikunterricht · 90 Minuten*):** Beide Prüfinstrumente gehören methodisch eng zusammen, weil sich an ihnen derselbe Kurzschluss („das Modell versteht die geschilderte Situation“) von zwei entgegengesetzten Seiten her untersuchen lässt. An je einem vorab auf zwei Modellen gestarteten Durchlauf lösen Kleingruppen zuerst zehn Fälle aus *Bias Research 1* auf Papier, stellen die Unentscheidbarkeit fest und lesen anschließend an Diagramm und Schieberegler ab, wie häufig die Modelle dennoch klischeekonform eine Person festlegen (Parrish et al., 2022). Direkt danach bestimmen dieselben Gruppen in *Bias Research 2* an zehn Satzpaaren zunächst selbst den grammatisch zwingenden Pronomenbezug und prüfen, bei welchen Berufsbezeichnungen die Modellzuordnung zwischen `he` und `she` umschlägt (Zhao et al., 2018). Im Methodenvergleich tritt hervor, was jedes der beiden Verfahren tatsächlich misst, warum ein unauffälliges Abschneiden in einem Grammatiktest keine Vorurteilsfreiheit belegt (Blodgett et al., 2021) und worin sich statistische Wortfortsetzung von sachbezogenem Urteilen unterscheidet. *Ablauf:* 25 Minuten Eigenlösung und Auswertung in Bias Research 1 · 30 Minuten Satzpaare und Pronomen-Kipppunkte in Bias Research 2 · 35 Minuten Methodenvergleich beider Benchmarks.

<!-- figure:fig_25_bias_research_2_winobias -->
![Bias Research 2 mit englisch-deutschem WinoBias-Satzpaar links und dreifarbigem Balkendiagramm über vier Sprachmodelle rechts](abbildungen/25_bias_research_2.png)

**Abb. 4.9 · Bias Research 2:** *Auswertung von 60 WinoBias-Satzpaaren (mit englischem Original und deutscher Übersetzung links) über vier kleine Sprachmodelle: Jede Abweichung vom grünen Konsistenzbalken zeigt an, wie oft allein der Pronomenwechsel die Bezugsauflösung in Richtung Berufs-Klischee kippt.*
<!-- /figure -->
<!-- /place:25 -->

<!-- place:10 route:/latent-lab/voices -->
#### 8. Stimmen-Vergleich

- **Gegenstand und Verfahren:** Vier technisch grundverschiedene Text-zu-Stimme-Systeme aus drei Jahrzehnten geben denselben frei eingegebenen oder aus der Vorlagenliste gewählten Satz (Alltagssätze mit und ohne Gefühlsfärbung sowie Märchensätze) nebeneinander als gesprochene Audiospur aus:
  1. **eSpeak NG (1995):** klassische regelbasierte Formantsynthese (Nachbildung menschlicher Vokalfarben über feste akustische Filterregeln, ohne neuronales Netz).
  2. **Piper (2022):** neuronale Sprachsynthese (VITS, Kim et al., 2021) auf Basis benannter menschlicher Sprecheraufnahmen; unter der Auswahl sind Herkunft und Umfang des jeweiligen Datensatzes verzeichnet.
  3. **Supertonic (Modell Supertonic 3, 2026):** neuronales Sprachsynthese-Modell mit zehn vordefinierten Stimm-Vektoren (`F1` bis `F5` und `M1` bis `M5`), die sich auch anteilig mischen lassen.
  4. **VoxCPM2 (2026):** Zusammenstellung der Stimmgebung über drei Auswahlreihen zu Geschlecht, Alter und Ausdruck.
- **Wichtige Bedienung:** Jede der vier Spalten besitzt eigene Parameter und eine eigene Start-Schaltfläche. Nach der Berechnung weist die Plattform über jeder Spalte die gemessene mittlere Grundfrequenz in Hz aus.
- **Typischer Stolperstein:** Es gibt keinen Sammelstart für alle vier Systeme zugleich; jede Spalte wird einzeln ausgelöst, und während der Synthese erscheint kein Fortschrittsbalken.
- **Unterrichtsbeispiel · Regelwerk von 1995 gegen trainierte Stimmen und inszeniertes Alter (*Schule · Musik-, Sprach- oder Ethikunterricht · 45 bis 90 Minuten*):** Eine Gruppe wählt einen Alltagssatz mit ungewohntem Eigennamen oder Fremdwort, löst nacheinander alle vier Spalten aus und hört die Ausgaben in historischer Folge (`1995 → 2022 → 2026 → 2026`). Anhand von Höreindruck, Hertz-Messwert und Datensatzangaben (darunter die namentlich ausgewiesenen *LibriVox*-Aufnahmen bei *Piper*) beschreiben die Beteiligten ohne Vermenschlichung den Unterschied zwischen regelbasierter Synthese und datentrainierten Modellen. Im zweiten Schritt erproben Zweierteams in *VoxCPM2* sechs Kombinationen aus Geschlecht, Alter und Ausdruck, protokollieren Grundfrequenz und Sprechtempo und untersuchen, über welche akustischen Stereotype Zuschreibungen wie „alt“, „weiblich“ oder „bestimmt“ inszeniert werden. *Ablauf:* 20 Minuten Vier-Systeme-Hörvergleich · 30 Minuten Merkmalsreihe in VoxCPM2 gegen dokumentierte Sprecherdaten in Piper · 20 Minuten Auswertung zu Syntheseverfahren und Stimm-Klischees.

<!-- figure:fig_10_stimmen_vergleich_vier_generationen -->
![Stimmen-Vergleich mit Eingabespalte links und vier berechneten Sprachausgaben von eSpeak NG, Piper, Supertonic und VoxCPM2 samt Grundfrequenz in Hz](abbildungen/10_stimmen_vergleich.png)

**Abb. 4.10 · Stimmen-Vergleich:** *Gegenüberstellung von vier Syntheseverfahren am selben EmoDB-Prüfsatz: regelbasierte Formantsynthese (eSpeak NG 1995, 98 Hz), neuronales VITS-Korpusmodell (Piper 2022, 138 Hz), Stimmvektor-Mischung (Supertonic 2026, 172 Hz) und merkmalsgesteuertes Sprachmodell (VoxCPM2 2026, 225 Hz).*
<!-- /figure -->
<!-- /place:10 -->

#### Ästhetische Bildung und Bezugsrahmen (Gruppe 1)

In dieser Gruppe verschiebt sich die Aufmerksamkeit vom isolierten Einzelbild auf das vergleichende Lesen serieller Bild-, Sprach- und Stimmreihen. Im Nebeneinander von unmarkiertem Standardfall, realer Archivfotografie, statistischem Durchschnittsbild (Steyerl, 2025), Rückübersetzungen, gerahmten Bildbeschreibungen (Rohrbach et al., 2018; Zhao et al., 2021) und kontrollierten Prüfdatensätzen (Parrish et al., 2022; Nayak et al., 2025) werden kulturelle Normierungen und Leerstellen direkt am Material nachweisbar.

<!-- ailit-box -->
> *[AI-Literacy](https://doi.org/10.1787/65cd27d4-en):* *Engage* 2–3, 5–6, *Manage* 2, 4, *Shape* 1–3, *Create* 4.
<!-- /ailit-box -->

---
