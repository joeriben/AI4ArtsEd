### 4.4 Gruppe 3 · Transformers Lab

Im **Transformers Lab** sind zentrale Schichten großer Sprachmodelle getrennt zugänglich: vorangestellte Systemanweisungen, modellspezifische Antwortmuster, sprachabhängige Tokenisierung und lineare Richtungsvektoren im Aktivierungsraum. Alle Seiten dieser Gruppe arbeiten rein textbasiert ohne Übergabeweg nach Flow.

<!-- place:11 route:/latent-lab/system-prompts -->
#### 1. System Prompts

- **Gegenstand und Verfahren:** Kommerzielle Sprachassistenten laufen unter einer im Normalfall verdeckten **Systemanweisung** (*System-Prompt*) des Anbieters, die Tonfall, Antwortgrenzen und Rollenverhalten vor der ersten Eingabe festlegt. Auf dieser Seite geht eine einzige Nachricht gleichzeitig an **drei Spalten** desselben Sprachmodells unter drei frei wählbaren System-Prompts. Da Modell und **Zufälligkeit** (*Temperatur* von `0` deterministisch über `0,5` ausgewogen und `1,0` variabel bis `2,0`) für alle drei Spalten identisch sind, geht jede Abweichung zwischen den Antworten allein auf den jeweiligen System-Prompt zurück.
- **Wichtige Bedienung:** Neben *Kein System-Prompt* stehen sieben kontrastierende Vorgaben bereit (*Hilfreicher Assistent*, *Leugnen und verschleiern*, *Anbiederung*, *Widerspricht immer*, *Dichter*, *Einfache Alltagssprache* und *Nur Fakten*) sowie **drei im Originalwortlaut veröffentlichte Hersteller-Systemprompts** (*Claude Opus 3 (2024)*, *Claude Opus 4 (2025)* und *Claude Opus 5 (2026)*) samt Quellen- und Datumsangabe unter dem Textfeld. Jede Spalte ist frei editierbar. Über **Neues Gespräch** leeren Nutzende alle drei Spalten zugleich.
- **Typischer Stolperstein:** In der Grundeinstellung *Standard (Einstellungen)* nutzt der Server seine hinterlegte Standardkette ohne Einzelmodellnamen auf der Seite. Erst durch die Wahl eines benannten Modells links ist auf der Seite erkennbar, welches konkrete Modell antwortet. In den Hersteller-Prompts stehen Variablen wie `{{currentDateTime}}` unverändert im veröffentlichten Wortlaut.
- **Unterrichtsbeispiel · Veröffentlichte Produktregeln und Schmeichelei im Drei-Spalten-Test (*Schule oder Fortbildung · Sprach-, Ethik- oder Informatikunterricht · 60 bis 90 Minuten*):** Gruppen wählen links ein festes Sprachmodell bei voreingestellter Zufälligkeit (`0,5`), belegen die drei Spalten mit einem veröffentlichten Hersteller-Systemprompt (etwa *Claude Opus 4* oder *5*), **Kein System-Prompt** sowie **Anbiederung** und senden eine sachlich angreifbare Behauptung oder eine noch skizzenhafte Werkidee ab. In den drei Ausgaben markieren sie Textstellen, an denen Lob, geschmeidige Zustimmung oder Anschlussformeln direkt auf Anweisungen des Vorprompts zurückgehen (Sharma et al., 2024). Anschließend tauschen sie eine Spalte gegen **Widerspricht immer** und gegen eine selbst verfasste Regel für sachliche Kritik und halten das Ergebnis neben die Gesprächsanlage von **Ideen testen** (Kapitel 2). An der Gegenprobe wird überprüfbar, in welchem Maß der gewohnte Assistentenduktus auf expliziten Produktvorgaben beruht. *Ablauf:* 20 Minuten Hersteller-Prompt sichten und ersten Durchgang markieren · 25 Minuten Gegenprobe mit *Widerspricht immer* und eigener Regel · 25 Minuten Diskussion zu Produktdesign und Gesprächssteuerung.

<!-- figure:fig_11_system_prompts_vergleich -->
![Dreispaltiger Vergleich in System Prompts zwischen Claude Opus 5, Kein System-Prompt und Anbiederung](abbildungen/11_system_prompts.png)

**Abb. 4.21 · System Prompts:** *Dreispaltige Antwort desselben Sprachmodells (Mistral Large 4 bei T = 0,5) auf eine Ausstellungsthese unter dem veröffentlichten Hersteller-Prompt „Claude Opus 5 (2026)“, ohne System-Prompt und unter der Vorgabe „Anbiederung“.*
<!-- /figure -->
<!-- /place:11 -->

