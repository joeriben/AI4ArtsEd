<!-- place:04 route:/canvas -->
## Kapitel 5 · Canvas Workflow

### 5.1 Aufgaben und Einsatzfelder

**Canvas Workflow** ist das modulare Experimentiersystem der Plattform zum Aufbau eigener mehrstufiger Apparat-Anordnungen. Einzelne Bausteine für Eingabe, Prompt Interception, Bildanalyse, Kriterienbewertung, Textvergleich, Übersetzung, Modell-Anpassung und Medienerzeugung werden frei auf der Fläche platziert und über sichtbare Leitungen zu Ketten, Parallelzweigen oder geschlossenen Rückkopplungsschleifen verschaltet.

Im Unterschied zu Parameter-Editoren für Sampler- und Tensoreinstellungen liegt der Fokus auf der **strukturellen Verschaltung** beteiligter Modelle: An welcher Stelle geht welches Ausgangsmaterial ein? Wo formt eine Prompt-Interception den Text um? Was verändert sich, wenn ein zweites Modell ein erzeugtes Bild beschreibt und erst diese Beschreibung an ein drittes Modell weiterläuft? Und wie verhält sich ein selbst gebauter Aufbau (im Fachzusammenhang *Apparat* genannt), wenn abgewiesene Ausgaben entlang expliziter Bewertungskriterien in eine erneute Überarbeitungsrunde zurückgeführt werden?

> **Grundsatz:** In Canvas Workflow lassen sich Modelle linear hintereinander, parallel nebeneinander oder in gegenläufigen Prüfketten verschalten. Ein selbst formulierter Bewertungsmaßstab wird dabei zum wirksamen Bestandteil der Versuchsanordnung.

Canvas Workflow ist auf **allen Sicherheitsstufen** verfügbar. Auf den Sicherheitsstufen *Kinder* und *Jugendliche* prüft der Server sämtliche Textfelder der Bausteine, hochgeladene Bilder sowie erzeugte Ausgaben automatisch, bevor ein Lauf startet, ein Workflow gespeichert oder eine Ausgabe an den nächsten Baustein übergeben wird. Ein gesonderter Sicherheitsbaustein ist dafür nicht erforderlich. Da in einzelnen Bausteinen externe Sprachmodell-Schnittstellen gewählt werden können, bleibt der Verzicht auf personenbezogene Eingaben in freien Textfeldern in der Verantwortung der Nutzenden.

Im **schulischen Unterricht** eignet sich Canvas Workflow für vertiefende Vorhaben im Kunst-, Ethik-, Politik- und Medienunterricht, etwa zur Untersuchung von Bildklischees in Rückkopplungsschleifen, zum systematischen Modellvergleich oder zu seriellen Bildreihen. In der **außerschulischen Bildungsarbeit** sowie in der **künstlerischen Forschung und Lehrkräftefortbildung** eignet sich die Arbeitsfläche für mehrtägige Versuchsanordnungen, deren Durchläufe im Serienbetrieb systematisch ausgewertet werden.

---

### 5.2 Oberfläche im Überblick

Nach dem Wechsel auf **Canvas Workflow** über das Verzweigungs-Symbol in der Kopfzeile liegt auf der Arbeitsfläche bereits eine Grundanordnung aus zwei Bausteinen: einem Baustein **Eingabe-Prompt** und dem festen Sammelbaustein **Medien-Ausgabe**. Rund um die Arbeitsfläche liegen vier Bereiche:

- **Obere Werkzeugleiste:**
  - *Links:* Zwei Schalter zum Ein- und Ausblenden der linken Modulpalette (*Sidebar ein/aus*) und einer unteren Ergebnis-Schublade (*Ausgaben*).
  - *Mitte:* Fehlt eine Pflichtangabe, wird sie hier in Rot genannt. Fehlen mehrere, steht hier ihre Anzahl (*N Fehler*), und ein Klick darauf öffnet die Liste. Solange Angaben fehlen, bleibt der Start gesperrt. Daneben liegen die grüne Start-Schaltfläche (**Ausführen**) und **Batch** für wiederholte Serienläufe.
  - *Rechts:* Ein direkt bearbeitbares **Namensfeld** (unter diesem Namen legt die Plattform exportierte Dateien und gespeicherte Favoriten ab), daneben **Neuer Workflow** zum Öffnen einer kreisförmigen Vorlagenauswahl, **Importieren**, **Exportieren** und das **Stern-Symbol**, über das sich der benannte Aufbau in der Favoritenleiste sichern lässt.
