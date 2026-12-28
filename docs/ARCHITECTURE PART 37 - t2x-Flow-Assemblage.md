# ARCHITECTURE PART 37 - t2x-Flow / Assemblage

**Datum:** 2026-07-09
**Status:** Konzept + Phase 1 gebaut (t2x-Assemblage Phase 1, develop). Phase 2 (Agent für ≥2 Texte) offen.
**Ausführliche Design-Entscheidung:** `docs/DEVELOPMENT_DECISIONS.md` (2026-07-09).

## Kernidee

**Medialität ist Produkt der Transformation (Stage 2), nicht Input-Wahl.** Dieser Satz löst den t2x-vs-Medialität-Konflikt.

Man wählt nicht "mach ein Bild"; das Medium entsteht aus der pädagogischen Verwandlung des Prompts. Die 4-Stage-Architektur bleibt dabei UNVERÄNDERT — es ist eine *Umverteilung*, kein Umbau.

**Stand 2026-11-22 (Projektleitung):** Der erste Satz dieses Abschnitts gilt nicht mehr. Das Medium wird vor dem Druck festgelegt: aus allem, was im Aktivkreis liegt, oder von Hand. Der Kasten nennt das Modell vor dem Druck, und an dieses Modell geht der Lauf; das Ergebnis der Interception ändert es nicht. Die Meta-Anweisung der Interception nennt kein Medium, und die Adaption der Ausgabe-Config setzt den Text in das Medium um. Die Fläche liest das Medium weiterhin aus dem Material; eine Wahl von Hand bleibt möglich. `docs/DEVELOPMENT_DECISIONS.md`, Eintrag vom 22.11.2026.

## Motivation

Es geht um eine **Haltung zur Medialität**, nicht um UX-Bequemlichkeit. Indem das Medium NICHT vorgewählt wird, wird der okulare Default (Bild als unmarkierte Norm) im Funktionieren sichtbar und befragbar — dieselbe Bewegung wie bei den Latent-Lab-Eingriffen (die Norm wird im Funktionieren sichtbar gemacht, nicht behauptet).

Medialität ist relational gedacht (N/Ä/M als Differenzrelationen, borromäisch verknüpft); die Plattform soll das nicht in eine sequentielle text→bild-Pipeline kollabieren.

## Gebrauchsmuster

