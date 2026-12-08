### 4.3 Gruppe 2 · Diffusion Lab

In den sieben Instrumenten des **Diffusion Lab** sind die Zwischenstufen der Bildberechnung direkt zugänglich und veränderbar (überwiegend an *Stable Diffusion 3.5*, in *Denoising Archaeology* zusätzlich an *SDXL*). Vier technische Grundbegriffe kehren dabei wieder:

- **Encoder und Embedding:** Vor der eigentlichen Bildberechnung überführen vorgelagerte Sprachmodule (*Encoder*) den geschriebenen Prompt in Zahlenvektoren (*Embeddings*). *Stable Diffusion 3.5* kombiniert dafür drei parallele Encoder: zwei kontrastiv an Bild-Text-Paaren trainierte Kurztext-Encoder (**CLIP-L** und **CLIP-G**, jeweils bis 77 Token) sowie einen großen Sprach-Encoder (**T5**) für längere Satzbezüge.
- **Rauschen und Denoising:** Ein Diffusionsmodell beginnt mit einem Tensor aus Zufallsrauschen (festgelegt durch den **Seed**) und entrauscht diesen Zustand schrittweise (meist über 25 Schritte) entlang der Prompt-Vektoren.
- **Attention:** In jedem Schritt gewichtet das Netzwerk rechnerisch, wie stark einzelne Prompt-Token auf bestimmte Regionen des Bildgitters einwirken.
- **Ausgaben-Leiste (Läufe):** Mit Ausnahme der Drei-Achsen-Matrix *Encoder Fusion Workbench* legt die Plattform in allen sechs übrigen Instrumenten dieser Gruppe jeden abgeschlossenen Durchlauf in der ausklappbaren Leiste **Läufe** am unteren Bildschirmrand ab; fertige Bilder lassen sich dort als Favorit sichern oder an Flow übergeben.

<!-- place:19 route:/latent-lab/encoder-fusion -->
#### 1. Encoder Fusion

- **Gegenstand und Verfahren:** Im Normalbetrieb von *Stable Diffusion 3.5* belegen CLIP und T5 getrennte Abschnitte einer gemeinsamen Konditionierungstabelle. In *Encoder Fusion* sind gezielte Eingriffe in diese Verrechnung möglich: Über drei Regler (`a` für den CLIP-Block, `b` für das Einmischen der ersten 77 T5-Zeilen in den CLIP-Block und `c` für den T5-Block) sowie Umschalter für die T5-Zeilen (**Zeilen 0–511** oder **Zeilen 77–511**), den gepoolten Satzvektor (**pool CLIP** oder **pool 0**) und die aktiven CLIP-Encoder (derzeit englisch **clip-l**, **clip-g**, **both**) berechnet der Server auch stark extrapolierte Zwischenzustände jenseits der Trainingsverteilung. Sechs Voreinstellungen (*Standard*, *Nur CLIP*, *Nur T5*, *Surrealisierung 5*, *15* und *35*) stehen als feste Vergleichswerte bereit. Über ein Schema und eine Worttabelle stellt die Oberfläche live dar, welches Wortstück in welcher Tabellenzeile von CLIP und T5 liegt.
- **Wichtige Bedienung:** Über das Perspektiven-Symbol im Promptfeld lässt sich ein Ausgangstext optional vorab über eine Interception umformulieren; Seed und **CFG-Wert** (*Classifier-Free Guidance*, 1 bis 15: Stärke der Bindung an den Prompt) liegen unter *Erweiterte Einstellungen*.
- **Typischer Stolperstein:** Die Regler folgen einer nichtlinearen Skala (bis `±75`, oberhalb von `1` rasch ansteigend), weil erst hohe Extrapolationswerte die gewohnte Bildkohärenz aufbrechen; bei konstantem Seed bleiben die Stufen exakt vergleichbar.
- **Unterrichtsbeispiel · Fusionsreihe außerhalb der Trainingsverteilung (*Schule oder Medienwerkstatt · Kunstunterricht · 90 Minuten*):** Zweierteams geben einen schlichten Alltagssatz ein und berechnen bei festem Seed vier Bilder unter *Standard*, *Surrealisierung 5*, *15* und *35*. Anschließend beschreiben sie das verfremdete Ergebnis aus *Surrealisierung 15* möglichst genau in eigenen Worten und geben diese Beschreibung unter *Standard* ein: Im Vergleich unterscheiden die Teams einen bloß sprachlich benannten Stil von einer numerischen Extrapolation außerhalb des trainierten Vektorraums. Ein ausgewähltes Fusionsbild merken die Teams über das Stern-Symbol auf der Kartenrückseite in ihren eigenen Favoriten und ziehen es aus der Favoritenleiste in den Aktivkreis von **Flow**, führen es dort mit eigener Skizze oder Klangspur weiter und klären entlang der drei Stufen (Ausgangsbild, Fusionsbild, Weiterarbeit in Flow), welche bildnerischen Setzungen aus eigener Hand stammen. *Ablauf:* 25 Minuten Fusionsreihe bei festem Seed · 25 Minuten sprachlicher Nachbauversuch unter Standard · 25 Minuten Weiterarbeit in Flow · 15 Minuten gemeinsame Werkschau.