- **Linke Modulpalette (*Module*):** In fünf farblich getrennten Gruppen stehen 14 frei platzierbare Bausteine bereit, die sich per Klick oder durch Ziehen auf der Arbeitsfläche ablegen lassen.
- **Arbeitsfläche mit Zoom-Werkzeugen:** Bausteine lassen sich an ihrer farbigen Kopfleiste verschieben, an der Ecke skalieren und über `×` entfernen. Durch Ziehen von einem runden Ausgangsanschluss zu einem runden Eingangsanschluss lassen sich zwei Bausteine verbinden. Nach Anklicken einer bestehenden Leitung trennt die Taste **Entf** die Verbindung wieder. Unten rechts liegen die Zoom-Schaltflächen (*Verkleinern*, *Zoom zurücksetzen*, *Vergrößern*, *An Inhalt anpassen*).
- **Schublade *Ausgaben* am unteren Rand:** Vor dem ersten Lauf ist sie eingeklappt. Beim Eintreffen des ersten Ergebnisses klappt die Plattform sie auf. Ihre Höhe lässt sich an der oberen Kante verstellen und über den Schalter in der Werkzeugleiste wieder ausblenden.

<!-- figure:fig_04_detail_canvas_werkzeugleiste -->
![Zwei gestapelte Ansichten der Canvas-Werkzeugleiste im aktiven Zustand oben und mit rotem Hinweis auf eine fehlende Angabe unten](abbildungen/04_detail_canvas_werkzeugleiste.png)

**Abb. 5.1 · Detail · Obere Werkzeugleiste in Canvas Workflow (startbereit und gesperrt):** *Die obere Werkzeugleiste von Canvas Workflow in beiden Betriebszuständen: oben ein vollständig konfigurierter Aufbau mit aktivem Start-Dreieck, „Batch“-Schaltfläche, benanntem Workflow und gelb markiertem Favoriten-Stern. Darunter steht der gesperrte Zustand bei fehlender Pflichtangabe mit rotem Hinweis auf das fehlende Ausgabe-Modell.*
<!-- /figure -->

<!-- figure:fig_04_canvas_workflow_graph -->
![Canvas Workflow mit linker Modulpalette und dem siebenteiligen Knotenaufbau Modell-Vergleich auf der Arbeitsfläche](abbildungen/04_canvas_workflow_graph.png)

**Abb. 5.2 · Canvas Workflow: Modulpalette und verschalteter Modell-Vergleich:** *Vorlage „Modell-Vergleich“ bei `78 %` Zoom mit geöffneter Modulpalette links (Bausteingruppen 1 bis 4 und Tools), gemeinsamem `SEED`, `EINGABE-PROMPT`, `ÜBERSETZUNG`, drei parallelen `GENERIERUNG`-Knoten und dem Sammelbaustein `MEDIEN-AUSGABE`.*
<!-- /figure -->

---

### 5.3 Bausteine und Anschlüsse

Sämtliche Bausteine gliedern sich in die fünf Gruppen der linken Palette sowie den festen Sammelbaustein **Medien-Ausgabe**, an dem alle eingehenden Texte und Medien für die Schublade *Ausgaben* zusammenlaufen.

#### Gruppe 1 · Eingabe

- **Eingabe-Prompt:** Textfeld für den Ausgangstext (*Dein Prompt…*), den der Server an verbundene Folgemodule übergibt.
- **Bild-Eingabe:** Dateiupload für ein eigenes Ausgangsbild (*Bild hochladen*), etwa für eine Bildanalyse oder Bild-zu-Bild-Kette. Solange kein Bild geladen ist, bleibt der Start mit einem Fehlerhinweis gesperrt.
- **Zufalls-Prompt:** In diesem Baustein erzeugt ein gewähltes Sprachmodell einen Ausgangstext anhand einer von fünf Voreinstellungen (szenische Beschreibung, Fotoprompt mit Filmtyp-Wahl, Kunstform-Transformation, kreative Anweisung oder Sprachvorschlag) sowie einer gewählten *Prompt-Länge* (kurz bis 75 Token oder lang bis 500 Token). Er ist auch als alleinige Quelle für serielle Läufe gültig.

#### Gruppe 2 · Interception