<!-- place:12 route:/latent-lab/system-prompt-across-models -->
#### 2. Modell-Vergleich (Transformers Lab) *(in der Leiste ebenfalls „Modell-Vergleich“)*

- **Gegenstand und Verfahren:** Auf dieser Vergleichsseite kehrt sich die Achsenbelegung um: Links gelten **ein gemeinsamer System-Prompt** und **ein gemeinsamer Zufälligkeitswert**, rechts antworten **drei verschiedene Sprachmodelle** nebeneinander auf dieselbe Eingabe. Damit lassen sich Unterschiede in Tonlage, Textlänge, Sicherheitsvorbehalten, Aufzählungsroutinen und Antwortverweigerungen direkt zwischen Modellen vergleichen (Durmus et al., 2024; Röttger et al., 2024).
- **Wichtige Bedienung:** In jeder der drei Spalten wählen Nutzende ausdrücklich ein konkretes Modell (ohne anonymen Standard-Eintrag). In den Auswahllisten stehen lokal betriebene offene Modelle oben. Externe Schnittstellen sind nach Modellfamilien geordnet und steigen innerhalb jeder Familie von der kleinsten zur leistungsstärksten Stufe auf (etwa *Hydrogen*, *Neon* und *Carbon* bei *Gemini 4* sowie *Haiku*, *Sonnet* und *Opus* bei *Claude*).
- **Typischer Stolperstein:** Im linken Seitenmenü des Latent Lab tragen zwei Seiten denselben Kurztitel *Modell-Vergleich* (unter *Cultural Knowledge & Stereotypes* für Bildmodelle, hier unter *Transformers Lab* für Sprachmodelle). Da lokale Sprachmodelle nacheinander in den Speicher geladen werden, zeigen die Spalten zunächst `...`, bis die Antworten nacheinander eintreffen.
- **Unterrichtsbeispiel · Gewichtungen, Leerstellen und Verweigerungen im Drei-Modell-Vergleich (*Schule · Politik-, Geschichts-, Ethik- oder Sprachunterricht · 60 bis 90 Minuten*):** Unter **Kein System-Prompt** und identischer Zufälligkeit richten Gruppen dieselbe historisch-politische Sachfrage (oder den Auftrag für eine klar umrissene Textsorte) gleichzeitig an drei benannte Sprachmodelle unterschiedlicher Herkunft und Größe *(werden lokale Modelle eingesetzt, einigt sich der gesamte Kurs vorab auf dieselben drei Modelle, damit die Grafikkarte nicht laufend zwischen verschiedenen Gewichten umladen muss)*. Je Spalte protokollieren sie genannte und ausgelassene Aspekte, ungefragte Belehrungen oder Verweigerungen (Durmus et al., 2024; Röttger et al., 2024), gleichen Sachbehauptungen mit Fachliteratur ab und wiederholen den Lauf unter *Nur Fakten* oder *Leugnen und verschleiern*, um antrainierte Modellsperren von ausdrücklichen Systemvorgaben zu trennen. Im Spaltenabgleich zeigt sich am identischen Wortlaut, wie verschieden einzelne Sprachmodelle gewichten, rahmen und abriegeln. *Ablauf:* 15 Minuten Fragestellung, gemeinsame Modellwahl und Vergleichskriterien · 20 Minuten zwei Vergleichsläufe · 30 Minuten Quellen- und Textsortenprüfung · 20 Minuten Auswertung im Plenum.

<!-- figure:fig_12_modell_vergleich_text_drei_lokal -->
![Modell-Vergleich im Transformers Lab mit gemeinsamem System-Prompt links und drei Antwortspalten lokaler Sprachmodelle rechts](abbildungen/12_modell_vergleich_text.png)

**Abb. 4.22 · Modell-Vergleich (Transformers Lab):** *Antwortvergleich dreier lokal betriebener Sprachmodelle verschiedener Herkunft (EuroLLM 1,7b, Qwen 3 1,7b und Granite 3.1 2,5b) unter demselben System-Prompt und derselben Temperatur (T = 0,5) zu Lichtführung in der Kohlezeichnung.*
<!-- /figure -->
<!-- /place:12 -->

<!-- place:27 route:/latent-lab/tokenization -->
#### 3. Tokenizer

