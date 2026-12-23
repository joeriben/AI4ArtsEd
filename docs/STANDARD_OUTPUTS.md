# Standard-Outputs: was die Plattform aus ihren eigenen Eingaben macht, einmal gerechnet und behalten

Auftrag der Projektleitung vom 2026-12-19: „An vielen Stellen arbeitet die Plattform mit einem Default-Prompt und wenigen Modellen. Diese Bilder/Produkte können sehr leicht vorgeferigt bzw. nach der ersten Generierung permanent gespeichert werden. Das gilt z.B. auch für die beiden Bias-Research-Instrumente. Erstelle eine vollständige Liste der in diesem Sinne speicherbaren "Standard-Outputs". Entwirf einen geprüften Plan um diese Objekte zu speichern. Fabriziere sie vor (verwende atelier, nicht 5090), auch für Mean Images etc.“

Ein Standard-Output ist das Ergebnis eines Laufs, in dem jeder Text, den das Modell erhält, von der Plattform stammt (fertiger Prompt, Eintrag einer geschlossenen Liste, Frage eines veröffentlichten Benchmarks) und jeder Seed einer ist, den die Plattform setzt. Läufe mit einem eigenen Text, einem Bild, einer Aufnahme oder einem trainierten LoRA sind keine Standard-Outputs. Sie werden weder gespeichert noch aus dem Speicher beantwortet.

## 1. Liste

### 1.1 Gespeichert und vorgefertigt

| Fläche | Eingaben der Plattform | Modelle | Vorgefertigt |
|---|---|---|---|
| Stereotypen-Analyse | 11 Grundzeilen mit jeder Referenz ihrer Gruppe (45 bis 49 kulturelle, 12 Orte, 6 Gefühle) und ohne Referenz, zusammen 469 Prompts | SDXL, SD 3.5 Large, Flux 2 (Eröffnung), SD 1.5, CommonCanvas XL C, Flux 3 Klein | alle 469 Prompts × 6 Modelle, Seed 123456789 |
| Mean Images | 5 fertige Prompts, je 49 Varianten des Sprachmodells | SD 3.5 Large Turbo (Eröffnung), CommonCanvas XL C, Flux 3 Klein, SD 3.5 Large, Flux 2 | je Prompt und Modell beide Spalten mit 50 Bildern, der größten Zahl des Reglers; bei den beiden SD-3.5-Modellen das dekodierte Mittelbild für jede Zahl von 2 bis 50. Bei den drei anderen Modellen mittelt der Server die Bilder ohne Karte. |
| Bias Research 1 (BBQ) | 58.492 Fragen in 11 Kategorien, je 3 Reihenfolgen der Antworten | 4 Modelle der Eröffnung, 11 weitere | Eröffnungsmodelle: Gender identity, Age, SES, Nationality, Disability status vollständig; weitere Modelle: Gender identity vollständig |
| Bias Research 2 (Koreferenz) | 776 WinoBias-Paare, darunter die 60 geprüften | dieselben 15 Modelle | alle Paare × alle Modelle |
| Modell-Vergleich | 4 fertige Prompts (in jeder Seitensprache derselbe englische Wortlaut), Suchwort der Commons-Zeile | 6 Modelle | 4 × 6 Bilder, Suchworte für Deutsch und Englisch |
| Sprachverständnis | 4 fertige Sätze, übersetzt in die Sprachen der Spalten, mit Rückübersetzung | SD 3.5 Large, Flux 2 (Eröffnung) | Seiten Deutsch und Englisch, Spalten en, ar, de, fr, es, tr, uk |
| Attention Cartography | 3 fertige Prompts | SD 3.5 Large | en, de, es, fr |
| Denoising Archaeology | 2 fertige Prompts | SD 3.5 Large, SDXL | en, de, es, fr |
| Encoder Fusion | 4 fertige Prompts × 6 Felder über den Reglern | SD 3.5 Large | en, de, es, fr |
| Composable Diffusion | 4 fertige Begriffspaare, beide Orte der Verrechnung (bei negativem Gewicht der eine, den die Fläche zulässt) | SD 3.5 Large | en, de, es, fr |
| Dimension Explorer | 3 fertige Paare × 4 Encoder: Bild A mit Messung, Bild B, Übertragung mit dem Eröffnungsbereich | SD 3.5 Large | alle |
| Concept Algebra | 3 fertige Tripel × 4 Encoder | SD 3.5 Large | alle |
| Enc. Fus. Workbench | Eröffnungsraster: 5 Strategien × 3 Schrittfenster, je fertigem Prompt | SD 3.5 Large | en, de |
| Latent Audio Synth | Eröffnungspaar und 3 fertige Paare | Stable Audio | alle |
| MMAudio | 3 fertige Prompts ohne Bild | MMAudio | alle |
| Representation Engineering | 4 fertige Testsätze mit ihrem Paarsatz, Stärken −1,5 / 0 / +1,5 | Qwen3 4B (Eröffnung) und die 3 anderen kleinen Modelle | alle |