- **Interception** (*Prompt-Interception*): In diesem Baustein formuliert ein wählbares Sprachmodell den eingehenden Text unter einer Prompt-Interception *(auf der Oberfläche „Perspektive“ genannt)* aus dem Plattformkatalog um. Beim Auswählen füllt die Plattform das Feld *Context-Prompt*, das sich direkt abändern lässt. Bei *Zufallsperspektive* und *Zufällige Kunstform* wählt die Plattform für jeden Lauf zufällig eine Perspektive beziehungsweise eine Kunstform aus. Wird der Text im Feld geändert, bleibt er für die folgenden Läufe bestehen. Zusätzlich steht ein **Feedback-Eingang** (`FB`) für Rückkopplungsschleifen bereit.
- **Bewertung:** In diesem Baustein stuft ein gewähltes Sprachmodell eingehenden Text oder eine Bildbeschreibung anhand frei formulierbarer **Bewertungskriterien** ein. Unter *Bewertungstyp* stehen vier Ausgangsvorlagen (*Fairness*, *Kreativität*, *Bias*, *Qualität*) sowie *Eigene* zur Verfügung. Über den *Ausgabe-Typ* (Voreinstellung **Alle**) lässt sich festlegen, ob das Modell direkt mit Kommentar und Ja/Nein-Entscheidung (*Kommentar + Binary*) oder über eine Punktzahl von 0 bis 10 (*Kommentar + Score + Binary* beziehungsweise *Alle*, bestanden ab 5) urteilt. Über drei getrennte Ausgänge verzweigt der Server das Ergebnis: **Bestanden (weiter)** für angenommene Ausgaben, **Feedback (Rückkanal)** für abgewiesene Ausgaben und **Kommentar (weiter)** für die schriftliche Begründung unabhängig vom Urteil.
- **Bildanalyse:** Ein wählbares Bild-Sprach-Modell verfasst zu einem eingehenden Bild einen schriftlichen Beschreibungs- oder Deutungstext. Im Feld *Analyse-Framework* stehen sechs Optionen zur Wahl: fünf Deutungsrahmen (*Bildungstheoretisch*, *Kunsthistorisch*, *Ethische Analyse*, *Kritische Lesart*, *Ausführliche Beschreibung*) sowie *Eigene Anweisung* mit freiem Textfeld.
- **Vergleich:** An bis zu drei Texteingängen (`Verbinde bis zu 3 Text-Outputs`) stellt ein wählbares Sprachmodell mehrere Texte anhand eigener *Vergleichs-Kriterien* gegenüber (etwa Originalität, Prägnanz oder Detailgrad), sobald alle verbundenen Eingänge vorliegen.

#### Gruppe 3 · Adaption

- **Übersetzung:** Ein gewähltes Sprachmodell überträgt eingehenden Text in eine Zielsprache (21 vorgegebene Sprachen sowie freie Sprachangabe) bei editierbarem *Übersetzungs-Prompt*. Wie beim Baustein für *Prompt-Interception* (**Interception**) steht auch hier ein **Feedback-Eingang** (`FB`) für Rückkopplungsschleifen bereit.
- **Modell-Anpassung:** Ein Sprachmodell bereitet den eingehenden Prompt für das Zielformat des nachgeschalteten Generators auf (*Keine Adaption*, *Stable Diffusion 3.5*, *Flux*, *Video-Modelle* oder *Audio-Modelle*).

#### Gruppe 4 · Generierung

- **Generierung:** Hier berechnet das gewählte Ausgabemodell das Zielmedium. Beim Anklicken des Modellfelds öffnet die Plattform das Suchfenster **Ausgabe-Modell wählen** mit 41 Modellen und Modell-Konfigurationen (Bild, Video, Sprache, Musik, Klang, 3D, Code sowie Forschungspfade). Drei Eingänge stehen bereit: **`1`** für den Hauptprompt, **`2`** für Zusatzangaben oder Negativ-Prompts und **`P`** für Parameterbausteine aus der Gruppe *Tools*. Bilder aus einer *Bild-Eingabe* oder einer anderen *Generierung* lassen sich mit **`1`** oder **`2`** verbinden, auch neben einem Text. *Flux 3 Multi* erzeugt aus einem Text und bis zu zehn Bildern ein neues Bild, *Wan 2.2 Bild-zu-Video (14B)* aus einem Bild ein Video und *Bild zu 3D (TRELLIS.2)* aus einem Bild ein 3D-Objekt. Den Zielprompt für *Flux 3 Multi* erzeugt ein Sprachmodell anhand des verbundenen Textes und der Bilder. Nach dem Lauf steht er auf der Rückseite der Bildkarte.

#### Gruppe Tools

- **Seed:** Hierüber lässt sich der Zufallsstartwert im Modus *Fest* (konstanter Wert für kontrollierte Vergleiche), *Zufällig* oder *Batch (+1)* (Startbasis mit automatischer Erhöhung um 1 je Durchlauf) einstellen. Übergibt eine *Generierung* ihr Bild im selben Lauf an eine nächste *Generierung* mit gleichem Seed, erhöht die Plattform den Seed automatisch, damit nicht nahezu dasselbe Bild erneut berechnet wird.
- **Auflösung:** Hierüber lässt sich das Seitenverhältnis der Bildmodelle wählen (*1024 × 1024*, *768 × 1344*, *1344 × 768* oder *Benutzerdefiniert* zwischen 64 und 4096 Pixeln).
- **Qualität:** Hierüber lassen sich Rechenschritte (*Steps*, `1` bis `150`, Voreinstellung `25`) und Prompt-Bindung (*CFG*, `0` bis `30`, Voreinstellung `5,5`) für Bildmodelle festlegen.
- **Vorschau:** An diesem Baustein blendet die Plattform einen Text- oder Bild-Zwischenstand direkt auf der Arbeitsfläche ein, ohne ihn weiterzuleiten, sodass sich beliebige Übergabestellen mitten in einer Kette beobachten lassen.