<!-- figure:fig_19_encoder_fusion_surrealisierung -->
![Encoder Fusion unter Surrealisierung 15 mit Konditionierungstabelle und geöffneter Läufe-Leiste](abbildungen/19_encoder_fusion.jpg)

**Abb. 4.12 · Encoder Fusion:** *Konditionierungstabelle und extrapolierte Bildausgabe unter „Surrealisierung 15“ (a = −14,00, b = 15,00, c = 1,00) neben dem Vergleichslauf unter „Standard“ in der geöffneten Leiste „Läufe“.*
<!-- /figure -->
<!-- /place:19 -->

<!-- place:23 route:/latent-lab/fusion-workbench -->
#### 2. Encoder Fusion Workbench *(in der Leiste „Enc. Fus. Workbench“)*

- **Gegenstand und Verfahren:** Während in *Encoder Fusion* einzelne Mischzustände berechnet werden, lassen sich in der *Workbench* Parameterkombinationen über drei frei belegbare Achsen systematisch durchlaufen (**X · Spalten**, **Y · Zeilen**, **Z · Regler (Durchfahrt)** beziehungsweise *Keine dritte Achse*). Jeder Achse lässt sich ein eigener Parameter zuweisen: *Prompt* (bis zu drei Texte, jeweils optional mit eigener *T5*-Anreicherung über *T5 erweitern*), *α (Fusionsstärke)*, *CFG*, *Entrauschungsfenster* (voreingestellt `Schritte 1–8`, `9–17`, `18–25`), *Eintrittsblock* (`0`, `10`, `23`), *Fusionsstrategie* (fünf Verfahren: *Centered Fade*, *Legacy*, *Dual Alpha*, *Slerp* und *Normalisiert*) oder *Seed*. Alle übrigen Größen bleiben über den gesamten Durchlauf konstant; unter *Fusionsformel (aktiv)* weist die Oberfläche die genaue Verrechnung von `core` und `tail` aus.
- **Wichtige Bedienung:** Nach **Sweep starten** baut die Plattform rechts das Raster aller Kombinationen aus X und Y auf; über den Z-Regler blättern Nutzende durch die dritte Achse und können einzelne Zellen herunterladen oder als Favorit sichern.
- **Typischer Stolperstein:** Sind fünf Strategien zugleich auf einer Achse aktiv, berechnet der Server bei einem einzigen Start **15 Zellen** nacheinander (die Gesamtzahl steht direkt am Startknopf). Für überschaubare Laufzeiten empfiehlt es sich, die dritte Achse zunächst auf *Keine dritte Achse* zu belassen und zwei Achsen mit je zwei bis drei Werten zu belegen.
- **Unterrichtsbeispiel · Wirkungsphasen im Drei-Achsen-Raster (*Schule · Kunst-, Mathematik- oder Informatikunterricht · 60 bis 90 Minuten*):** Gruppen legen bei festem Seed und moderater Fusionsstärke `α` auf **X · Spalten** die drei **Entrauschungsfenster** (`Schritte 1–8`, `9–17`, `18–25`), auf **Y · Zeilen** zwei **Fusionsstrategien** und stellen **Z** auf *Keine dritte Achse* (sechs Zellen gesamt). Vor dem Klick auf **Sweep starten** lesen sie unter *Fusionsformel (aktiv)* ab, wie die ersten 77 Positionen (`core`) und der T5-Rest (`tail`) gewichtet werden; nach dem Lauf protokollieren sie spaltenweise, ob der Eingriff im frühen Fenster die Raumaufteilung (*Komposition*), im mittleren die Gegenstände (*Semantik*) oder im späten lediglich die Oberflächenbeschaffenheit (*Detail*) verschiebt (Choi et al., 2022). *Ablauf:* 15 Minuten Achsenbelegung und Formelprüfung · 25 Minuten Sechs-Zellen-Sweep · 25 Minuten Vergleichstabelle über die drei Zeitfenster · 15 Minuten Auswertung im Plenum.