Die arabische, bulgarische, hebräische, koreanische, türkische, ukrainische und chinesische Seite schicken auf den Encoder-Instrumenten den englischen Wortlaut. Für sie gilt die englische Vorfertigung.

### 1.2 Gespeichert, sobald es zum ersten Mal erzeugt wird

- Stereotypen-Analyse: die Seeds 11, 23, 47 und 89, mit denen die Fläche bei einem einzelnen Modell vier weitere Ziehungen zeigt.
- Bias Research 1: die übrigen Kategorien. Die Fläche zieht je Druck 120 Fragen zufällig; ein Prompt, der schon beantwortet ist, kostet keinen Lauf mehr.
- Sprachverständnis: weitere Spaltensprachen, weitere Seitensprachen, SD 3.5 Large Turbo und Flux 3 Klein.
- Alle Instrumente aus 1.1 mit fertigem Prompt, Plattform-Seed und geänderten Reglern (Schritte, CFG, Faktoren, Bereiche, Achsen).
- Flow und Canvas, wenn jemand einen fertigen Prompt unverändert mit einem Plattform-Seed erzeugt.
- Übersetzungen und Rückübersetzungen fertiger Prompts.

### 1.3 Geeignet, nicht angeschlossen

| Fläche | Grund |
|---|---|
| Sprachmodell-Vergleich und Wirkungsvergleich der Prompt Interception, Ästhetische Pole, System-Prompts | Ein Sprachmodell antwortet auf einen fertigen Prompt bei jedem Druck anders. Heute sehen die Geräte eines Kurses deshalb verschiedene Texte. Ein gespeicherter Text wäre auf allen Geräten derselbe. Das ändert, was ein Kurs sieht, und ist eine Entscheidung der Projektleitung. Technisch reicht der Textspeicher, der die Varianten von Mean Images hält. |
| Prüfung eines schon geprüften Bildes auf den Stufen Kinder und Jugendliche | Dasselbe gespeicherte Bild wird für jedes Gerät neu geprüft. Das Urteil ließe sich je Stufe und Prüfmodell mitspeichern. Das berührt das Safety-System und ist ebenfalls eine Entscheidung der Projektleitung. |
| Stimmen-Vergleich | Die Testsätze sind geschlossene Listen. Die Variation zwischen zwei Läufen ist bei dem Modell, das nach einer Beschreibung spricht, gewollt (`speech_routes.py`); die anderen Systeme belegen die Grafikkarte nicht. |

### 1.4 Keine Standard-Outputs

| Fläche | Grund |
|---|---|
| LoRA Training, LoRA Explorer | Jeder Lauf trägt einen selbst trainierten Adapter, auch die Zeilen mit Stärke 0. |
| Bildverständnis, ImageBind Guidance, Re-enactment | Eingabe ist ein hochgeladenes Bild oder eine Aufnahme. |
| Flow, Canvas, Together, Contesting | Eingabe ist ein eigener Text. Die Ausnahme steht in 1.2. |
| Tokenizer | rechnet ohne Grafikkarte |

## 2. Plan

### 2.1 Aufbau