---

### 5.4 Vorlagenauswahl, Rückkopplungsschleifen, Serienläufe und Sicherung

#### Vorlagenauswahl (*Neuer Workflow*)

Beim Klick auf **Neuer Workflow** öffnet die Plattform einen runden Auswahlring mit den Arbeitsvorlagen. In der Mitte steht **Leere Fläche** (nur *Eingabe-Prompt* und *Medien-Ausgabe*). Darum herum liegen neun Vorlagen in zwei Gruppen, die beim Auswählen als bearbeitbare Kopie auf die Fläche geladen werden:

- **Grundformen (4 Vorlagen):** *Text → Bild*, *Text → Video*, *Text → Klang* und *Bild → Text*. Darin sind die aus Flow vertrauten Standardabläufe in einzelne sichtbare Bausteine zerlegt, sodass sich jede Stufe gesondert einsehen und abändern lässt.
- **Erkundungen (5 Vorlagen):** *Sprachmodell-Vergleich* (ein Prompt durch eine Prompt-Interception mit vier Sprachmodellen samt fünftem unverändertem Vergleichspfad bei gemeinsamem Seed), *Wirkungsvergleich* (vier Prompt-Interceptions durch ein Sprachmodell samt fünftem unverändertem Vergleichspfad bei gemeinsamem Seed), *Bildverständnis* (ein Bild durch drei unterschiedlich große Bild-Sprach-Modelle), *Modell-Vergleich* (ein Prompt gleichzeitig an *Stable Diffusion 1.5*, *Stable Diffusion XL* und *Stable Diffusion 3.5 Large* bei gleichem Seed) sowie **Stille Post** (eine sechsteilige Kette aus abwechselnder Bildgenerierung und Bildbeschreibung).

#### Kriteriengeleitete Rückkopplungsschleifen

Über den Baustein **Bewertung** lassen sich geschlossene Rückkopplungsschleifen verschalten. Wird dessen Ausgang **Feedback (Rückkanal)** mit dem **Feedback-Eingang (`FB`)** eines Bausteins für *Prompt-Interception* (**Interception**) oder *Übersetzung* verbunden, stellt die Plattform diese Rückführung als **rote Linie** dar. Im Lauf bewertet das gewählte Sprachmodell das eingehende Ergebnis anhand der formulierten Kriterien, je nach eingestelltem Ausgabe-Typ über eine Punktzahl von 0 bis 10 (bestanden ab 5, Voreinstellung **Alle** sowie **Kommentar + Score + Binary**) oder über ein direktes Ja/Nein-Urteil (**Kommentar + Binary**):

- **Nicht bestanden (Wert unter 5 beziehungsweise negatives Urteil):** Der Server gibt geprüften Text und Kritik über die rote Rückkanalleitung an den verbundenen Baustein für *Prompt-Interception* (**Interception**) oder *Übersetzung* zurück, berechnet dort unter Einbezug des Einwands eine neue Textfassung und führt den nachgeschalteten Zweig erneut aus.
- **Bestanden (Wert ab 5 beziehungsweise positives Urteil):** Der Server leitet das Ergebnis über **Bestanden (weiter)** an den Folgeknoten oder in die *Medien-Ausgabe* weiter. Die schriftliche Begründung jeder Runde gibt er unabhängig davon über **Kommentar (weiter)** aus.

Um Endlosschleifen auszuschließen, beendet der Server jeden Gesamtlauf spätestens nach **50 Bausteinschritten**. Bricht ein Baustein unterwegs ab (etwa durch eine Sicherheitsprüfung oder einen Modellfehler), hält der Server den nachfolgenden Zweig kontrolliert an, sodass keine Folgeausgaben aus leeren Eingaben berechnet werden.

<!-- figure:fig_04_canvas_rueckkopplung -->
![Canvas Workflow mit geschlossener sechsteiliger Rückkopplungsschleife Prüfschleife Klischeekritik samt roter Rückkanalleitung zwischen Bewertung und Interception](abbildungen/04_canvas_rueckkopplung.png)

