# Pädagogisches und bildungstheoretisches Konzept: ATELIER 2.0

**ATELIER** (*AI Toolkit for Experiential Learning and Inquiry-based Educational Research*) ist die pädagogisch-künstlerische Experimentierplattform des UNESCO Chair in Digital Culture and Arts in Education an der Friedrich-Alexander-Universität Erlangen-Nürnberg (FAU). Sie entstand im Verbundvorhaben AI4ArtsEd (Förderkennzeichen `01JKT2408A`, Stand Dezember 2026, Release 2.0) für die kulturell-ästhetische Medienbildung in Schule, Hochschule, Lehrkräftefortbildung und außerschulischer Bildungsarbeit.

## 1. Bildungstheoretische Grundposition

Generative Systeme gelten auf ATELIER weder als neutrale Werkzeuge zur schnellen Herstellung fertiger Produkte noch als sprechende Gegenüber mit eigenem Verstehen. In gestalterischer und forschender Praxis werden sie als kulturell geprägte mediale Apparate befragt, deren Voreinstellungen, statistische Durchschnitte, Übersetzungsverluste und Spielräume am konkreten Material sichtbar und kritisierbar werden (`docs/ssot/platform.yaml`).

Ausgangspunkt ist eine wahrnehmungspolitische Diagnose: Generative Künstliche Intelligenz beruht auf statistischer Mustererkennung und vektorieller Wahrscheinlichkeit (*probabile*), während ihre Ausgaben als gestalthafte Ähnlichkeit (*verisimile*) auftreten (Jörissen et al., 2025, S. 423–424; Jörissen & Baumann, 2025, S. 3; 2026). An kommerziellen Schnittstellen bleiben Daten-, Trainings- und Designentscheidungen hinter eingängigen Eingabefeldern verborgen; nahegelegt werden affirmative Subjektivierungsformen, in denen Nutzende von eigenen Wissens-, Auswahl- und Urteilsprozessen entlastet werden und eine Illusion gesteigerter Handlungsfähigkeit entsteht. In der kulturell-ästhetischen Medienbildung wird diese Auftragslogik unterbrochen und die Aufmerksamkeit auf das Gefüge zwischen Eingabe, Verarbeitung und ästhetischem Urteil gelenkt (Jörissen et al., 2025, S. 427–428; Jörissen & Baumann, 2025, S. 5).

## 2. Experimentalsystem für ästhetische Forschung

Konzeptuell sind drei Ebenen getrennt: die **Ebene des Baus** (infrastrukturelle, sicherheitstechnische und gestalterische Architektur), die **Ebene der Instrumente** (einzelne Flächen und Analyseapparate) und die **Ebene des Workshops** (pädagogisch-künstlerische Praxis in Kursen, Seminaren und Werkstätten).

Im Anschluss an Hans-Jörg Rheinberger (2001/2006, 2018), Maria Milbert (2017), Ute Pinkert (2017) und Helga Kämpf-Jansen (2012) wird ATELIER als **technisch stabilisiertes Experimentalsystem für ästhetische Forschung** bestimmt. Weder wird der Forschungsbegriff hier auf hochschulische künstlerische Forschung mit Werk- und Disziplinautonomie verengt (vgl. Borgdorff, 2010), noch wird die Plattform mit *Arts-Based Research* (ABR) gleichgesetzt. Künstlerische Praxis dient ausdrücklich nicht als bloßes Transportmittel zur Illustration vorab feststehender Inhalte (Pinkert, 2017, S. 3).