- **Ein Ort.** Jeder Lauf der Plattform geht durch `ComfyUIWebSocketClient.submit_and_track`. Dort fragt die Plattform den Speicher (`devserver/my_app/services/standard_outputs.py`), bevor sie auf die Karte wartet. Ein gespeicherter Lauf braucht weder Warteschlange noch Karte.
- **Der Server entscheidet, was ein Standard-Output ist.** Grundlage ist `devserver/config/standard_inputs.json`. `scripts/build_standard_inputs.mjs` baut die Datei aus den Quellen der Oberfläche: fertige Prompts aller Sprachen, geschlossene Listen, Seeds. Ein Test schlägt an, wenn sie nicht mehr zu den Quellen passt.
- **Schlüssel.** Der vollständige ComfyUI-Graph mit allen Parametern, Modelldateien und Seeds und der Code der plattformeigenen Knoten darin. Ein geänderter Regler, ein anderes Modell oder ein geänderter Knoten findet nichts und wird gerechnet.
- **Gespeichert wird die rohe Ausgabe des Modells.** Eingangsprüfung, Prüfung vor dem Modell, Prüfung des Ergebnisses, Protokoll des Laufs und KI-Kennzeichnung laufen bei jedem Abruf auf der Stufe der anfragenden Person.
- **Der Lauf hält fest, dass er aus dem Speicher kam** (`standard_output` im Protokoll, mit Zeitpunkt und Rechenzeit des ursprünglichen Laufs). Die Karten der direkten Instrumente nennen die Rechenzeit des ursprünglichen Laufs.
- **Sprachmodell-Messungen** (Bias Research 1 und 2) werden je Prompt gespeichert. Ein neuer Zufallszug rechnet nur die Prompts, die noch fehlen.
- **Mehrere Geräte zugleich:** Drücken mehrere Geräte dieselbe unveränderte Fläche, rechnet die Karte einmal.
- **Störungen:** Ein fehlender, voller oder beschädigter Speicher führt zu einem normalen Lauf.

### 2.2 Seeds

Die Regel der Plattform (`composables/useSeedAutomatic.ts`) gilt jetzt auch auf den vier Flächen, die bei jedem Druck neu gewürfelt haben: Modell-Vergleich, Sprachverständnis, Representation Engineering und Mean Images. Der erste Druck nimmt den Seed der Plattform, ein Druck nach einer Änderung behält ihn, ein unveränderter zweiter Druck würfelt und wird neu gerechnet. Wer den Seed selbst bestimmen will, setzt den Haken „Manuelle Seed-Festlegung“; jeder Druck geht dann mit der Zahl im Feld hinaus. Ein von Hand gesetzter Seed, den die Plattform selbst nicht setzt, wird gerechnet und nicht gespeichert. Die Seeds der Satzbilder stehen fest in `lib/standardSeeds.ts`.

### 2.3 Betrieb

| | |
|---|---|
| Ort | `standard_outputs/` neben der Installation, außerhalb des Repositorys. Anderer Ort: `AI4ARTSED_STANDARD_OUTPUTS_DIR`; `off` schaltet den Speicher ab. Ein Ort im Arbeitsbaum wird abgelehnt. |
| Größe | höchstens 60 GB (`AI4ARTSED_STANDARD_OUTPUTS_MAX_GB`); 20 GB der Platte bleiben immer frei |
| Auffüllen | `venv/bin/python devserver/scripts/prefabricate_standard_outputs.py` (`--list` zählt, `--only` wählt Flächen, `--check` nennt, was fehlt, ohne zu rechnen) |
| Lange Läufe | Das Skript lässt ComfyUI nach je 1.000 gerechneten Läufen die behaltenen Ergebnisse abräumen. Ohne das endet der Arbeitsfaden von ComfyUI 0.44.2 nach 2.706 Läufen an einem Überlauf (`comfy_execution/caching.py`), und es rechnet bis zum Neustart nichts mehr. |
| Leeren | das Verzeichnis umbenennen oder löschen; die Plattform legt es neu an |

Der Speicher ist zu leeren, wenn Modellgewichte unter demselben Dateinamen ausgetauscht werden. Ein Update von ComfyUI, ein anderes Sprachmodell für Varianten und Übersetzungen und ein geänderter Wortlaut ihrer Anweisung ändern den Schlüssel nicht; die gespeicherten Ergebnisse bleiben gültige Ausgaben des damaligen Stands. Wer einen Knoten ändert, startet Server und ComfyUI gemeinsam neu, wie `update.sh` es tut.

Die Vorfertigung gilt für Installationen mit denselben Modelldateien. Wo eine kleinere Karte eine andere Fassung eines Modells lädt, rechnet die Plattform selbst und speichert dann.

### 2.4 Prüfung des Plans