**Abb. 5.3 · Kriteriengeleitete Rückkopplungsschleife in Canvas Workflow:** *Geschlossene Prüfschleife „Prüfschleife Klischeekritik“ mit sechs Bausteinen bei eingeklappter Modulpalette: „Eingabe-Prompt“, „Interception“ („Entkitscher“, „Qwen 3 4B lokal“), „Generierung“ („flux_2“), „Bildanalyse“ („Qwen 3.5 4B lokal“, „Ethische Analyse“), „Bewertung“ („Bias“, Ausgabe-Typ „Alle“) und „Medien-Ausgabe“. Über die rote Rückkanalleitung ist der Ausgang „FB“ von „Bewertung“ zurück an den Eingang „FB“ von „Interception“ gekoppelt, während sowohl der Freigabe-Ausgang „Bestanden“ (Häkchen) als auch die direkte Medienleitung aus „Generierung“ am Baustein „Medien-Ausgabe“ angeschlossen sind.*
<!-- /figure -->

#### Ausgaben-Schublade, Serienläufe (*Batch*) und Speichern

Sämtliche an *Medien-Ausgabe* angeschlossenen Ergebnisse sammeln sich in der Schublade **Ausgaben** am unteren Bildschirmrand. Für jedes Element gilt dieselbe Kartenansicht wie in Flow: Beim Anklicken öffnet die Plattform das Vollbild samt dokumentierter **Rückseite** daneben (mit Prompt, Modell, KI-Kennzeichnung und Zeitstempel), bei langem Halten wendet sie das Element direkt in der Schublade. Von dort aus lassen sich Ergebnisse über **Merken** in die eigenen Favoriten legen (und von der Favoritenleiste nach Flow oder Together ziehen), **im Kurs teilen**, **herunterladen**, **drucken**, bei Bildern zur **Bildanalyse** öffnen, per Ziehen auf das Board übernehmen oder einzeln entfernen.

Für vergleichende Reihen öffnet die Plattform über **Batch** ein Dialogfeld für die **Anzahl Runs** (1 bis 100, Voreinstellung 3). Mit gesetztem Häkchen **Basis-Seed verwenden** erhöht der Server den eingetragenen Basis-Seed bei jedem Durchlauf um 1 (*Jeder Run: Seed + Index*). Während der Serie steht über der Arbeitsfläche ein Fortschrittsbalken. Über **Abbrechen** oder direkt über das Stopp-Quadrat im Ladekreis oben in der Leiste lässt sich die Reihe vorzeitig beenden. Über das Stopp-Quadrat lässt sich auch ein einzelner Lauf abbrechen. Die Ergebnisse bereits fertiger Bausteine bleiben dabei erhalten.

<!-- figure:fig_04_detail_canvas_vorlagen_batch -->
![Zweiteilige Nahaufnahme des Vorlagenrings Neuer Workflow links und des geöffneten Dialogfensters Batch-Ausführung rechts](abbildungen/04_detail_canvas_vorlagen_batch.png)

**Abb. 5.4 · Detail · Vorlagenring „Neuer Workflow“ und Serien-Dialog „Batch“:** *Links der über „Neuer Workflow“ geöffnete Auswahlring mit „Leeres Brett“, „Erkundungen“ und den vier aufgeklappten „Grundformen“. Rechts liegt das über „Batch“ geöffnete Dialogfenster für Serienläufe mit Laufanzahl und automatischer Seed-Erhöhung („Seed + Index“).*
<!-- /figure -->

Eigene Aufbauten lassen sich auf zwei Wegen sichern: Über **Exportieren** lässt sich die Schaltung als `.atcanvas`-Datei lokal speichern und über **Importieren** wieder laden (auch ältere `.json`-Dateien bleiben lesbar). Über das **Stern-Symbol** oben rechts legt die Plattform den gesamten Aufbau in der unteren Favoritenleiste ab. Mit der Schaltfläche **Im Kurs teilen** neben dem Stern lässt sich der Aufbau für den Kurs freigeben. Vorausgesetzt ist ein eigener Name im Namensfeld, der keiner der neun Standardvorlagen gleicht.

<!-- figure:fig_04_canvas_ausgaben -->
![Ausgeführter Canvas Workflow Modell-Vergleich oben und geöffnete Ausgaben-Leiste mit drei erzeugten Waldbildern unten](abbildungen/04_canvas_ausgaben.jpg)

**Abb. 5.5 · Ausgeführter Workflow mit geöffneter Ausgaben-Leiste:** *Vollständig durchgelaufener „Modell-Vergleich“ (`3 Bilder` am Sammelbaustein) über der aufgeklappten Leiste `AUSGABEN` (`3`) mit den drei parallel erzeugten Varianten zu „ein Spaziergang im Wald, am Nachmittag“.*
<!-- /figure -->

---

### 5.5 Hinweise für den ersten Einsatz