<!-- figure:fig_23_encoder_fusion_workbench_sweep -->
![Encoder Fusion Workbench mit Achsenwahl links und vollständigem 15-Bilder-Raster über Fusionsstrategien und Entrauschungsfenster rechts](abbildungen/23_encoder_fusion_workbench.jpg)

**Abb. 4.13 · Encoder Fusion Workbench:** *Zweidimensionaler Sweep (5 × 3 Zellen) über fünf Fusionsstrategien zwischen CLIP und T5 (Spalten) und drei Entrauschungsfenster von Schritt 1 bis 25 (Zeilen): Eingriffe in den frühen Kompositionsschritten 1 bis 8 lösen den Bildaufbau auf, während späte Eingriffe ab Schritt 18 nur noch Oberflächendetails verschieben.*
<!-- /figure -->
<!-- /place:23 -->

<!-- place:20 route:/latent-lab/dimension-explorer -->
#### 3. Dimension Explorer

- **Gegenstand und Verfahren:** Aus zwei eingegebenen Prompts **A** und **B** (etwa einem ruhigen Haus und einem Haus im Sturm) und einer Encoder-Auswahl (*Alle*, *CLIP-L*, *CLIP-G* oder *T5*) berechnet der Server in **Schritt 1 (Analysieren)** beide Embeddings, sortiert sämtliche Vektordimensionen der Größe ihrer Abweichung nach und erzeugt das Referenzbild zu A sowie das Vergleichsbild zu B. In **Schritt 2 (Übertragen)** überträgt der Server bis zu vier gewählte Rangbereiche aus dieser sortierten Liste (voreingestellt `13–1156`) bei unverändertem Seed von B in A. Rechts stehen dann Bild A, das veränderte Mischbild in der Mitte und Bild B nebeneinander.
- **Wichtige Bedienung:** Oben in der Leiste liegen zwei nummerierte Startknöpfe (**1** für die Analyse, **2** für die Übertragung). An gestuften Übertragungen wird am Ergebnisbild nachprüfbar, dass visuelle und begriffliche Eigenschaften nicht in einer einzelnen Koordinate gespeichert sind, sondern verteilt über zahlreiche Dimensionen kodiert werden (*Superposition*, Elhage et al., 2022).
- **Typischer Stolperstein:** Beide Startknöpfe sind nacheinander auszulösen; nach Schritt 1 bleibt die mittlere Spalte leer, bis Schritt 2 gestartet wird. Dimensionskennungen wie `d1478` tragen keine semantischen Etiketten, sondern bezeichnen interne Koordinaten des jeweiligen Encoders.
- **Unterrichtsbeispiel · Gestufte Dimensionsübertragung an einem Einzelmerkmal (*Schule · Kunst-, Philosophie- oder Informatikunterricht · 60 bis 90 Minuten*):** Zweierteams formulieren zwei Sätze **A** und **B**, die sich allein durch ein Wort für Wetter, Farbe oder Licht unterscheiden, führen **1 (Analysieren)** aus und erproben in **2 (Übertragen)** über gestufte Rangbereiche (oberste 10, 100 und 1000 Dimensionen sowie getrennte Encoder *CLIP-L*, *CLIP-G* und *T5*), ob sich genau dieses eine Merkmal isoliert in Bild A verschieben lässt. In einem knappen Versuchsprotokoll notieren sie je Durchgang, welche ungenannten Bildanteile (etwa Uferlinie, Horizont oder Fassade) mitkippen: Weil kein einzelner Dimensionsausschnitt allein das Wettermerkmal trägt, tritt der strukturelle Unterschied zwischen diskreten Sprachbegriffen und verteilten Vektordarstellungen am Bildmaterial hervor (Elhage et al., 2022). *Ablauf:* 15 Minuten Satzpaar und Analyse · 35 Minuten gestufte Übertragungen mit Protokoll · 20 Minuten Abgleich der Protokolle.