- **Ambiente Medien-Inferenz:** Man schreibt und denkt im Prompt; das Medium wird inferiert und ambient angezeigt (Mediensymbole leuchten, mehrere zugleich möglich) — nach demselben Muster wie Safety: Catchword + kleines lokales LLM, ständig an der Inputbox. Steuerung über den Prompt; versteckte Overrides (Klick = exklusiv, Langklick = Modell-Bubbles). Modellwahl automatisiert und kuratiert — die Kuratierung entscheidet die *Vorauswahl*, nicht die *Erreichbarkeit*: seit 2026-08-12 stehen auch die vier Bild-Eingang-Routen in der Liste hinter dem Langklick und sind von Hand wählbar — **ohne Bedingung**. Zuvor standen sie durchgestrichen da, solange weniger Bilder im Kreis lagen als `minImages` (1, für die Fusion 2), und der Startknopf ging dunkel dazu. Das ist zurückgenommen: **die Fläche verweigert keine Generierung — sie findet immer etwas zu generieren**. Trägt das Material die Wahl nicht, wird die Wahl von Hand vom Auto-Modus überschrieben: wer kein Bild in den Kreis legt und Qwen Edit wählt, bekommt das Modell, das die automatische Route ohnehin gewählt hätte, und der Kasten nennt es. Dasselbe für die Fusion mit einem statt zwei Bildern (→ i2i) und für HeartMuLa ohne geschriebene Zeile (→ Stable Audio, das Material wird gelesen). **Genau eine Route ist ausgenommen, und nicht aus Vorliebe: 3D hat überhaupt keinen Textweg** — nachgeben hieße dort, das Medium aufzugeben. Also macht der Lauf erst das Bild (SD3.5, mit einer eigenen Adaption, denn die `optimization_instruction` der 3D-Config sagt ausdrücklich „No text optimization needed — the image IS the input"), wirft es wie jedes andere Artefakt auf den Tisch und macht das Mesh daraus (`noOtherPath` in `IMAGE_INPUT_ROUTES`, Kette in `finishRun`, genau eine Ebene tief — das Modell, das ein Bild macht, braucht keines). Die Lauf-Karte nennt dabei erst Stable Diffusion, dann TRELLIS.2. **Die Wahl bleibt stehen** — sie ist nicht verworfen, sie greift, sobald das Material sie trägt; die Markierung „deine Wahl, sie bleibt bestehen" steht dann aber am Medium und nicht über einem fremden Modellnamen. Eine Wahl von Hand wird auch ausgeführt — vorher verwarf die Lesung sie und beschrieb das Material. Verworfen ist die Gegenrichtung als ALLGEMEINE Regel: für jedes gewählte Modell das fehlende Eingangsbild zu erzeugen. Nicht jede Modellwahl von Hand braucht eine solche Entsprechung. Wer Qwen Edit ohne Bild wählt, bekommt kein gebautes Bild zum Bearbeiten, sondern die automatische Route. **Nicht wieder aufmachen** — außer eben dort, wo es keine andere Route gibt.
- **Fluss ist Oberfläche:** Feature-Vues als Fluss-Karte auf einem Screen (Überblick + Zoom in einen Knoten mit großer Detailfläche), statt Scroll-Flow. Container-Geste = feste Panel-Bühne (berechenbare Modul-Fläche).
- **Assemblage:** mehrere Texte kombinierbar in den Rollen *Material* vs. *Perspektive* — die Komposition ist das Werk; bei ≥2 Texten entscheidet ein Agent die Rolle (Phase 2).

## Phase 1 (gebaut, deterministisch)

- Bild-Anzahl → Config-Routing (t2x / i2i / i2v / mi2x).
- `flux3_multi` (seit 2026-11-05) nimmt 1 bis 10 Referenzbilder und ist seit 2026-12-18 die einzige Route für Bilder mit dem Medium Bild (`IMAGE_INPUT_ROUTES`). Qwen Edit und Qwen Multi (`qwen_img2img`, `qwen_2511_multi`) stehen in Flow nicht mehr zur Wahl; Canvas, Model Comparison und Together verwenden ihre Configs weiter. Die Prompt Adaption dieses Modells schreibt Qwen 3.8 27B, das die Bitte und die Bilder liest (Chunk `adaption_image_flux3`, in zwei Schritten: Der erste bestimmt das Medium des Ergebnisses, der zweite schreibt den Prompt mit dem Systemprompt von Black Forest Labs und den Regeln der Plattform für dieses Medium): `meta.adaption_chunk` nennt den Chunk, `/pipeline/optimize` führt ihn mit den Bildern des Laufs aus, und seine Bildunterschrift geht wie jede Adaption durch Prüfung und Übersetzung in den Bild-Workflow. Die Bilder gehen als `input_image1` bis `input_image10` an das Backend (`schemas/engine/multi_image_params.py`), unbesetzte Plätze nimmt `multi_image_adaptation` des Chunks aus dem Workflow.
- Ein Bild, das zum ersten Mal an ein Bildmodell geht, bekommt einen neuen Seed (`finishRun`, seit 2026-12-18): Flux 3 hält an einem Referenzbild fest, das mit demselben Seed entstanden ist. Bleibt das Bild und ändert sich nur der Prompt, bleibt der Seed.
- Ein 3D-Objekt in der Aktivzone geht als Bild mit, sobald das Medium Bild von Hand gewählt ist (`picturedMeshes`, seit 2026-12-18): Beim Start nimmt `takeMeshPictures` die eingestellte Ansicht auf (`lib/meshPicture.ts`, 1536 Pixel), und das Bild läuft durch Upload und Bildprüfung wie jedes andere. Eine ungeänderte Ansicht wird nicht neu aufgenommen, solange der Server das Bild noch hat. Ändert sich während der Aufnahme die Aktivzone oder die Wahl, endet der Lauf als gestoppt. In der Aktivzone dreht sich das Objekt nicht von selbst.
- Die Bild-Eingang-Routen stehen seit 2026-08-12 in EINER Tabelle (`IMAGE_INPUT_ROUTES` in `useMaterialRouting.ts`): Medium, Anzeigename, Kapazität und Übergabeform. Vorher standen dieselben vier Configs in vier Tabellen und noch einmal in den Zweigen von `resolveRoute`; eine fünfte, die nur in einige eingetragen wird, scheitert dort lautlos.
- Medium vor dem Druck bestimmt, in dieser Reihenfolge (`settleMedium`): Wahl von Hand; zwei Texte als Liedtext und Stil; ein Element im Aktivkreis, das ein Medium trägt (`mediumFromZone`); die geschriebenen Wörter. Route und Modell hält `runGenerate` beim Druck fest. Ein Medium tragen eine Perspektive aus „Photography & Media“ (`technical_imaging`) und ein LoRA, dessen Modell angeboten wird und antwortet (beide Bild), und eine p5.js-Perspektive (`default_output: code`, Code); es zählt die letzte solche Perspektive der Kette, ein LoRA dort, wo keine Perspektive entscheidet. Vor jeder Perspektive und jedem LoRA entscheiden ein Video und ein Klang, die die Plattform gemacht hat und die zusammen im Aktivkreis liegen (`laysSoundUnderVideo`, seit 2026-11-22): der Druck legt den Klang unter das Video (`video_plus_audio`) und ruft kein Modell, das Medium ist Video, und der Kasten nennt kein Modell. SD-3.5-LoRA, Foto-Perspektive und eine Filmszene im Prompt ergeben ein Bild. Bis 2026-11-22 wurde das Medium nach der Interception aus ihrem Text neu gelesen. Ein Medium aus der Wahl von Hand, aus dem Aktivkreis oder aus Liedtext und Stil klemmt die Zahl der Bilder nicht; "?"-Marker bei Unklarheit.
- Freier I-Prompt (`user_defined`).
- **Der Sketch fällt auf den Tisch (seit 2026-08-12).** Bild, Video und Klang fielen nach dem Lauf als Material auf die Fläche, Code nicht — er stand in der Ausgabebox und war mit ihr weg. Jetzt fällt er als `AsmItem.kind === 'code'`: Code in `text`, Laufzeit in `codeKind`, vorne ein Standbild. Das Standbild kommt aus einem unsichtbaren `srcdoc`-Rahmen (`lib/sketchFrame.ts` mit `captureId`), der den Sketch 1,5 s zeichnen lässt, `canvas.toDataURL()` per `postMessage` hochgibt und wieder abgeräumt wird; die Seite nimmt es nur an, wenn sie genau dieses Bild angefordert hat, verkleinert es auf 240 px JPEG (sonst überschreitet das Brett die `sessionStorage`-Quote) und verwirft eine leere Leinwand. **Nur p5.js** — Tone.js hat nichts zu zeigen, und ein Sketch, der ein fremdes Bild lädt, macht die Leinwand unlesbar; dann bleibt der Name der Laufzeit stehen.
- **Text als sechstes Medium (seit 2026-08-12).** Es ist das eine Medium, das die Fläche NICHT erschließt: `CATCHWORDS.text` ist leer, also kann es weder leuchten noch `primary` gewinnen. Gewählt bedeutet es, dass der Lauf das Material im Kreis liest, statt etwas zu machen — ein Stück wird beschrieben, zwei werden verglichen, mehr werden nacheinander gelesen. Hinter dem langen Druck stehen an der Stelle des Modells die fünf **Deutungsrahmen**, die `IMAGE_ANALYSIS_PROMPTS` in `config.py` schon trug und die bis dahin `/direct` und der Bildvergleich in Compare (`views/compare/vlm_analysis_comparison.vue`) erreichten, die Fläche aber nicht: strukturale Bildinterpretation (Jörissen/Marotzki 2009, Voreinstellung), Ikonologie (Panofsky), Ikonik (Imdahl), ethisch, dekolonial. Der gewählte Rahmen geht als `frame` an `/api/media/analyze/image` und an `/api/media/analyze/compare`; **`/api/media/analyze/av` kennt ihn nicht** — die Rahmen sind Methoden der Bildinterpretation, für Klang und Video gibt es keine. Eine Lesung, die von selbst zustande kommt (Material allein, nichts gewählt), läuft weiter ohne Rahmen. Die Namen der fünf Rahmen kommen aus `compare.vlmAnalysis.perspectives.*` — dieselbe Methode heißt plattformweit gleich, in allen sechs Sprachen. `route` reicht einen Rahmen nie als `pinnedConfigId` weiter — sonst stünde ein Analyse-Schlüssel als Output-Config in Stage 4. Liegt nichts zu Lesen im Kreis, sondern nur ein Satz, dann **macht** der Lauf seinen Gegenstand: dieselben Worte gehen an das Bildmodell des Mediums, und der Rahmen liest, was dabei herauskam. Auch das Lesen fängt also mit etwas an, das die Fläche selbst hergestellt hat.

## Die Adaption bestimmt die Länge des Klangs

**Datum:** 2026-08-12. Die Adaption des Klang-Laufs im Fluss erzeugt die
Längenangabe selbst mit.

Eine zufallende Tür und ein Musikstück sind nicht gleich lang. Vor diesem Tag
waren sie es: jede Ausgabe von Stable Audio 3 im Fluss war exakt so lang, wie
die Vorgabe der Config sagte, unabhängig davon, was beschrieben wurde. Die Länge
ist aber nichts, was die Oberfläche wissen kann — sie steht in dem, was die
Adaption gerade geschrieben hat. Also schreibt die Adaption sie mit.

Die `optimization_instruction` in
`devserver/schemas/chunks/output_audio_stableaudio_diffusers.py` verlangt als
**letzte Zeile, allein**, die Form `DURATION: <ganze Sekunden>`, zwischen 10 und
240, entschieden an dem, was gerade gemacht wird: ein einzelnes Ereignis ist in
Sekunden vorbei, eine Atmosphäre braucht lang genug, um nicht wie eine Schleife
zu klingen, ein Stück braucht lang genug, um eine Form zu haben.

`_take_duration()` nimmt diese Zeile **vom Prompt herunter**, bevor er ans
Modell geht — sie ist eine Anweisung an diesen Chunk, kein Klang, den irgendwer
rendern soll. Gelesen wird tolerant (`**DURATION:** 45 seconds`, `dauer: 90
sek`, `- length = 33s`, Dezimalkomma), aber **nur** als letzte nicht-leere
Zeile: Prosa über eine Dauer bleibt Prosa und bleibt im Prompt. Werte außerhalb
10–240 s werden geklemmt und geloggt — der GPU-Dienst klemmt sonst still.

Zwei Belege, beide am 2026-08-12 gemessen:

- **Die Zeile überlebt Stage 3.** Der Weg ist Adaption → Stage 3 (Übersetzung +
  Safety) → Stage 4. Über `/api/schema/pipeline/translate` gemessen: zwei
  deutsche Prompts kamen übersetzt zurück, `DURATION: 12` und `DURATION: 90`
  wortgetreu erhalten.
- **Die Zahl kommt am Modell an.** Gleicher Prompt, Seed 12345: 12 s → 289 688
  Bytes, Config-Vorgabe 47,6 s → 1 144 206, 120 s → 2 881 453, 240 s →
  5 761 610.

Der Deckel dazu ist `STABLE_AUDIO_MAX_DURATION` in `gpu_service/config.py`, am
selben Tag von 120 auf 240 gezogen, dazu `max_duration` in
`stableaudio_open.json`, `stableaudio_music.json` und `stableaudio_sfx.json`.
`devserver/tests/test_stable_audio_duration.py` hält Parser, Rahmen und die
Kopplung an diesen Deckel fest — `DURATION_MAX_SECONDS` darf nie mehr versprechen,
als der GPU-Dienst rendert.

Wer die Länge schon kennt, ist nicht betroffen: die Kette der Cover-Band-Seite
(PART 38) ruft keine Adaption auf. Sie schreibt sich die Zeile selbst ans Ende
ihres Textes, mit der Länge der Aufnahme — so kann eine Zeile, die zufällig in
Lyrics oder Tags steht, die Länge nicht an ihrer Stelle entscheiden: gelesen wird
die LETZTE, und das ist ihre.

### Was drei Prüfläufe daran gebrochen haben

**Ob das Modell die Zeile überhaupt schreibt, war nicht gemessen — jetzt ist es
20 von 20.** Der Widerspruch ist echt: die Aufgaben-Anweisung
(`prompt_optimization` in `schemas/engine/instruction_selector.py`) sagt „Output
ONLY the transformed result. NO meta-commentary, NO headers, NO formatting",
während die Stil-Anweisung dieses Chunks eine Zeile in fester Form verlangt.
Welche das Modell befolgt, entscheidet, ob es das Ganze gibt. Gemessen am
laufenden Backend über `/pipeline/optimize`, zehn Prompts in de/en/tr/ko/uk/fr,
zwei Durchgänge: **jeder** Lauf endete auf `DURATION: <Zahl>`, in allen Sprachen
in der englischen Form.

**Der Parser hat sich an Ausgaben gebrochen, die ein Modell wirklich schreibt.**
Jede dieser Eingaben hat vorher zweifach geschadet — die Länge verworfen UND die
Anweisung als Text an das Audio-Modell durchgereicht: eine schließende Zeile
hinter der Längenzeile (```` ``` ````, `---`, `***`, ein Anführungszeichen), zwei
Längenzeilen hintereinander, `DURATION 45` ohne Doppelpunkt, `~45`. Dazu ein
Vorzeichenfehler eigener Art: `1,200` wurde als 1,2 gelesen und auf den BODEN
geklemmt — die längste Anfrage, die ein Modell stellen kann, wurde zum kürzesten
Klang, den die Plattform rendert. Alle sieben Formen stehen als Testfälle in
`devserver/tests/test_stable_audio_duration.py` (29 Tests).

**Ein Ausbleiben der Zeile war unsichtbar.** Ein Lauf, in dem die Adaption die
Vorgabe der Config wählte, und einer, in dem sie gar keine Zeile schrieb, hinterließen
dieselbe Spur. Der Chunk sagt beides jetzt im Log, sonst ist die Trefferquote im
Betrieb nicht messbar.

**Die Akte hielt die Länge nirgends fest.** Die Metadaten des Audio-Eintrags
trugen Config, Backend, Format und Seed — nicht die Länge. Solange die Länge aus
der Config kam, beantwortete die Config die Frage; seit die Adaption sie pro Lauf
wählt, beantwortet sie niemand mehr. `duration_seconds` steht jetzt in den
Eintrags-Metadaten.

### Der Deckel gilt nur dort, wo das große Modell liegt

Gemessen an den Modelldateien: SA3 **medium** rendert 380,4 s, die kleinen
Music-/SFX-Modelle exakt **120,00 s** — und welches geladen wird, entscheidet die
Karte (`gpu_service/services/stable_audio_model.py`, Schwelle 50 GB VRAM). Der
Entwicklungsrechner hat 96 GB und lädt medium; die Karten, für die ausgeliefert
wird, liegen darunter und laden klein. `_aligned_sample_size` kürzt auf den
Deckel der geladenen DATEI und meldet nichts: eine Anfrage über 240 s kam dort
als 120 s zurück, mit einer Quittung, die 240 sagte.

Geändert: der konfigurierte Deckel wird beim Laden mit dem der Datei geschnitten
(`min(STABLE_AUDIO_MAX_DURATION, sample_size / sample_rate)`), ein Kürzen steht
als Warnung im Log, und die Route meldet `duration_seconds` als das, was erzeugt
wurde, dazu `requested_duration_seconds` als das, was verlangt war. Gemessen:
300 s angefragt → `240.0` gemeldet, im Log „300.0s requested, this model tops out
at 240.0s"; 240 s angefragt → 42 336 044 Bytes wav, was bei 44 100 Hz, Stereo,
16 Bit exakt 240,0 s sind.

**Offen, und so festgelegt:** auf einer Karte unter 50 GB bleibt die längste
Ausgabe bei 120 s. Das Versprechen „bis zu vier Minuten" hält dort nicht — jetzt
sichtbar statt still.

## Belege: was eine Perspektive nachgeschlagen hat

Rund 28 Interception-Konfigurationen tragen `meta.wikipedia: true`. Bei ihnen
schreibt das Modell beim Lesen Marker in seinen eigenen Text; die Engine löst
sie gegen Wikipedia auf (Whitelist `*.wikipedia.org`, Opensearch + Page Summary,
Cache 3600 s) und legt das Ergebnis dem nächsten Durchgang derselben Perspektive
vor. Bis 2026-08-12 blieb das unsichtbar: `execute_pipeline_streaming` sendete
`wikipedia_lookup` auf denselben Strom, den die Fläche für die Interception
ohnehin offen hält, und niemand hörte zu.

Jede Fundstelle liegt jetzt als eigene Karte unter dem Kreis.

- **Der Suchbegriff kommt von der Perspektive, nicht von der Plattform.** Die
  Karte zeigt also, wonach *diese* Perspektive gesucht hat.
- **Fehlschläge bekommen ebenfalls eine Karte.** Die Dokumentationsseite
  verspricht, dass sichtbar wird, was gesucht wurde UND was nicht gefunden
  wurde; die Karte ist nach dem Wegfall der Verwandlungs-Modi der einzige Ort,
  an dem das noch steht.
- **Ein Beleg ist kein Material.** `zoneItemIds` nimmt `kind === 'source'` aus.
  Ohne diese Ausnahme zeigte der Kreis mit einer Quellenkarte darin an, dass er
  Material hält (`zoneArmed`, Klasse `holds`), obwohl kein Lauf darin etwas
  lesen kann. Bis 2026-11-23 hätte die Karte zudem alles außerhalb aus der
  Lesung genommen; seither liest der Lauf ohnehin nur, was im Kreis liegt.
- **Der Text war schon gelesen.** Die Karte ist keine Option, die man noch
  wählen könnte; sie zeigt, was ohnehin in die Lesung geflossen ist. Das trägt
  die Beschriftung selbst (`x2xFlow.sourceText`), nicht nur ein Code-Kommentar.
- **Ungeprüft.** Der abgerufene Text geht ohne Prüfung durch die Sicherheitskette
  auf den Schirm. Das ist der erste Pfad auf dieser Fläche, für den das gilt —
  offener Punkt, siehe `docs/devserver_todos.md`.

## Dokumente: Zusammenfassung, Wiedererkennung, Lauf

Ein PDF kommt über das Plus auf den Tisch. Die Plattform fasst es zusammen wie die Wissensbibliothek ein Dokument verdichtet (`scene_ingest_service`: Docling, `knowledge_processing.process_document`, dann die Prüfung jedes Teils auf der Stufe der Sitzung). Die Karte (`SceneStrip`) zeigt Profil, Abschnitte und Glossar; zurückgehaltene Teile stehen als Zahl. PDF und Volltext liegen nur im Arbeitsverzeichnis des Auftrags (`scene_pdf_<port>` im Temp-Verzeichnis, eines je Backend) und gehen an seinem Ende. Aufträge leben im Speicher, ein Neustart beendet sie ohne diesen Schritt; was sie liegen ließen, löscht der nächste Start des Backends (`sweep_staging`).

**Solange sie läuft**, nennt die Zeile unter dem Titel der Karte den Schritt, an dem der Auftrag steht (`message` des Auftrags, `sceneStatus` in `x2x_flow.vue`): Hochladen, Warteschlange, Texterkennung, Sicherheitsprüfung beim Eingang, Zusammenfassung, Profil, Gegenprüfung, Korrektur, Sicherheitsprüfung der Zusammenfassung. Die Schritte der Verdichtung meldet `process_document` über `on_step`. Vom Hochladen an dreht hinter dem Namen der Wartering, und die Sekunden des Schritts zählen, wie an einer wartenden Station des Laufbands. Der Server misst sie je Schritt (`step_seconds`); eine Karte, die nach einem Seitenwechsel zurückkommt, zählt vom Beginn des Schritts an. Dokumentteile werden nur gezählt, wo die Bibliothek ein Dokument über 120.000 Zeichen in mehrere geschnitten hat. Bis 2026-11-29 zählte die Zeile allein die Teile: ein Dokument von 31 Seiten stand am 29.11. auf ai4artsed03 fünf Minuten lang auf „Section 0 of 1“ und „1 of 1“, ohne Zeichen und ohne Zeit (Verdichtung 49 s, Profil 6 s, Gegenprüfung 117 s, Korrektur 44 s, zweite Gegenprüfung 74 s).

**Die Karte ist Material.** Sie gehört zu dem, was ein Lauf liest, nach demselben Gesetz wie jede Karte: der Lauf liest nur, was in der Zone liegt, eine Dokument-Karte in der Zone eingeschlossen (`effDocStrips`). Eine leere Zone liest nichts, auch wenn außerhalb Material liegt, und der Generieren-Knoten lässt sich dann nicht starten (`nothingToRunFrom`, `canRun`). Das gilt seit 2026-11-23 (UCD-489); bis dahin las eine leere Zone den ganzen Tisch außer den Ergebnissen, die von selbst dorthin gefallen waren (`AsmItem.fell`, mit der Regel entfallen). Gelesen wird das Profil (`documentText`), hinter dem geschriebenen Text, damit eine Anweisung vor ihrem Material steht. Die Zusammenfassung wächst mit dem Dokument, bis zu tausend Seiten, und die URL einer Generierung trägt den Text des Laufs zwei- bis dreimal; der Tunnel weist eine URL irgendwo zwischen 60 und 120 KB ab (gemessen 2026-11-06). Die Abschnitte bleiben deshalb auf der Karte. Hat die Prüfung das Profil zurückgehalten, tritt der erste Abschnitt an seine Stelle; eine Karte, von der `documentText` nichts liefert, ist kein Material und schaltet die Zone nicht scharf, auch wenn sie noch ihr Glossar zeigt. Einen Abschnitt legt der Knopf `carry` als eigene Textkarte auf den Tisch.

Das Medium wird aus dem geschriebenen Text erschlossen (`effWrittenText`), nicht aus den Wörtern des Dokuments. `interceptionResult` entscheidet seit 2026-11-22 in keinem Lauf über das Medium. Ein von Hand gewählter lesender Lauf über Bild, Klang oder Video, ein Song aus zwei Texten und das Zusammenlegen von Video und Klang lesen keine Dokumente (`docsPassedOver`): die Karte trägt das Fragezeichen `surplusHint`, sie zählt nicht in der Zeile des Materials, und auf ihre Zusammenfassung wird nicht gewartet. Ein von Hand gewählter lesender Lauf ohne Bild, Klang und Video liest sie. Die Lupe (`runReading`) liest auch keine Dokumente und wartet nicht auf sie; das Fragezeichen spricht vom nächsten Start, die Lupe ist ein eigener Druck, und die Zeile ihres Laufs zählt die Karte nicht. In jedem anderen Fall lässt sich kein Lauf starten, solange die Zusammenfassung einer Karte läuft, die er lesen würde (`effUploadsPending`). Ein Dokument im Lauf hebt die Fortsetzung an einer Stations-Box auf (`zoneResume`, das auch die Zeile unter dem Dreieck liest), denn seine Wörter sind nicht die, für die die Box steht: sie gehen durch die ganze Kette, Stufe 1 eingeschlossen. Vom Tisch bekommt die Hilfe nur den geschriebenen Text (`pageContent.inputText`), weil der Chat ohne diese Prüfung liest. Das Ergebnis der Interception geht wie bei jedem Lauf mit, auf 150 Zeichen gekürzt; es hat Stufe 1 hinter sich und kann Wörter des Dokuments tragen.

**Wiedererkennung.** Die Sitzungskennung trägt das Datum (`useDeviceId`), damit ein geteiltes Gerät an einem anderen Tag eine andere Identität hat. Eine Suche in der Sitzung endet deshalb um Mitternacht UTC. `scene_document_space.find_summary` sucht in allen Sitzungen nach demselben SHA-256 der Datei in der Sprache der Oberfläche; unter mehreren nimmt sie die von der lockersten Stufe, weil sie am wenigsten zurückgehalten hat. Eine Kopie von einer strengeren Stufe als der dieser Sitzung zählt nur, wenn sie nichts zurückgehalten hat: sonst fehlt ihr, was diese Sitzung sehen darf, und ein neuer Lauf gibt es ihr. `scene_ingest_service.take_summary` spart die Texterkennung und die Verdichtung und sonst nichts: jeder Teil läuft noch einmal durch die Prüfung, auf der Stufe dieser Sitzung und gegen die heutigen Listen. Dann liegt die Zusammenfassung in dieser Sitzung, unter dem Dateinamen dieses Uploads, und was die Prüfung jetzt zurückhält, kommt zur Zahl der zurückgehaltenen Teile hinzu. Die Antwort ist 409 mit der `doc_id`. Steht schon eine Karte des Dokuments, liest sie die Sitzungskopie neu, und die wartende geht; sonst wird die wartende Karte zur Karte des Dokuments. Gibt die Prüfung keine Antwort, gilt die Kopie, die diese Sitzung auf ihrer Stufe schon hält; ohne sie fragt der Auftrag noch einmal und endet als technischer Fehler. Ein Auftrag fragt dasselbe noch einmal, wenn er an der Reihe ist: stand er hinter derselben Datei einer anderen Sitzung, gab es beim Hochladen noch nichts zu finden. Eine Datei, die nur die Wissensbibliothek kennt, bekommt keine Karte. Ein Dokument steht einmal auf dem Tisch: `settleSceneStrip` nimmt eine ältere Karte desselben Dokuments weg und stellt die neue an ihren Platz, weil die Zone nach dem Ort geht.

**Was die Routen herausgeben.** Die Liste der Aufträge verlangt die `journal_id` und zeigt nur die eigene Sitzung, und keine Auftrags-Route gibt das Protokoll heraus, das die Überschriften des Dokuments nennt, auch die zurückgehaltener Teile, oder die Sitzung, denn ein einzelner Auftrag wird allein über seine Kennung gelesen. Ein Dokument liest nur eine Sitzung, deren Stufe nicht strenger ist als die, auf der es geprüft wurde (`checked_for`); zieht die Stufe an, fehlt die Karte beim nächsten Aufbau der Seite, bis die Datei wieder hereinkommt.

## Die Kennzeichnung auf der Rückseite

Unter dem Modell steht seit 2026-08-15 eine Zeile „AI marking". Sie ist keine
Wiedergabe unserer eigenen Notizen: Der Server öffnet die ausgelieferte Datei
und meldet, was darin steht (`read_media_disclosure`, Part 36). Gefunden →
`aiMarkYes`, nichts gefunden → `aiMarkNone`; die Maschinenzeile („AI-generated,
model=…, date=…") steht im Tooltip, damit die Karte in jeder Sprache spricht.
Fehlt die Datei, fehlt die Zeile — über Ungelesenes wird nichts behauptet.
Gefragt wird pro Karte (`?type=<medium>`), erst wenn eine Rückseite aufgeht.

## Der Lauf auf dem Tisch und im Laufband

**Stand:** 2026-11-22. Beleg: `views/x2x_flow.vue` (`runGenerate`, `adaptFor`, `runStations`, `fallText`), `components/FlowRunPanel.vue`.

- **Kein Halt.** Ein Lauf geht von der Prompt Interception über die Prompt Adaption und die Prüfung zum Modell, ohne anzuhalten (Entscheidungen vom 2026-09-03 und 2026-10-10 in `DEVELOPMENT_DECISIONS.md`).
- **Was der Lauf schreibt, liegt auf dem Tisch.** Die Prompt Interception wirft ihre Box leer und schreibt sie Wort für Wort voll (`fallText('', 'interception')`, `feedInto`). Die Prompt Adaption wirft ihre Box, sobald die Antwort da ist (`fallText('', 'adaption')` in `adaptFor`), bei zweiteiligen Modellen mit der langen Fassung. Musste der Text auf das Fenster des Modells gekürzt werden, fällt daneben eine zweite Box, deren Kopf die Kürzung nennt. Eine Stationsbox im Ring lässt den nächsten Lauf an ihrer Station fortsetzen (`zoneResume`).
- **Das Laufband zeigt jede Station.** Stationen ohne eigene Schritte (Analyse, Prompt Interception, Prompt Adaption, Prüfung) zeigen die Sekunden, die sie arbeiten (`waitingStation`, `stationSeconds`); Adaption und Prüfung tragen währenddessen ihr Wort. Die Station des Modells zeigt in der Warteschlange die Position als Hauptzeile und danach den Fortschritt in Prozent. Eine noch leere Stationsbox auf dem Tisch zeigt die Sekunden in ihrem Kopf.
- **Das Dreieck trägt keine Beschriftung des nächsten Schritts.** Nach einem Lauf steht darunter der Hinweis auf den Hover, der den gesendeten Prompt zeigt (`x2xFlow.hoverShowsPrompt`).
- **Nach einem Stopp steht das Dreieck wieder** (2026-12-18). Darunter steht „Gestoppt.“ (`x2xFlow.stopped`, `genStopped`, `stoppedShown`), bis der nächste Lauf beginnt oder sich der Tisch ändert. Als Meldung in der Box hielt das Wort die Box in der Ansicht ohne Dreieck.

## Zeichen, Warten, Loslassen über der Knotenleiste (2026-11-22)

- **Hinweise:** Ein Zeichen der Seite, das eine Zeile Erklärung braucht, trägt `data-hint` (und denselben Text als `aria-label`). Ein Lauscher an `.flow-view` (`hintOver`/`hintOut`) zeigt die Zeile in der Karte von `useInfoCard`. `title` wird auf dieser Seite nur noch für den vollen Wortlaut gekürzter Zeilen im Laufknoten verwendet.
- **Warten:** Der arbeitende Knoten (`.nd.live`) hat einen stehenden, beleuchteten Rand und keinen Ring (seit 2026-11-24; vorher ein 9-px-Ring in der Ecke). Den drehenden Ring trägt im geöffneten Laufband (`FlowRunPanel`) die wartende Station hinter ihrem Namen, neben ihren Sekunden. Auf der Dokumentkarte trägt ihn die Statuszeile hinter dem Namen des Schritts (Abschnitt „Dokumente“). Kein Rand pulsiert. Die Drehung ist das globale `@keyframes wait-spin` in `assets/flow-stage.css`.
- **Knotenleiste:** Material (`startMaterialDrag`) und Perspektiven oder LoRA (`endBubbleDrag`), die über `mapEl` losgelassen werden, setzt `intoZone` in die Zone.
- **Ablegen unter der Knotenleiste (2026-12-08):** Was ein Lauf selbst ablegt, die Boxen der Stationen (`stationPoint`) und fallende Stücke ohne Abwurfpunkt (`fallPoint`), liegt mindestens 16 Weltpunkte unter der Unterkante der Leiste, gerechnet mit dem aufgeklappten Laufband (`GEN_WIDE`), das während eines Laufs tiefer reicht als die drei Knoten (`belowBand`). Bis dahin maßen beide ihre Höhe allein an der Zone, und eine Box konnte unter der Leiste liegen, wo das Sperrrechteck (`.lock-rect`) den Druck auf ihre Kopfzeile nahm. Die Wörter der Leiste (`.map-wrap`) und der Griffleiste einer Karte (`.asm-bar` in `components/FlowCard.vue`) lassen sich nicht markieren.

## Die Fläche bleibt je Platz und Konto (2026-12-08)

**Stand:** 2026-12-08. Beleg: `composables/useFlowBoardStore.ts`, `views/x2x_flow.vue` (`boardRecord`, `applyBoardRecord`, `resetBoard`, `restoreSceneStrips`), `stores/labAuth.ts` (`beforeSessionChange`), `devserver/my_app/services/flow_board_store.py`, `devserver/my_app/routes/flow_board_routes.py`. Auftrag vom 2026-12-08: „Flow sollte per Seat/Code permanent bleiben.“

- **Ein Datensatz.** Karten mit Ort, Größe und Text, Perspektiven, LoRA-Kacheln, Ort und Größe der Zone, Dokumentkarten, Laufzähler, das Gedächtnis der Kette (`lastChain`) und die Bücher der Seed-Automatik stehen in einem Datensatz (`FlowBoardRecord`). Eine Dokumentkarte trägt die Sitzung, in der ihr Dokument zusammengefasst wurde (`journalId`), und liest es an einem anderen Tag von dort. Eine Dokumentkarte, deren Dokument beim Laden nicht gelesen werden konnte (Netz, Serverfehler), bleibt im Datensatz und wird beim nächsten Besuch wieder gelesen (`unreadStrips`); eine, deren Dokument die Sitzung nicht lesen darf, geht. Bilder, die noch hochladen, gehören nicht dazu. Bis 2026-12-08 lag die Fläche in einzelnen Schlüsseln des Tabs (`sessionStorage`) und war mit dem Tab weg.
- **Ort.** Ein Platz (Code) oder ein Konto hält den Datensatz auf dem Server: `GET/PUT /api/flow/board`, Datei `exports/flow_boards/<Schlüssel>/board.json`. Der Schlüssel kommt aus Id und Stempel des Besitzers, bei einer Kursleitung dazu aus Id und Stempel des Kurses (`owner_of`): ein Platz, eine Kursleitung je Kurs und eine Kursleitung in eigener Nutzung haben je eine eigene Fläche, und ein später unter derselben Id angelegter Platz hat eine neue.
- **Tab.** Nur eine Sitzung ohne Konto (der Server antwortet 401) hält die Fläche im Tab (`t2i_board`), dazu die Schlüssel, unter denen ein Tab sie bis 2026-12-08 hielt. Eine Seite mit Konto liest nichts aus dem Tab und löscht ihn: Ein Gerät, das mit einem anderen Code eintritt, findet die Fläche des Platzes davor dort nicht, eine Sitzung, die unter der offenen Seite endet, schreibt nichts dorthin, und eine Fläche aus einem Tab von vor der Umstellung geht in keine Fläche auf dem Server über.
- **Speichern.** 600 ms nach der letzten Änderung, wenn die Seite verdeckt wird (`visibilitychange`) und beim Verlassen (`pagehide`, mit `keepalive` bis 60.000 Bytes). Eine Speicherung, die nicht durchkommt (Netz, Serverfehler), geht nach 2, 5 und 10 Sekunden, dann alle 30 Sekunden noch einmal hinaus. Schlägt das erste Lesen fehl, steht die Seite leer und fragt in denselben Abständen wieder; hält der Server dann eine Fläche, nimmt sie den Platz der Seite ein. Die Seite holt das Token gegen fremde Anfragen (`X-CSRF-Token`), sobald der Server die Fläche gelesen hat (`holdCsrfToken`): eine Anfrage, die erst auf das Token wartet, geht mit der schließenden Seite verloren.
- **Zwei Fenster.** Jede Speicherung nennt die Revision, auf der sie entstand. Hat ein anderes Fenster desselben Besitzers dazwischen gespeichert, antwortet der Server 409 `stale`, und das Fenster übernimmt die Fläche des anderen; seine eigene letzte Änderung geht dabei verloren. Ein Fenster, das unverändert wieder nach vorn kommt, holt eine neuere Fläche. Jede Speicherung trägt außerdem eine Fenster-Id und eine Zahl: von zwei Speicherungen desselben Fensters gilt die spätere, in welcher Reihenfolge sie auch ankommen (409 `superseded` für die frühere). Eine Seite, die geht, während ihre Speicherung als `stale` zurückkommt, schickt nichts mehr hinterher.
- **Besitzer.** Jede Antwort nennt den Besitzer als Token (`owner_token`), jede Speicherung den Besitzer der Fläche, auf der sie entstand. Wechselt eine Kursleitung den Kurs in der Kopfzeile oder meldet sich in einem anderen Tab desselben Browsers jemand anderes an, verweigert der Server eine Speicherung für den früheren Besitzer (409 `moved`), und die Seite übernimmt die Fläche des neuen Besitzers oder eine leere (`resetBoard`). Einen Kurswechsel in diesem Tab übernimmt sie sofort. Vor dem Kurswechsel und vor dem Abmelden schickt sie, was noch aussteht, und wartet auf die Antwort (`beforeSessionChange`).
- **Bilder.** Der Server kopiert jedes hochgeladene Bild der Fläche mit seinen Prüfurteilen in den Ordner der Fläche (`_keep_pictures`) und legt es beim Lesen nach `uploads_tmp` zurück, wenn es dort fehlt (`_lay_pictures`), etwa nach einem Start, der den Ordner geleert hat. Den Pfad, den die Pipelines lesen, setzt der Server aus der Upload-Id; einen Pfad der Seite liest er nicht. Ein Bild, das keiner der beiden Orte mehr hat, steht markiert auf der Fläche und bleibt im Datensatz, und kein Lauf liest es.
- **Stufe.** Eine Fläche gilt für die lockerste Stufe, auf der eine ihrer Speicherungen entstand (`looser_level`): Wird die Stufe eines Kurses verschärft, während eine Seite offen ist, oder antwortet die Stufenauflösung bei einem Fehler mit der strengsten, bleibt die lockerere Stufe an der Fläche. Eine Fläche einer lockereren Stufe als der der Sitzung kommt nicht zurück (`run_opens_at`, Antwort `held`); die Seite beginnt leer und sagt das mit ihrer Speicherung, und der Server hält deren Fläche dann auf der Stufe der Sitzung.
- **Löschen.** Die Fläche geht mit dem Kurs, mit allen Flächen seiner Plätze und Kursleitungen (`drop_in_course`), und mit dem Konto (`drop_owned`); eine Speicherung, die dabei noch unterwegs war, verweigert der Server (410 `gone`). Unter der Aufbewahrung von 24 Stunden (`RESEARCH_DATA_RETENTION = "24h"`) trägt eine neue Fläche den Stempel ihrer ersten Speicherung und geht 24 Stunden danach (`research_retention.sweep_boards`). Eine Fläche, die der Server nicht mehr hält, verschwindet auch von einer offenen Seite, sobald diese speichert oder nach vorn kommt, und wird nicht neu geschrieben.

## Seitenverhältnis, Auflösung und Dauer am Modell-Chip (2026-12-24)

**Beleg:** `devserver/my_app/services/run_choices.py`, `devserver/my_app/lab/output_limits.py`, `lib/runChoices.ts`, `components/FlowParams.vue`, `views/x2x_flow.vue` (`namedModel`, `paramRows`, `RunOrigin.params`). Auftrag vom 2026-12-23: „eine Liste mit Parametern die gewählt werdne können / < 1:1 > / < 1k >“.

- **Quelle.** Was ein Modell anbietet, steht an seiner Output-Config (`meta.choices`: `ratio`, `size`, `seconds`, je mit Stufen und Vorgabe; `null` heißt, dass das erste Bild oder der Prompt entscheidet; `up_to` ist die längste Dauer bei einer Auflösung). `GET /api/schema/output-cards` reicht es der Seite. Eine Config ohne `choices` hat keinen Chip.
- **Grenzen.** `users.output_limits` hält je Kursleitung die höchste Auflösung für Bild und Video und ob eine Dauer wählbar ist; neue Konten beginnen mit 2k, 480p, ohne Dauer. Wessen Einstellung gilt, ist dieselbe Regel wie bei der KI-Kennzeichnung (`Snapshot.output_limits`). Die Seite zeigt nur Stufen innerhalb der Grenzen, der Server senkt einen höheren Wert auf die Grenze.
- **Lauf.** Die Seite schickt `aspect_ratio`, `size` und `seconds` nur, wo sie von der Vorgabe abweichen. Ein Lauf ohne eine Wahl hat deshalb denselben Graphen wie bisher und trifft den Speicher der Standard-Outputs. `run_choices.params_of` rechnet Breite, Höhe und die Länge aus; einen Wert, den das Modell nicht anbietet, beantwortet die Route mit 400. Ein Lauf mit gewählten Werten hat keine Zeitgrenze (`timeout=None`).
- **Fläche statt Kante.** Eine Auflösung ist eine Fläche (1k = 1024², 2k = 2048²): 21:9 bei 2k hat so viele Bildpunkte wie 1:1 bei 2k. Wo der Hersteller feste Formate nennt (Wan 2.2), stehen sie in `pixels`.
- **Ein Lauf, der nur für einen anderen vorsorgt** (das Bild vor einem 3D-Objekt), nimmt keine Werte mit, ebenso ein Lauf eines anderen Modells als des beim Druck genannten.
- **Zurück auf die Vorgabe** heißt nicht gewählt: Das nächste Modell derselben Sorte läuft dann mit seiner eigenen Vorgabe.
- **Startwert.** Die Werte gehören zum Schlüssel der Seed-Automatik: Wer nur das Seitenverhältnis ändert, behält den Startwert.
- **Dauer des Laufs.** Die Schleuse misst Läufe mit gewählter Auflösung oder Dauer getrennt (`current_workload`, „flux2 @ 2k“); sonst stünde in der Zeitangabe der Mittelwert aus beiden.
- **Klang.** Die gewählte Dauer gilt vor der, die die Adaption in den Prompt schreibt (`chosen_seconds`).

## Verwandte Parts

- PART 01 — 4-Stage Orchestration Flow (bleibt unverändert)
- PART 26 — Canvas-Workflow-System
- PART 29 — Safety-System (Vorbild für die ambiente Inferenz)
- PART 32 — Dialogic-AI-Persona (Resona)
- PART 38 — Cover-Band (derselbe SA3-Chunk, ohne Adaption)