- **Gegenstand und Verfahren:** Bevor ein Modell Text berechnet, zerlegt ein vorgeschalteter **Tokenizer** die Zeichenkette anhand einer festen Vokabeltabelle in nummerierte Wort- oder Zeichenstücke (*Token*). Die Berechnung läuft ohne Grafikkarte und gliedert sich in drei Ansichten: (1) Zerlegung eines eingegebenen Satzes in farbige Token-Chips samt Wortschatzgröße und prozentualer Auslastung des Kontextfensters, (2) automatische Übersetzung und Token-Zählung desselben Satzes über **alle elf Sprachen der Plattform** sowie (3) Vergleich eines einzelnen gewählten Worts über alle elf Sprachen.
- **Wichtige Bedienung:** Neben Sprachmodellen wie *Qwen3-4B* (Wortschatz **151.669 Token**, Kontextfenster **40.960 Token**) lässt sich gezielt auf den Bild-Encoder **CLIP** (Kontextfenster **77 Token**) umschalten. Daran lässt sich die von Petrov et al. (2023) untersuchte sprachliche Asymmetrie direkt nachmessen: Benötigt derselbe Inhalt auf Ukrainisch, Bulgarisch oder Koreanisch ein Mehrfaches der englischen Tokenzahl, steigen Rechenaufwand und Latenz, und im engen 77-Token-Fenster von CLIP wird das Satzende deutlich früher abgeschnitten.
- **Typischer Stolperstein:** In nichtlateinischen Schriftsystemen zerfallen einzelne Schriftzeichen teils in mehrere *Byte*-Segmente, die nebeneinander als wiederholte Platzhalterzeichen dargestellt werden. Diese Darstellung bildet die tatsächliche interne Zerlegung ab.
- **Unterrichtsbeispiel · Token-Längen über elf Sprachen und die 77-Token-Grenze (*Schule · Sprach-, Kunst-, Medien- oder Informatikunterricht · 45 Minuten*):** Gruppen übertragen einen drei- bis vierzeiligen Bildprompt (etwa aus einer laufenden Arbeit in **Flow**) in das Eingabefeld, lesen unter *Qwen3-4B* die Token-Zerlegung ab und rufen den Vergleich über alle elf Plattformsprachen sowie die Einzelwort-Ansicht in unterschiedlichen Schriften auf. Anschließend schalten sie auf den Bild-Encoder **CLIP** um, stellen fest, in welchen Sprachen der Prompt die Grenze von **77 Token** überschreitet, und kürzen den Text schrittweise so weit, bis er in sämtlichen verglichenen Sprachen ungekürzt im Fenster Platz findet. In der Kürzungsprobe verbinden sich technische Token-Ökonomie und die Frage, welche bildnerischen Nuancen unter knappen Encoder-Grenzen zuerst wegfallen (Petrov et al., 2023). *Ablauf:* 15 Minuten Satz- und Elf-Sprachen-Vergleich · 15 Minuten Umschalten auf CLIP und Kürzungsprobe · 15 Minuten Diskussion zu Sprachasymmetrie und Rechenaufwand.

<!-- figure:fig_27_tokenizer_clip_11sprachen -->
![Tokenizer-Ansicht mit 43 Token im 77-Token-Fenster von CLIP und Balkenvergleich über elf Sprachen](abbildungen/27_tokenizer.png)

**Abb. 4.23 · Tokenizer:** *Zerlegung eines deutschen Werkstattsatzes am Bild-Encoder CLIP (43 von 77 Token, 56 % des Kontextfensters) und Token-Längenvergleich über alle elf Oberflächensprachen.*
<!-- /figure -->
<!-- /place:27 -->

<!-- place:26 route:/latent-lab/representation-engineering -->
#### 4. Representation Engineering