<!-- figure:fig_20_detail_dimension_explorer_steuerung -->
![Nahaufnahme der nummerierten Startknöpfe 1 und 2 links und des violetten Dimensions-Bereichsreglers rechts](abbildungen/20_detail_dimension_explorer_steuerung.png)

**Abb. 4.14 · Detail · Zweistufige Startknöpfe und Dimensions-Bereichsregler:** *Spezielle Bedienelemente im Dimension Explorer: links die zwei nummerierten Start-Dreiecke „1“ (Analysieren) und „2“ (Übertragen) in der oberen Leiste; rechts der violette Bereichsregler zur Auswahl von bis zu vier Rangintervallen („+“, „Alle“, „Keine“, „Absteigend sortiert“) über der Differenzliste.*
<!-- /figure -->

<!-- figure:fig_20_dimension_explorer_rangtransfer -->
![Ansicht des Dimension Explorer mit 1.706 ausgewählten Differenzdimensionen in zwei Intervallen (violett und türkis) sowie drei Bildern rechts: Bleistiftzeichnung Original A, farbiges Hybridbild Modifiziert und Morgenfotografie Original B.](abbildungen/20_dimension_explorer.jpg)

**Abb. 4.15 · Dimensions-Transfer im Dimension Explorer:** *Zwischen Prompt A („the street where I live, in the morning, as a pencil drawing“) und Prompt B („... as a photography“) werden über alle Encoder hinweg 1.706 von 4.096 absteigend sortierten Differenzdimensionen aus den Rängen 13 bis 601 sowie 1554 bis 2670 übertragen, während die obersten zwölf Ränge abgewählt bleiben. Rechts stehen die monochrome Bleistiftzeichnung von Original A, das modifizierte Hybridbild und die farbige Morgenfotografie von Original B nebeneinander. Im modifizierten Bild bleiben Straßenverlauf, Strommasten und linke Gebäudestruktur aus A neben Farbpalette, grünem Laub und Autos aus B erhalten.*
<!-- /figure -->
<!-- /place:20 -->

<!-- place:21 route:/latent-lab/concept-algebra -->
#### 4. Concept Algebra