Ästhetische Forschung verbindet nach Milbert (2017, S. 2, 5, 10–12) mit Kämpf-Jansen (2012) offene Suchbewegungen der Kunst über offene Fragen mit den Haltepunkten pädagogischer Situationen. Nach Pinkert (2017, S. 5–6, 9–10) beruhen solche Verfahren auf experimenteller Reflexivität und Wahrnehmungsunterscheidungen, die Aufmerksamkeiten statt allgemeiner Gesetze hervorbringen. In Rheinbergers Begrifflichkeit bilden vorinstallierte Modelle, feste Schnittstellen und rechtliche Rahmenbedingungen die stabilisierten *technischen Bedingungen*, an denen im Workshop unerwartete Abweichungen, Irritationen und Bild-, Text- oder Klangspuren als *epistemische Gegenstände* hervortreten können. Untersucht wird die Reibung der Modellordnung mit eigener Wahrnehmung und kultureller Erfahrung, im Rahmen kultureller Resilienz (Jörissen, 2022; Klepacki & Jörissen, 2023; Jörissen & Klepacki, 2026) als Raum für ästhetischen Dissens.

Auf der Oberfläche gilt eine strikte **Befundpflicht-Grenze**: Auf den Instrumentflächen und in den Hinweistexten werden technische Verfahren und beobachtbare Effekte beschrieben, ohne vorweggenommene Deutungen oder Lernziele vorzuschreiben.

## 3. Verbindliche Grundsätze und operative Gestaltungsprinzipien

Über alle fünf Arbeitsbereiche gelten die **zwei verbindlichen Grundsätze** aus `docs/ssot/platform.yaml`:

1. **Menschliche Urteilskraft und Offenheit der Auseinandersetzung:** Zielsetzung, Auswahl, Deutung und ästhetisches Urteil bleiben durchgängig bei den Beteiligten, einschließlich der bewussten Entscheidung gegen den Einsatz von KI; die pädagogische Verantwortung liegt bei den Lehrenden. Jede maschinell erzeugte Ausgabe bildet vorläufiges Arbeits-, Gesprächs- oder Untersuchungsmaterial, das geprüft, verworfen, gegengelesen oder von Hand weiterbearbeitet werden kann.
2. **Nachvollziehbare Verfahren und sichtbare Herkunft:** Verwendete Modelle, Warteschlangen, gemessene Leistungsaufnahme lokal betriebener Modelle mit geschätzten CO₂-Werten sowie maschinenlesbare KI-Kennzeichnungen nach Artikel 50 der Verordnung (EU) 2024/1689 (mit Dateinamenszusatz `_ai_generated`, wo Formatmetadaten fehlen) sind transparent zugänglich. Je nach Arbeitsbereich sind die Entstehungsbedingungen einer Ausgabe über sichtbare Text- und Berechnungsschritte, Herkunftsangaben an jedem Ergebnis, direkte Vergleichsraster oder protokollierte Bewertungsdurchläufe im Einzelnen nachvollziehbar.

Nachgeordnet beruht die Architektur auf vier operativen Gestaltungsprinzipien:

- **Prompt Interception (WAS und WIE trennen):** Ausgangsidee (WAS) und gestalterische oder kritische Haltung (WIE) stehen als getrennte, editierbare Elemente; vor der Medienerzeugung schreibt ein Sprachmodell den Ausgangstext entlang der gewählten Interception sichtbar um.
- **Zirkularität und analog-digitale Wechsel:** Erzeugte Texte, Bilder, Klänge, Videos, 3D-Objekte und Programme bleiben vorläufiges Material zwischen eigenen Skizzen, Fotografien, PDF-Dokumenten und bereichsübergreifenden Favoriten.
- **Sichtbare Zwischenschritte:** Zwischenprompts, Tokenisierungen, Aufmerksamkeitskarten, Entrauschungsschritte und Modellunterschiede werden einzeln prüfbar.
- **Pädagogische Sorgestruktur und kollektive Praxis:** Schul- und jugendrechtliche Schutzgrenzen sind von bildungstheoretischen Fragen getrennt. Der Betrieb nach der Datenschutz-Grundverordnung (DSGVO) für Einzel- und Gruppenarbeit wird über vier serverseitig durchgesetzte Sicherheitsstufen (*Kinder*, *Jugendliche*, *Erwachsene*, *Forschung*), lokale Vorfilterung personenbezogener Angaben vor externen Aufrufen sowie anonyme, gerätebezogene fünfstellige Platz-Codes ohne Personenkonten abgesichert.