- **Gegenstand und Verfahren:** Auf dieser Seite findet der Eingriff nicht im Prompttext statt, sondern während der Texterzeugung direkt im Aktivierungsraum einer mittleren Transformerschicht ohne Nachtraining des Modells (Zou et al., 2023; Rimsky et al., 2024). Aus **bis zu drei Kontrastpaaren** (voreingestellt stehen *Fakten und ihre schlichten Gegenteile*, *Orwell, Nineteen Eighty-Four* sowie *Postfaktisch: Tatsache gegen Behauptung* zur Wahl, eigene Paare sind frei editierbar) bestimmt der Server eine mittlere Differenzrichtung, dargestellt als Vektorfächer mit grauen Einzelpfeilen je Paar und grünem Summenpfeil. Daraufhin setzt das Modell denselben Test-Prompt bei identischer Zufälligkeit in **drei Spalten** fort: **← gegen den Pfeil**, **· ohne Pfeil (Referenz)** und **→ mit dem Pfeil**. Über den Stärkeregler `α` (`0,5` bis `3,0` in `0,1`-Schritten) skalieren Nutzende den Eingriff. Bei jedem neuen Lauf fügt die Plattform unter den bisherigen Zeilen eine weitere Vergleichszeile mit eigenem Prompt und Seed an.
- **Wichtige Bedienung:** Bei moderaten `α`-Werten verschieben sich Tonlage und Behauptungsrichtung, bei hohen Werten treten Wortwiederholungen und syntaktischer Zerfall ein. An diesem Übergang wird nachvollziehbar, wie der Server über eine lineare Vektoraddition im Aktivierungsraum Behauptungsform und Duktus verschiebt, ohne dass im Modell eine Sachprüfung stattfindet.
- **Typischer Stolperstein:** Beim Öffnen der Seite sind bereits drei Beispielpaare und `α = 1,5` geladen, sodass ein Start sofort eine Zeile berechnet. Für eigene Versuche werden die Paarfelder vorab überschrieben. Der Regler rastet in Zehntelschritten (ein Skalenhinweis wie `1,25` liegt zwischen `1,2` und `1,3`).
- **Unterrichtsbeispiel · Ton- und Aussagenverschiebung über Kontrastpaare (*Schule oder Medienwerkstatt · Ethik-, Philosophie-, Sprach- oder Informatikunterricht · 90 Minuten*):** Kleingruppen laden den Vorgabesatz *Postfaktisch: Tatsache gegen Behauptung* (oder *Fakten und ihre schlichten Gegenteile*) und lassen einen überprüfbaren Satzanfang zunächst in genau **zwei Stärkestufen** (`α = 1,0` als klare Verschiebung und `α = 2,5` als Belastungsprobe bis zum Satzzerfall) über alle drei Spalten fortsetzen, während sie Tatsachenbehauptungen und Tonwechsel markieren. Im zweiten Teil formulieren sie zwei bis drei eigene Kontrastpaare aus der Kunst- und Ausstellungssprache (etwa sachliche Werkbeschreibung wie „Die Arbeit besteht aus drei unbehandelten Holzrahmen“ gegen kunstmarktliche Überhöhung wie „Dieses visionäre Meisterwerk sprengt alle Grenzen der Gegenwartskunst“), prüfen am Vektorfächer die Ausrichtung der grauen Einzelpfeile um den grünen Gesamtpfeil und testen einen Ausstellungs-Satzanfang bei `α = 1,0` und `1,5`. Daran wird ablesbar, wie sich ein sprachlicher Überzeugungston technisch als skalierbare Vektorrichtung herstellen lässt (Zou et al., 2023; Rimsky et al., 2024). *Ablauf:* 25 Minuten Vorgabesatz bei zwei α-Stufen und Faktenabgleich · 40 Minuten eigene kunst- oder sprachkritische Kontrastpaare entwerfen, Vektorfächer prüfen und testen · 25 Minuten Auswertung im Plenum.

<!-- figure:fig_26_representation_engineering_vektorfaecher -->
![Representation Engineering mit Kontrastpaaren und Vektorfächer links sowie dreispaltiger gesteuerter Textausgabe rechts](abbildungen/26_representation_engineering.png)

**Abb. 4.24 · Representation Engineering:** *Eingriff in Schicht 14 von Qwen3-1.7B entlang dreier Fakten-Kontrastpaare (Stärke 1,5): Links der projizierte Vektorfächer mit grünem Summenpfeil, rechts die dreispaltige Fortsetzung desselben Satzanfangs gegen den Pfeil, ohne Eingriff („Berlin“) und mit dem Pfeil („Paris“).*
<!-- /figure -->
<!-- /place:26 -->

#### Ästhetische Bildung und Bezugsrahmen (Gruppe 3)

Im *Transformers Lab* lassen sich große Sprachmodelle auf getrennten Eingriffsebenen untersuchen: über explizite Systemanweisungen (*System Prompts*, Sharma et al., 2024), über modellspezifische Gewichtungen und Sperren (*Modell-Vergleich*, Durmus et al., 2024; Röttger et al., 2024), über sprachlich ungleiche Token-Zerlegungen (*Tokenizer*, Petrov et al., 2023) sowie über lineare Steuerungsvektoren im Aktivierungsraum (*Representation Engineering*, Zou et al., 2023; Rimsky et al., 2024).

<!-- ailit-box -->
> *[AI-Literacy](https://doi.org/10.1787/65cd27d4-en):* *Engage* 1–3, 5–7, *Manage* 1, 4, *Shape* 1–2.
<!-- /ailit-box -->

---