- **Kein Medium ohne Generierungsbaustein:** Sind lediglich *Eingabe-Prompt* und *Medien-Ausgabe* direkt verbunden, erscheint nach **Ausführen** in der Schublade nur der eingegebene Text selbst. Für Bilder, Klänge oder Videos muss mindestens ein Baustein aus Gruppe 4 (*Generierung*) dazwischengeschaltet sein.
- **Per Klick eingefügte Bausteine über bestehenden Linien:** Beim Anklicken in der linken Palette setzt die Plattform den neuen Baustein an einer festen Stelle ab, häufig direkt über einer vorhandenen Verbindungslinie. Um sauber neu zu verdrahten, wird der neue Baustein zunächst an eine freie Stelle gezogen (oder gleich per Ziehen aus der Palette platziert), die alte Verbindung angeklickt, mit **Entf** gelöscht und anschließend neu verbunden.
- **Gesperrter Start bei offenen Pflichtfeldern:** Solange einem Generierungsbaustein das Zielmodell, einem Baustein für Prompt-Interception (Interception) oder Übersetzung das Sprachmodell, einer Bildanalyse das Bild-Sprach-Modell oder einer Bildeingabe die Bilddatei fehlt, zeigt die Plattform in der Werkzeugleiste in Rot die fehlende Angabe an (bei mehreren ihre Anzahl, *N Fehler*), und **Ausführen** sowie **Batch** bleiben gesperrt.
- **Umfangreiche Modellauswahl:** Im Fenster *Ausgabe-Modell wählen* stehen alle 41 Modelle und Forschungskonfigurationen gemeinsam. Über das Suchfeld oben im Fenster lässt sich die Liste direkt eingrenzen.
- **Überlagerung durch die Ausgaben-Schublade:** Nach jedem Lauf klappt die Schublade über dem unteren Teil der Arbeitsfläche auf. Über den Schalter *Ausgaben* oben links lässt sie sich sofort wieder ein- oder ausblenden. Für den direkten Blick auf Zwischenstände auf der Fläche selbst dient der Baustein *Vorschau*.

---

### 5.6 Unterrichtsbeispiele

#### Beispiel 1 · Kriteriengeleitete Prüfschleife

*Rahmen: Schule · Kunst- oder Ethikunterricht · 2 × 90 Minuten*

Ausgehend von der Grundvorlage *Text → Bild* und einem gemeinsamen Schaltbild an Tafel oder Projektor erweitern Kleingruppen die Kette schrittweise zu einer kriteriengeleiteten Prüfschleife: **Eingabe-Prompt → Interception → Generierung → Bildanalyse → Bewertung**. Zwei Leitungen sind für die Auswertung entscheidend: Erstens wird **Generierung** zusätzlich direkt mit der **Medien-Ausgabe** verbunden, damit jedes erzeugte Zwischenbild in der Schublade *Ausgaben* landet (über den Bewertungsbaustein läuft ausschließlich der Beschreibungstext der Bildanalyse weiter). Zweitens formulieren die Gruppen im Baustein *Bewertung* in eigenen Worten ein klares Ausschlusskriterium dafür, was das Bild **nicht** zeigen soll (etwa Postkarten-Idylle, Berufsklischees oder gleichförmige Werbegesichter), führen *Bestanden (weiter)* und *Kommentar (weiter)* in die *Medien-Ausgabe* und ziehen *Feedback (Rückkanal)* als rote Linie zurück an den *Feedback-Eingang* des Moduls für *Prompt-Interception* (**Interception**). Da jede Schleifenrunde Bildmodell, Bildanalyse und Sprachmodell nacheinander auslöst, beobachten die Teams die Laufzeit und brechen bei einer festgefahrenen Schleife gezielt nach zwei bis drei Runden über **Stopp** ab. Für das Speichern vergeben die Teams im Namensfeld der oberen Leiste einen eigenen Workflow-Namen (unter einem Vorlagennamen sperrt die Plattform das Merken), sichern die Schaltung über das Stern-Symbol (**Workflow merken**) und geben sie anschließend in der unteren Favoritenleiste über **Im Kurs teilen** für andere Teams unter **Alle** frei, sodass Nachbargruppen im zweiten Durchgang fremde Prüfschleifen laden, alle Runden in *Ausgaben* nebeneinander lesen und das Kriterium gezielt nachschärfen können. Da das Ausschlusskriterium sprachlich selbst gefasst und an Fehleinstufungen der Schleife korrigiert werden muss, verbleibt das ästhetische und ethische Qualitätsurteil bei der Gruppe statt beim Bewertungsbaustein.

