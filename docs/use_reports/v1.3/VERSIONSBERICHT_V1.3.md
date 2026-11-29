# Versionsbericht Fassung 1.3 (`docs/use_reports/v1.3/`)

**Stand:** 28.11.2026 · **Konsolidierung:** (Entscheidung `05cdac12`: `v13_ersetzen_und_behalten`; Weisung `aa874769`: englische Übersetzung und unabhängige Gegenkontrolle auf `google/gemini-4-carbon`)

## 1. Gegenstand und Konsolidierungsregel

Fassung 1.3 führt die 33 englischen Nutzungsberichte vollständig mit dem am 28.11.2026 abgenommenen *ATELIER-Handbuch für Lehrkräfte* zusammen:
- **Durchgängige Einsprachigkeit (Englisch, Carbon-übersetzt und Carbon-geprüft):** Alle 33 Berichte bleiben vollständig englischsprachig für die maschinelle Verarbeitung in `use_reports.json`, `lookup_scenarios`, `read_scenario` und `ailit_matrix.html` und wurden gemäß `COPY_RULES.md` unabhängig auf `google/gemini-4-carbon` geprüft.
- **Dublettenfreie Übernahme aller 44 Handbuch-Unterrichtsbeispiele:** In `01_flow.md` bis `04_canvas.md` wurden die elf reflexiven Schlusssätze aus der Schlussredaktion vom 24.11.2026 ergänzt; in `05_ueberblick.md` bis `33_lora_explorer.md` ersetzen die 28 einzelinstrumentbezogenen Unterrichtsbeispiele des Handbuchs (einschließlich des gemeinsamen Paarbeispiels für *Bias Research 1* und *Bias Research 2*) jeweils ihren unmittelbaren Vorläufer unter stabiler `S`-Kennung.
- **Verlustfreier Erhalt der Matrix- und Szenarienbasis:** Alle 134 Szenarien, sämtliche 166 direkten `(a)`- und 22 angepassten `(b)`-Kompetenzzuordnungen sowie beide Übersichtsmatrizen bleiben referenzstabil erhalten (`0` Parser-Warnungen, `0` Alters- oder Jahrgangsstufenangaben).
- **Plattformstand 28.11.2026:** Nachführung von `Together` (absatzweises Blättern `‹ 1 / N ›`, Schaltflächen „Antwort → Notiz“ und „Plan → Notiz“, wendbare Notizen in Weltkoordinaten), `Contesting` (flüchtiger Hilfeverlauf, Umleitungsgrenze), `Flow` und `Latent Lab` (bis zu fünf gleichzeitige Läufe je angemeldetem Platz oder Konto, Ladekranz im Startknopf, Wiederherstellung aller vier Textstufen bei Favoriten `#171`, echte Bild-Referenzen bei Mehr-Bild-Läufen `#174`, *Gemini-4*-Familiensortierung).

## 2. Einzelverzeichnis der 40 Szenario- und Abschnittsaktualisierungen