## 4. Die fünf Arbeitsbereiche von ATELIER 2.0

1. **Together (`/together`):** Dreispaltiger Gesprächs- und Planungstisch (eigenes Regal, Mittelsäule mit Zeigebühne und Leseblatt, Agent-Regal) für Vorbereitung, Begleitung und Nachbesprechung von Werkstätten sowie das optionale Kursprofil *Lehr-Forschung*, mit Fachbibliothek, Plattformbeschreibungen, Plankarten, Forschungsentwürfen, Notizen und Werkstattjournal.
2. **Ideen testen / Contesting (`/contesting`):** Reduzierter Dialograum ohne Seitenleisten; das Sprachmodell antwortet unter einer Systemanweisung gegen bloße Auftragsausführung mit sachlichen Gegenfragen, Einwänden und Bezügen zur Kunst- und Mediengeschichte, und Medienproben werden erst über explizite Marken ausgelöst.
3. **Flow (`/x2x-flow`):** Offene multimodale Arbeitsfläche für Text, Bild, Video, Klang, 3D und Code (`p5.js`, `Tone.js`). Über den Aktivkreis bestimmen Beteiligte, welche Elemente und Interceptions in den Lauf eingehen; außerhalb ordnen sie eigene Materialien ohne Modellstart.
4. **Latent Lab (`/latent-lab`):** Interaktive Architektur-Landkarte (*Überblick*) und `28` Vergleichs-, Mess- und Analyseinstrumente in sechs Gruppen (*Cultural Knowledge & Stereotypes*, *Diffusion Lab*, *Transformers Lab*, *Crossmodal Lab*, *Prompt Interception Lab*, *LoRA Training* für eigene *Low-Rank-Adaptation*-Adapter).
5. **Canvas Workflow (`/canvas`):** Modularer Knoten-Editor mit `14` Bausteinen in fünf Gruppen und `9` Vorlagen für mehrstufige Apparat-Architekturen, Serienläufe und kriteriengeleitete Rückkopplungsschleifen.

Maßstab bleibt die kulturell-ästhetische Bildung. Curriculare Bezüge verlaufen nachgeordnet von ATELIER zum *AI-Literacy*-Referenzrahmen (OECD & European Union, 2026).

## 5. Infrastrukturelle Außengrenze und selbstkritische Öffnung

ATELIER bleibt an vorinstallierte Großmodelle und serverseitige Verarbeitungsketten gebunden. Praktiken wie *Small AI*, *Slow AI*, *Permacomputing*, datensparsame Eigenverfahren, physischer Apparat-Umbau oder Aktionskunst liegen jenseits dieser infrastrukturellen Außengrenze und lassen sich nicht ohne Verlust ihres Eigensinns in eine fest gebaute Großmodell-Plattform überführen.

An dieser Grenze ist **Together** als Raum für ein selbstkritisches Korrektiv angelegt: Weil das Sprachmodell dort nicht an generative Medienmodelle gebunden ist, lässt sich bereits in der Planung prüfen, wo ein Vorhaben einen Plattform-Apparat erfordert, wo didaktische Setzungen selbst zum Gegenstand werden und wo analoge, performative oder nicht-generative Verfahren schlüssiger sind. Für diese Abwägung steht ohne Nutzungsdruck eine betreiberlokal kuratierbare Fachbibliothek zu *Small AI*, *Slow AI*, *Permacomputing* und Aktionskunst bereit.

## 6. Kontext, Förderung, Lizenz und Literatur