*Ablauf:* 20 Minuten Einstieg an der Grundkette und gemeinsamem Schaltbild · 30 Minuten Kriterium formulieren und Schleife verdrahten · 40 Minuten erster Durchlauf (2 bis 3 Runden), Workflow umbenennen, merken und im Kurs teilen · 40 Minuten Gegentest und zweites Kriterium · 50 Minuten Kurzvorstellung je Gruppe (Ausgangsprompt, Bildlesart, Urteil, überarbeitetes Bild).

*Fachbezug:* Kriterienbildung, Klischeekritik, iterative Überarbeitung, Prüfung automatisierter Bewertungen.

#### Beispiel 2 · Wechselseitige Übersetzungskette zweier Modelle

*Rahmen: Schule · Kunst- oder Ethikunterricht · 90 Minuten*

Zweierteams verschalten zwei parallele Ketten nebeneinander oder gehen von der Vorlage *Stille Post* aus: In der ersten Kette berechnet Modell A aus einem eigenen Prompt ein Bild. *Bildanalyse* beschreibt es im Rahmen *Kritische Lesart*, das Modul für *Prompt-Interception* (**Interception**) spitzt den Beschreibungstext zu, und Modell B berechnet daraus ein neues Bild. Im Gegenzug tauschen beide Modelle ihre Plätze. Im Vergleich der beiden offenen Ketten trennen die Teams Schritt für Schritt, welche sichtbaren Bildmerkmale die Bildanalyse erfasst hat, welche freien Ausschmückungen hinzutraten und wie sich modellbedingte Gewichtungen und Auslassungen von einer Übergabestelle zur nächsten verstärken.

*Ablauf:* 15 Minuten Aufbau der Kette · 30 Minuten beide Durchläufe mit getauschten Modellen · 30 Minuten Vergleich der Bild- und Textstufen · 15 Minuten Auswertung zu Übersetzungsverlusten und Modellzuschreibungen.

*Fachbezug:* Medienübersetzung, Modellvergleich, Trennung von Beobachtung und Deutung.

#### Beispiel 3 · Rückgekoppelter Apparat als Versuchsanordnung

*Rahmen: Außerschulische Medienwerkstatt oder Kunstprojekt · 2 Tage*

Teilnehmende entwerfen einen Apparat, bei dem nicht ein einzelnes Endbild, sondern die gesamte Anordnung samt ihrer protokollierten Urteile das Werk bildet. Am Anfang erzeugt ein allein stehender Baustein *Zufalls-Prompt* über ein Sprachmodell den Ausgangstext. Daran schließt eine Rückkopplungsschleife aus dem Modul für *Prompt-Interception* (**Interception**), *Generierung* (zusätzlich direkt mit *Medien-Ausgabe* verbunden), *Bildanalyse* und *Bewertung* nach eigens verfassten ästhetischen Kriterien an. Nach ersten Probeläufen schärfen die Teilnehmenden Kriterien und Prompt-Interception nach, vergeben einen eigenen Namen, sichern die Schaltung sowohl über das Stern-Symbol in der oberen Leiste (**Workflow merken** und bei Bedarf in der unteren Favoritenleiste **Im Kurs teilen**) als auch über **Exportieren** als `.atcanvas`-Datei und stellen am zweiten Tag die vollständige Spur ausgewählter Durchläufe (Ausgangstext, Bildlesarten, Urteilskommentare und Bilder) räumlich nebeneinander aus.

*Ablauf:* Tag 1 Schaltung entwerfen, Probeläufe sichten, Kriterien überarbeiten, benennen und als Favorit sowie Datei sichern · Tag 2 Serienläufe, Auswahl der prägnantesten Spuren und gemeinsame Werkpräsentation.

*Fachbezug:* Künstlerische Forschung, Regelwerk und Kriterium als gestalterische Setzung, Prozessdokumentation als Werkform.

#### Beispiel 4 · Serielle Bild- und Medienforschung im arbeitsteiligen Batch-Lauf

*Rahmen: Schule, Hochschule oder Fortbildung · Kunst- oder Medienwissenschaft · 2 × 90 Minuten*

Ausgehend von einer gemeinsamen Untersuchungsfrage (etwa welche Bildformeln zu demselben Alltagsbegriff bei wechselndem Zufalls-Prompt oder festem Prompt über aufsteigende Seeds wiederkehren) verschalten Gruppen **Zufalls-Prompt** oder **Eingabe-Prompt**, einen **Seed**-Baustein im Modus *Batch (+1)*, **Generierung** und **Medien-Ausgabe**. Damit die gemeinsame Grafikkarte nicht durch hunderte parallele Einzelbilder blockiert wird, baut die Klasse das Korpus **arbeitsteilig** auf: Jede Gruppe erhält einen eigenen Start-Seed (etwa Gruppe 1 ab `1000`, Gruppe 2 ab `2000`) und berechnet genau **4 bis 5 Durchläufe** über **Batch** (alternativ startet die Kursleitung vorab genau einen gemeinsamen Klassen-Batch aus 24 bis 30 Bildern). Die Gruppen sichern prägnante Fundstücke über **Merken** und **Im Kurs teilen** unter **Alle** oder führen die heruntergeladenen Teilserien zu einem gemeinsamen Klassen-Korpus von 30 bis 40 Bildern zusammen und werten es vergleichend nach wiederkehrenden Bildmustern, Perspektiven, Körperhaltungen, Farbschemata und Auslassungen aus. Methodisch knüpft diese Arbeitsweise an die seriell-ikonografische Fotoanalyse (Pilarczyk & Mietzner, 2005) sowie an vergleichende digitale Korpusstudien (Manovich, 2017) an.