- **Gegenstand und Verfahren:** Angelehnt an lineare Wortanalogien aus der Computerlinguistik (Mikolov et al., 2013; Wang et al., 2023) berechnet der Server in *Concept Algebra* die Vektorsumme **A − B + C** (etwa *König − Mann + Frau*) direkt auf den Text-Embeddings von *Stable Diffusion 3.5*. Bei identischem Seed stehen rechts zwei Bilder nebeneinander: links das unveränderte Referenzbild zu **A**, rechts das Bild aus dem verrechneten Vektor **A − B + C**. Über zwei Skalenregler (`0` bis `3`) stellen Nutzende das Gewicht von Abzug und Addition ein; als **L2-Distanz** steht daneben der euklidische Abstand zwischen Ausgangs- und Ergebnisvektor.
- **Wichtige Bedienung:** Der Eingriff lässt sich auf *Alle*, *CLIP-L*, *CLIP-G* oder *T5* eingrenzen; abgeschlossene Läufe stehen unten in der Leiste **Läufe** auch zur Übergabe an Flow bereit.
- **Typischer Stolperstein:** Vektorarithmetik greift nur bei einzelnen Begriffspaaren glatt und schlägt bei anderen unerwartet um (Linzen, 2016). Wo die Rechnung kippt oder ungenannte Begleitdetails mitzieht, treten im Vektorraum gekoppelte Kontextmerkmale hervor, die im geschriebenen Prompt nicht vorkamen.
- **Unterrichtsbeispiel · Begriffsrechnung und mitkodierte Begleitmerkmale (*Schule · Kunst-, Sprach-, Ethik- oder Informatikunterricht · 60 bis 90 Minuten*):** Gruppen berechnen bei festem Seed zunächst das Literaturbeispiel (`König − Mann + Frau`, Mikolov et al., 2013) und entwerfen anschließend zwei eigene Berufs- oder Alltagsrechnungen (etwa `Krankenpfleger − Mann + Frau`, `Leitung − Mann + Frau` oder `Straße − Sommer + Winter`), jeweils verglichen bei Skala `1,0` und `2,0`. Zwischen Referenzbild **A** und Ergebnisbild protokollieren sie samt **L2-Distanz**, welche ungenannten Begleitmerkmale (Kleidung, Raumausstattung, Alter, Lichtführung) haften bleiben und an welchem Punkt die Differenzrechnung ins Unstimmige umschlägt (Linzen, 2016). An den Abweichungen wird ablesbar, welche sozialen Rollenbilder und Kontextmerkmale im Embedding räumlich benachbart kodiert sind. *Ablauf:* 15 Minuten Literaturbeispiel · 30 Minuten eigene Begriffsrechnungen und Skalierungsvergleich · 25 Minuten Auswertung zu Bedeutungsnachbarschaften im Vektorraum.

<!-- figure:fig_21_concept_algebra_strasse_fluss -->
![Ansicht von Concept Algebra zu A − B + C mit den Eingaben Prompt A, Subtraktion „the street“ und Addition „a river“ sowie zwei Bildern: links eine morgendliche Straße mit kleinem braunem Reh, rechts ein grüner Fluss mit demselben Reh im Uferwasser.](abbildungen/21_concept_algebra.jpg)

**Abb. 4.16 · Vektorarithmetik in Concept Algebra:** *Ausgehend vom Basis-Prompt A („the street where I live, in the morning, with an animal“) wird über alle Encoder hinweg der Begriff B („the street“) subtrahiert und C („a river“) addiert. Im Referenzbild links liegt eine sonnige Asphaltstraße am Morgen mit Bäumen, Gebäuden, Autos und einem kleinen braunen Reh rechts im Vordergrund. Im Ergebnisbild zu A − B + C rechts sind Straße, Autos und Gebäude durch einen grünen Fluss mit Grasufer ersetzt, während das kleine braune Reh im flachen Wasser unter Morgenlicht erhalten bleibt.*
<!-- /figure -->
<!-- /place:21 -->

<!-- place:16 route:/latent-lab/denoising-archaeology -->
#### 5. Denoising Archaeology

