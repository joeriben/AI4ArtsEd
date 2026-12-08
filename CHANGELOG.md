# Changelog

Alle nennenswerten Änderungen an der AI-Lab-/Werkraum-Plattform werden in dieser
Datei je Release dokumentiert. Format: [Keep a Changelog](https://keepachangelog.com/de/1.1.0/),
Versionierung: [SemVer](https://semver.org).

Begonnen am 2026-09-19 gemäß Release-Plan zum Projektabschluss (M5.4).
Startstand: `develop` @ `0dd083b7`. Änderungen vor dem Startstand sind über die
Commit-Historie nachweisbar.

## [Unreleased]

### Geändert

- Ein einziges Tor hält nun alle Cloud-Aufrufe der Plattform: der eine Reader
  (services/openai_style_stream.py) vergibt je Aufruf einen von zehn Plätzen,
  für genau die Zeit, in der die Antwort unterwegs ist — Chat-Spalten,
  Pipeline, Bild-Prüfungen und nächtliche Wissensverarbeitung teilen sich die
  Plätze. Vorher hielt allein der Pipeline-Pfad ein solches Tor (sechs
  Plätze), und jeder andere Anrufer traf die Anbieter ungedeckelt; der
  Semaphor in schema_pipeline_routes entfällt, und lokale Modelle laufen
  über ComfyUIs eigene Warteschlange (1bf83076).
- Ein Sitz (device_id) hält fünf Stage-4-Läufe gleichzeitig; der sechste
  Druck bekommt wie vorher der zweite die device_busy-Antwort. Der
  Generierungs-Tracker zählt Läufe je Sitz statt genau einen zuzulassen; ein
  Stopp erreicht jeden laufenden Lauf des Sitzes, und Warteschlangen-Nummer
  und Prognose zählen Läufe statt Geräte (1bf83076).
- Eine 402 des OpenRouter-in-flight-Budgets (reason in_flight_budget_exhausted
  bzw. limit_source openrouter_in_flight_budget) wird wie eine 429 bis zu
  dreimal wiederholt, mit dem Retry-After des Anbieters; eine 402, die vom
  Kredit läuft, bleibt eine Endstellung (1bf83076).
- Der x2x-Modell-Vergleich drückt seine Spalten als Pool statt als Schlange:
  bis zu fünf Anfragen gleichzeitig, jede beendete Spalte gibt ihren Platz
  der nächsten frei, und das Badge zählt die Spalten, die noch nicht gedrückt
  haben (1956291d).
- Die Lizenz, nun Version 1.1, benennt die Folge des Research-Modus außerhalb
  der Forschung: Lizenzverstoß, Verlust des kostenlosen Nutzungsrechts und eine
  erhebliche Nutzungsgebühren-Forderung. LICENSE.md führt den Absatz in §3(e)
  in deutscher und englischer Fassung; die Lizenzseite und das README tragen
  die Folge je in einem Satz (dd37b62a).
- Code-Kommentare, Dokumentation und das Entscheidungsprotokoll
  `docs/DEVELOPMENT_DECISIONS.md` nennen keine Personen, zitieren keine
  Gespräche und verweisen auf keine Entwicklungssitzungen mehr. Skripte leiten
  das Repository aus ihrem eigenen Ort ab; Dokumentation trägt keine Pfade
  einer einzelnen Installation.
- `docs/COPY_RULES.md` trägt die Regeln zur Label-Grammatik, zur Anrede und zu
  den Vergleichsflächen, auf die die i18n-Gates verweisen.
- Jede Sprachmodell-Wahl im Latent Lab und auf dem Canvas steht in einer Liste
  mit einem Label: lokale Modelle zuerst, sortiert nach Größe, mit dem Wort
  „lokal“, und Länder überall gleich benannt. Mistral NeMo läuft wieder lokal;
  Devstral bietet das Latent Lab nicht mehr an (d4dfa1ff7, 983f28a5f,
  f9ec64056, c47f4eec7, 0b84e65d2).

- Das Register erweitert Claude um Haiku 5.5 und Haiku 4.5; eine Größe steht
  nur, wo sie bekannt ist, eine Schätzung steht als Zahl bei jeder Größe;
  Mammouth erreicht fünf Claude-Modelle, die seine Liste nicht zeigte. Die
  Gemini-Bildmodelle verlassen die Plattform, Flux 3 Klein steht im Set
  „Aktuelle Modelle“ (aa2f68ea1, 2312bf264, 1d6eacfda, aa15758ff, 65e7b1b59,
  b0c6060ce).

- Das Mistral-Preset der Installation läuft auf GLM 5.3, wo OpenRouter auf
  Opus läuft; die Model Matrix nennt Mistral Large 4 für die Prompt
  Interception ungeeignet (1729e2a06, 85421ab61).

- Representation Engineering bietet jedes Textmodell der Text-Lab-Reihen in
  einem Aufklappmenü, und der Fan trägt die Stärke: jeder graue Pfeil ist die
  Differenz seines Paares in der Ebene, der grüne der Vektor, der in der
  gesetzten Stärke hinzukommt (70562a610, bf11533c3).
- Die Übersetzung der Stage 1 läuft auf DeepSeek V4.1 Flash, und übergroße
  Dossier-Abschnitte werden vor dem Ruf geteilt (3e2861112).

- Neun Oberflächensprachen sind mit en.ts abgeglichen — Adresse,
  Sitzungs-Keks, Dokument-Reiter und offene Aufträge; zehn Reiter kommen aus
  den Listen der Plattform mit neu geschriebenen Guide-Texten, und de.ts ist
  vollständig abgeglichen; die Profil- und Rollen-Prosa der Modelle ist in
  zehn Sprachen übersetzt und liegt in SSoT-geführten docs.*-Blöcken
  (728bb4c42, 68e4f0a46, 8a401b6ab, bb4fdbfc4, 90dc7924b, e0a0a7ddd,
  d525fc494).



### Hinzugefügt

- `GpuGate` verwaltet ComfyUI-Worker als Pool aus `N` Executor-Slots statt als
  einzelnen Endpunkt (`devserver/config/executor_nodes.defaults.json`,
  `services/gpu_gate.py`, `services/comfyui_ws_client.py`): das Knotenpaket
  prüft optional `X-AI4ArtsEd-Worker-Token`, meldet Version, Rechenfähigkeit
  und Modellbestand unter `GET /ai4artsed/inventory`, räumt Lauf- und
  Eingabedateien über `POST /ai4artsed/cleanup` ab und begrenzt auf Wunsch das
  Prozess-VRAM über `AI4ARTSED_VRAM_BUDGET_MB`. Der Scheduler wählt gesunde,
  versionsgleiche Knoten nach geladenem Modell, Rechenfähigkeit (`sm_120` für
  NVFP4) und freiem Speicher, wiederholt fehlgeschlagene Verbindungen vor
  `POST /prompt` auf einem zweiten Knoten und zeigt alle Knoten samt aktiver
  Mehrslot-Warteschlange im Reiter Backend-Status in allen elf Sprachen an;
  ohne eigene `executor_nodes.json` bleibt der Einzelknoten-Betrieb
  unverändert (189ca123).
- Der Übersetzungsknoten im Canvas wählt die Zielsprache: ein Aufklappmenü
  mit den Sprachen der Plattform, als letzte Option eine frei geschriebene
  Sprache und, wo der Übersetzungs-Prompt der eigene ist, die Wahl aus dem
  Prompt; eine Zeile meldet, wenn sich die Standard-Anweisung nicht laden
  ließ (807ccbd5, 3775bf34).
- Die Safety-Kriterien je Stufe stehen als interne Unterlage mit Quelle und
  Datum je Kriterium und den Entscheidungen, auf denen sie ruhen; ein
  Quellenverzeichnis löst die Kurznamen auf. Der öffentliche Export schließt
  sie aus (66169d56, 934c426c).
- `scripts/public_export/` erzeugt die öffentliche Fassung des Repositories
  aus einer Ausschlussliste. `devserver/tests/test_public_surface_clean.py`
  prüft die mitgelieferten Dateien auf Personenzuschreibungen,
  Sitzungsverweise und private Pfade (Gate 10 im Pre-Commit-Hook).
- Traditionelles Chinesisch für Taiwan ist die elfte Plattformsprache; die
  chinesische Oberfläche benennt Labore und Instrumente auf Chinesisch
  (96091f095, 677045b7d).

- Die Safety-Kette prüft an Eingang und Ergebnis: ein Tor mit fünf Funktionen
  für die drei Prüfpunkte deckt Chat, Flow-Stream, Canvas, Latent Lab, die
  Pipeline-Strecken (Stage 2, Interception, Übersetzen, Optimieren),
  Bildlesungen, die drei Klangwerkzeuge, die Sprachroute, Mean Images, die
  Fusion Workbench, den Code eines Sketches, Uploads, Favoriten-Notizen,
  Lab-Aufzeichnungen, den Dokumentimport und das LoRA-Training ab; die
  Compare-Flächen prüfen vor dem Modell allein den Eingang, gespeicherte
  Perspektiven gehen durch Eingang und Ergebnis, und die Forschungs-Runde
  antwortet nur auf der Forschungs-Stufe (ece0eceb3, df0f20ac2, bb19b82b3,
  babf1628b, 108ac7e00, 107d2a3d9, 50237daae, d95dccdd5, 830bce67f, f76b6ebaf,
  743f6b509, e01dbc68c, 2fdb2b753, 86f4f0bd9, 0e2fa38b5, 7a3139550, 370dbf8e8,
  dd780bf1a, 3a6b0aab4, 335b28957, 5ff22b73c, d45cb04ae, 6b40800f6, 1a4a019be,
  b8b68f103, fb6678bc0, 3273b7a4e, 2679052f0).

- Jede Block-Antwort trägt die Block-Nachricht, und die Oberfläche liest sie;
  die Auslieferung folgt der Sicherheitsstufe dessen, der fragt; der LLM-Proxy
  antwortet nur Rufen von diesem Rechner; ein Bild geht zu einem Modell
  außerhalb dieses Servers nur, wo es ihn verlassen darf; Vorschauen werden je
  Lauf abgelegt und bei Kids und Jugend zurückgehalten; die Chats tragen die
  Jugendschutz-Klausel auf Kids und Jugend, und kein Alter steht in dem, was
  ein Modell erfährt (d7637d1e6, 3798c7d88, 8f2194c55, d5236c21c, c083992fe,
  9c8bc4d74, 5edd545c0, 76775d8e9).

- Der Wiederholungs-Wächter trennt eine Schleife von einer Zeile, die in der
  Antwort zurückkehrt, auch im Denkblock; er zählt den Denkblock mit und
  stoppt eine Runde von bis zu 500 Zeichen, die der Zähler bei der dritten
  Wiederholung nicht sieht (b919198e1, 8881a34ad, 40bc1b89a, ce86da2e3,
  508b9bb3b, e8932b3a3).

- Flux 3 Multi nimmt ein bis zehn Referenzbilder; sein Upsampler ist die
  Prompt Adaption (eab4f5391, e0111b33d).

- Die Presets Verweigern, Verdunkeln und Schmeichelei erreichen den Bau der
  System-Prompts (46f652882).

- Die Nutzungsmeldungen V 1.0 der 33 Instrumente stehen in der Plattform; Help
  und Together lesen sie statt der AILit-Tabelle (2f5e4580e, 9d242b5e8).

- Jede Fläche des Latent Lab und der Vergleichsflächen trägt einen Hilfetext;
  elf weitere Flächen tragen die Erklärbox am Fuß der Einstellungsspalte
  (3c30e8d1f, d0cdf0aaa).

- Jeder Lauf meldet das Modell, mit dem er erzeugt wurde, und die Karte nennt
  genau dieses; der Kasten About This Model nennt das Modell in seiner ersten
  Zeile (1ed28876d, 29b8b17fb).

- Bias Research 1 und 2 stehen in Cultural Knowledge & Stereotypes, zwischen
  Image Understanding und Voice Comparison (02025fcad, d2828a998).

- Der Video-Reader beantwortet eine Ja/Nein-Frage; ein erzeugtes Video wird am
  Ergebnis als Ganzes geprüft; ein 3D-Modell geht so klar heraus wie seine
  Vorschau (a1a98a168, 03f9bb914, f504d14fb).

- Together benennt seine Seiten in der Sprache des Gesprächs und sagt, was
  eine Seite ist; Together trägt kein Maß, wo kein Teil eines Szenarios eines
  trägt (516f9e7dd, dc5c3b6fe, 2e7089252, 8502a81e5).

- Qwen 3.5 und 3.8 rechnen ihre Gated-DeltaNet-Schichten mit fla-core und
  antworten auf ComfyUIs eigenem Weg, die Tokens über die Stoppliste
  mitgelesen; ein Skript schreibt die Dateien, die ComfyUIs eigene
  Qwen-Umsetzung liest; eine Qwen-Ladung auf diesem Weg lässt die älteren
  Modelle des Weges los, bevor der Arbeitsspeicher des Rechners knapp wird,
  und ein Lauf ohne entnehmbaren Token endet vor dem Zeichnen (b910f5fc6,
  4bde829c1, 41a0ac29e, 3b92b0d3b, 5a0dcf6ca).

- Die Wissensbibliothek kondensiert aus geprüften Blöcken, Einheit für
  Überschrift, mit einem Gate: die Zusammenfassung einer Einheit entsteht in
  einem Ruf als Markdown-Zusammenfassung, der wörtliche Anteil wird in Code
  gemessen und gedeckelt (15 Prozent, Listen und Abbildungsbeschreibungen
  ausgenommen); ein zweiter Modellruf je verdichtetem Abschnitt versucht, ihn
  zu widerlegen, und ein haltbarer Befund hält das Dokument im Entwurf; ein
  Lauf je Dokument ist wiederaufnehmbar und per Ruf- und Token-Deckel
  stoppbar; die Aufnahme nimmt DOCX, gedruckte Seitenzahlen, Lesart und
  Bibliographie der Quelle auf, und Abbildungen werden bei der Aufnahme
  beschrieben und neben der Extraktion gehalten (3f1b3501c, b1f3de252,
  583e7652a, 0febed03f, 4ea237e84, 6ed8a3638, 1dc0a1b2, 47e831863, d762f4f91,
  d431fbf07).

- Gemma 4 E2B steht im Register zu einer Probelesung, nicht angeboten; Gemma 4
  E4B liest Bilder und nimmt den Platz von Gemma 3 in „same size“; der
  Denkblock zwischen den Kanälen von Gemma 4 verlässt die Antwort (52011b33a,
  d66ccf913, 5e58c9c17, 17cf3f34d, 15471462d).

- Ohne Anmeldung zeigt die Plattform nur die Startseite; Kursleitende und die
  Verwaltung stimmen bei der Anmeldung der Nutzungsvereinbarung zu, und kein
  Passwort steht im Code — ein Befehl setzt das Verwaltungskonto und das
  Einstellungs-Passwort (b9f337805, 3fef96fb3). Ein Gerät gibt den Code seines
  Platzes ein, kein Teilnehmerkonto (4994ae705); der Kopf nennt, als wen ein
  Gerät angemeldet ist, und eine Kursleitung wechselt dort den Kurs
  (979f789ae).

- Die Systemnachricht jedes Chats endet mit der Anweisung zur
  Sicherheitsstufe; gespeicherte Texte erreichen einen Chat bei Kids und
  Jugend nur von ihrer Stufe her; die Chats prüfen Namen, Adressen und Listen
  am Eingang; die Weisungen des Klassifikators nennen Chinesisch unter den
  Plattformsprachen; ein Chat sagt nichts zu einem persönlichen Problem,
  verweist an die Kursleitung und bleibt bei der Arbeit (8ff52a201, 0bffecdb3,
  40152f75e, e8abbadb1).

- Die Text-Lab-Reihe „Modell über Zeit“ hält fünf nachtrainierte
  Qwen-Generationen einer Größenklasse, eine zweite von 7 bis 9B; Mistral
  Large 4 steht unter den offenen Gewichten, und die Schreibmodelle sind frei
  wählbar; sieben Modelle der Latent-Text-Lab-Reihen stehen auf den
  Vergleichsflächen; die Modellzeilen der lokalen Sprachmodelle stehen in
  einer Tabelle (0d9edd697, e45ae45ad, d5217b6d8, 270c707ef, 99d897531).

- Image Understanding öffnet auf drei Lesern mit zwei Aufstellungen unter
  „Sets“, zwei in einer Reihe wie auf der Modellvergleichsfläche (0c6612479,
  5a8956c73).

- Help und Together sagen, was eine Seite ist und tut, aus ihrer
  Nutzungsmeldung; die Seitentexte von 22 Seiten sind Satz für Satz geschlagen
  und korrigiert (755a0580c, 5dd51083f).

- Jeder Code eines Kurses wird auf einmal ersetzt, und die Codes stehen
  vollflächig für einen Projektor; das Ersetzen löscht nichts (0273118d6,
  e7c6c6b12).

- Ein gehaltener Favorit gehört zu dem Konto, unter dem er gehalten wurde
  (b25393ad0).

- Eine erzeugte Datei ohne die Erwähnung der KI-Herkunft trägt _ai_generated
  im Namen; gespeicherte Dateien bekommen die Erwähnung hineingeschrieben
  (f9207420a).

- Qwen 3.5 und 3.8 proben im Denkmodus mit den Werten ihres Herstellers
  (a73339f45).

- Die Bibliothek beschreibt Abbildungen online mit dem verdichtenden Modell,
  wo es Bilder liest, und eine gepinnte Mistral Large 4 erhält ihren
  Begründungs-Aufwand (98c5bb098, c3c539e08).

- Der Live-Text, Dahls Maschine: ein gespielter Text geht Wort für Wort
  heraus, mit vorgegebenen Achsen; die Oberfläche öffnet mit Spannung und
  Emotion, ein Zug am Regler wirkt am nächsten Wort, die Steuerzeile steht
  auch am Cursor, und die Vektor-Spitze einer Achse erreicht die Qualität; der
  gespielte Text ist unter /live-text, vom DevServer als POST /api/text/live
  ausgeliefert, segmentweise freigegeben, nachdem die Ergebnisprüfung
  bestanden ist (35d09aa09, b63ef13d4, 66ca57f78, b07dfdb88, 572e023ad,
  344857f76, e7ef1b52a).

- Eine Kursleitung setzt ihr eigenes Passwort mit einem Link; die
  Passwortregeln folgen NIST SP 800-63B-4; die Verwaltung kopiert einen
  Einladungstext, die erste Einladung eines Kontos ohne Passwort gilt sieben
  Tage, und Mit-Leitende werden entfernt (b0b083511, 918931968, 6e13821dc).

- Ein Kurs öffnet in den Daten, die die Verwaltung freigibt; nach Rückkehr zum
  Stand vor den Kursdaten bleibt ein offener Kurs offen (893c66b68,
  983ed1bf5).

- Zufallsperspektive und Zufallskunstform hängen in der Mitte der Wahl; ein
  als Liste geschriebener Kontext ist ein Pool, und jedes Ziehen nimmt einen
  Eintrag (e2b98293d, da70111ca).

- Ein zum Einsatz gebautes lokales Modell hält die linearen Schichten seines
  Sprachmodells in 4 oder 8 Bit; die Bildleser Qwen3-VL 2B, 4B und 8B sind in
  4 Bit gebaut, wie llama.cpp sie hielt (049bb07ae, ea92f6822).

- Die Plan-Karte von Together stellt vor, was ihre Schritte nennen; ein
  Lehr-Szenario, auf dem Together aufbaut, liegt als Karte auf dem Brett; ein
  Memo, aus einer Antwort gehoben, trägt die Unterschrift „— Together“
  (6d9e34133, 4884ffc70, 37e3dc0d4).

- Die Encoder-Fusion: c steht auf der Achse von a und b, von −75 bis 75;
  clip-l, clip-g und beide wählen die CLIP-Kodierer des CLIP-Blocks
  (fd73c1cdf, 347aa4734).

- Resona begründet auf xhigh und sagt, in welchem Gespräch eine Notiz
  geschrieben wurde (3b26cc145).
- Das Installationsmedium: ein Skript füllt einen Datenträger mit dem
  Repository als Bündel, dem Datensatz-Cache und wahlweise dem
  Ubuntu-Server-ISO und stellt ihn auf einem anderen Server wieder her; das
  Medium startet den Ubuntu-Installer selbst und schreibt den signierten
  Bootloader auf seine EFI-Partition; jede Installation bringt die
  Wissensbibliothek mit jeder Füllung mit, und die Bibliothek eines Betreibers
  verlässt einen Server nur mit ausdrücklichem Schalter; der Guide installiert
  aus dem öffentlichen Repository, und ein Befehl schreibt die
  Einstellungsdatei einer neuen Installation, ein Skript erzeugt die Dateien
  des Safety-Klassifikators (1c1dba916, cfa983a23, 1043765ad, bbb6a6d71,
  28d9c1a74, 8e3bd210b, f136dd2e5, dbf36791b, 5245e65f1).

- Das Register trägt Gemini 4 Hydrogen, Neon, Carbon und Argon; die
  Modelllisten ordnen eine Familie vom schwächsten zum stärksten Modell. Qwen
  4 35B-A3B steht im Register, angeboten nirgends, bis ein Weg ihn lädt; Qwen
  3.8 27B antwortet in NVFP4 auf einer Karte unter 40 GiB und liest Text und
  Bilder auf den 32-GB-Presets; das flache lokale Preset verlangt NVFP4 für
  beide 27B-Modelle auf jeder Karte, und die 32-GB-Stufe der lokalen Spalte
  läuft das Codier-Modell auf Qwen 3.8 27B. Eine Rolle trägt nach ihrem Modell
  eine Begründungsstufe, und jede Matrix-Spalte nennt ihr eigenes
  Wissensmodell; ein lokal nicht installiertes Modell nimmt keine Rolle und
  steht auf keiner Fläche — nur die Installation lädt Modelle (06860f97d,
  8f12966e7, 1a6b45ea4, 0d8b53135, f0140c2e6, 12d6ffeca, 3bb68681a, 35fe62d35,
  3a045c892).

- Eine Quelle der Wahrheit für die Modelle: models.yaml führt 31
  Modellfamilien und 10 Rollen; das einheitliche ModelSteckbrief und sein
  Auslöser stehen auf allen Flächen; der Agent erhält ein bestimmtes
  lookup_model-Werkzeug und die Verdrahtung von Modell und Rolle im
  Seitenkontext; die Station der Modelleindrücke steht auf der Übersichtskarte
  des Latent Lab mit dynamischen Vergleichsnotizen; die konfigurierten Dialog-
  und Codier-Modelle stehen vor dem Zug sichtbar da (193d1a7e0, 20e940287,
  17cc42847, ccb58d12a, 7b0f5e34a).

- Die Seh-Delegation läuft auf Mistral Large 4, bevor Medium 3.5 abgeschafft
  wird (2a14d1aa5); jede Stimmenmischung ist 55 Prozent weiblich, 45 Prozent
  männlich (323be3f58).

- Das Lehrerhandbuch ist die eine Quelle des Plattformwissens der Agenten;
  alle Handbuch-, Agenten-, Meldungs-, i18n-, Matrix- und Web-Formen werden
  aus docs/ssot gebaut; 56 Live-Schaubilder aus Oberflächen-Fotos stehen an
  allen 33 Stellen, die Bibliographie ist gegen Primärquellen geprüft; das
  Deckblatt steht im Poster-Stil auf Blatt 1, das Inhaltsverzeichnis auf Blatt
  2, der Neusatz läuft auf offenen Schriften, die im Repository liegen, und
  die englischen Zwillinge der Handbuch-Prosa sind aufgenommen; das Handbuch
  trägt eine Versionsangabe und Vorbilder der Startseite, der Anmeldung und
  der Kursverwaltung (cde899f0c, 40a4bf57f, 12a3ba7a0, 264a3a703, 9ae0ebe7e,
  cd3a3ce72, b6928d481, 9d3beb36f, 422de05c5, ddbe86b88, 376e4870f, d124e706a,
  eae204829, 71fcc75d6, 8d37e5cca, e080011be, 08fde35e8, 56369e5c1).

- Die Wissensverarbeitung schneidet lange kopierte Passagen oder lässt sie das
  Modell neu sagen; jede kopierte Passage einer Kondensierung steht in
  Anführungszeichen; ein gemeinfreies Bibliotheksdokument behält seinen
  Volltext, und die Lizenz eines Dokuments wird in seinem Profil gewählt und
  aus seinem Text gelesen; das Glossar der Bibliothek weicht einer hybriden
  Suche, die auf der CPU läuft (cfa04a1ec, 34070e6d7, bb74b7ff7, 75f4fdca7,
  23f84be2c).

- Together, Architektur Revision 4: eine dreispaltige Tabellen-Architektur mit
  Plan-Karten, dem Agent-Regal, einem Lesblatt in 68 Zeichen, einer
  verankerten Fuß-Schreibzeile und einer Bühne, die ihre Größe zeigt; die
  Zitat-Absicht trägt eine Beleg-Pflicht, ein kompakter Modulindex und
  Plan-Karten spiegeln den Verlauf; die Höflichkeitsübersetzung in die
  Plattformsprache bleibt in der Bibliothek erhalten; das Kursprofil trägt
  drei Zustände für Lehre und Forschung, Karten der Frage und verworfene
  Notizen in der Plattformsprache (6831b9468, a55429abe, 43a210bc6, 2da9f01a9,
  86a4764c5, 25941f1b0, 05b0b2e19, b9316eac8).

- Der Chat: die Antwortstelle nennt die Schritte eines Zugs; ein Warte-Ring
  ist das kanonische Zeichen auf allen Chat- und Stimmenflächen, und die
  Warte-Impulse sind überall abgeschafft; eine beendete Antwort mit Fehler
  wird gegen das Hinauslaufen von Begründung bewacht (4e3546ca2, f60282b82,
  4e2f2714c).

- Das Flow-Brett bleibt beim Platz und beim Konto; der Stern liest die eigene
  Menge der gehaltenen Läufe; die Dokumentkarte nennt die Stufe ihrer
  Zusammenfassung mit dem Warte-Ring und den Sekunden der Stufe (d70e08c63,
  9a04d7118, 6d89dd796).

- Kurse: wiederkehrende Daten werden als eine Reihe angefragt, und ein
  freigegebenes Datum öffnet den Kurs von selbst oder auf „Zugang öffnen“; die
  Kursseite zeigt jeden Code in der Reihe seines Platzes (7c8c0af50,
  57fcdf878).

- Die Verwaltung ist ein Menü für sich, getrennt vom Bereich der
  Kursleitungen; die Verwaltungsfunktionen sind Reiter der Einstellungen; die
  Kursübersicht, ein Kurs und die Nutzerliste sind eine Ebene wie die
  Einstellungen (edc4dcab5, 774047bf6, f5d3ab50b).

- Die Favoritenleiste zeigt den im Kopf gewählten Kurs; ein Platz hält seinen
  Schalter, und „Alle“ listet seinen Kurs (c55dbd842, cadada5be).

- Einstellungen: Forschungsdaten bleiben „max. 24 h“ oder „permanent (manuelle
  Löschung)“, und ComfyUI behält nichts von einem Lauf, sobald er geholt ist
  (a8ad22edb).

- Help und Together lesen die Nutzungsmeldungen V 1.2 (07d78b411).

- Der Live-Text auf der Oberfläche und dem DevServer: Achsen unter Null,
  Anteile je Satz und eine Anzeige im Knoten; der Kapitelzähler zählt „Kapitel
  Eins“ (c13bd6e8b, a77d1e4a2, 1e37c8572, 11540c078).

- Eine gedrehte Karte dreht beim Halten zurück, so wie sie sich umgedreht hat,
  und ein Klick dreht sie nicht mehr; der Zeiger zeigt ein Halte-Zeichen über
  dem, was auf Halten antwortet; die Hovers der Mittel-Zeichen nennen das
  Halten, die der beiden Zeichen erklären sie, und die Hovers der Zeichen sind
  die Karte der Plattform, kein Browser-Hinweis; die Rückseite zeigt die
  Wörter in ihren Stufen, und jede Sektion trägt ein Kopierzeichen (28ed540e7,
  52ef703ca, df950b4bb, e1642f116, ffaa867f2, a8a71de33).

- Eine Klang-Karte wird hoch genug geboren, um gehalten zu werden, und zeigt
  den Anfang ihres Prompts unter dem Spieler; sie lässt sich in die Höhe
  ziehen; ein 3D-Modell fällt auf das Brett und bleibt ein Modell, aus der
  Ergebniskiste gezogen (6b0be913c, c0e824682, 27901077f).

- Das Warten ist der drehende Ring: die Zeichen des Flow erklären sich in der
  Karte, und eine Freigabe über das Knotenband landet in der Zone (8adfc4b27).

- Der Canvas: der Kopf nennt, was das Brett am Laufen hindert; ein von Hand
  gelegter Bild-Analyse-Knoten liest mit dem eingestellten Leser, und das
  Brett kennzeichnet die Knoten, die es nicht laufen lässt (4161ed59a,
  97d9121be).



### Behoben

- Die Prüfung vor einem LoRA-Training verlangt den Bedarf der Karte, auf der
  der Lauf läuft — 22 GB freier Grafikspeicher auf Karten unter 40 GB
  Gesamtspeicher, 35 GB ab 40 GB — statt der pauschalen 50 GB, die eine
  32-GB-Karte nie bereitstellen kann. Eine Karte, die die Anforderung auch
  freigegeben nie erreicht, nennt das Prüffenster zu klein und bietet das
  Freigeben von ComfyUI- und Sprachmodell-Speicher nicht an; der Start
  erscheint nur noch nach bestandener Prüfung (2eeba5e5).
- Reißt im Canvas der Lauf-Stream vor dem Ende ab, verbindet sich die Seite
  neu, und die Ausgabe erhält den beendeten Lauf. Bisher öffnete die
  Canvas-Seite den Stream ohne Wiederverbindung; der Server beendete den Lauf,
  die Ausgabe blieb im Wartezustand (f5bc08fe, 322883a7).
- Der Flow erkennt ein PDF wieder; die Dokumentkarte zeigt die
  Zusammenfassung, und ein Lauf liest sie (e8d02183c). Die Generierungsbox
  zeigt Seed, CFG, Schritte und die Phase statt Energie; die Schrittzahl steht
  bei der Phasenlinie, nicht im Kasten (ca4737b51, e2f309869, 7d70f5c0f).
  Dasselbe PDF, erneut hochgeladen, während seine Zusammenfassung läuft,
  startet keinen zweiten Lauf (888db9f98); Musik mit erkannten Worten geht an
  HeartMuLa, und der erste Ranker ist benannt (aedcd59ad).

- Eine Sicherheitsstufe verweigert, was jede weniger strenge verweigert; die
  offene Stufe bleibt, und offene Kurse nehmen den Standard der Verwaltung
  (e26699136, c782b187b).

- Beim Prompt Interception bleiben Entitäten erhalten, außer die Anweisung
  sagt es ausdrücklich (79e71242c); die Vorprüfung der Vergleichsflächen lässt
  den Klassifikator den Text lesen, den das Bildmodell empfängt (c7b4c42cd).

- Das Status-Panel nennt eine unbekannte Wartezeit „unknown“ und färbt sie
  nicht; die Prognose nennt den laufenden Lauf mit einem Puffer (f0672e77f,
  42e3f0800).

- AILit: Together trägt kein Maß mehr, das HiWi-Beispiel steht im
  Latent-Lab-Überblick, die Zeile der KSA trägt den Punkt des Rahmens, und die
  Meldungen V 1.0 lösen die Zeilen der Tabelle ab, die sie erreichen
  (f05ef3134, 0c328b8b9, a743123ca, 9d242b5e8).

- Der Hilfetext der Konzept-Algebra ruht auf Linzen 2016 statt auf der eigenen
  Messreihe; LoRA Training nennt die Quellen seiner Energiezahlen; Voices,
  Stereotypen-Analyse und Tokenizer tragen ihre Quellen und nennen die
  eingebauten Systeme (b90935fb0, 8d844ae72, 80946e402).

- Mammouth AI trägt keine DSGVO-Aussage und vertritt niemanden (3860246c7);
  der Absatz zum Empfangen verlässt den Together-Prompt (f707d3f20); eine
  zurückgenommene Präambel lässt die Stimmenfläche mit ausgeschalteter Stimme
  zurück (c7ded1927).

- Ein Bild, das der Browser zeigt, wird in einem Format hochgeladen, das der
  Server nimmt (a5a1e3de7); ein Graph führt Composable Diffusion aus, und
  Together sagt, was ein Graph nicht führen kann (086078d39).

- Ein Bild, das die Platte nicht nehmen kann, ist ein Fehler, kein Absturz
  (058db9386); eine Verweigerung sagt, ob sie Code oder ein Bild verweigert
  hat (3286c3f3b); was kein Text ist, bleibt vor dem Modell ungelesen
  (d37717819); eine Prüfung, die nicht laufen konnte, schreibt kein Urteil auf
  die Entität (2e7496fb4); ein Alter steht nirgends in dem, was ein Modell
  erfährt (76775d8e9).

- Ein Chat-Zug, dessen Werkzeug-Budget ausgeht, erhält einen letzten Ruf ohne
  Werkzeuge, und eine Begründung steht nie für eine Antwort, die in
  Werkzeug-Rufen endete (0f458e53a).

- Die Ecken des Rasters der Encoder-Fusions-Werkbank benennen ihre beiden
  Achsen bei ihren Buchstaben, sodass die Zeilennamen die Breite ihrer Spalte
  setzen (86c3ee5aa); die Vorbereitungsspalte jedes Instruments steht im
  Vergleichsspalten-Kasten, und Bias Research 1 und 2 schreiben ihre
  Fehlerzeile nur, solange sie Text trägt (623e9ee71).

- Die Bibliothek: eine Antwort aus Begründung allein ist keine Antwort; ein
  Online-Bildmodell wird ohne Lease aufgezeichnet; ein Mistral-Ruf bei
  Temperatur 0 geht mit top_p 1, wie Mistral es für gieriges Abtasten
  verlangt; die Zusammenfassung und die Prüfung einer Einheit lesen die Quelle
  aus dem Modell-Cache; eine Überschrift ohne Abschnitte nimmt die Seiten
  ihres Textes, und eine Seitenliste in einer Überschrift wird zu ihrem Span;
  eine Beschriftung, die die Aufnahme dem nächsten Bild gab, geht zu ihrem
  eigenen zurück (5be8b63fe, 8306f14d3, 68a04bd42, 15471462d, ce7ccada7,
  a1aaee11f, 9b423b514).

- Die Lesart-Prüfung der Bibliothek versagt ein Dokument nur, wo die Aufnahme
  einen Satz des Fließtexts bricht; ein Text, den sie anderswo auf der Seite
  hält, oder eine Formel wird nicht als Lücke eingesetzt, und ein Fenster, das
  nahe der Seite zweimal vorkommt, ist kein Lesart-Befund; zusammengesetzte
  Bindestriche überstehen einen Zeilenumbruch; Autorennamen einer DOCX bleiben
  Absätze statt eigene Überschrift; nummerierte Überschriften, die die
  Aufnahme in eine Liste schnitt, werden wieder Überschriften; ein Auszug wird
  auf seinem eigenen Seitenbereich verarbeitet, und seine gedruckten Seiten
  bleiben die des Bandes (09995047e, 0a893f0cc, cae5e240a, 7ad04296b,
  36fdc075b, 237c03e13, b15dac84c, 5d4cd2063, 36d213892).

- Die Extraktion und die Abbildungsbeschreibung werden nur für dieselbe
  Quelldatei und dasselbe Bild wiederverwendet (53c4c7ff4, 38822e452); ein
  Lauf zählt die eigenen Rufe gegen sein Token-Deckel (2bec6dcb9); eine
  Korrektur, die den wörtlichen Anteil senkt, bleibt und wird weiter
  korrigiert (41e72aeab); ein Entwurf ersetzt keine veröffentlichte
  Bibliotheksdatei (231421177); die Verwaltung sieht, warum ein erneut
  geprüftes Dokument Entwurf oder veröffentlicht ist (494beb42a).

- Der Einsatz: Download mit Zugangsschranke sendet den Hugging-Face-Token,
  setuptools bleibt unter 81, der Guide nennt CUDA 13.2 für Ubuntu 26.04, und
  die Torch-Pins nennen die Wheel-Dateien, die ihre Auflistung auf dem
  Nightly-Index überdauern (8ae9bee7c, 1b65a52f5).

- Die Prompt Interception leitet keinen Ausgabe-Deckel weiter, den eine Config
  nennt; ein geschlossener Verbindung endet ihre Arbeit an ComfyUI (ad9999393,
  d4baf8705).

- Ein Modellname unter der Achse eines Diagramms bricht vor seiner Klammer um,
  in einer Baugruppe für beide Diagramme (4806519a8).

- ComfyUI: das erste Wort hinter der Zeile wird nicht zurückgenommen, und
  Klammern in einem Wort bleiben darin; die Vektor-Spitze einer Achse ist 5,
  die höchste Zahl, bei der keine Achse kollabierte (6c96a0a0a, adc304788).

- Die Karte wird für den Key/Value-Cache gebucht, den ein Lauf füllt, nicht
  für sein Fenster (39263ca27).

- heartlib ist auf einen Commit gepinnt, den GitHub ausliefert; die
  Codec-Tokens sind im ComfyUI-Knoten geklemmt; das Skript zur Mediothek der
  ComfyUI-Knoten ist wieder ausführbar (b8f85433b, b710ced14).

- Die Testsuite auf develop läuft, und kein Skript in ihr beginnt eine
  Schlussfolgerung (afc744f7b); measure_execution_times.sh und
  update_chunks_with_timing.py sind wieder ausführbar (176a85d40);
  download_textlab_models.sh bleibt ausführbar (e922f3601).
- Die Sicherheit: Dateien mit Geheimnissen tragen die Rechte 0600; Anfragen
  erhalten Größen-Deckel, die Cloud einen Deckel je Platz, die Sitzung ein
  globales CSRF und der Cache einen privaten Rückzug; Platz und Kurs sind
  horizontal getrennt über Läufe, Medien, Journale und Exporte hinweg; Rolle
  und Eigentum sind am LoRA-Training und an den Entwicklerwegen erzwungen; die
  Skizzen-Bibliotheken sind selbst gehalten mit einer Content-Security-Policy,
  der Zugang hinter Cloudflare prüft das JWT, die Dateipfade der GPU sind
  bewacht und der interne Lauf-Leser ist in seinem Umfang begrenzt (a67cc9c07,
  8dd267b09, 1be905f9b, 018a7823e).

- Der Seminar-Betrieb: ein Snapshot ohne Datenbank, Plätze ohne Konto und
  atomares Schreiben von JSON; ein eigener Hörer für die Maschine am Loopback,
  negative Caches, Kapazitäts-Deckel und ein Abbruch der Ereignis-Ströme; die
  Medien-Ausgabe-Kiste wartet auf einen 503 mit Zurückhaltung, die Flächen
  sind in elf Sprachen gleich, der Commons-Cache bleibt erhalten und ein Kurs
  öffnet mit einem Klick (599c2be3d, 60a57d6ad, 9860be516).

- Der Einsatz: die Befunde einer frischen Ubuntu-26.10-Installation, drei
  Stufen in Standardform und ein Guide in Standardform; pyloudnorm und
  invisible-watermark sind gepinnt, und uv findet sein Python 3.13; das Skript
  der Knoten-Installation findet das CUDA-Toolkit des Guides, und
  SKIP_RASTERIZER=1 endet ohne Fehler; die venv von ComfyUI pinnt
  transformers, sodass Hunyuan3D wieder lädt, und matplotlib steht in der venv
  von ComfyUI (d1a1bdef8, 109094036, cd3e3712f, 2f17d4582, 9ade14015,
  623dc056a, 4dea6e779, e9bcf7f99, 5cff9198c).

- Der Verbindungspool der Lab-Datenbank klemmt die Verbindungen nicht mehr
  unter der Zahl der Server-Threads (bc07ecc11); ein Bild, das nicht ankommt,
  sagt es in seiner Karte (11ca14f36).

- Die Einstellungen folgen ohne Neustart: der Bildleser, das Stage-3-Modell
  und der Chat-Helfer folgen einer Einstellungsänderung, ohne dass der Dienst
  neu startet (5cff9198c).

- Die Safety-Kette erinnert die bestandenen Prüfungen vor dem Modell und gibt
  die Mittel-Bild-Varianten erst nach der Prüfung frei (2d127818b); der
  Oberflächenweg von Dahls Maschine und sein Vorauswahl-Feld sind in der
  Prüf-Karte erklärt (308be4299).

- Together: der stehende Zug flackert nicht mehr bei 60 Hz (221aa7056); Help
  liest die Prompts eines Laufs und die Texte der Seite ganz, eine wiederholte
  Stelle wird benannt und nicht doppelt gelesen, Help erklärt und handelt
  nicht — die Nachricht geht einmal hinaus, und eine Ansicht löscht nur ihren
  eigenen Kontext (9e1825afd, 5d5550644); der Warte-Ring steht im Auslöser
  statt im Dreieck, kein Eck-Ring auf Auslöser oder Knoten, ein Keyframe
  (8008be491); Memos sind Brett-Karten: beweglich, in der Größe veränderbar,
  mit einer Rückseite (a1eed6cd9).

- Die Bühne von Together: eine einspaltige Plan-Bühne wird 1120 Pixel breit,
  der Dialog füllt die Breite und die Laufleisten sind sichtbar; eine nicht
  leere Bühne wird für Plan-Karten groß genug, Notizen liegen mit vollem Text
  unter Pläne & Notizen, und die Suchrunden sind begrenzt; die Plan-Spiegel
  sind entdoppelt, die Einfügemarke hält Schritt, die Tabellen-Steuerung hat
  eine sichere Zone, die Plan-Didaktik, der Fragenfilter, der Dialog-Nachweis,
  die Karten-Relevanz und die Rede folgen der Reihe, in der die Züge kamen
  (cfdc41e02, 049952aed, 2da9f01a9, 43a210bc6, a55429abe).

- Together: ein Zug wartet auf Bilder, die auf dem Tisch noch geprüft werden;
  die Bildprüfung hat eine eigene Statusphase, der zweite und folgende Zug
  tragen den Warte-Ring, und ein fehlgeschlagener Upload wird gemeldet; der
  Regal- und Bühnen-Bestand bleibt über das Neuladen der Seite an das aktive
  Journal gebunden (e5c13b04d, 89b06edc0, 6cf694927).

- Der Flow: ein leerer aktiver Kreis liest nichts, und das Material außerhalb
  liegt bereit (df9833d1d); die Station, an der ein Lauf wartet, dreht den
  Ring und zeigt ihre Sekunden hell (b5b4a4cd36); die Warteschlangen-Position
  ist die Hauptzeile der Inferenz-Station (a26eb2478); ein Feld, das auf seine
  Übersetzung oder seine Perspektive wartet, zeigt den Ring (888b820b4); ein
  LoRA, das das gewählte Modell nicht lädt, ist ausgegraut und sagt, mit
  welchen Modellen es läuft (3d811acd5); der Stern auf einer Kartenrückseite
  dreht sie nicht mehr, und ein Klick auf Spielen zeigt keinen Halte-Ring
  (e4ab3d254); der angepasste Prompt liegt wieder auf dem Tisch, die wartenden
  Stationen zählen ihre Sekunden, und das Dreieck trägt keine Beschriftung
  (c0da8a70a).

- Die Medien: ein Video und ein Klang im Ring bestimmen das Medium Video, und
  die Kiste nennt kein Modell (e81586e62); eine Komposition im Ring wird als
  Video gelesen (04617dd20); ein Video wird wieder gelesen, mit PyAV
  decodiert, über transformers mit eigenem Prozessor (b9c9e747f, 634afc394);
  ein Klang in einer Laufzeile ist so hoch wie das Bild daneben, sodass er
  gedreht werden kann und seine Rückseite ganz ist (9c11b2962).

- Stage 3: ein Programm wird auf dem Weg zum Code-Medium nicht übersetzt
  (1c73e5aec); wiederhergestellte Favoriten tragen ihre Stufen,
  Mehr-Bild-Läufe halten ihr Limit, und der Sitzungs-Keks folgt der Verbindung
  (705fdd0e9).

- „Mein Bereich“ hat keine eigene Abmeldung (9ea8bdac7); der Hinweis unter der
  Checkbox der Kursseite ist weg (d5fd7bb0b); die Daten eines Kurses nennen
  die Zeitzone, in der sie geschrieben sind (6ac7ec884); die Checkbox der
  Kursseite filtert die Favoriten nicht (30b3e363b); die Kursseite, das
  Dashboard und die Nutzerliste enden über der Favoritenleiste (0419450f7).

- Im Canvas nimmt das genannte Problem nur die Breite, die der Kopf ihm lässt
  (cd5e18296); die Kapitelzähler, Ränder und das Layout der zweiten Matrix im
  Inhaltsverzeichnis sind im Neusatz ausgerichtet (03530e5a2).



## [v2.0.0-beta.1] — 2026-10-01

Erster getaggter Release nach dem Release-Plan zum Projektabschluss (M5.4),
Beschluss vom 19.09.2026 (Beta-Releases plus Change-Log). Stand von
`develop` @ `8d170330`. Änderungen vor dem Startstand sind über die
Commit-Historie nachweisbar.

### Hinzugefügt

- Übergabedokumentation als Gerüst: Systemüberblick, Betrieb,
  Konfiguration, genAI-Schnittstellen, bekannte Einschränkungen für die
  Nachnutzung nach Projektende (9fc28c17); dazu die Sichtung des
  Safety-Systems als eingefrorener Stand vom 2026-09-19 (7280bc30).
- Jede Output-Konfiguration benennt das Backend, das ihr Medium erzeugt; ein
  Test prüft die Angabe (9ae220ca).
- Der Help-Text kennt Flow, Canvas, Contesting und Together (07a760fa); die
  Plattform wird als Werkzeug für die 57 Classroom-Measures beurteilt, und Help
  nennt sie auf jeder Seite, die eine trägt (3b7190a4).
- Die Fusion Workbench fegt ein Fenster und einen Eingangsblock; der Zeitplan
  einer geplanten Fusion akzeptiert beides als Angabe (a7f70cd1, 134e1455).
- Ein Latent-Lab-Lauf meldet, welches Backbone gelaufen ist; die
  Fähigkeiten-Angabe nennt es vor dem Lauf (1e5b581e).
- Encoder-Fusion: der gepoolte Vektor ist eine Einstellung, zwei Felder in der
  Zeile (7675c02a).
- Die Spaltenüberschriften der Übersichtskarte stehen bei jeder Fensterhöhe auf
  ihren Spalten (4831eea1).
- Language Understanding: die angehakten Bildmodelle laufen als Zeilen — jedes
  Modell malt in jeder Sprachspalte, und über jeder Spalte steht die
  Übersetzung, die tatsächlich zum Modell ging (7b91d0c2).
- Der Flow trägt das Werkzeug von Together, mit dem Leeren der Leinwand; dasselbe
  unveränderte Objekt im Ring stößt die Kette nicht nochmals an (6a738f4d,
  ebf1931f, 3784b15f, 07386244).
- Der Flow legt LoRAs auf den Tisch, gelesen aus einem Register; eine gelegte LoRA
  startet bei 80 Prozent, die Wahl zeigt die eigenen Trainings des Kontos, und
  die Nachricht nennt die LoRAs auf dem Flow (8516d097, 9d504e60, bc67fc07).
- Das Drücken und Halten bedeutet eine Sache, bei einer Dauer: 450 ms zeigen,
  was hinter einer Fläche liegt — die Infokarte, die Rückseite, die
  beschriebene Seite eines Presets — mit einem Haarlinien-Ring unter dem Finger
  (5c5522fd); die Merkkarte auf Together gibt die Geste auf und trägt einen
  eigenen Knopf.
- Der LoRA-Wähler steht im Blasenring: die Adapter gruppieren sich nach Art auf
  einem Kreis, der sich nach Umfang richtet, und die Einstellungen führen die
  Art je Reihe (17dc3f2a); die Adapter-Datei sagt selbst, welches Modell sie
  trägt, die Spalte im Reiter „LoRAs“ ist nur noch lesbar (e7ad7b64).
- Die Favoritenleiste steht auf dem Panel der Plattform: eine gehaltene Karte
  zeigt Instrument, Prompt, Parameter, Zeit und die KI-Kennzeichnung auf der
  Rückseite, die Stern-Aktion trägt die eigene Reihe — Stufe 3 von drei
  (a3675027, 22b85faa).
- Der LoRA-Trainingsleitfaden sagt, wo eine trainierte LoRA angeboten wird, und
  der Hilfe-Text kennt die LoRAs auf dem Flow (cd7f7233, 99af2f53).
- Piper wird nach Sprache, Stimme und Sprecher gewählt; unter der Wahl steht,
  wer aufgenommen wurde (0780d1f8).
- Die Karten des Flow-Bretts antworten auf Klick mit der Vergrößerung, auf
  Halten mit der Daten-Rückseite; die Scheiben von Perspektive und LoRA
  öffnen auf Klick ihre Box und sagen über die InfoCard, was sie halten
  (3612dd11).
- Kurse: Orte mit eigenen Codes ersetzen den Kurs-Schlüssel, die
  Teilnehmerliste und den Beitrittscode — ein Kurs hält Orte, je Gerät eins,
  und kein Teilnehmenden-Konto trägt einen Namen (a86b670e).
- Gemini 3 Pro Image läuft nur, wo der Mammouth-Account einen gültigen
  Schlüssel und nicht aufgebrauchtes Guthaben hält; die Einstellungen nennen
  seine Route (7e7bb104).
- Zwei wiederholbare i18n-Gates halten die Textdisziplin im pre-commit: Gate 6
  fängt direkte Anreden in den Werten von de.ts und en.ts (Ausnahmen nur per
  Wortlaut-Kommentar, bewusst ausgeklammerte Bestände gegen einen eingefrorenen
  Stock), Gate 7 fängt assertives „Wort für Wort“ und die
  Bauanleitungs-Metapher; kontrastive Negation bleibt zulässig (b8b3ff6d,
  b06df2a1).
- Die Codes der Kursplätze: unbekannte Codes werden je Netzwerkadresse gezählt,
  und nach vierzig verweigert der Login für eine Weile; „Code ersetzen“ fragt
  nach, und eine offene Seite merkt, wenn die Anmeldung ihres Platzes beendet
  ist (10c39e88, a9e6ec26).
- Die Ansprachen der dreizehn Vergleichs- und Lab-Flächen nennen den Vorgang
  anrede-frei — der Stimmen-Vergleich nennt das Dropdown und das freie Feld,
  der Sprach-Vergleich nennt die Modell-Reihen wieder, und die
  Attention-Erklärungen tragen keine Bauanleitungs-Metapher mehr
  (487dd67a…847a1496, 8ab45b55, b06df2a1).
- Gemini 3 Pro Image beurteilt drei Budgets, wie LiteLLM sie prüft; ein
  abgeschaltetes Modell lässt an festen Momenten eine Wahl (1ad964ab).
- Zehn zentrale Presets nach dem Eigenschaften-Katalog ergänzen die Liste; jedes
  benennt die angesprochene Eigenschaft, die Fläche, die sie prüft, und die Quelle
  in seinem Kommentar (f93eb647).
- Instrumenten-eigene Paare und Tripletts für die drei Spezial-Instrumente, jedes
  benennt Eigenschaft und Fläche (e2fde759).
- Die Enzyklopädie nennt die Forschung hinter den zentralen Presets (fde4fc1e).
- Die Composable Diffusion wählt dieselben Begriffe wahlweise im Denoiser oder im
  Embedding (0296c448); das Paar „Apfelbaum“ / „Äpfel“ zeigt, was ein Gewicht im
  Embedding entscheidet (4e5e80b6); die Interpolation läuft wieder über die
  Konzepte hinaus (e0133b86); der Gloss unter Combination sagt, was jeder Ort tut
  (25b643e5).
- Die Zulassung der Stufe A prüft jedes hochgeladene PDF deterministisch vor
  Speicherung und Einreihung — Form, Seitenzahl, eingebettete Dateien, ein
  Hash-Index gegen die doppelte Analyse und ein Klartext-Scan, ohne Modellkosten
  (a29fc07f).
- Die Szenen-Kapsel-Pipeline verdichtet ein hochgeladenes PDF zu visuellen
  Szenen-Kapseln; das Roh-File überlebt den Job nicht, und die Sicherheitsprüfung
  reitet auf demselben Modellruf (c07a56a5, 5fc35c47). Der Dokument-Weg trägt ein
  eigenes PDF-Zeichen (ca212850), der Intake liegt im Flow, nicht im Resona
  (9ba704af), und das Plus benennt die Dokument-Option einsprachig (bab48765).
- Vier Qualitätsstufen stehen gesetzt — Qwen Image Edit Lightning 3, Qwen 2511
  Multi-Image Fusion 4, Stable Audio 3 3, Hunyuan3D-2 2 —, der Name des
  Wan-Modells verliert „(ComfyUI)“ in allen zehn Sprachen, und /chunk-metadata
  verlässt die API (36c1d709, 28272857).
- Der Dimension Explorer misst mit zwei nummerierten Dreiecken von der Messleiste
  aus (2bf83a74); Bild B steht rechts, von ▶ 2 vor der Mischung gemacht
  (1579d4c6); ▶ 2 misst zuerst am gewechselten Encoder (b0510dea); die
  Rang-Auswahl öffnet bei 13-1156 und wartet auf die Messung des gezeigten
  Encoders (d8e84039); ▶ 1 misst auf jedem Encoder zugleich, ein Wechsel des
  Encoders läuft nichts (2f6c6171).
- Die Anbieter-Tabelle benennt, wie ein Konto gelesen wird (account_api: litellm,
  openrouter); der Reiter API-Verwaltung zeigt je Anbieter einen Block (6a2cee27).

### Geändert

- Code-Kommentare nennen keine Initialen mehr (9c85dad7, 310486c9 u. a.).
- i18n-Batch 2026-09-11: 23 Schlüssel in neun Sprachen übersetzt, vier tote
  entfernt; die neun Sprachdateien stehen wieder auf `en.ts` (4b102577,
  c19eaf2b).
- Die Decomposition verlässt die Plattform; ihr Forschungspfad bleibt erhalten
  (02492390).
- Bad Picture und Good Picture tragen ihre Sprechblase (743de888, 8a956f9b,
  38bfbae8, b3dc04ad).
- Die drei Komposit-Platten tragen die KI-Herkunftskennzeichnung auf der Seite,
  nicht nur auf der Platte (a47e6d57).
- Die Architektur-Dokumentation PART 12 und PART 21 beschreiben den Baum und
  die Navigation, die es gibt: die archivierte Auswahlseite und ihre
  Konfigurationskacheln sind fort (a995410e, 733f4250, 1b96ae78, 6ccf0b72).
- Die Markierungs-Dokumentation zitiert den Wortlaut des Artikels 50 der
  KI-Verordnung (EUR-Lex, abgerufen 2026-09-22) und sagt keine eigene
  Einschätzung der Plattform mehr (1c27fb2a).
- Die Anweisungen für den Übersetzungs-Agenten sagen, dass eine gemessene Zahl
  hinfällig wird, wenn ihr Satz neu übersetzt wird (278a5f81).
- Das Mistral-Set läuft auf GLM 5.3 (zai-glm-5-3); ein Modell, das nicht
  sehen kann, fragt über look_at_image ein zweites Modell nach dem Bild
  (3ae43db3).
- Die Safety-Prüfkette läuft auf einem Klassifikator, Shieldstral 1.0 3B, an
  Stelle dreier Modelle und eines Cloud-Verdicts; eine Anfrage ohne Score
  blockt (494a659c). Beschreibung, Entwurf, Review und Vergleich des
  Safety-Systems samt Recherche aktueller Safety-Modelle sind dokumentiert
  (3bb61c2a), ebenso Befunde und Vorschlag zum Rückweg zum GPU-Dienst mit
  der Entscheidung vom 2026-09-23 (b58fe158).
- Die Infokästen sind Satz für Satz nach 24 Regeln geprüft und bereinigt —
  17 Kästen, 140 Sätze, Deutsch und Englisch; die Prüftabelle liegt unter
  docs/analysis/copy/ (999a3063).
- Feature Probing heißt Dimension Explorer — der Name wechselt überall, wo
  Besucher oder Modelle ihn lesen: Liste, Titel, Diffusion-Lab-Beschreibung,
  Config-Namen in zehn Sprachen, Download-Dateinamen und Help (02d63e1a).
- Die Meta-Instruktion verliert die drei Sätze, die den Context benennen und die
  wichtigsten Elemente aufzählen sollten (12bf0a3f).
- Mistral-Verkehr läuft auf dem EU-Endpunkt; der Eintrag des Presets sagt, dass
  Zero Data Retention noch zu beantragen ist (591d6300).
- Together trägt vier der 57 Classroom-Maßnahmen, das Kriterium ist eng gefasst
  (2051e91d).
- CommonCanvas XL C trägt einen Qualitätsstern, SD 3.5 Large Turbo behält zwei
  (d4bf33fa).
- i18n: die Work Orders 2026-09-27-M, -N und -L des Dimension Explorer sind
  übersetzt, die Batch-Abstimmung für de, tr, ko, uk, fr, es, he, ar und bg
  eingebracht (330732ca, ebbd6ec7, 7c4c1596).
- Der pre-commit-Haken prüft die Flow-Specs gegen das gestellte Frontend
  (3552593a).

### Behoben

- Das OpenRouter-EU-Preset in `hardware_matrix.json` nennt keine Tilde-Aliase
  mehr, die der EU-Katalog nicht führt: alle neun Rollen auf
  `openrouter/z-ai/glm-5.3` (0dd083b7).
- FLUX.2 läuft wieder unter transformers 5.17 (142bcf67).
- Latent Lab: SD 3.5 Large auf jeder Karte, der nie autorisierte
  Medium-Fallback entfällt (393ac696); eine gespeicherte Sitzung trägt das
  Gerät, das sie geöffnet hat (c58a16b3).
- Der Übersetzungs-Endpoint liest das Modell des Übersetzungsschritts (d1b242de).
- Deployment: die Text-Lab-Gewichte kommen über plain HTTPS, xet aus (03bbf95c).
- Der Stage-4-Timing-Harness stoppt, statt Nullen zu schreiben (eb451896).
- Sechs Flächen zeigen wieder den Standardprompt statt seines Schlüssels
  (a3e37c54).
- Der Standard-Testprompt trägt beide seiner Sätze überall hin (1472a895).
- Ein Klick öffnet das Medium und seine Rückseite zusammen; die Vollbild-Schicht
  trägt das Panel, die Schicht des Flow geht (58f7920f, 92140701).
- Die drei Abschnitte der Entrauschungs-Archäologie stehen als Zonen unter der
  Achse, und die Achse heißt Entrauschungsschritte (5ef05054); der direkte
  Endpoint zeichnet den Lauf selbst auf und antwortet mit den Adressen der
  Frames (0d4f98f5).
- Ein Modell, das ComfyUI von der Karte nimmt, wird freigegeben statt im RAM
  geparkt: ein SD-3.5-Large-Bild ging auf der 96-GB-Karte von 322 s auf 16,2 s
  (7be63623).
- Die Entrauschungs-Archäologie reist wieder mit allen Schritt-Bildern in der
  Antwort, sodass die Achse aus dem Speicher scrubbt; der Server schreibt den
  Lauf in die benannte Sitzung, die 65–79 s dauernde Nachbereitung nach dem
  fertigen Bild entfällt (c7ae1285).
- Mean Images baut die Zeichnung auf den Kinder- und Jugendstufen von der
  ersten Karte auf auf; eine ungeprüfte Karte tritt einen Schritt später bei,
  statt die Zelle zu verstummen, und die Antwort nennt den Fall (1aa5cf42).
- Die Aufstellung „large models“ des Text-Lab trägt wieder die aktuelle
  gemischte Reihe (da8a5241).
- Der Plattform-Items-Bau behält handgeschriebene Help-Felder einzeln, statt
  sie mit der Ernte insgesamt zu verlieren; platform_items.json ist aus den
  Quellen am HEAD neu gebaut (4d3be122).
- Fehlt dem §86a-Scan des Upload-Gate sein Matcher, lehnt das Gate ab statt
  durchzulassen — wie jede andere Kategorie, mit Audit-Zeile (d6c4a9b3).
- Docling-OCR läuft unter dem GPU-Gate, nicht daran vorbei (e2cfdc81).
- Model Adaption läuft auf dem Canvas; der Generierungs-Knoten nimmt Saat,
  Auflösung und Qualität zusammen (c04525f5).
- Ein Fangwort muss ein Wort beginnen: „Karton“, „Beton“, „Farbtöne“, „Einklang“
  und „emotion“ lesen sich nicht mehr als Klang (a4103442).
- Gemma 4 12B lädt wieder, und MuQ-MuLan des Re-enactment liest wieder (5532529a).
- Bias Research läuft an einem gescheiterten Modell vorbei und benennt es; zwei
  Ursachen tragen ihre Namen (f98a551d).
- Concept Algebra: B ≠ A im Kind und in den einsamen Tripletts (c261d4c8).
- Die Output-Cards-Route liest das CHUNK_META eines Python-Chunks mit ast, statt
  die Datei auszuführen; ein meta, das kein Objekt ist, lässt nur diese eine Karte
  aus (5353189a).
- Die Seite des Flow lädt wieder: Die Uhr der Modell-Karte steht unterhalb des
  readingFrame (32fa5c7b).
- Ein Klick auf eine Perspektive antwortet sofort, das Symbol pulsiert überall,
  wo eine Perspektive den Prompt umschreibt, und der Chooser holt die Wortung
  einer Kategorie erst, wenn sie sich öffnet (8322f6ad).
- Jede Fläche, deren Auswahl ein Feld umschreibt, bietet keine
  Ganz-Kategorie-Geste mehr; das parallel laufende Vermessen des Dimension
  Explorer bleibt aus dem Commit draußen (2889c35a, d3fb5913).
- Das Grenz-Experiment des Festivals ist einem themen-freien Widerspruch
  gewichen (c76d42c8).
- Der Lauf-Eintrag benennt die Modelle, die übersetzt und geurteilt haben
  (b6a1b0b5).
- Die Übersetzung ins Englische schlägt nichts mehr nach (6a1d5cca).
- Der Reiter API-Verwaltung zeigt, was der Mammouth-Schlüssel in der Key-Datei
  ausgegeben hat (5a95f986); die zwei Übersetzungs-Rollen beanspruchen die
  Sicherheitsprüfung nicht mehr (5b141ce4).
- Das LoRA-Zeichen steht unten links am Plus und hält Karten und Bogen frei
  (a53ef474); ein Druck zieht eine Perspektiven- oder LoRA-Scheibe, ein Klick
  öffnet ihre eine Box (a52f94ca); Plus, LoRA-Zeichen und Perspektiven-Zeichen
  stehen als Dreieck, die Prompt-Box darunter, alle als Anteile der Box
  „Vorbereitung“ (2894d393).
- Die Hilfe-Maske ist so groß wie die freien Zeichen auf dem Brett (5b44beca,
  b2a063c0).
- Composable Diffusion: die Gewicht-Achse endet im Embedding bei null (8825aa0c);
  der Eintrag nimmt die Adresse des Bildes, und die Note steht an ihrem Feld
  (96e1c7ad); der Auslöser kommt zurück, wenn das Bild steht (ae6d59a1); zwei
  falsche Angaben über die Gewichte sind gestrichen (a6dfc8df).
- Das Paar des Feature Probing hält zwei klar getrennte Vektoren, keinen schwachen
  Widerspruch im Satz (17d2f624).
- Die Karten des Flow-Bretts sind wieder so hoch wie ihre Vorderseite, und eine
  Wikipedia-Karte lässt sich länger ziehen (cb08d750); ein Scheiben-Zug endet
  wieder im Kontextmenü, für jeden Zeiger (b1263c80).
- Flow: Material aus dem Plus landet wieder auf dem nächsten freien Platz
  (1a59060f); die Karte eines Dokuments wird fertig, wenn ihre Analyse durch ist,
  und Karten aus dem Plus bleiben auf der Fläche und außerhalb des Rings
  (178d179f); das Kreuz des Skizzen-Fensters liegt nicht mehr auf Done (f42f03cf);
  der Voice-Ref lässt die vier Sätze des Dokument-Intakes ankommen (d5d9f3c7); die
  Karte eines Dokuments steht während der Analyse auf dem Brett, an der Stelle,
  an der sie landete (c7658845); der zweite Name des Streifens geht mit dem Doppel
  des Intakes (11aea22d); die Kommentare des zurückgenommenen Intakes gehen mit
  ihm (61289ad5).
- Stable Audio Open 1.0 verlässt die Plattform, Stable Audio 3 tritt an seine
  Stelle und hat keinen Ausweichweg mehr: ein gescheiterter Lauf endet mit seinem
  eigenen Fehler, die Verfügbarkeit meldet das Modell selbst, und die Gewichte
  liegen in der Ablage (5b02c61b).
- SD 3.5 img2img läuft wieder unter ComfyUI 0.36: Der Router lädt das Eingabebild
  auch auf dem Workflow-Chunk-Weg hoch, mit derselben Funktion wie die übrigen
  Bildeingänge (4168aa0d).

## Geplante Releases

- `v2.0.0-beta.1` — 2026-10-01
- `v2.0.0-beta.2` — 2026-11-02
- `v2.0.0` — 2026-12-15 (Finale Version zum Projektende; danach nur Fixes
  bis 31.12.2026)