*Ablauf:* 30 Minuten Fragestellung, Seed-Aufteilung und Aufbau · 35 Minuten arbeitsteilige Batch-Teilserien (4 bis 5 Bilder je Gruppe) und Korpus-Zusammenführung · 75 Minuten serielle Korpusauswertung in Gruppen (Muster, Ausreißer, Leerstellen) · 40 Minuten Diskussion der Befunde im Plenum.

*Fachbezug:* Forschendes Arbeiten an Bildkorpora, serielle Bildanalyse, empirische Muster- und Leerstellenkritik.

---

### 5.7 Ästhetische Bildung und Bezugsrahmen

In Canvas Workflow wird über das einzelne Medienergebnis hinaus die Verschaltung mehrerer Modelle selbst zum Gegenstand gestalterischer und analytischer Arbeit. Wer Eingaben, Prompt-Interceptions, Bildanalysen und Kriterienbewertungen zu Ketten, Verzweigungen und Rückkopplungsschleifen zusammensetzt, kann an jeder Übergabestelle verfolgen, welche Übersetzungsverluste, Zuspitzungen und Filterwirkungen eintreten. Empirische Untersuchungen zu Bildgeneratoren unterstreichen diese Kopplung: Sobald ein zweites Modell erzeugte Bilder beschreibt oder nach Kriterien einstuft, fließen dessen eigene Trainingsverzerrungen und Erfassungsgrenzen unmittelbar in das Urteil ein (Luccioni et al., 2023; Cho et al., 2023). In Verbindung mit seriellen Bildanalysen (Pilarczyk & Mietzner, 2005; Manovich, 2017) richtet sich die kritische Prüfung deshalb gleichermaßen auf die erzeugten Bilder, den gebauten Apparat und die selbst gesetzten Bewertungsmaßstäbe.

<!-- ailit-box -->
> *[AI-Literacy](https://doi.org/10.1787/65cd27d4-en):* *Create* 2–3, *Engage* 2–3, 6, *Manage* 3–4, *Shape* 2.
<!-- /ailit-box -->

### 5.8 Weiterführende Literatur

- **Cho, J., Zala, A., & Bansal, M. (2023).** DALL-Eval: Probing the Reasoning Skills and Social Biases of Text-to-Image Generation Models. *Proceedings of the IEEE/CVF International Conference on Computer Vision (ICCV 2023)*, 3043–3054. https://doi.org/10.1109/ICCV51070.2023.00283  
  Untersuchung dazu, wie erzeugte Bilder anhand definierter Kriterien durch nachgeschaltete Modelle ausgewertet werden und wo deren Verlässlichkeit endet (im Forschungsregal der Plattform).
- **Luccioni, A. S., Akiki, C., Mitchell, M., & Jernite, Y. (2023).** Stable Bias: Evaluating Societal Representations in Diffusion Models. *Advances in Neural Information Processing Systems 36 (NeurIPS 2023, Datasets and Benchmarks Track)*, 56338–56351. https://doi.org/10.52202/075280-2458  
  Analyse von Bildgeneratoren als zusammengesetztem System, bei der andere Modelle erzeugte Bilder lesen und eigene Verzerrungen als methodische Grenze ausgewiesen werden (im Forschungsregal der Plattform).
- **Manovich, L. (2017).** *Instagram and Contemporary Image.* https://manovich.net/index.php/projects/instagram-and-contemporary-image  
  Methodische Verbindung von qualitativer Bildbetrachtung und vergleichender Auswertung großer digitaler Bildserien.
- **Pilarczyk, U., & Mietzner, U. (2005).** *Das reflektierte Bild. Die seriell-ikonografische Fotoanalyse in den Erziehungs- und Sozialwissenschaften.* Bad Heilbrunn: Klinkhardt. https://doi.org/10.25656/01:2666  
  Standardwerk zur seriellen Bildanalyse in den Erziehungs- und Sozialwissenschaften als Grundlage für die vergleichende Auswertung von Bildreihen.

---
<!-- /place:04 -->