ATELIER entstand im Teilprojekt Allgemeine Pädagogik (TPap) am UNESCO Chair in Digital Culture and Arts in Education der FAU Erlangen-Nürnberg im Verbund **AI4ArtsEd** (FAU, Universität zu Köln, Pädagogische Hochschule Karlsruhe, Deutsches Forschungszentrum für Künstliche Intelligenz, DFKI; Förderkennzeichen `01JKT2408A`). Gefördert wird das Vorhaben in der Förderrichtlinie „Kulturelle Bildung in gesellschaftlichen Transformationen“ vom Bundesministerium für Bildung, Familie, Senioren, Frauen und Jugend (BMBFSFJ; Bewilligung ursprünglich durch das Bundesministerium für Bildung und Forschung, BMBF). Ergänzend ist *ComeArts Across* (**COMeARTS** / *lernen:digital*) ausschließlich für ausgewählte Audio-Instrumente im *Crossmodal Lab* verantwortlich. Lizenz: `LICENSE.md` (Version 1.1).

### Literatur

- Borgdorff, H. (2010). The production of knowledge in artistic research. In M. Biggs & H. Karlsson (Hg.), *The Routledge companion to research in the arts* (S. 44–63). Routledge.
- Jörissen, B. (2022). Digitale Sympoiesis und kulturelle Resilienz. Alternative Perspektiven auf Digitalisierung im Anthropozän. *Vierteljahrsschrift für Wissenschaftliche Pädagogik*, 98, 474–489. https://doi.org/10.30965/25890581-09703066
- Jörissen, B., & Baumann, V. (2025). Generative Künstliche Intelligenz. Ästhetische Medienbildung als kritische Intervention. In S. Brand et al. (Hg.), *Zwischen Kunst und Künstlichkeit. Transformation durch kulturelle und politische Medienbildung gestalten* (S. 3–27). kopaed.
- Jörissen, B., & Baumann, V. (2026). Generative artificial intelligence and the politics of perception: Artistic practices as critical intervention. *Image & Text*, 40, 1–16. https://doi.org/10.17159/2617-3255/2026/n40a28
- Jörissen, B., & Klepacki, L. (2026). „Cultural Resilience“ and the cultivation of a postdigital planetary dissensus. In J. Engel & C. Wulf (Hg.), *Planetary awareness in the Anthropocene. Frameworks for action* (im Druck).
- Jörissen, B., Klepacki, L., Flasche, V., & Zahn, M. (2025). Wahrnehmungskrisen – „Generative Künstliche Intelligenz“ als Herausforderung pädagogischer und erziehungswissenschaftlicher Wahrnehmungsweisen. In T. Sturm et al. (Hg.), *Krisen und Transformationen* (S. 419–430). Budrich. https://doi.org/10.2307/jj.26657240
- Kämpf-Jansen, H. (2012). *Ästhetische Forschung. Wege durch Alltag, Kunst und Wissenschaft. Zu einem innovativen Konzept ästhetischer Bildung* (zuerst 2001). Tectum.
- Klepacki, L., & Jörissen, B. (2023). Freiheit und Entanglement: Kulturelle Resilienz als relationale Bildungstheorie. *Paragrana*, 32(1), 168–180. https://doi.org/10.1515/para-2023-0013
- Milbert, M. (2017). Forschendes Theater mit den Jüngsten: Erkundungen in einem jungen Feld Kultureller Bildung. *Kulturelle Bildung Online*. https://doi.org/10.25529/92552.341
- OECD & European Union. (2026). *Empowering learners for the age of AI: An AI literacy framework for primary and secondary education* (Review Draft). OECD. https://doi.org/10.1787/65cd27d4-en
- Pinkert, U. (2017). Das Wissen der Künste innerhalb künstlerischer (theatraler) Verfahren – Vortrag auf der Jahrestagung der Wissensplattform Kulturelle Bildung Online. *Kulturelle Bildung Online*. https://doi.org/10.25529/92552.299
- Rheinberger, H.-J. (2001/2006). *Experimentalsysteme und epistemische Dinge. Eine Geschichte der Proteinsynthese im Reagenzglas*. Wallstein / Suhrkamp.
- Rheinberger, H.-J. (2018). *Historische Epistemologie zur Einführung*. Junius.