- **Gegenstand und Verfahren:** Auf *Denoising Archaeology* speichert der Server sämtliche Zwischenzustände eines Diffusionslaufs vom anfänglichen Zufallsrauschen bis zum fertigen Bild als Einzelbilder ab (bei voreingestellten 25 Schritten 26 Aufnahmen, wählbar zwischen 10 und 50 Schritten). Zur Wahl stehen zwei unterschiedliche Bildarchitekturen mit ihren jeweiligen Standard-Schedulern: **SD 3.5 (2024)** (Transformer-Architektur *MMDiT*, CFG-Voreinstellung `4,5`) und **SDXL (2023)** (Faltungsnetz-Architektur *U-Net*, CFG-Voreinstellung `7,0`). Unter dem Schrittregler markieren drei Orientierungszonen (**Komposition**, **Semantik**, **Detail** nach Choi et al., 2022) den typischen Verlauf.
- **Wichtige Bedienung:** Nach dem Lauf blättern Nutzende über den Schieberegler Schritt für Schritt durch die aufgezeichnete Sequenz; frühere Läufe bleiben in der Leiste **Läufe** vergleichbar.
- **Typischer Stolperstein:** Unmittelbar nach Abschluss des Laufs steht der Regler auf **Schritt 1**, sodass rechts zunächst ein farbiges Rauschfeld zu sehen ist. Erst beim Aufziehen des Reglers treten die Zwischenzustände hervor; bei *SD 3.5* bleibt die erste Laufhälfte lange flächig verrauscht, bevor sich in der zweiten Hälfte scharfe Konturen abzeichnen.
- **Unterrichtsbeispiel · Eigenes Weiterzeichnen am frühen Zwischenschritt (*Schule · Kunst- oder Informatikunterricht · 60 bis 90 Minuten*):** Zu Beginn sammelt die Kursleitung geläufige Redeweisen („die KI malt ein Haus“, „sie skizziert erst den Umriss“) und stellt ihnen historische Zufalls- und Fleckenverfahren der Kunstgeschichte gegenüber (etwa Alexander Cozens' Tuscheflecken von 1785). Anschließend berechnen Zweierteams denselben Raumprompt auf **SDXL** und **SD 3.5**, greifen einen frühen Zustand (etwa Schritt 7) heraus und zeichnen auf Papier weiter, welche Figuren die eigene Wahrnehmung bereits in das Fleckenfeld hineinliest. Danach fahren sie alle 25 Schritte bis zum Endbild durch, halten fest, ab welchem Schritt Großformen, Gegenstände und Texturen hervortreten (Choi et al., 2022), und formulieren die gesammelten Ausgangssätze ohne „Malen“, „Sehen“ und „Vorstellen“ präzise um. *Ablauf:* 15 Minuten Sammlung und Bildlauf · 25 Minuten Weiterzeichnen am frühen Zwischenzustand · 25 Minuten Architekturvergleich SDXL gegen SD 3.5 · 15 Minuten begriffliche Neufassung.

<!-- figure:fig_16_denoising_archaeology_step19 -->
![Denoising Archaeology bei Schritt 19 von 25 mit Schrittregler und geöffneter Läufe-Leiste](abbildungen/16_denoising_archaeology.jpg)

**Abb. 4.17 · Denoising Archaeology:** *Zwischenzustand bei Schritt 19 von 25 auf SD 3.5 mit sichtbarem Restrauschen über Architektur und Baumkrone; links der Schrittregler mit den Zonen „Komposition“, „Semantik“ und „Detail“, unten in „Läufe“ die Endbilder von SDXL und SD 3.5.*
<!-- /figure -->
<!-- /place:16 -->

<!-- place:18 route:/latent-lab/attention-cartography -->
#### 6. Attention Cartography

- **Gegenstand und Verfahren:** Nach einem Bildlauf stellt die Plattform sämtliche Wörter des Prompts als anklickbare Chips dar (zusammengefasst über Teilwort-Token für *CLIP* und *T5*). Beim Anklicken eines oder mehrerer Wörter legt die Plattform deren räumliche Gewichtung als farbige Wärmekarte über das Ergebnisbild (berechnet aus den *Cross-Attention*-Gewichten zwischen Text-Token und Bildkacheln, Hertz et al., 2023; Tang et al., 2023). Frei umschaltbar sind der Entrauschungsschritt (Startansicht **Schritt 17**), die Schichttiefe (**Flach (Komposition)**, **Mittel (Semantik)**, **Tief (Detail)** oder **Alle Schichten**), der Encoder (**CLIP** gegen **T5**) sowie Deckkraft und Hintergrundbild (**Farbe**, **S/W**, **Aus**).
- **Wichtige Bedienung:** Der direkte Wechsel zwischen *CLIP* und *T5* am selben Wortchip macht vergleichbar, wie verschieden beide Encoder-Familien Wörter räumlich auf Bildkacheln beziehen.
- **Typischer Stolperstein:** Die Farben der Wärmekarten richten sich nach der Auswahlreihenfolge der Wort-Chips; Ab- und erneutes Anwählen kann die Farbzuordnung tauschen. Ist kein Wort-Chip aktiv und steht das Hintergrundbild auf *Aus*, bleibt das Anzeigefeld schwarz. Für den produktiven Betrieb setzt die Plattform zudem eine Grafikkarte mit mindestens 40 GB Grafikspeicher (VRAM) voraus; auf kleineren Karten (etwa mit 24 oder 32 GB) bleibt das Instrument ohne ausdrückliche Betreiber-Freischaltung gesperrt.
- **Unterrichtsbeispiel · Räumliche Wortgewichtung und Adjektiv-Ausstrahlung (*Schule · Kunst-, Sprach- oder Informatikunterricht · 60 Minuten*):** Zweierteams formulieren einen Prompt mit zwei getrennten Gegenständen und einem markanten Farbadjektiv (etwa „ein rotes Fahrrad vor einer grauen Holztür“), halten vor dem Start schriftlich fest, auf welchen Bildbereich sich jedes Wort beschränken müsste, und prüfen nach dem Lauf Chip für Chip die Wärmekarten. Über Schrittregler, Schichttiefen (*Flach*, *Mittel*, *Tief*, *Alle Schichten*) und den Umschalter zwischen **CLIP** und **T5** verfolgen sie, wo „rot“ auf Tür oder Pflaster übergreift (Tang et al., 2023), und arbeiten daran den Unterschied zwischen numerischer Token-Gewichtung im Gesamtsatz und menschlichem Hinsehen heraus. *Ablauf:* 15 Minuten Satz und Vorhersage · 25 Minuten Auswertung über Schritte, Schichten und Encoder · 20 Minuten Vorstellung des auffälligsten Befunds.

<!-- figure:fig_18_attention_cartography_waermekarte -->
![Attention Cartography mit den ausgewählten Wortchips „haus“ und „tieren“ links sowie einer 100-%-Heatmap über einem S/W-Basisbild rechts](abbildungen/18_attention_cartography.jpg)

**Abb. 4.18 · Attention Cartography:** *Überlagerte Cross-Attention-Heatmap (100 % Deckkraft auf S/W-Basisbild, Alle Schichten, Schritt 17/25, CLIP-L + G und T5-XXL): Für die ausgewählten Wortchips „haus“ (rot) und „tieren“ (blau) liegen die farbigen Gewichtungsflächen getrennt über dem zentralen Haus und den weidenden Tieren im Vordergrund, während die drei danebenstehenden Personen ungefärbt bleiben.*
<!-- /figure -->
<!-- /place:18 -->

<!-- place:22 route:/latent-lab/composable-diffusion -->
#### 7. Composable Diffusion

- **Gegenstand und Verfahren:** In zwei bis fünf getrennten Textfeldern tragen Nutzende eigenständige Konzepte ein, jedes mit einem eigenen Gewicht zwischen **`−2,0` und `+2,0`** (Liu et al., 2022): Mit positiven Gewichten verstärkt der Server den Anteil eines Konzepts, mit **negativen Gewichten** drängt er ein Motiv zurück oder extrapoliert über den trainierten Bereich hinaus. Über einen Umschalter wählen Nutzende zwischen zwei Eingriffsorten: Unter **Im Denoiser** geht jedes Konzept in jedem Entrauschungsschritt gesondert in die Rauschvorhersage ein; unter **Im Embedding** verrechnet und extrapoliert der Server vorab die Textvektoren, bevor ein regulärer Bildlauf startet.
- **Wichtige Bedienung:** Nach jedem Lauf weist die Plattform links Konzepte, effektive Gewichte und Rechenweg zusammenfassend aus; alle Ergebnisse sammeln sich zusätzlich in der Leiste **Läufe**.
- **Typischer Stolperstein:** Negative Gewichte im Modus *Im Embedding* führen häufig zu stark abstrahierten Stör- oder Rauschmustern infolge der Extrapolation außerhalb des Trainingsraums. Die Normalisierungs-Option (Gewichtssumme 1,0) ist im Modus *Im Embedding* grundsätzlich deaktiviert und im Modus *Im Denoiser* immer dann gesperrt, wenn mindestens ein negatives Gewicht gesetzt ist.
- **Unterrichtsbeispiel · Schnitt-Collage auf Papier gegen Konzeptgewichte im Modell (*Schule · Kunstunterricht · 90 Minuten*):** Beteiligte wählen zwei kontrastierende Motive (etwa ein Möbelstück und eine Landschaft), fertigen in zehn Minuten auf Papier eine Schnitt-Collage oder Transparentpapier-Schichtung an, in der eines der Motive klar dominiert, und berechnen dieselben beiden Begriffe anschließend bei festem Seed in *Composable Diffusion*: zuerst unter **Im Denoiser** mit gestuften Gewichten (`2,0 / 0,5`, `1,0 / 1,0`, `0,5 / 2,0`), danach unter **Im Embedding** sowie ergänzt um ein drittes Konzept mit negativem Gewicht (`−1,0`). An der Wand stehen Papierarbeit und Bildreihe nebeneinander: Wie verhalten sich gesetzte Schnittkante und bildnerische Gewichtung von Hand zur fließenden Vektorüberblendung im Modell (Liu et al., 2022)? Gelungene Blätter oder Modellbilder lassen sich über **Läufe** in **Flow** weiterbearbeiten. *Ablauf:* 20 Minuten Papiermontage · 35 Minuten Gewichtungs- und Modusreihe · 35 Minuten Wandvergleich und Werkgespräch.

<!-- figure:fig_22_composable_diffusion -->
![Ansicht von Composable Diffusion im Modus „Komposition: Mischung“ mit zwei gewichteten Konzepten (1,70 und 1,00) und einem Ergebnisbild eines roten Holzhauses auf einem blau-roten Schiffsrumpf mit Mast auf offenem Meer.](abbildungen/22_composable_diffusion.jpg)

**Abb. 4.19 · Composable Diffusion im Mischungs-Modus (Denoiser):** *Die beiden per AND verknüpften Konzepte „ein rotes Haus auf einem Hügel“ (Gewicht 1,70) und „ein blaues Schiff auf dem Meer“ (Gewicht 1,00) werden im Modus „Komposition: Mischung“ mit normierten CFG-Anteilen von 0,63 und 0,37 bei Seed 123456789 zusammengeführt. Im Ergebnisbild steht ein rotes Holzhaus mit Satteldach und Fenstern direkt verbunden mit einem blau-roten Schiffsrumpf samt Mast und Takelage auf offenem Meer. Der im ersten Konzept genannte Hügel erscheint nicht.*
<!-- /figure -->

<!-- figure:fig_22_composable_diffusion_embedding -->
![Ansicht von Composable Diffusion im aktiven Modus „In the embedding“ für „a tree“ (1,35) und „a house“ (1,55) mit einem Ergebnisbild eines efeubewachsenen Steinhauses auf einem einzelnen Baumstamm über einem grünen Hügel.](abbildungen/22_composable_diffusion_embedding.jpg)

**Abb. 4.20 · Composable Diffusion im Embedding-Raum:** *Für die per AND verknüpften Konzepte „a tree“ (Gewicht 1,35) und „a house“ (Gewicht 1,55) ist neben der Denoiser-Option der Modus „In the embedding“ bei vier Läufen ausgewählt. Im Ergebnisbild steht ein efeubewachsenes Steinhaus mit Schornsteinen und Holzbalkon unmittelbar auf einem einzelnen Baumstamm mit Ästen über einem grasbewachsenen Hügel.*
<!-- /figure -->
<!-- /place:22 -->

#### Ästhetische Bildung und Bezugsrahmen (Gruppe 2)

Im *Diffusion Lab* sind die Rechenstufen der Bildgenerierung aus Textkodierung, schrittweisem Entrauschen und räumlicher Kachelgewichtung getrennt zugänglich und veränderbar (Esser et al., 2024; Choi et al., 2022). Zugleich lassen sich über Extrapolationen jenseits des gewohnten Wertebereichs (etwa in *Encoder Fusion*, *Encoder Fusion Workbench* und *Composable Diffusion*) formale Brüche und Verfremdungen herbeiführen, die über die Leiste **Läufe** wieder als bildnerisches Rohmaterial in Flow eingehen können.

<!-- ailit-box -->
> *[AI-Literacy](https://doi.org/10.1787/65cd27d4-en):* *Engage* 2, 6, *Create* 1–2, 4, *Manage* 4, *Shape* 1–2.
<!-- /ailit-box -->

---