- 01_flow.md S1: added reflexive closing sentence
- 01_flow.md S2: added reflexive closing sentence
- 01_flow.md S3: added reflexive closing sentence
- 01_flow.md S4: added reflexive closing sentence
- 01_flow.md S6: added reflexive closing sentence
- 02_together.md S1: added reflexive closing sentence
- 02_together.md S2: added reflexive closing sentence
- 02_together.md S3: added reflexive closing sentence
- 03_contesting.md S1: added reflexive closing sentence
- 04_canvas.md S1: added reflexive closing sentence
- 04_canvas.md S2: added reflexive closing sentence
- 05_ueberblick.md S1: replaced with approved handbook scenario 'Reading the map before the first experiment'
- 06_modell_vergleich.md S2: replaced with approved handbook scenario 'Testing manufacturer claims and archive photographs against model outputs'
- 07_stereotypen_analyse.md S1: replaced with approved handbook scenario 'Holding one's own everyday practice against the unmarked default'
- 08_bildverstaendnis.md S2: replaced with approved handbook scenario 'One picture, three reading frames and checking against sources'
- 09_sprachverstaendnis.md S1: replaced with approved handbook scenario 'Checking the back-translation first, then locating the visual shift'
- 10_stimmen_vergleich.md S1: replaced with approved handbook scenario '1995 formant rules against data-trained voices and staged age'
- 11_system_prompts.md S2: replaced with approved handbook scenario 'Published product rules and sycophancy in a three-column test'
- 12_modell_vergleich_llm.md S1: replaced with approved handbook scenario 'What three language models foreground, smooth over or refuse'
- 13_sprachmodell_vergleich.md S2: replaced with approved handbook scenario 'Testing an artistic tradition or an own rule across language models'
- 14_wirkungsvergleich.md S1: replaced with approved handbook scenario 'An art-historical work under four stances and the sentence in between'
- 15_aesthetische_pole.md S4: replaced with approved handbook scenario 'Who appears at the 'worst' end of the scale, and where a deliberate break carries'
- 16_denoising_archaeology.md S5: replaced with approved handbook scenario 'From noise blot to image: own continuation drawing against 25 calculation steps'
- 17_mean_images.md S1: replaced with approved handbook scenario 'Hanging the class's mean drawing beside the model average'
- 18_attention_cartography.md S1: replaced with approved handbook scenario 'Where in the image each word acts, and when an adjective bleeds across'
- 19_encoder_fusion.md S1: replaced with approved handbook scenario 'The picture no ordinary prompt reaches'
- 20_dimension_explorer.md S1: replaced with approved handbook scenario 'Where in the coordinate space is the 'storm'?'
- 21_concept_algebra.md S2: replaced with approved handbook scenario 'What remains after subtracting a word?'
- 22_composable_diffusion.md S1: replaced with approved handbook scenario 'Paper cut-out collage against concept weights in the model'
- 23_fusion_workbench.md S1: replaced with approved handbook scenario 'Narrowing down when the mixture acts in a three-axis grid'
- 24_bias_research_1.md S1: replaced with approved handbook scenario 'Undecidable situation against unambiguous grammar (paired with Bias Research 2)'
- 25_bias_research_2.md S1: replaced with approved handbook scenario 'Unambiguous grammar against undecidable situation (paired with Bias Research 1)'
- 26_representation_engineering.md S2: replaced with approved handbook scenario 'Fact against assertion: shifting tone and claim with a steering vector'
- 27_tokenizer.md S2: replaced with approved handbook scenario 'Whose language takes more tokens, and what falls away at 77 tokens'
- 28_latent_audio_synth.md S1: replaced with approved handbook scenario 'Crossfading two everyday sounds and listening critically against value axes'
- 29_mmaudio.md S1: replaced with approved handbook scenario 'What sounds in a still image, when text overrides it, and where own Foley wins'
- 30_imagebind_guidance.md S1: replaced with approved handbook scenario 'Holding a blind listening judgement against the model's similarity score'
- 31_re_enactment.md S1: replaced with approved handbook scenario 'Sending room silence, humming and dialect through the four stages'
- 32_lora_training.md S1: replaced with approved handbook scenario 'Curating under scarcity, editing automatic captions and weighing computing energy'
- 33_lora_explorer.md S1: replaced with approved handbook scenario 'Reading four rows: word effect, training gain and distribution drift'
- **Rhetorical alignment (`2026-11-29`, ):** Removed unmotivated OECD-style *learners* framing, Germanisms and residual contrast/metaphor clichés in the handbook-derived passages of `01`–`05`, `07`, `09`, `11`, `12`, `17`, `20`, `22`, `27` and `32`, keeping all Section 9 framework quotations and mappings unchanged.
- **Together-Nachführung (`2026-11-29`, ):** `02_together.md` beschreibt das absatzweise Blättern der Antwort auf der Fläche und die Schaltflächen „Reply → Note“ / „Plan → Note“; der ganze Gesprächszug als Anzeige ist entfallen.