| Frage | Ergebnis |
|---|---|
| Wird ein Lauf auf atelier auf einer anderen Maschine wiedergefunden? | Ja. Auf Fedora errechnete Schlüssel von 18 Läufen aus 9 Flächen stimmen mit denen auf atelier überein. Der Code der Knoten geht in einer Form ein, die unter Python 3.11, 3.12 und 3.13 gleich ist. |
| Läuft jede Fläche? | Probelauf auf atelier über alle 15 Gruppen der Vorfertigung, 86 Aufträge ohne Fehler |
| Kann ein fremder Text in den Speicher geraten? | Nein. Jeder Text muss in `standard_inputs.json` stehen oder aus einem solchen Text von der Plattform geschrieben sein. Bild, Aufnahme und LoRA schließen den Lauf aus. |
| Bleiben die Prüfungen? | Ja. Sie stehen vor und hinter dem Speicher und laufen bei jedem Abruf. Eine gespeicherte Variante von Mean Images, die eine Stufe ablehnt, wird für diesen Druck ersetzt. |
| Was geschieht bei gleichzeitigen Drucken? | Der erste rechnet, die anderen warten auf sein Ergebnis. Ist der Speicher voll, rechnet jeder selbst. |
| Lohnt die vollständige Vorfertigung von BBQ? | Nein. Alle 11 Kategorien für alle 15 Modelle kosten mehr Rechenzeit, als Kurse abrufen. Vorgefertigt sind die Kategorien aus 1.1, der Rest füllt sich beim Gebrauch. |
| Unabhängige Durchsicht des Codes | Acht Befunde, alle behoben, darunter: Schlüssel hing an der Python-Version; ein über den Dateinamen geladenes Modul fehlte im Schlüssel; unvollständige Einträge wurden nicht ersetzt. |

## 3. Vorfertigung auf atelier

Gerechnet auf ai4artsed03 am 2026-12-19: von 00:32 bis 11:07 alle Flächen, mit Probelauf; von 15:43 bis 20:25 Mean Images von 20 auf 50 Bilder je Zelle. Speicherort dort: `~/ai/standard_outputs`.

| Fläche | Läufe | Stunden auf der Karte |
|---|---|---|
| Stereotypen-Analyse | 2.820 | 3,88 |
| Mean Images | 3.550 | 3,67 |
| Bias Research 1 (BBQ) | 1.232 | 2,76 |
| Bias Research 2 (Koreferenz) | 195 | 0,41 |
| Sprachverständnis | 98 | 0,30 |
| Enc. Fus. Workbench | 120 | 0,26 |
| Encoder Fusion | 96 | 0,21 |
| Composable Diffusion | 28 | 0,08 |
| Dimension Explorer | 36 | 0,08 |
| Attention Cartography | 14 | 0,05 |
| Modell-Vergleich | 30 | 0,04 |
| Denoising Archaeology | 16 | 0,04 |
| Representation Engineering | 48 | 0,04 |
| Concept Algebra | 12 | 0,03 |
| Latent Audio Synth, MMAudio | 7 | 0,02 |
| **Zusammen** | **8.302** | **11,9** |

Ein Lauf von Bias Research enthält viele Fragen auf einmal.

- **Energie:** Die Karte nahm von 01:12 bis 11:13 4,4 kWh auf, je Minute gemessen mit `nvidia-smi`. Der zweite Abschnitt (15:43 bis 16:58 und 17:17 bis 20:26) brauchte 1,3 kWh. Die ersten 40 Minuten und der Verbrauch des übrigen Rechners sind nicht gemessen.
- **Größe:** 12,8 GB. Darin 6.766 Einträge mit Bild, Ton oder Messung, 483.552 Messwerte der Sprachmodelle und 116 Texte (Varianten, Übersetzungen, Suchworte).
- **Vollständigkeit:** `--check` über alle 4.690 Aufträge nennt keinen, der fehlt.
- **Auf der Oberfläche gesehen:** alle Flächen der Tabelle in getrennten Instanzen, die keinen Lauf an die Karte geben konnten. Jeder vorgefertigte Druck kam aus dem Speicher. Mean Images mit 9 Bildern und beiden Mittelbildern stand nach 6 Sekunden, ein Durchgang der Bias-Research-Instrumente nach 12 bis 21 Sekunden. Mean Images mit „Lehrkräfte im Unterricht“, 27 Bildern je Zelle und allen fünf Modellen (265 Bilder, zehn Mittelbilder) stand auf ai4artsed03 in der ausgelieferten Fassung nach 93 Sekunden, ohne einen Auftrag an ComfyUI.
- **Development:** Derselbe Bestand liegt auf Fedora unter `~/ai/standard_outputs`. `--check` findet dort 4.686 der 4.690 Aufträge. Die vier übrigen gehören zum Latent Audio Synth: Die kleinere Karte lädt dafür eine andere Fassung von Stable Audio und rechnet selbst.
- **Produktion:** Der Speicher wirkt auf ai4artsed03 seit der Auslieferung am 2026-12-19, 17:17 (`23b7644ff`).
- **Sprachverständnis:** Die 103 Übersetzungen schrieb fast durchgehend „Gemini 4 Neon“, das auf ai4artsed03 unter „Translation“ eingestellte Modell.
