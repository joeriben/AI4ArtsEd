# ATELIER · Handbuch für Lehrkräfte

<p class="subtitle">Pädagogisch-künstlerische Experimentierplattform des UNESCO Chair in Digital Culture and Arts in Education für den explorativen Einsatz von generativer Künstlicher Intelligenz in der kulturell-ästhetischen Medienbildung</p>
<p class="cover-context">ATELIER wurde im Teilprojekt Allgemeine Pädagogik (TPap) an der Friedrich-Alexander-Universität Erlangen-Nürnberg im Forschungsverbund <strong>AI4ArtsEd</strong> (<em>Artificial Intelligence for Arts Education</em>; Verbundpartner sind die Friedrich-Alexander-Universität Erlangen-Nürnberg, die Universität zu Köln, die Pädagogische Hochschule Karlsruhe und das Deutsche Forschungszentrum für Künstliche Intelligenz, DFKI) entwickelt. Ergänzend ist das Teilprojekt <em>ComeArts Across</em> des Verbunds <strong>COMeARTS</strong> im Kompetenzverbund <em>lernen:digital</em> ausschließlich für ausgewählte medienübergreifende Klanginstrumente der Instrumentengruppe <em>Crossmodal Lab</em> (Kapitel 4.5) verantwortlich.</p>
<p class="cover-funding">Artificial Intelligence for Arts Education, Teilprojekt Allgemeine Pädagogik. 01JKT2408A · Das Verbundprojekt <strong>AI4ArtsEd</strong> (Teilprojekt Allgemeine Pädagogik, Förderkennzeichen <strong>01JKT2408A</strong>) wird im Rahmen der Förderrichtlinie „Kulturelle Bildung in gesellschaftlichen Transformationen“ vom <strong>Bundesministerium für Bildung, Familie, Senioren, Frauen und Jugend (BMBFSFJ)</strong> gefördert (Bewilligung ursprünglich durch das Bundesministerium für Bildung und Forschung, BMBF).</p>
<p class="meta"><strong>Versionshinweis:</strong> V. 1.0 · 05.12.2026 (<code>ATELIER 2.0.0-alpha.2</code>). Dieses Handbuch wurde automatisiert aus dem strukturierten Dokumentationsbestand unter <code>docs/ssot/</code> erstellt. Text und Abbildungen entsprechen dem Entwicklungsstand am Redaktionsdatum; einzelne Arbeitsbereiche (insbesondere <em>Together</em>, Kapitel 1) entwickelt das Projektteam laufend weiter.</p>

## Teil I · Einleitung

### 1. Gegenstand und Grundsätze

ATELIER (*AI Toolkit for Experiential Learning and Inquiry-based Educational Research*) ist die pädagogisch-künstlerische Experimentierplattform des UNESCO Chair in Digital Culture and Arts in Education an der Friedrich-Alexander-Universität Erlangen-Nürnberg für die kulturell-ästhetische Medienbildung in Schule, Hochschule, Lehrkräftefortbildung und außerschulischer Bildungsarbeit. Dieses Handbuch richtet sich an Lehrkräfte, Lehrende und Kursleitungen aller Fächer und künstlerischen Praxisfelder und setzt keine technischen Vorkenntnisse voraus. Dargestellt sind die Arbeitsbereiche, die gestalterischen und wissenschaftlichen Grundlagen sowie Vorschläge für Unterricht und Werkstattpraxis zu allen Teilen der Plattform.

Der gesamten Plattform liegt eine gemeinsame bildungstheoretische Position zugrunde: Generative Systeme gelten hier weder als neutrale Werkzeuge zur schnellen Herstellung fertiger Produkte noch als sprechende Gegenüber mit eigenem Verstehen. In gestalterischer und forschender Praxis werden sie als kulturell geprägte mediale Apparate befragt, deren Voreinstellungen, statistische Durchschnitte, Übersetzungsverluste und Spielräume am konkreten Material sichtbar und kritisierbar werden. Über alle fünf Arbeitsbereiche hinweg gelten zwei verbindliche Grundsätze:

- **Menschliche Urteilskraft und Offenheit der Auseinandersetzung:** Zielsetzung, Auswahl, Deutung und ästhetisches Urteil bleiben durchgängig bei den Beteiligten, einschließlich der bewussten Entscheidung gegen den Einsatz von KI; die pädagogische Verantwortung liegt bei den Lehrenden. Jede maschinell erzeugte Ausgabe bildet vorläufiges Arbeits-, Gesprächs- oder Untersuchungsmaterial, das geprüft, verworfen, gegengelesen oder von Hand weiterbearbeitet werden kann.
- **Nachvollziehbare Verfahren und sichtbare Herkunft:** Verwendete Modelle, Warteschlangen, gemessene Leistungsaufnahme lokal betriebener Modelle mit geschätzten CO₂-Werten sowie maschinenlesbare KI-Kennzeichnungen nach Artikel 50 der Verordnung (EU) 2024/1689 (mit Dateinamenszusatz `_ai_generated`, wo Formatmetadaten fehlen) sind transparent zugänglich. Je nach Arbeitsbereich sind die Entstehungsbedingungen einer Ausgabe über sichtbare Text- und Berechnungsschritte, Herkunftsangaben an jedem Ergebnis, direkte Vergleichsraster oder protokollierte Bewertungsdurchläufe im Einzelnen nachvollziehbar.

Auf dieser Grundlage gliedert sich die Plattform in fünf unterschiedlich angelegte Arbeitsbereiche:

- **Planen, Begleiten und Dokumentieren (*Together*, Kapitel 1):** Auf einer gemeinsamen Arbeitsfläche entwerfen, begleiten und reflektieren Lehrende oder Gruppen eigene Vorhaben im Dialog mit einem Sprachmodell, das auf eine integrierte Fachbibliothek, Beschreibungen aller Plattformbereiche sowie im Projektverlauf gesammelte Arbeitsergebnisse zugreifen kann.
- **Schärfen am Widerspruch (*Ideen testen*, Kapitel 2):** Auf einen Entwurf, eine These oder eine Werkidee antwortet das Sprachmodell mit gezielten Rückfragen, Einwänden und fachlichen Verweisen; daran sowie an einzelnen im Gesprächsverlauf ausgelösten Medienproben lässt sich ein Vorhaben explorieren, begründen und zuspitzen.
- **Offenes multimodales Gestalten (*Flow*, Kapitel 3):** Auf einer freien Arbeitsfläche greifen zwei gestalterische Prinzipien ineinander: die **Trennung von Ausgangsidee und Haltung (*Interception*)**, über die ein Ausgangstext vor der Medienerzeugung unter einer gewählten oder selbst verfassten Sichtweise umgeschrieben wird, sowie das **zirkuläre Weiterarbeiten**, bei dem erzeugte Texte, Bilder, Klänge, Videos, 3D-Objekte und Programme mit eigenen Skizzen, Fotografien und Dokumenten verbunden und über Mediengrenzen hinweg weitergeführt werden.
- **Kontrollierte Einzelversuche (*Latent Lab*, Kapitel 4):** In 28 spezialisierten Vergleichs-, Mess- und Analyseinstrumenten (gegliedert in sechs Gruppen von kulturellen Stereotypen über Eingriffe in Diffusions- und Sprachmodelle, medienübergreifende Klang- und Bild-Klang-Übersetzungen sowie vergleichende Interception-Serien bis zum Training eigener Stil- und Form-Adapter, *LoRA*) lassen sich einzelne Stufen generativer Verfahren unter kontrollierten Bedingungen isoliert untersuchen.
- **Entwerfen eigener Systemarchitekturen (*Canvas Workflow*, Kapitel 5):** Einzelne Bausteine für Eingaben, Interceptions, Bildanalysen, Kriterienbewertungen und Medienerzeugung lassen sich hier frei zu mehrstufigen Ketten, Parallelvergleichen und kriteriengeleiteten Rückkopplungsschleifen verschalten.

Zwischen den fünf Bereichen bestehen direkte Übergänge: Erzeugte Bilder aus *Ideen testen*, aus ausgewählten Bildinstrumenten des *Latent Lab* und aus *Canvas Workflow* lassen sich unmittelbar nach *Flow* übergeben; in *Flow* selbst verfasste und gespeicherte Interceptions stehen im *Latent Lab* für systematische Modell- und Wirkungsvergleiche bereit; selbst trainierte *LoRA*-Adapter lassen sich sowohl in *Flow* einsetzen als auch im *Latent Lab* vergleichend prüfen; und über ein bereichsübergreifendes Favoritensystem (Abschnitt 4) bleiben ausgewählte Bilder, Klänge, Videos, Code-Elemente und Workflows über Sitzungen und Arbeitsbereiche hinweg verfügbar.

Für eine einheitliche Orientierung gelten in diesem Handbuch durchgehend vier feste Grundbegriffe, auch dort, wo einzelne Hinweistexte der deutschen Benutzeroberfläche ältere Bezeichnungen tragen:

- **Interception** bezeichnet eine gewählte oder selbst geschriebene Bearbeitungsregel (*auf der Oberfläche „Perspektive“ genannt*).
- **Aktivkreis** bezeichnet den kreisförmigen Wirkungsbereich auf der Arbeitsfläche von Flow (*auf der Oberfläche teils „Zone“ oder „Ring“ genannt*).
- **Arbeitsfläche** bezeichnet die frei verschiebbare Fläche in Together und Flow sowie die Aufbauebene in Canvas Workflow (*auf der Oberfläche teils „Board“ oder „Tisch“ genannt*).
- **Element** bezeichnet einzelne Text-, Bild-, Skizzen-, Klang-, Video-, Dokument-, Code- und 3D-Objekte auf der Arbeitsfläche.

<!-- ailit-box -->
> Maßstab der Arbeit mit ATELIER ist durchgängig die künstlerisch-ästhetische Bildung; nachgeordnete Bezüge verlaufen ausschließlich von ATELIER zum *AI-Literacy*-Referenzrahmen ([OECD & EU, 2026](https://doi.org/10.1787/65cd27d4-en)). Diese Bezüge stehen jeweils in einem eigenen Hinweiskasten am Kapitel- und Gruppenende sowie in den Übersichtsmatrizen im Anhang.
<!-- /ailit-box -->

### 2. Aufbau der Plattform

Nach der Anmeldung führen fünf Symbole in der Mitte der Kopfzeile (rechts neben dem Haus-Symbol der Startseite) direkt in die Arbeitsbereiche:

1. **Together:** gemeinsame, frei verschieb- und zoombare Gesprächs- und Planungsfläche für Vorbereitung, Begleitung und Auswertung von Werkstätten und Unterrichtsreihen, mit Zugriff auf hinterlegte Fach- und Plattformtexte sowie gespeicherte Arbeitsergebnisse.
2. **Ideen testen** *(auf der Startseite auch „Contesting“)*: reduzierter Dialograum ohne Seitenleisten, in dem das Sprachmodell eingebrachte Entwürfe und Thesen mit Gegenfragen konfrontiert und punktuell Medienproben anstößt.
3. **Flow:** offene multimodale Arbeitsfläche zum Kombinieren, Verändern und Vergleichen von Texten, Bildern, Skizzen, PDF-Dokumenten, Klängen, Videos, 3D-Objekten und ausführbarem Code.
4. **Latent Lab:** Untersuchungsbereich mit einer grafischen Architektur-Übersicht (*Überblick*) und 28 Einzelinstrumenten in sechs Gruppen des linken Seitenmenüs: *Cultural Knowledge & Stereotypes* (kulturelle Muster, Mehrsprachigkeit und Bias-Benchmarks), *Diffusion Lab* (Text-Encoder, Embedding-Dimensionen und schrittweises Entrauschen), *Transformers Lab* (System-Prompts, Sprachmodellvergleich, Tokenisierung und Richtungssteuerung), *Crossmodal Lab* (Klangsynthese im Vektorraum, vierstufiges Audio-Re-enactment und Bild-zu-Klang-Verfahren), *Prompt Interception Lab* (Serienvergleiche zu Sprachmodellen, Haltungen und ästhetischen Eigenschaftsskalen) sowie *LoRA Training* (Kuratieren, Trainieren und Prüfen eigener Stil- und Form-Adapter).
5. **Canvas Workflow:** Baukasten zum Verschalten einzelner Module zu mehrstufigen Abläufen (*Apparaten*) mit Parallelpfaden, Bildlesungen, Kriterienprüfungen und geschlossenen Rückkopplungsschleifen.

![Vergrößerte Navigationsleiste der Kopfzeile mit beschriftetem Haus-Symbol links und den fünf Arbeitsbereichssymbolen Together, Ideen testen, Flow, Latent Lab und Canvas Workflow](abbildungen/00_detail_kopfleiste_navigation.png)

**Abb. I.1 · Detail · Die fünf zentralen Arbeitsbereichssymbole in der Kopfzeile:** *Vergrößerte Mitte der durchgehenden Kopfzeile mit dem Haus-Symbol der Startseite links und den fünf zugeordneten Arbeitsbereichssymbolen daneben: 1 · Together (aktiv hervorgehoben), 2 · Ideen testen (Contesting), 3 · Flow, 4 · Latent Lab und 5 · Canvas Workflow.*

![Startseite von ATELIER mit Kopfzeile, Titelbereich, fünf Arbeitsbereichskarten und Förderlogos](abbildungen/00_startseite.png)

**Abb. I.2 · Startseite und Kopfleiste von ATELIER:** *Einstiegsansicht unter „Eigene Nutzung“ mit den sechs Navigationssymbolen in der Mitte der Kopfzeile, den übergreifenden Werkzeugen rechts, den fünf Bereichskarten (Together, Contesting, Flow, Latent Lab, Canvas) sowie den Projekt- und Förderangaben unten rechts.*

### 3. Zugang, Kurse und Rahmenbedingungen

#### Anmeldung

Ohne Anmeldung sind ausschließlich Startseite, Anmeldeseite, Impressum und Datenschutzerklärung erreichbar (sowie über einen Einmal-Link eine Seite zur Passwortvergabe). Auf der Anmeldeseite unterscheidet das System zwei Zugangswege:

- **Kursleitung:** Lehrkräfte und Kursleitungen melden sich mit Benutzername oder E-Mail-Adresse und Passwort an. Konten für Kursleitungen werden von der Administration der jeweiligen Installation eingerichtet; eine offene Selbstregistrierung ist nicht vorgesehen.
- **Teilnehmende:** Schülerinnen, Schüler und Kursteilnehmende benötigen weder eigenes Konto noch Passwort. Sie tragen auf dem Reiter **Platz** den fünfstelligen Platz-Code ein, den die Kursleitung für das jeweilige Gerät ausgibt (ohne leicht verwechselbare Zeichen wie `0`/`O` oder `1`/`I`).

Nach der Anmeldung blendet die Plattform im Auswahlmenü links in der Kopfzeile den gewählten Kurs, den angemeldeten Platz oder bei Kursleitungen **Eigene Nutzung** ein. Über dieses Menü wechseln Kursleitungen zwischen eingerichteten Kursen und eigener Nutzung, öffnen „Mein Bereich“ oder „Bereich der Kursleitung“ und melden sich ab. Auf schmalen Bildschirmen verkürzt sich das Feld auf sein Symbol; das Menü bleibt unverändert nutzbar. Die Plattform lässt sich im eigenen Kabel- oder Funknetz einer Schule oder Hochschule vollständig ohne externes Tunnel-Konto betreiben (Standardport `17801`; für Mikrofonaufnahmen und das Kopieren in die Zwischenablage wird im Einrichtungsnetz ein lokaler HTTPS-Zugang mit dem Zertifikat der Einrichtung vorgeschaltet). Eine Anmeldung bleibt ohne Aktivität 24 Stunden bestehen, verlängert sich bei Nutzung automatisch und endet spätestens 30 Tage nach dem Anmelden.

![Anmeldeseite von ATELIER mit geöffnetem Reiter Kursleitung neben dem Reiter Platz](abbildungen/00_anmeldung.png)

**Abb. I.3 · Anmeldeseite mit getrenntem Zugang für Kursleitung und Platz:** *Öffentlich erreichbare Anmeldeansicht mit Umschaltung zwischen dem persönlichen Kontozugang unter „Kursleitung“ (E-Mail oder Benutzername und Passwort, ohne Selbstregistrierung) und der namensfreien Anmeldung über einen fünfstelligen Code auf dem Reiter „Platz“.*

#### Kurse, Plätze und Termine

Über „Bereich der Kursleitung“ legen sich die Kursübersicht und die einzelnen Kursseiten als Ebene über die geöffnete Arbeitsfläche; nach dem Schließen bleibt der vorherige Arbeitsstand erhalten. Ein Kurs wird in fünf Schritten eingerichtet:

1. In der Kursübersicht unter „Kursname“ einen Namen eintragen, die gewünschte Sicherheitsstufe wählen und den Kurs anlegen.
2. Den neuen Kurs öffnen, im Abschnitt „Plätze“ bei „Anzahl Geräte“ eine Zahl zwischen 1 und 100 eintragen und die Codes erzeugen.
3. Jeder Platz erhält eine Nummer und einen dauerhaft sichtbaren fünfstelligen Code direkt in seiner Zeile. Die Code-Liste lässt sich kopieren, ausdrucken oder im Vollbild über einen Projektor zeigen. Welche Person an welchem Gerät arbeitet, hält die Einrichtung bei Bedarf lokal fest; zu Plätzen speichert die Plattform keine Namen.
4. Einzelne Codes oder alle Codes eines Kurses lassen sich jederzeit ersetzen. Ein Gerät, das noch mit einem alten Code angemeldet ist, wird dabei abgemeldet; bereits als Favoriten gemerkte Ergebnisse (Abschnitt 4) und selbst gespeicherte Interceptions (Abschnitt 3.4) bleiben dem Platzkonto jedoch erhalten, ebenso stehen im Kurs trainierte *LoRA*-Adapter (Abschnitt 4.7) weiterhin dem gesamten Kurs bereit *(die Anordnung auf der Arbeitsfläche in Flow besteht nur für die laufende Browser-Sitzung, siehe Abschnitt 3.3)*.
5. Im Abschnitt „Termine“ werden die Unterrichtszeiten bei der Administration angefragt, entweder als Einzeltermin oder als wiederkehrende Reihe mit Startdatum, Enddatum, Uhrzeiten und Wochentagen. Alle Zeitangaben tragen die lokale Zeitzone des Browsers. Zu Beginn eines freigegebenen Termins öffnet sich der Kurs standardmäßig automatisch (Autostart). Soll der Zugang erst im Raum manuell freigegeben werden, lässt sich der Autostart vor Terminbeginn abschalten und der Kurs während des Zeitfensters über die Schaltfläche **Offener Zugang** (`Open access`) öffnen. Außerhalb freigegebener Termine bleibt die Anmeldung über Platz-Codes gesperrt.

Auf der Kursseite stehen außerdem ein derzeit noch nicht geschaltetes Kontrollkästchen für eine künftige Einsicht der Kursleitung in die Arbeiten der Plätze (bei neu angelegten Kursen vorbelegt, vor einer späteren Einführung an den Plätzen sichtbar ausgewiesen) sowie der Abschnitt „Perspektiven in diesem Kurs“ bereit. Dort legt die Kursleitung fest, welche vorgegebenen Interceptions sowie welche eigenen gespeicherten und veröffentlichten Interceptions für den Kurs sichtbar sind und in welcher Reihenfolge (`↑` / `↓`) sie stehen. Bleibt die Liste vorgegebener Einträge leer, sind alle vorgegebenen Interceptions verfügbar. Sobald mindestens eine vorgegebene Interception eingetragen ist, stehen an den Plätzen unter den Vorgaben ausschließlich die dort eingeschalteten Einträge bereit; einzelne Einträge lassen sich jederzeit ein- oder ausschalten, ohne ihren Listenplatz zu verlieren. Sind alle eingetragenen Vorgaben ausgeschaltet, erscheinen im Kurs keine vorgegebenen Interceptions. Im Abschnitt „Gefahrenzone“ kann die Kursleitung einen Kurs samt seiner Plätze und gespeicherten Werke endgültig löschen; die vorgegebenen Interceptions der Plattform bleiben davon unberührt.

![Kursverwaltung zu Medienwerkstatt Druckgrafik mit Kurseinstellungen, Terminen und Termin-Anfrageformular](abbildungen/00_kursverwaltung_termine.png)

**Abb. I.4 · Kursverwaltung: Einstellungen und Terminfreigabe:** *Oberer Abschnitt der geöffneten Kursansicht („Medienwerkstatt Druckgrafik“) mit Kursname, Sicherheitsstufe (`youth`), Terminübersicht (`FREIGEGEBEN` und `ANGEFRAGT` samt `Autostart`), Termin-Anfrageformular für Einzel- und Serientermine sowie anonymer Raumbelegungsanzeige.*

![Kursverwaltung mit drei fünfstelligen Platz-Codes, Code-Aktionsleiste und kuratierten Kurs-Perspektiven Bauhaus und Renaissance](abbildungen/00_kursverwaltung_plaetze.png)

**Abb. I.5 · Kursverwaltung: Platz-Codes und kuratierte Perspektiven:** *Unterer Abschnitt derselben Kursansicht mit Geräteanzahl, dauerhaft sichtbaren fünfstelligen Codes für `Platz 1` bis `Platz 3`, den Schaltflächen „Kopieren“, „Drucken“, „Vollbild“ und „Alle Codes ersetzen“ sowie der Auswahl und Reihenfolge freigeschalteter Perspektiven (`Bauhaus`, `Renaissance`).*

#### Sicherheitsstufen und pädagogische Begleitung

Eingaben und erzeugte Medien durchlaufen auf dem Server automatische Prüfungen auf Datenschutzverstöße, verbotene Kennzeichen und altersangemessene Inhalte. Dafür bestehen vier Sicherheitsstufen:

- **Kinder** und **Jugendliche:** In beiden Stufen greifen sämtliche Prüfungen (Inhaltsprüfung, Schutz vor personenbezogenen Daten, verbotene Symbole sowie visuelle Prüfung erzeugter Medien) mit gleicher Strenge nach jeweils altersentsprechenden Kriterien. In der Stufe Kinder sind unter anderem Horror-, Gewalt- und Nacktdarstellungen strikt ausgeschlossen; in der Stufe Jugendliche bleiben explizite Gewalt, Nacktheit, Hass, Selbstverletzung und Terrorismus gesperrt, während nicht-grafische Motive etwa aus dem Fantasy- oder Gruselbereich zulässig sind.
- **Erwachsene:** Datenschutz- und Kennzeichenprüfung bleiben aktiv; Jugendschutz und visuelle Ergebnisprüfung entfallen.
- **Forschung:** Alle Sicherheitsfilter sind abgeschaltet. Diese Stufe ist ausschließlich für autorisierte Forschungseinrichtungen vorgesehen; ungefilterte Ausgaben sind für die Arbeit mit Kindern, Jugendlichen und Kursteilnehmenden ausgeschlossen.

Auf der Kursseite wählt die Kursleitung zwischen Kinder, Jugendliche und dem von der Administration gesetzten Standard der Installation *(auf der Oberfläche „kids“, „youth“ und „admin default“)*. Beim Wechsel zu einem Kurs in der Kopfzeile wird die dort eingestellte Stufe aktiv; über eine Kurseinstellung lässt sich der Schutzrahmen stets nur enger fassen als der Standard der Installation, niemals weiter.

In den Gesprächsbereichen (Together, Ideen testen sowie im Hilfefenster, Abschnitt 4) prüft der Server jede Eingabe auf personenbezogene Angaben und verbotene Kennzeichen; die Antworten des Sprachmodells unterliegen vorrangigen Sicherheitsanweisungen für die jeweilige Stufe, werden aber nicht separat nachgefiltert. Sobald aus diesen Bereichen ein Bild-, Klang- oder Videoprompt an ein generatives Modell übergeben wird, greift die vollständige Sicherheitsprüfung. Auch **Canvas Workflow** ist auf allen Sicherheitsstufen verfügbar; alle Textfelder der Bausteine, hochgeladene Bilder und erzeugte Ausgaben durchlaufen die automatische Serverprüfung der aktiven Sicherheitsstufe. Da dort in einzelnen Bausteinen externe Sprachmodell-Schnittstellen gewählt werden können, bleibt der Verzicht auf personenbezogene Eingaben in der Verantwortung der Nutzenden.

Technische Filter ersetzen nicht die pädagogische Aufsicht. Bei sprachmodellgestützten Prüfungen können im Einzelfall unerwartete Inhalte durchrutschen oder unbedenkliche Eingaben gesperrt werden. Die Begleitung vor Ort, eine passende Stufenwahl und das eigene Erproben geplanter Vorhaben vorab bleiben stets Aufgabe der Kursleitung.

#### Datenaufbewahrung und KI-Kennzeichnung

Die Administration legt in den allgemeinen Einstellungen der Installation fest, ob Lauf- und Forschungsdaten höchstens 24 Stunden aufbewahrt oder bis zur manuellen Löschung gespeichert werden *(voreingestellt: dauerhaft bis zur manuellen Löschung)*. Bei der Einstellung auf höchstens 24 Stunden löscht der Server neue Läufe, Dialoge, hochgeladene Dateien und Dokumentzusammenfassungen spätestens nach einem Tag automatisch; Ergebnisse, die als Favoriten gemerkt wurden, bleiben davon ausgenommen. Unabhängig von dieser Einstellung werden abgeschlossene Rechenläufe und zwischengespeicherte Dateien unmittelbar nach der Übernahme vom Rechenserver gelöscht. Welche Aufbewahrungsdauer auf der jeweiligen Installation gilt, ist jederzeit auf der Datenschutzseite ausgewiesen.

Erzeugte Bilder, Klänge, Videos, 3D-Objekte, SVG-Grafiken und erzeugter Code (*p5.js* und *Tone.js*) versieht der Server in der Grundeinstellung durch maschinenlesbare Metadaten oder eine Kommentarzeile in der Datei mit einer KI-Herkunftskennzeichnung; sichtbare Wasserzeichen im Bild sind standardmäßig nicht aktiv. Kann ein Dateiformat keine eigenen Metadaten aufnehmen, erhält der Dateiname den Zusatz `_ai_generated`. Reine Prosatexte tragen keine Datei-Kennzeichnung. Auf der Rückseite erzeugter Medienelemente (Bild, Klang, Video, 3D) lässt sich die aus der Datei gelesene Kennzeichnung jederzeit prüfen.

### 4. Übergreifende Funktionen

Am rechten Rand der Kopfzeile liegen die bereichsübergreifenden Werkzeuge und Statusanzeigen:

- **Dokumentation:** Zugang zur kompakten In-App-Übersicht über Grundsätze, Kursbetrieb und alle fünf Arbeitsbereiche.
- **Einstellungen** *(Zahnradsymbol)*: Konfigurationsbereich für die Administration. Für angemeldete Administrationskonten stehen dort am Ende der Reiterleiste auch **Terminplanung** (`Scheduling`) und **Mitgliederverwaltung** (`Member management`); ein roter Zähler am Zahnrad zeigt an, wie viele Terminanfragen warten. In sämtlichen Sprachmodell-Auswahllisten stehen lokal betriebene Modelle oben, während externe Anbieter nach Modellfamilien geordnet sind und innerhalb jeder Familie aufsteigend von der kleinsten zur leistungsstärksten Stufe führen (etwa bei *Gemini 4* von *Hydrogen* über *Neon* zu *Argon* und *Carbon*, bei *Claude* von *Haiku* über *Sonnet* zu *Opus*).
- **Sprachauswahl:** Umschalter der Oberfläche zwischen elf Sprachen (Arabisch, Bulgarisch, Deutsch, Englisch, Spanisch, Französisch, Hebräisch, Koreanisch, Türkisch, Ukrainisch und Traditionelles Chinesisch).
- **Sprachausgabe:** Ein- und Ausschalter für das automatische Vorlesen von Hilfetexten und Gesprächsantworten.
- **Rechtliches (§):** Direktzugang zu Impressum und Datenschutzerklärung.
- **Hintergrundton:** Anpassung von Helligkeit und Farbtemperatur der dunklen Oberfläche an die Lichtverhältnisse im Raum (von tiefem Schwarz bis zu helleren neutralen, kühlen oder warmen Abstufungen).
- **Statusanzeigen:** Am äußersten rechten Rand stehen bei ausreichender Bildschirmbreite Angaben zur Position in der gemeinsamen Rechenwarteschlange, zur geschätzten Wartezeit, zur gemessenen Leistungsaufnahme lokal betriebener Modelle samt geschätztem CO₂-Wert, zum Datenschutzstatus und zur aktiven Sicherheitsstufe. Pro angemeldetem Platz oder Konto lässt der Server bis zu fünf gleichzeitige Läufe zu (ein begonnener Lauf läuft beim Seitenwechsel im Hintergrund weiter); da sich alle Geräte einer Installation die Rechenwarteschlange teilen, lässt sich daran der Zeitbedarf im Raum abschätzen.

![Zweiteilige Nahaufnahme der Kopfzeile mit geöffnetem Kontomenü oben sowie sechs Werkzeugsymbolen und sechsteiligem Statusfeld unten](abbildungen/00_detail_kopfleiste.png)

**Abb. I.6 · Detail · Kontomenü links sowie Werkzeuge und Statusfeld rechts in der Kopfzeile:** *Zweiteilige Nahaufnahme der durchgehenden Kopfzeile: oben das geöffnete Kontomenü unter „Eigene Nutzung“ mit direktem Wechsel zwischen eingerichteten Kursen („Medienwerkstatt Druckgrafik“, „Werkstatt Bild & Klang“), „Mein Bereich“ und „Bereich der Kursleitung“ sowie „Abmelden“; darunter rechts in der Kopfzeile die sechs übergreifenden Werkzeuge (Dokumentation, Einstellungen, Sprachwahl, Sprachausgabe, Rechtliches §, Hintergrundton) und das sechsteilige Statusfeld zu Warteschlange, Wartezeit, Leistungsaufnahme, CO₂-Schätzung, Datenschutz und Sicherheitsstufe.*

Über **Hilfe** *(Maskensymbol)* ist ein Gesprächsfenster mit einer kurzen Einordnung der aktuellen Seite und einem Fragefeld erreichbar. Beim ersten Besuch einer Seite mit eigener Beschreibung klappt dieses Fenster automatisch auf, ohne den Schreibfokus von der Arbeitsfläche abzuziehen. Im Gespräch beantwortet das Sprachmodell Fragen auf Basis der aktuellen Arbeitsseite und bis zu 6.000 Zeichen des zuletzt ausgeführten Prompts; ergänzend greift es auf ein integriertes Forschungsregal mit 40 wissenschaftlichen Aufsätzen und elf UNESCO-Referenzdokumenten zu (dieses Forschungsregal ist über Hilfe und Together abrufbar). Tippt jemand versehentlich einen Gestaltungs-Prompt oder eine Arbeitsaufgabe in das Hilfefeld, verweist das Sprachmodell in zwei bis drei Sätzen auf das passende Eingabefeld der jeweiligen Seite; auf **Ideen testen** bleibt der Hilfeverlauf zudem flüchtig und wird beim Neuladen nicht gespeichert. Werden persönliche Probleme zur Sprache gebracht, verweist das Sprachmodell an die Kursleitung und führt das Gespräch auf die fachliche Arbeit zurück.

Eine durchgehende **Favoritenleiste** am unteren Bildschirmrand dient zugleich als persönlicher Zwischenspeicher und als geteiltes Kursarchiv für ausgewählte Ergebnisse. Dort erscheinen stets die Einträge des in der Kopfzeile gewählten Kurses oder der eigenen Nutzung. Das **Stern-Symbol** (*Merken*) sichert ein Ergebnis zunächst ausschließlich für den eigenen Platz oder das eigene Konto unter **Meine**, ohne es im Kurs zu veröffentlichen; erst über die Schaltfläche **Im Kurs teilen** (neben dem Stern sowie direkt auf den eigenen Kacheln der Favoritenleiste) erscheint ein gemerktes Werk auch unter **Alle** für die Kursleitung und alle Plätze des Kurses und lässt sich auf dieselbe Weise wieder aus der Kursfreigabe zurücknehmen. Favoriten bleiben auch über mehrere Wochen und nach einem Code-Wechsel erhalten; 3D-Objekte sind vom Favorisieren ausgenommen. Aus der Favoritenleiste lassen sich gemerkte Elemente bereichsübergreifend direkt auf die Arbeitsflächen von Flow und Together ziehen, und in Canvas Workflow lassen sich benannte Abläufe als Ganzes merken sowie gezielt im Kurs teilen.

![Zweiteilige Nahaufnahme des geöffneten Hilfefensters mit blauem Maskensymbol oben sowie der aufgeklappten Favoritenleiste mit drei gesicherten Bildkacheln unten](abbildungen/00_detail_hilfe_favoriten.png)

**Abb. I.7 · Detail · Hilfefenster und befüllte Favoritenleiste:** *Bereichsübergreifende Begleitwerkzeuge: oben das über das blaue Maskensymbol geöffnete Hilfefenster mit seitenbezogener Einführung und Rückfragefeld; unten die am Bildschirmrand aufgeklappte Favoritenleiste mit Zähler („3“), Umschalter zwischen „Meine“ und „Alle“ sowie drei gesicherten Bildarbeiten samt Teilen-Status und Entfernen-Schaltfläche.*

---

## Kapitel 1 · Together

### 1.1 Aufgaben und Einsatzfelder

Together ist der Gesprächs- und Planungsraum der Plattform für gemeinsame Arbeit in Gruppen sowie für die Vorbereitung durch Lehrende und Vermittelnde. Den Raum bildet kein durchlaufendes Chat-Protokoll, sondern ein dreispaltiger Arbeitstisch ohne Redundanz: In der Mittelsäule stehen oben in kompakter Zeigegröße das selbst eingebrachte Material sowie primäre Arbeitsentwürfe (Plankarten mit allen Phasenköpfen auf einen Blick, per Klick als Volltext-Leseblatt in die Hand nehmbar, Apparat-Läufe und erzeugte Medien) und darunter das mittige rahmenlose Ein-Zug-Leseblatt über der fest verankerten Schreibzeile; links bewahrt das einklappbare **Eigenes Regal** aktiv festgehaltene Stücke als verkleinerte, drehbare Karten-Entitäten auf; rechts legt das einklappbare **Agent-Regal · Verlauf** herangezogene Literatur und Lehrszenarien sofort sowie nicht übernommene Entwürfe ab dem Folgezug mehrzeilig lesbar, aufklappbar und nach Typ geordnet ab.

In Together lassen sich drei Phasen ohne Moduswechsel durchlaufen: die **Vorbereitung und Planung** einer Unterrichtseinheit oder Werkstatt durch Lehrende und Vermittelnde, die **Begleitung während der praktischen Arbeit** im Raum sowie die **Nachbesprechung**, in der eine Gruppe eigene Arbeiten und Modellausgaben auswertet. Die Gesprächsrolle richtet sich automatisch nach dem Sitzungskontext und dem gewählten Kursprofil: Ohne aktiven Kurs unterstützt das Sprachmodell die Planung; innerhalb eines laufenden Kurses gibt es im Werkstattprofil knappe Impulse für den gemeinsamen Arbeitsprozess, während das optionale Kursprofil **Lehr-Forschung** (fest für den gesamten Kurs oder auf Together über das Zahnradmenü umschaltbar) die methodische und theoretische Prüfung eigener Artefakte im Umfang von ein bis drei Absätzen samt eigenem Kartentyp **Forschungsentwurf** ermöglicht. Zielsetzung, Ausformulierung und Urteil bleiben stets bei den Beteiligten.

> **Grundsatz:** In Together bleibt die künstlerische und pädagogische Regie bei den Beteiligten. Auf Anfrage legt die Plattform Arbeitspläne, Bildbeschreibungen, Quellenbelege oder kompakte Versuchsaufbauten auf die Mittelfläche; Gesprächsführung und Auswahl darüber, was im eigenen Regal Bestand hat, bleiben im Raum.

Damit verbindet Together zwei Ebenen: Vorhaben lassen sich anhand der eingebrachten Materialien auf einem aufgeräumten Tisch entwerfen, strukturieren und dokumentieren; zugleich lässt sich an jedem Vorschlag prüfen, welche Schritte fachlich und künstlerisch tragen, wo das Sprachmodell Vorannahmen fortschreibt und an welchem Punkt die Weiterarbeit ohne generative Modelle schlüssiger ist.

Im **schulischen Unterricht** eignet sich Together für den Kunst- und Medienunterricht ebenso wie für fächerübergreifende Projektphasen, in denen Gruppen eigene Zeichnungen, Fotografien oder Fragestellungen einbringen und einen gemeinsamen Arbeitsplan abstimmen. In der **außerschulischen Bildungsarbeit** begleitet die Fläche Vorhaben von der ersten Ideensammlung über Zwischensicherungen bis zur abschließenden Werkbesprechung. In der **Lehrkräftefortbildung** dient sie als kritischer Planungstisch, an dem vorgeschlagene Sequenzen gegen eigene Praxis und fachdidaktische Maßstäbe gegengelesen werden.

---

### 1.2 Oberfläche im Überblick

Nach dem Wechsel auf **Together** über das Gruppen-Symbol in der Kopfzeile gliedert sich der Raum in drei Spalten:

- **Linke Spalte (Eigenes Regal, einklappbar):** Hier liegen ausschließlich Gegenstände, die Beteiligte bewusst für ihre Arbeit festgehalten haben, etwa über den Pfeil `←` in einer Kartenleiste oder im rechten Regal, über **Antwort → Notiz**, über **Plan → Notiz** oder per Ziehen; beim Ziehen schwebt eine Vorschaukarte frei über die Spaltenfuge in die obere gestrichelte Zielmulde (**Ins eigene Regal übernehmen**). Jedes übernommene Stück bleibt im eigenen Regal eine aktive, verkleinerte Karte, lässt sich durch langes Halten auf die Rückseite mit Herkunft und Vollbeleg drehen, per Klick in der Mitte vollständig im Karten-Fokus lesen und über `→` oder per Ziehen jederzeit wieder auf die Mittelbühne legen. Über das Spaltensymbol oben rechts im Regal klappt die Spalte auf eine schmale Leiste zusammen.
- **Mittelsäule oben (Kompakte Zeigebühne und Karten-Fokus):** Auf der kompakten Zeigebühne ohne verdeckten Außenraum stehen eigene Materialien neben primären Arbeitsentwürfen des aktuellen Zugs (Plankarten mit Titel, Zweckzeile und allen Phasenköpfen im direkten Blick, Apparat-Läufe und erzeugte Medien); ein Klick auf eine Karte auf der Bühne oder in einem der beiden Regale öffnet sie in voller Breite über der aktiven Schreibzeile im Karten-Fokus, mit vollständiger Bibliotheks-Zusammenfassung (Profil, Abschnitte und Glossar) beziehungsweise übersichtlich gegliederten Planphasen (`×`, `Esc` oder Klick daneben schließt den Fokus, ohne den Ablageort zu verändern). Ist die Bühne leer, stehen Plus und Zahnrad rahmenlos in den oberen Ecken; verworfene Lektüren erscheinen nirgends.
- **Mittelsäule unten (Rahmenloses 68ch-Ein-Zug-Leseblatt und feste Schreibzeile):** Unterhalb der Bühne bildet der aktuelle Zug ein mittiges rahmenloses Leseblatt in fester Buchbreite (`68ch`): Oben im Blattkopf stehen ohne Etikett die eigenen gesendeten Worte in der warmen Farbe der Schreibmarke (bis drei Zeilen sichtbar, per Klick aufklappbar) mit **Antwort → Notiz** und dem **Lautsprecher-Symbol** rechts; darunter folgen linksbündig die Antwortabsätze, die bei Überlänge sanft mit Kanten-Ausblendung und Stimmführung gleiten. Fest am Fuß verankert bleibt die offene Schreibzeile: Tastatureingaben landen direkt darin, die **Eingabetaste** sendet ab; mit **Sprachausgabe** erscheinen und gleiten die Sätze synchron zum Vorlesen bis zum nächsten Zug.
- **Rechte Spalte (Agent-Regal · Verlauf, einklappbar):** Herangezogene Literatur und Lehrszenarien legt die Plattform sofort im laufenden Zug mehrzeilig lesbar mit Zugnummer (`#1`, `#2`) und Quellenzeile unter *Literatur & Szenarien* ab; ein Klick auf einen Eintrag öffnet die ungekürzte Bibliotheks-Zusammenfassung beziehungsweise das vollständige Lehrszenario direkt im Karten-Fokus der Mittelsäule. Nicht ins eigene Regal übernommene Bühnen-Entwürfe räumt die Plattform mit Beginn des nächsten Zugs ebenfalls nach rechts in die Rubriken *Pläne*, *Workflows* und *Artefakte*; ebenso legt das Schließen (`×`) einer Agenten-Karte auf der Mittelbühne den Eintrag an seinen ursprünglichen Zug-Platz im rechten Regal zurück. Ziehen Beteiligte einen Eintrag (oder wählen in der Leiste der fokussierten Karte `→` **Auf den Tisch legen**) auf die Mittelbühne, berücksichtigt das Sprachmodell diese Rückholung im nächsten Gesprächszug; ein Übernehmen über `←` oder per Ziehen in das linke **Eigenes Regal** dient allein der persönlichen Ablage.
- **Grünes Plus-Symbol und Einstellungen am oberen Bühnenrand:** Links oben auf der Bühne öffnet das grüne Plus-Symbol (*Etwas einbringen*) zwei Wege: **Hochladen** hängt ein geprüftes Bild als Vorschaubild an die nächste Nachricht an, **Text** legt eine direkt beschreibbare Notizkarte auf die Mittelbühne. Rechts oben öffnet das Zahnrad **Einstellungen der Fläche** die Zeile des aktiven Modells samt Modell-Steckbrief sowie die Steuerung des *Werkstattjournals* (*Journal pausieren* / *Journal fortsetzen*), **Fläche leeren** und **Neuer Dialog**. Am unteren Fensterrand liegt die Favoritenleiste (*Meine* / *Alle*) mit der rechtsbündigen Verbindungs- und Schrittanzeige für laufende Modellanfragen, oben rechts das Maskensymbol der **Hilfe**.

![Zweiteilige Nahaufnahme des grünen Plus-Bogens mit Hochladen und Text links sowie des geöffneten Zahnrad-Menüs mit Modellanzeige und Journal-Schaltflächen rechts](abbildungen/02_detail_together_plus.png)

**Abb. 1.1 · Detail · Grüner Plus-Bogen und Zahnrad-Menü in Together:** *Zweiteilige Nahaufnahme der Bühnensteuerung in Together: links der geöffnete grüne Plus-Bogen mit den beiden Optionen „Hochladen“ (Bildanhang zum nächsten Zug) und „Text“ (direkt beschreibbare Notizkarte); rechts das über das Zahnrad oben rechts geöffnete Menü mit aktivem Modell, Werkstattjournal-Status sowie den Schaltflächen „Journal pausieren“, „Fläche leeren“ und „Neuer Dialog“.*

![Dreispaltige Together-Arbeitsfläche mit Eigenem Regal links, zwei Dokumentkarten über der zweispaltigen Dialogzone in der Mitte und Agent-Regal rechts](abbildungen/02_together_arbeitsflaeche.png)

**Abb. 1.2 · Dreispaltige Arbeitsfläche in Together:** *Links das „Eigene Regal“ mit einer gesicherten eigenen Notiz; in der Mitte oben die Arbeitsbühne mit zwei herangezogenen Literaturkarten aus dem integrierten Literaturbestand und darunter die zweispaltige offene Dialogzone („Eigener Beitrag“ links, „Together“ rechts samt Schaltfläche „Antwort → Notiz“); rechts „Agent-Regal · Verlauf“ mit abgelegter Planungsnotiz und der Schaltfläche „Auf den Tisch legen“.*

---

### 1.3 Elemente des Arbeitstisches, Regale und Werkstattjournal

In der unteren Sprechzone der Mittelsäule steht immer ausschließlich der eine aktuelle Wortwechsel; frühere Gesprächszüge weichen beim nächsten Beitrag aus der Sprechzone, bleiben aber im Sitzungsspeicher des Servers erhalten. Auf dem oberen Objektfeld und im linken **Eigenes Regal** kommen sechs Kartenarten zum Einsatz, die sich alle durch langes Halten (`450 ms`) auf ihre Rückseite mit Herkunft und Belegangaben wenden lassen:

1. **Ablaufpläne (Plankarten):** Schlägt das Sprachmodell auf Wunsch einen gegliederten Arbeits- oder Unterrichtsplan vor, zeigt die Plattform ihn in kompakter Zeigegröße mit Titel, Zweckzeile und allen Phasenköpfen auf der Mittelbühne; ein Klick öffnet den vollständigen Plan über der aktiven Schreibzeile (`Esc` oder Klick daneben legt zurück). Über **Plan kopieren** gelangt der Plan in die Zwischenablage, über `←` oder Ziehen in die Zielmulde als drehbare Karte ins linke **Eigenes Regal**, über **Plan → Notiz** dort als Textnotiz, und `×` legt die Karte unter *Pläne* ins rechte **Agent-Regal · Verlauf** zurück, wohin sie ohne Übernahme auch beim nächsten Zug wechselt.
2. **Notizen:** Über das grüne Plus-Symbol (**Text**) oder durch Ablegen einer Textdatei legen Beteiligte eigene Notizkarten auf die Mittelfläche, die dort direkt beschreibbar bleiben und mit jedem Zug in den Gesprächskontext eingehen, solange sie auf der Mittelfläche liegen. Über **Antwort → Notiz** oder **Plan → Notiz** festgehaltene Antworten landen direkt im linken **Eigenes Regal** und lassen sich über `–` / `+` falten sowie jederzeit auf den Tisch ziehen.
3. **Literatur, Lehrszenarien und Belegkarten (`Dokument`, `Seite`, `Lehrszenario`, `Notiz` und `Apparat`):** Stützt sich die aktuelle Antwort konkret auf einen Fachtext aus dem Forschungsregal, auf ein Lehrszenario oder auf eine kuratierte Seite, legt die Plattform pro herangezogenem Werk genau einen mehrzeiligen Eintrag mit Zugnummer, Autor·innen und Jahr direkt im rechten **Agent-Regal · Verlauf** unter *Literatur & Szenarien* ab. Ein Klick öffnet die vollständige Bibliotheks-Zusammenfassung (Profil, Abschnitte und Glossar) beziehungsweise das vollständige Lehrszenario samt Quellenangabe im Karten-Fokus der Mittelsäule; weicht die Sprache einer Karte von der eingestellten Plattformsprache ab, bietet die Kopfleiste eine Gefälligkeitsübersetzung in die aktive Plattformsprache an (bei Bibliotheksdokumenten und Lehrszenarien dauerhaft in der Bibliothek gespeichert, jederzeit auf **Original anzeigen** umschaltbar); über `←` oder per Ziehen sichern Beteiligte relevante Quellen als drehbare `FlowCard` ins linke **Eigenes Regal**, über `→` **Auf den Tisch legen** oder per Ziehen holen sie eine Quelle als Belegkarte auf die Mittelbühne.
4. **Erzeugte und mitgebrachte Medien:** Vom eigenen Gerät oder aus der Favoritenleiste auf die Mittelfläche gezogene Bilder, Klänge und Videos bleiben als eigenes Tischmaterial stehen, bis Beteiligte sie über `←` ins **Eigenes Regal** legen oder schließen. Vom Sprachmodell erzeugte Medienvorschläge folgen der Zug-Ordnung (über `←` ins eigene Regal oder im Folgezug unter *Artefakte* ins Agent-Regal); ein Klick öffnet das Vollbild samt Rückseite (**Merken**, **Im Kurs teilen**, **Herunterladen**, **Bildanalyse**).
5. **Kompositionen (`Bild+Klang` und `Video+Klang`):** Auf Anfrage koppelt der Server ein vorhandenes Bild oder Video und einen Klang zu einer abspielbaren Datei mit Quellenausweis auf der Rückseite.
6. **Apparat-Läufe:** Auf Anfrage führt der Server einen kompakten mehrstufigen Canvas-Ablauf aus und legt das Ergebnis auf die Mittelfläche (beim nächsten Zug ohne Übernahme unter *Workflows* im **Agent-Regal · Verlauf**).

#### Steuerung des Werkstattjournals

Für jede Sitzung führt der Server standardmäßig im Hintergrund ein **Werkstattjournal** mit. Darin hält das System erarbeitete Ziele, Arbeitsschritte, Verabredungen und Ergebnisse sachbezogen ohne Personenbezug fest. Beim erneuten Öffnen der Seite stellt die Plattform sowohl die Verteilung der Elemente auf beide Regale und die Mittelfläche als auch den letzten Stand des Journals wieder her. Über das Zahnrad **Einstellungen der Fläche** stehen neben der Anzeige des aktiven Modells drei getrennte Eingriffe bereit:

- **Journal pausieren / Journal fortsetzen:** Hierüber unterbrechen oder setzen Gruppen die laufende Aufzeichnung neuer Einträge fort, ohne vorhandene Elemente anzutasten.
- **Fläche leeren:** Nach einer Bestätigung räumt die Plattform sämtliche sichtbaren Elemente aus beiden Regalen und von der Mittelfläche; **der bisherige Gesprächszusammenhang und das Werkstattjournal bleiben vollständig erhalten.**
- **Neuer Dialog:** Nach einer Rückfrage beendet der Server das bisherige Gespräch und löscht das zugehörige Werkstattjournal samt aller gemerkten Arbeitseinträge endgültig. Bereits in der Favoritenleiste gesicherte Favoriten und erzeugte Mediendateien bleiben davon unberührt.

![Dreispaltige Together-Ansicht im zweiten Zug mit Raumnotiz und Dokument im Eigenen Regal links, Plan-Entwurf und geöffnetem Zahnrad-Menü in der Mitte sowie geordnetem Agent-Regal rechts](abbildungen/02_together_elemente_journal.png)

**Abb. 1.3 · Übergang in Zug 2, Plankarte und Einstellungsmenü:** *Dreispaltige Ansicht im zweiten Gesprächszug: links im „Eigenen Regal“ liegen die bewusst übernommene Raumnotiz und die gesicherte Literaturkarte aus dem integrierten Literaturbestand; in der Mitte stehen der aktuelle „Plan-Entwurf“ mit den Schaltflächen „Plan kopieren“ und „Plan → Notiz“, das geöffnete Zahnrad-Menü sowie der zweispaltige Gesprächszug; rechts im „Agent-Regal · Verlauf“ sind herangezogene Literatur (2) und der frühere Plan (1) nach Typen geordnet.*

---

### 1.4 Hinweise für den ersten Einsatz

- **Zurückhaltung beim ersten Satz:** Eine allgemein gehaltene Begrüßung ohne Angaben zu Vorhaben, Zeitrahmen oder vorhandenem Material beantwortet das Sprachmodell meist mit einer kurzen Rückfrage; offene didaktische Begriffsfragen erhalten einen offenen Klärungsimpuls ohne ungefragtes Unterrichtsrezept. Sobald benannt wird, was im Raum bereitliegt oder wann ein konkreter Plan gewünscht ist, legt die Plattform passende Quellen und Plankarten auf die Mittelfläche.
- **Bewusstes Festhalten vor dem nächsten Zug:** Nicht übernommene Agenten-Karten räumt die Plattform beim nächsten eigenen Beitrag automatisch von der Mittelfläche in das rechte **Agent-Regal · Verlauf**, während die Antwort der unteren Sprechzone dem neuen Zug weicht. Was als volle, drehbare Karte im Blick bleiben soll, sichern Beteiligte über `←` in der Kartenleiste oder über **Antwort → Notiz** in das linke **Eigenes Regal**; alles Übrige bleibt rechts nach Typ geordnet griffbereit.
- **Unterschied zwischen Tisch-Rückholung und Regalsammlung:** Nur Gegenstände, die aus dem rechten **Agent-Regal · Verlauf** auf die **Mittelfläche** zurückgeholt werden, gehen im nächsten Zug wieder als aktiver Gesprächsbezug an das Sprachmodell. Wer einen Eintrag direkt in das linke **Eigenes Regal** übernimmt, legt ihn ruhig für sich ab, ohne das laufende Gespräch umzulenken.
- **Stille Bildprüfung und Lautstärke im Raum:** Angehängte oder abgelegte Bilder prüft und liest zunächst ein lokales Bild-Sprach-Modell ohne Prozentbalken. Arbeiten mehrere Gruppen im selben Raum, lässt sich die **Sprachausgabe in der Kopfzeile** ausschalten; die linksbündige Antwort im Leseblatt steht dann ohne Zeitdruck vollständig lesbar über der Schreibzeile.
- **Trennung beim Aufräumen:** Um lediglich Regale und Mittelfläche zu leeren, dient **Fläche leeren**. Über **Neuer Dialog** löscht der Server Gespräch und Journal unwiderruflich; diese Option gehört an den Abschluss eines Projekts oder an einen Gruppenwechsel am Gerät.

---

### 1.5 Unterrichtsbeispiele

#### Beispiel 1 · Gemeinsame Werkstattplanung mit vorhandenem Material

*Rahmen: Außerschulische Medienwerkstatt oder Projektvormittag · 2 Stunden*

Eine Gruppe beginnt ohne festgelegtes Thema. Gemeinsam halten die Beteiligten an einem großen Bildschirm fest, welche Geräte, Instrumente oder analogen Materialien im Raum liegen, welche Interessen sie einbringen und wie viel Zeit zur Verfügung steht. Daraufhin legt die Plattform eine Plankarte mit aufeinander aufbauenden Stationen und Verweisen auf passende Arbeitsbereiche auf die Fläche, während der begleitende Satz vorgelesen wird. Die Gruppe geht die Plankarte Schritt für Schritt durch, streicht oder ändert unpassende Vorschläge und übernimmt die abgestimmte Fassung über **Plan kopieren** in ein gemeinsames Arbeitsdokument. Nach der praktischen Phase kehrt die Gruppe zu Together zurück, zieht zwei ausgewählte Favoriten aus der unteren Leiste auf die Fläche und gleicht ab, wo der tatsächliche Arbeitsgang vom Entwurf abgewichen ist. Im Abgleich mit der ursprünglichen Plankarte rekonstruiert die Gruppe ihre eigenen Entscheidungen, produktiven Umwege und verworfenen Schritte.

*Ablauf:* 15 Minuten Ausgangslage eingeben, Plan prüfen und abändern · 85 Minuten Arbeit in den gewählten Bereichen der Plattform · 20 Minuten Rückkehr auf Together, Abgleich von Plan und tatsächlichem Verlauf.

*Fachbezug:* Projektplanung, kollektive Arbeitsorganisation, Kritik maschineller Strukturvorschläge.

#### Beispiel 2 · Eigene Zeichnung und maschinelle Bildbeschreibung

*Rahmen: Schule · Kunstunterricht · 45 bis 90 Minuten*

Zweierteams zeichnen auf Papier einen realen oder vorgestellten Ort (etwa einen Hof, ein Treppenhaus oder einen Innenraum) und fügen wahlweise ein kurzes handschriftliches Wort hinzu. Anschließend fotografieren sie ihre Zeichnung mit dem Tablet, bringen das Bild über das grüne Plus-Symbol oder durch Ziehen auf die Arbeitsfläche ein und fragen in Together ab, was auf dem Blatt zu sehen ist. Das lokale Bild-Sprach-Modell gibt daraufhin eine wörtliche Aufzählung einzelner Linien, Formen und Beschriftungen aus. Die Teams sichern die Beschreibung über **Antwort → Notiz** auf der Fläche und sortieren die Aussagen daneben in drei Spalten auf Papier: zutreffend benannt, übersehen, hinzugedeutet. Im Anschluss zeichnen sie eine gezielt abgewandelte zweite Fassung, um zu prüfen, ab welcher grafischen Setzung die Einordnung umschlägt. Im Vergleich zwischen eigener Zeichnung und ausgegebener Inventarliste bestimmen die Teams, wo das Bild-Sprach-Modell isolierte Einzelformen aufzählt und wo es räumliche Bezüge, Strichführung oder Mehrdeutigkeiten auslässt.

*Ablauf:* 15 Minuten zeichnen · 10 Minuten fotografieren, einbringen und Beschreibung abrufen · 20 Minuten Abgleich zwischen Zeichnung und ausgegebener Beschreibung (45 Minuten) · bei einer Doppelstunde zusätzlich 45 Minuten zweite Zeichnung, erneuter Durchlauf und Auswertung.

*Fachbezug:* Bildbeschreibung, Wahrnehmung und sprachliches Benennen, Differenz menschlicher und algorithmischer Bildlesarten.

#### Beispiel 3 · Planungsgespräch in der Lehrkräftefortbildung

*Rahmen: Lehrkräftefortbildung oder Fachkonferenz · 60 Minuten*

Lehrkräfte arbeiten zu zweit an einem Gerät ohne aktiven Kurs (Planungsmodus). Sie umreißen Fach, Zeitbudget, eine konkrete künstlerische oder medienbezogene Fragestellung sowie die Bedingungen vor Ort. Den vorgeschlagenen Ablaufplan übertragen sie über **Plan kopieren** und prüfen ihn gegen ihre eigene künstlerische und fachdidaktische Praxis: Welche Übergänge tragen zeitlich und sachlich, welche genannten Bereiche kennen sie aus eigener Erprobung, und wo setzt der Entwurf falsche Prioritäten oder schematische Abläufe an? Im Plenum stellen die Tandems ihre eigenen Eingriffe und Streichungen samt Begründung zur Diskussion. Zum Gegenstand der Auswertung wird damit nicht die Tauglichkeit einer fertigen Vorlage, sondern das fachdidaktische und ästhetische Urteil gegenüber automatisierten Planungsroutinen.

*Ablauf:* 15 Minuten Planungsdialog und Kopieren · 20 Minuten kollegiale Prüfung und Umarbeitung · 25 Minuten Diskussion der Eingriffe im Plenum.

*Fachbezug:* Unterrichts- und Werkstattplanung, fachdidaktische Urteilskraft, kritische Prüfung generativer Planungsvorschläge.

---

### 1.6 Ästhetische Bildung und Bezugsrahmen

In Together wird verhandelbar, welche Rolle ein sprachliches KI-System in einem gemeinsamen künstlerisch-pädagogischen Arbeitsprozess einnehmen soll und wann es zurücktritt. Indem Gruppen vorgeschlagene Pläne umschreiben, automatische Bildbeschreibungen an der eigenen Zeichnung auf ausgelassene und frei hinzugedeutete Elemente gegenlesen (vgl. Rohrbach et al., 2018) und entscheiden, welche Notizen auf der Arbeitsfläche Bestand haben, behaupten sie die Regie über den Stellenwert maschineller Beiträge. Empirische Studien aus Werkstätten zur generativen Bildproduktion unterstreichen, dass kritische Einsicht in algorithmische Prägungen auf gemeinsamer Planung, praktischer Erprobung und kollektiver Auswertung beruht (Vartiainen et al., 2025).

<!-- ailit-box -->
> *[AI-Literacy](https://doi.org/10.1787/65cd27d4-en):* *Engage* 3, *Manage* 1, 3, 4.
<!-- /ailit-box -->

### 1.7 Weiterführende Literatur

- **Rohrbach, A., Hendricks, L. A., Burns, K., Darrell, T., & Saenko, K. (2018).** Object Hallucination in Image Captioning. *Proceedings of EMNLP 2018*, 4035–4045. https://arxiv.org/abs/1809.02156  
  Grundlagenstudie zu frei hinzugedeuteten Gegenständen (*Object Hallucination*) in automatischen Bildbeschreibungen (Hintergrund zum Gegenlesen eigener Zeichnungen in Together).
- **Vartiainen, H., Kahila, J., Tedre, M., López-Pernas, S., & Pope, N. (2025).** Enhancing children's understanding of algorithmic biases in and with text-to-image generative AI. *New Media & Society*, 27(9), 5342–5368. https://doi.org/10.1177/14614448241252820  
  Empirische Unterrichts- und Workshop-Studie dazu, wie gemeinsame Projektplanung, eigene Erprobung und kollektive Auswertung das Verständnis datenbedingter Verzerrungen generativer Bildmodelle fördern (im Forschungsregal der Plattform).

---

## Kapitel 2 · Ideen testen

### 2.1 Aufgaben und Einsatzfelder

**Ideen testen** ist ein reduzierter Dialograum zur Konfrontation und Schärfung künstlerischer, gestalterischer oder theoretischer Vorhaben. Das Sprachmodell antwortet hier unter einer Systemanweisung, die gefällige Bestätigung, pauschales Lob und bloße Auftragsausführung unterbindet: Auf einen eingebrachten Gedanken folgen sachliche Gegenfragen, Einwände und Verweise auf Kunst-, Film- oder Mediengeschichte, und auf den ersten Beitrag hin startet grundsätzlich noch keine Medienerzeugung. Wer einen Entwurf oder eine These einbringt, präzisiert und begründet das Vorhaben an konkreten Beobachtungen.

> **Grundsatz:** Auf Ideen testen antwortet das Sprachmodell unter einer Systemanweisung mit Rückfragen, Einwänden und Gegenbeispielen. An diesem Widerspruch klären Beteiligte ihre eigenen Setzungen, prüfen Gründe und entscheiden bewusst, welche Einwände sie aufgreifen und welche sie verwerfen.

In der Auseinandersetzung mit Gegenargumenten präzisieren Beteiligte ihr Vorhaben begrifflich und ästhetisch; zugleich wird direkt am Gesprächsverlauf überprüfbar, wie stark der vorangestellte System-Prompt Tonfall, Nachgiebigkeit und Antwortverhalten eines Sprachmodells steuert.

Im **schulischen Unterricht** eignet sich Ideen testen für den Kunst-, Sprach-, Ethik- und Medienunterricht, etwa zur Zuspitzung von Werkideen, zur Auseinandersetzung über Autorschaft und Kunstbegriffe oder zur Untersuchung gesteuerter Gesprächsführung. In der **außerschulischen Bildungsarbeit** sowie in **Hochschul- und Kunstwerkstätten** lässt sich die Seite vor oder zwischen praktischen Arbeitsphasen nutzen, um Entwürfe an gezielten Gegenfragen zu erproben.

---

### 2.2 Oberfläche im Überblick

Nach dem Wechsel auf **Ideen testen** über das Kopf-Symbol in der Kopfzeile erscheint eine bewusst leer gehaltene dunkle Fläche ohne Seitenleiste, ohne Datei-Upload und ohne Modus-Schaltflächen:

- **Schreibzeile in der Mitte:** Auf der Fläche blinkt eine orangefarbene Schreibmarke ohne Rahmen und ohne Vorgabetext. Solange kein Vollbild geöffnet ist, landet jede Tastatureingabe direkt in dieser Zeile; über die **Eingabetaste** senden Beteiligte den Beitrag ab. Eine gesonderte Senden-Schaltfläche gibt es nicht.
- **Synchrone Ausgabe Absatz für Absatz:** Die Antwort des Sprachmodells erscheint direkt auf der Fläche und wird bei eingeschalteter **Sprachausgabe in der Kopfzeile** gleichzeitig gesprochen. Schrift und Stimme laufen im selben Takt: Jeder Absatz (bis zu drei Sätze beziehungsweise bis zu einer Leerzeile) tritt auf die Fläche, sobald sein gesprochener Abschnitt beginnt, und wird durch den Folgeabsatz abgelöst. Auch bei abgeschalteter Sprachausgabe erscheinen die Absätze zeitgesteuert im Lesetakt nacheinander. Am Ende einer Antwort bleibt ausschließlich der letzte Absatz sichtbar stehen. Im Hintergrund behält der Server den vollständigen Gesprächsverlauf für die laufende Sitzung im Speicher; auf dem Bildschirm selbst gibt es jedoch kein Rückblättern.
- **Lautsprecher-Symbol unter der Antwort:** Bei aktiver Sprachausgabe lässt sich das Vorlesen des aktuellen Zuges während der Wiedergabe per Klick anhalten (*Stopp*) und anschließend erneut starten (*Stimme abspielen* beziehungsweise *Antippen zum Hören*, falls der Browser die Tonwiedergabe zunächst blockiert). Für Oberflächensprachen ohne eigene lokale Stimme weist die Seite darauf hin, dass die Sprachausgabe auf Englisch erfolgt.
- **Einstellungen der Fläche (Zahnrad-Symbol am unteren Rand):** Dieses Symbol erscheint erst nach Gesprächsbeginn. Über den einzigen Eintrag **Neuer Dialog** beendet die Plattform das laufende Gespräch sofort ohne Rückfrage, sichert den bisherigen Verlauf im Sitzungsspeicher, räumt alle schwebenden Medienelemente von der Fläche und startet einen leeren Dialog.
- **Hilfe (Maskensymbol oben rechts) und Favoritenleiste (unten):** Beim ersten Besuch klappt das Hilfefenster mit einer kurzen Einordnung der Seite auf, ohne den Schreibfokus von der Schreibzeile abzuziehen; auf **Ideen testen** bleibt der Hilfeverlauf flüchtig (wird beim Neuladen nicht wiederhergestellt), und versehentlich dort eingetippte Thesen verweist das Hilfemodell knapp an die Schreibzeile in der Mitte. Am unteren Rand liegt die Favoritenleiste (*Meine* / *Alle*).

![Minimalistische Oberfläche von Ideen testen mit Nutzereingabe oben und kritischer Entgegnung darunter](abbildungen/03_contesting_gespraech.png)

**Abb. 2.1 · Reduzierte Gesprächsfläche in Ideen testen:** *Leere dunkle Fläche ohne Seitenleiste oder Werkzeuge; auf einen formelhaften Plakatentwurf folgt ein knapper Widerspruch direkt unter dem eigenen Beitrag.*

---

### 2.3 Automatisch ausgelöste Medienerzeugung im Gespräch

In Ideen testen steht keine manuelle Modellauswahl bereit. Ob ein Gedanke in ein Medium überführt wird oder ob es bei einem Einwand, einer Rückfrage oder einer Verweigerung bleibt, steuert das Sprachmodell über eine Generierungsmarke innerhalb seiner Antwort. Sobald das Sprachmodell im Gesprächsverlauf eine solche Marke setzt, formuliert es eine knappe Begründung, und der Server startet unmittelbar die Berechnung eines Bildes, Videos, Klangs, Musikstücks oder 3D-Objekts; auch mehrere Elemente in einem Zug sind möglich.

Für jede ausgelöste Berechnung legt die Plattform ein schwebendes **Medienelement** auf die Fläche:

- **Während des Laufs:** Im Element stehen Modellname, prozentualer Fortschritt und bei Bild- oder Videoläufen eine laufende Vorschau.
- **Nach Abschluss:** Das fertige Bild, Video oder Audiostück liegt direkt im Element bereit. Es lässt sich an seiner oberen Leiste verschieben, an der unteren Ecke skalieren und über `×` von der Fläche schließen.
- **Vollbild und Rückseite:** Beim Anklicken eines fertigen Bildes öffnet die Plattform die Großansicht mit der **Rückseite** direkt daneben; bei langem Halten wendet sie das Element unmittelbar auf der Fläche. Auf der Rückseite sind der vom Sprachmodell formulierte Prompt, die Modellbezeichnung, die KI-Kennzeichnung und der Zeitstempel verzeichnet. Darunter liegen die Schaltflächen **Merken** und **Im Kurs teilen** (für Bild, Video, Klang und Musik, nicht für 3D-Objekte; gemerkte Elemente lassen sich aus der Favoritenleiste direkt nach Flow und Together ziehen), **Herunterladen**, **Drucken** sowie bei Bildern **Bildanalyse**.

Im weiteren Gespräch bleibt das zuletzt erzeugte Bild im Sitzungskontext hinterlegt, sodass spätere Nachfragen oder Einwände darauf Bezug nehmen können.

![Ideen testen mit automatisch erzeugter Fassadenstudie in einer schwebenden Bildkarte links neben dem Gesprächszug](abbildungen/03_contesting_medien.jpg)

**Abb. 2.2 · Automatisch ausgelöstes Medienelement im Gespräch:** *Schwebende Bildkarte links zu einer konkreten Fassadenspannung aus Waschbeton, Efeu und Stoffbahnen neben der prüfenden Rückfrage auf der Fläche.*

---

### 2.4 Hinweise für den ersten Einsatz

- **Flüchtiges Bildschirmprotokoll:** Da nach jedem Zug nur der letzte Absatz sichtbar bleibt, verschwinden frühere Gegenfragen, Werkverweise und Argumente nach dem Weiterlaufen vom Bildschirm. Für die weitere Auswertung empfiehlt es sich, Stichworte unmittelbar mitzuschreiben oder im Gespräch gezielt eine Zusammenfassung des bisherigen Verlaufs anzufordern.
- **Widerstand gegen Ausführungsbefehle:** Eine Eingabe wie „Mach mir ein Bild von einem Sturm“ beantwortet das Sprachmodell absichtsvoll mit Widerspruch statt mit einem Bild. Erst wenn eine konkrete Beobachtung, ein Formproblem oder eine gestalterische Setzung benannt wird, geht das Sprachmodell inhaltlich darauf ein und löst gegebenenfalls eine Medienprobe aus.
- **Ungefragte Medien und Laufzeiten:** Dass ohne ausdrücklichen Auftrag ein Bild- oder Videolauf anspringt, ist Teil der Anordnung. Insbesondere Videoläufe benötigen spürbar mehr Rechenzeit als Einzelbilder; im Element ist der Fortschritt ablesbar, und es lässt sich jederzeit beiseiteschieben oder mit `×` schließen. Warum an genau dieser Gesprächsstelle ein bestimmtes Medium angestoßen wurde, lässt sich anhand der Rückseite direkt prüfen.
- **Raumakustik:** Da Text und Stimme im selben Takt laufen, bietet sich bei mehreren Geräten im selben Raum die Arbeit mit Kopfhörern, die gemeinsame Projektion im Plenum oder das Abschalten der **Sprachausgabe in der Kopfzeile** an.

---

### 2.5 Unterrichtsbeispiele

#### Beispiel 1 · These und Gegenfrage

*Rahmen: Schule · Ethik, Sprach- oder Kunstunterricht · 45 bis 60 Minuten*

Zweierteams formulieren vorab auf Papier eine zugespitzte Behauptung zu Kunst, Gestaltung oder generativer KI (etwa „KI-Bilder sind Kunst“ oder „Eine Skizze ohne Ziel ist kein Entwurf“). Sie geben ihre These in Ideen testen ein, hören zu und notieren Gegenfrage sowie genannte Werk- oder Theorieverweise auf ihrem Blatt. Anschließend antworten sie mit einem konkreten Beispiel aus eigener Anschauung oder aus früheren Arbeiten auf der Plattform und halten fest, wie die Erwiderung ausfällt: Folgt eine geschärfte Rückfrage, ein Einwand oder eine Medienprobe? Danach tauschen je zwei Teams ihre Mitschriften und markieren, welche Rückfragen sachlich weiterführten und wo das Sprachmodell auswich. Im Abgleich zwischen Ausgangssatz und überarbeiteter Fassung halten die Teams fest, an welchen Stellen die Rückfragen ungeklärte Vorannahmen des ersten Entwurfs betroffen haben.

*Ablauf:* 10 Minuten These formulieren · 15 Minuten zwei bis drei Gesprächszüge mit Mitschrift · 15 Minuten Austausch der Aufzeichnungen zwischen zwei Teams · 15 Minuten Auswertung im Plenum zu Argumentationsgang und Systemvorgabe.

*Fachbezug:* Argumentieren, Position und Gegenposition schärfen, Belegen am konkreten Fall.

#### Beispiel 2 · Ausgelöste Medien im Gesprächsverlauf

*Rahmen: Außerschulische Medienwerkstatt oder Kunstunterricht · 90 Minuten bis 3 Stunden*

Teilnehmende bringen eine eigene Arbeit mit (eine Zeichnung, eine Fotografie oder ein Ergebnis aus Flow) und beschreiben in Ideen testen genau jenes Detail, das ihre Aufmerksamkeit gebunden hat. Löst das Sprachmodell im Gesprächsverlauf ein Bild, einen Klang oder ein Video aus, ziehen die Teilnehmenden das Element neben die Schreibzeile, öffnen seine Rückseite und lesen den Prompt, den das Sprachmodell für diese Entgegnung formuliert hat. Anschließend legen sie eigene Arbeit, formuliertes Anliegen und ausgelöstes Element nebeneinander: Was hat das Sprachmodell im Prompt aufgegriffen oder ins Gegenteil gewendet, gehört eine ungefragt erzeugte Probe überhaupt in die eigene Werkreihe, und wann gibt eine Verweigerung Anlass, das Vorhaben ohne generative Modelle auszuarbeiten? Ausgewählte Bilder lassen sich über die Rückseite nach Flow übergeben und dort gezielt umarbeiten.

*Ablauf:* 20 Minuten Auswahl der Ausgangsarbeit · 45 Minuten Dialoge und Sichten der Rückseiten · 25 Minuten Gegenüberstellung an Wand oder Bildschirm zu Autorschaft und gestalterischer Entscheidungshoheit.

*Fachbezug:* Autorschaft, Rezeptionsästhetik, bewusste Entscheidung für oder gegen generative Anteile im eigenen Werk.

#### Beispiel 3 · Flüchtiges Gesprächsprotokoll

*Rahmen: Schule oder Hochschule · Medienbildung oder Sprachunterricht · 90 Minuten*

Eine Gruppe führt im Plenum oder in Kleingruppen ein kurzes, konzentriertes Gespräch über vier Züge in Ideen testen und sichert parallel den Ton im Raum (oder eine Mitschrift in verteilten Rollen). Unmittelbar danach rekonstruiert die Gruppe aus Gedächtnis und Aufnahme die Stationen des Arguments und hält diese Rekonstruktion neben den einzigen auf dem Bildschirm verbliebenen Schlussabsatz. In einem zweiten Schritt bittet die Gruppe das Sprachmodell im Eingabefeld um eine Zusammenfassung des bisherigen Verlaufs und gleicht ab, welche Argumente erhalten blieben und welche wegfielen. Die Untersuchung richtet sich damit auf die Schnittstelle selbst: Wie verschieben sich Zuhören, Einwand und Gedächtnis, wenn die Oberfläche kein zurückblätterbares Schriftprotokoll bereithält?

*Ablauf:* 20 Minuten Gespräch und Aufzeichnung · 35 Minuten Rekonstruktion und Vergleich mit der Zusammenfassung des Modells · 35 Minuten Diskussion zu Mündlichkeit, Schriftlichkeit und Schnittstellengestaltung.

*Fachbezug:* Mündliche und schriftliche Argumentation, Schnittstellenkritik, Mediengestaltung.

---

### 2.6 Ästhetische Bildung und Bezugsrahmen

An Ideen testen lässt sich überprüfen, dass die gewohnte Rolle kommerzieller Sprachassistenten als zustimmende Dienstleister eine gestaltete Produktvoreinstellung und keine technische Notwendigkeit ist. In der Sprachmodellforschung wird diese durch menschliches Präferenztraining begünstigte Bestätigungstendenz unter dem Begriff *Sycophancy* untersucht und ihre Abhängigkeit von Rolle und Systemanweisung nachgewiesen (Sharma et al., 2024). In künstlerisch-ästhetischen Prozessen verlangen Rückfragen, ungefragt angestoßene Medienproben und Verweigerungen von den Beteiligten eine begründete Entscheidung darüber, ob sie ihren Entwurf schärfen oder ohne generative Medien ausarbeiten.

<!-- ailit-box -->
> *[AI-Literacy](https://doi.org/10.1787/65cd27d4-en):* *Create* 1, 4, *Engage* 7, *Shape* 1.
<!-- /ailit-box -->

### 2.7 Weiterführende Literatur

- **Sharma, M., Tong, M., Korbak, T., Duvenaud, D., Askell, A., Bowman, S. R., Cheng, N., Durmus, E., Hatfield-Dodds, Z., Johnston, S. R., Kravec, S., Maxwell, T., McCandlish, S., Ndousse, K., Rausch, O., Schiefer, N., Yan, D., Zhang, M., & Perez, E. (2024).** Towards Understanding Sycophancy in Language Models. *International Conference on Learning Representations (ICLR 2024)*. https://arxiv.org/abs/2310.13548  
  Empirische Untersuchung dazu, wie antrainierte Zustimmungsbereitschaft (*Sycophancy*) in präferenztrainierten Sprachmodellen entsteht und wie Systemanweisungen und Nutzendenhaltungen darauf einwirken.

---

## Kapitel 3 · Flow

### 3.1 Aufgaben und Einsatzfelder

Flow ist das offene multimodale Atelier der Plattform. Auf einer frei verschieb- und zoombaren Arbeitsfläche liegen eigene Texte, Fotografien, Handskizzen, PDF-Dokumente, Klänge, Videos, 3D-Objekte, Code-Elemente und frühere Ergebnisse räumlich nebeneinander; Materialien lassen sich frei kombinieren, unter wechselnden Interceptions und Modellen weiterführen und nach eigenen Kriterien zu Werkserien ordnen.

Im **schulischen Unterricht** eignet sich Flow sowohl für kurze Einzelvorhaben als auch für mehrwöchige Werkreihen im Kunstunterricht, das Entwickeln und Überarbeiten eigener Interceptions als präzise Sprach- und Haltungsregeln im Sprachunterricht sowie das vergleichende Gegenlesen von Bilddeutungen in Ethik, Politik und Gesellschaftslehre. In der **außerschulischen Bildungsarbeit** sowie in **Hochschul- und Kunstwerkstätten** dient die Fläche eintägigen oder mehrtägigen Atelier- und Staffelformaten über Mediengrenzen hinweg. Als Zugangsvoraussetzung genügt die reguläre Anmeldung; einzig für Arbeiten mit selbst trainierten Stil-Adaptern wird vorab unter *LoRA Training* (Abschnitt 4.7) ein Adapter erstellt.

Gestalterisch bleibt auf Flow der gesamte Arbeitsgang auf einer Fläche sichtbar und veränderbar: Welche Materialien in einen Lauf eingehen, wird räumlich am vorhandenen Bestand entschieden; die sprachlichen Zwischenstufen jeder Interception landen als direkt bearbeitbare Textelemente auf der Arbeitsfläche; und unerwartete Brüche, Reibungen oder Modellabweichungen lassen sich als produktive Ausgangspunkte der weiteren Gestaltung aufgreifen (Peña & James, 2016).

### 3.2 Arbeitsfläche und Regel des Aktivkreises

Auf Flow steht über der unbegrenzt verschieb- und zoombaren **Arbeitsfläche** eine schmale obere Funktionsleiste.

In der **oberen Leiste** liegen drei miteinander verbundene Stationen nebeneinander:

1. **Medien- und Modellwahl (links):** Sechs Symbole stehen für Bild, Video, Klang, 3D, Code und Text; darunter steht der Name des für den nächsten Lauf aktiven Modells.
2. **Start und Laufanzeige (Mitte):** Im Ruhezustand zeigt das Startfeld ein Dreieck zum Auslösen des Laufs; während eines Laufs wechselt es an derselben Stelle in einen drehenden Ladekranz und klappt zum Laufband mit Warteschlangenposition, aktiven Stationen, Modellnamen und Fortschritt auf. Einen begonnenen Lauf führt der Server im Hintergrund fort, wenn die Seite gewechselt wird; auf derselben Flow-Fläche startet der nächste Lauf nach Abschluss des laufenden.
3. **Ausgabe (rechts):** Hier erscheinen während eines Bildlaufs fortlaufende Zwischenvorschauen und am Ende das fertige Ergebnis. Zugleich legt die Plattform jedes Ergebnis als eigenes nummeriertes Element auf der Arbeitsfläche ab.

![Nahaufnahme der dreiteiligen oberen Funktionsleiste von Flow mit Medienwahl, Startfeld und Ausgabefeld](abbildungen/01_detail_flow_obere_leiste.png)

**Abb. 3.1 · Detail · Obere Funktionsleiste in Flow:** *Die drei verbundenen Stationen der oberen Leiste in Flow: links die sechs Mediensymbole mit aktivem Modellnamen darunter, in der Mitte das Start- und Lauffeld, rechts das Ausgabefeld mit der fertig berechneten Vorschau.*

Auf der **Arbeitsfläche** selbst grenzt der runde **Aktivkreis** mit Griffpunkten zum Verschieben (oben) und Skalieren (rechts) den Einzugsbereich des nächsten Laufs ab. Ausnahmslos gilt:

> **Nur was innerhalb des Aktivkreises liegt, geht in den nächsten Lauf ein.**  
> **Ist der Aktivkreis leer, startet kein Lauf.**

Alles außerhalb des Aktivkreises bleibt unberührt auf der Fläche liegen und dient als Archiv, Vergleichsfeld oder Ablage verworfener Versuche. Beim Öffnen einer frischen Arbeitsfläche liegt bereits ein leeres Textelement bereit, zunächst außerhalb des Aktivkreises; erst wenn ein beschriebenes oder hochgeladenes Element an seiner Kopfleiste in den Aktivkreis gezogen wird, gibt die Plattform das Startfeld frei.

![Flow-Arbeitsfläche mit Prompt-Karte im Aktivkreis, zweiter Karte in der äußeren Ablage und erzeugtem Gewächshausbild](abbildungen/01_flow_aktivkreis.jpg)

**Abb. 3.2 · Flow mit Aktivkreis und Ablage:** *Prompt-Karte zum Gewächshaus innerhalb des Aktivkreises und zugehöriges Ergebnisbild `#1` rechts darunter; die zweite Karte oben rechts liegt außerhalb des Kreises in der Ablage und bleibt unberücksichtigt.*

### 3.3 Ausgangsmaterial, Ablage und Elementansichten

Über das frei verschiebbare **grüne Plus-Symbol** lassen sich vier Arten von Ausgangsmaterial auf der Arbeitsfläche anlegen:

- **Text:** Über diesen Eintrag legt die Plattform ein frei editierbares Textfeld für Prompts, Notizen oder Entwürfe an.
- **Bild:** Hierüber öffnet die Plattform den Dateidialog für eigene Fotografien oder Bilddateien vom Gerät (hochgeladene Bilder durchlaufen beim Einbringen die Sicherheitsprüfung). Dateien lassen sich ebenso direkt aus dem Dateimanager auf die Arbeitsfläche ziehen.
- **Skizze:** Hierüber öffnet sich ein Zeichenfeld mit Stift, Radierer, drei Strichstärken sowie Rückgängigmachen und Leeren; nach dem Bestätigen legt die Plattform die Handzeichnung als Bildelement auf die Fläche.
- **Dokument:** Beim Hochladen einer PDF-Datei bereitet der Server daraus eine strukturierte Zusammenfassung mit Gesamtprofil, Einzelabschnitten und Glossar auf; während der Verarbeitung blendet die Plattform auf der Dokumentkarte den laufenden Teilschritt samt Wartering und Sekundenanzeige ein. Liegt das Dokument-Element im Aktivkreis, geht sein Profil hinter dem geschriebenen Text in den Lauf ein; einzelne Abschnitte lassen sich per Klick als eigene Textelemente auf die Arbeitsfläche herausziehen. Solange die Aufbereitung eines im Aktivkreis liegenden Dokuments andauert, bleibt der Start gesperrt.

Jedes **Ergebnis** eines Laufs legt die Plattform nummeriert auf der Arbeitsfläche ab, sodass es unmittelbar für weitere Läufe bereitsteht. Klänge, Videos und 3D-Objekte lassen sich zusätzlich direkt aus dem Ausgabefeld oben rechts an eine gewünschte Stelle ziehen. Sämtliche Elemente werden an ihrer Kopfleiste verschoben, an der unteren Ecke skaliert oder über das Schließen-Kreuz entfernt; durch Ziehen im freien Hintergrund verschieben Nutzende die Fläche und steuern über die Tasten `+`, `−` und `1:1` sowie das Mausrad den Zoom.

Für mehrteilige Arbeitsreihen ist zu beachten, dass die räumliche Anordnung auf der Arbeitsfläche nur für die laufende Browser-Sitzung erhalten bleibt. Ergebnisse, an denen in einer späteren Sitzung weitergearbeitet werden soll, werden über den Stern auf der Elementrückseite in der **Favoritenleiste** gesichert; von dort kehren sie beim Herausziehen samt allen gespeicherten Textstufen (*Original-Prompt*, *Interception*, *Adaption* und endgültigem *Prompt*) auf die Fläche zurück. Über das Zahnrad „Einstellungen der Fläche“ lässt sich die Arbeitsfläche nach einer Bestätigung leeren; Material, Interceptions und Adapter verschwinden dann von der Fläche, während die letzte Ausgabe oben rechts stehen bleibt.

#### Vorderseite, Rückseite und Hinweissymbole

Beim kurzen Anklicken öffnet die Plattform ein Bild, ein 3D-Objekt (frei drehbar) oder ein Code-Ergebnis (les- und bearbeitbar) in voller Größe. Bei Klang- und Video-Elementen steuert ein einfacher Klick die Wiedergabe und ein Doppelklick öffnet die Großansicht; unter Ton-Elementen steht bereits auf der Vorderseite der Anfang des Prompts.

Bei **langem Halten** (knapp eine halbe Sekunde) wendet die Plattform ein erzeugtes Element auf seine **Rückseite** *(auf der Oberfläche „Karte umdrehen“)*; erneutes langes Halten dreht es zurück, sodass sich Text auf der Rückseite markieren lässt, ohne die Ansicht ungewollt zu schließen. Auf der Rückseite dokumentiert die Plattform die Entstehung des Elements vollständig:

- alle durchlaufenen Textstufen in eigener Reihenfolge (**Original-Prompt**, **Interception**, **Adaption** und endgültiger **Prompt**), jeweils mit eigenem **Kopier-Symbol**,
- das eingesetzte Modell, verwendete Bild-Adapter samt Stärke sowie bei Medienelementen die aus der Datei ausgelesene **KI-Kennzeichnung**,
- die Schaltflächen **Favorit** *(außer bei 3D-Objekten)*, **Herunterladen** und bei Bildern **Drucken**.

In der Kopfleiste einzelner Elemente im Aktivkreis stehen bei Bedarf drei Hinweissymbole zur Verarbeitung im nächsten Lauf: **`Tt`** steht dafür, dass ein Bild, Klang oder Video für das gewählte Zielmodell zunächst sprachlich beschrieben wird und als Text in den Prompt eingeht; **`?`** steht für ein Element, das im aktuellen Lauf unberücksichtigt bleibt (etwa ein Text bei einer reinen Bildlesung oder ein Dokument bei der Vertonung eines Videos); **`!`** steht für einen fehlgeschlagenen Bildupload. Beim Ruhen des Zeigers blendet die Oberfläche kurze Erläuterungen ein; ein kleines Halte-Zeichen am Zeiger kennzeichnet Stellen, an denen langes Drücken eine Zusatzfunktion auslöst.

![Zweiteilige Nahaufnahme mit aufgeklapptem Plus-Bogen, Netz- und Punktsymbol links sowie der vollständigen Element-Rückseite mit Aktionsleiste, drei Prompt-Stufen und Modellangabe rechts](abbildungen/01_detail_flow_plus_und_rueckseite.png)

**Abb. 3.3 · Detail · Plus-Bogen, Flächensymbole und vollständige Element-Rückseite:** *Links der aufgeklappte Bogen am grünen Plus-Symbol („Dokument“, „Skizze“, „Bild“, „Text“) über dem violetten Netzsymbol für Bild-Adapter und dem gelben Punktsymbol für Interceptions; rechts die vollständige, unbeschnittene Element-Rückseite nach langem Drücken mit fünfteiliger Aktionsleiste (Favorit, Teilen, Herunterladen, Drucken, Bildanalyse), allen drei dokumentierten Prompt-Stufen („Original-Prompt“, „Interception-Ergebnis“, „Adaptionsergebnis“) samt Kopiersymbolen und der Modellangabe („sd35_large“).*

### 3.4 Auswahl, Verkettung und eigene Formulierung von Interceptions

Über das pulsierende Punktsymbol neben dem grünen Plus-Symbol öffnet die Plattform einen runden Auswahlring mit den **Interceptions**. In sieben kreisförmigen Auswahlgruppen stehen im vollen Katalog 31 vorgegebene Haltungen bereit: fotografische und mediale Zugänge (*Gutes Bild*, *Analogfotografie*, *Cooked Film*, *Schlechtes Bild*), kritische Haltungen (*Gegen das Modell*, *Konsumkritik*, *Eine Welt*, *Das Unausgesprochene*), kunsthistorische Bezüge (*Bauhaus*, *Renaissance*, *Literati*), sprachliche und formale Verschiebungen (*Entkitscher*, *Übertreiber!*, *Im Gegenteil!*, *Sprachspiel*, *Kettenübersetzung*, *Auflister*), Stimmungen (*kraftvoll*, *verrückt*, *sensibel*) sowie Zufalls- und Schreibvorlagen in der mittleren Auswahlgruppe (*Zufallsperspektive*, *Zufällige Kunstform*, *Deine Geschichte*, *Du bestimmst!*). Hat die Kursleitung auf der Kursseite eine Auswahl festgelegt, erscheinen genau die dort eingeschalteten Einträge.

Beim Anklicken eines Eintrags legt die Plattform das runde Interception-Element auf die Arbeitsfläche *(aus dem Auswahlring heraus wird geklickt, nicht gezogen)*; bei einem Doppelklick auf eine Gruppenblase legt sie die gesamte Gruppe ab. Wirksam wird eine Interception erst, sobald sie innerhalb des Aktivkreises liegt. Liegen **mehrere Interception-Elemente** zugleich im Aktivkreis, verarbeitet der Server sie nacheinander als nummerierte Kette in der Reihenfolge des Hineinlegens.

Nach dem Start legt die Plattform den umgeschriebenen Text als eigenes editierbares Textelement (**Prompt Interception**) auf der Arbeitsfläche ab; findet für das Zielmodell zusätzlich eine Format-Anpassung statt, tritt daneben ein zweites Textelement (**Prompt Adaption**) hinzu. Beide Zwischentexte lassen sich direkt gegen den Ausgangstext lesen, von Hand abändern und einzeln für Folgeläufe in den Aktivkreis ziehen.

#### Eigene Interceptions

Beim Anklicken von **„Du bestimmst!“** oder eines bereits abgelegten Interception-Elements öffnet die Plattform dessen Anweisungstext zum Lesen und Umschreiben. Dort lässt sich in eigenen Worten festlegen, nach welcher Regel, Gattung oder Blickrichtung ein Ausgangstext gebrochen, verknappt oder verschoben werden soll. Unter eigenem Namen gespeichert (oder als Variante neben einer bestehenden Vorlage abgelegt), steht die eigene Interception künftig in der mittleren Auswahlgruppe (Stiftsymbol) neben „Du bestimmst!“ bereit, gebunden an das jeweilige Konto beziehungsweise den jeweiligen Platz.

#### Quellenelemente aus Wikipedia-Abrufen

Unter einzelnen vorgegebenen Interceptions ruft das Sprachmodell während der Umschreibung passende Wikipedia-Artikel zu Begriffen, kulturellen Praktiken oder historischen Bezügen in der jeweiligen Artikelsprache ab. Jeden Abruf legt die Plattform als eigenes **Quellenelement** mit Wikipedia-Zeichen und Suchbegriff neben den Aktivkreis. Beim Anklicken öffnet die Plattform die Detailansicht (bei langem Halten wendet sie die Karte direkt auf der Fläche) mit ausgegebener Suchbegründung, Interception-Name, Suchbegriff, Artikelsprache, Direktlink und eingelesenem Einleitungstext. Quellenelemente gehen selbst nicht als Material in den Aktivkreis ein; da Wikipedia-Auszüge ohne zusätzliche inhaltliche Prüfung übernommen werden, ist damit transparent zugänglich, welcher Quelltext in die Umschreibung eingeflossen ist.

![Kreisförmiger Auswahlring der Interceptions in Flow mit aufgeklappter Gruppe Bauhaus, Renaissance und Literati](abbildungen/01_flow_interception_ring.jpg)

**Abb. 3.4 · Auswahlring der Interceptions:** *Geöffneter kreisförmiger Auswahlring mit den sieben Auswahlgruppen über der Arbeitsfläche; aufgeklappt ist die kunsthistorische Gruppe mit „Bauhaus“, „Renaissance“ und „Literati“.*

### 3.5 Medien, Modelle, Kombinationen und Lesen

#### Bestimmung des Zielmediums

Vor dem Schreiben muss kein Ausgabemedium vorab gewählt werden; dennoch steht das Zielmedium immer bereits **vor** dem Start fest und wird oben links über das hervorgehobene Symbol und den Modellnamen ausgewiesen. Die Festlegung folgt vier Rangstufen:

1. **Manuelle Wahl:** Über einen kurzen Klick auf eines der sechs Mediensymbole halten Nutzende dieses Medium fest; bei **langem Halten** öffnet die Plattform die Modellliste dieses Mediums. Über den obersten Eintrag „auto“ kehrt die Auswahl zur Automatik zurück.
2. **Liedtext und Stilangabe:** Erkennt die Plattform zwei Textelemente im Aktivkreis als Liedtext und musikalische Stilbeschreibung, wählt sie das Medium Klang mit dem Musikmodell *HeartMuLa*.
3. **Elementkonstellationen im Aktivkreis:** Liegen ein auf der Plattform erzeugtes Video und ein auf der Plattform erzeugter Klang gemeinsam im Aktivkreis, gilt das Medium Video (beim Start legt der Server die Tonspur direkt unter das Video, ohne ein generatives Modell neu aufzurufen). Mit einer fotografischen Interception oder einem Bild-Adapter im Aktivkreis wählt die Plattform das Medium Bild; mit einer Code-Interception (derzeit *Auflister*) wählt sie das Medium Code.
4. **Geschriebene Wörter:** Greift keine der drei oberen Stufen, leitet die Plattform das Medium fortlaufend aus dem Text im Aktivkreis ab. Das spätere Textelement einer Interception verändert das vorab bestimmte Medium nicht mehr.

![Dreiteilige Nahaufnahme der sechs Mediensymbole mit Bildmodell-Auswahlliste, den fünf Deutungsrahmen unter Text und der Leselupe am Aktivkreis](abbildungen/01_detail_flow_mediensymbole_modellwahl.png)

**Abb. 3.5 · Detail · Mediensymbole, Modellwahl, Deutungsrahmen und Leselupe:** *Steuerung des Zielmediums und der Bildlesung in Flow: links die sechs Mediensymbole (Bild, Video, Klang, 3D, Code, Text) bei manuell festgehaltenem Bild-Symbol und durch langes Halten aufgeklappter Modellliste samt oberstem Eintrag „auto“; in der Mitte die am Text-Symbol aufgeklappte Liste der fünf Deutungsrahmen; rechts die Leselupe am linken Rand des Aktivkreises für direkte Bildbeschreibungen.*

Passt ein manuell festgehaltenes Modell nicht zur Bildanzahl im Aktivkreis (etwa eine Mehrbild-Verschmelzung bei nur einem Bild), blockiert die Plattform den Lauf nicht, sondern weicht auf ein passendes Modell aus und zeigt dessen Namen im Startfeld an. Eine Sonderregel gilt für **3D**: Da kein direkter Text-zu-3D-Pfad besteht, berechnet der Server bei einem 3D-Lauf ohne Bildvorlage zunächst ein Zwischenbild und leitet daraus das 3D-Objekt ab.

#### Sechs Ausgabemedien

- **Bild:** Für reine Texteingaben stehen *Common Canvas* (ausschließlich auf frei lizenzierten Creative-Commons-Bildern trainiert), *Stable Diffusion Turbo* (verkürzte Schrittzahl), *Stable Diffusion*, *Flux 2* und *Flux 3 Klein* bereit. Liegen ein bis zehn Bilder im Aktivkreis, übergibt die Plattform sie in der Voreinstellung als echte Bild-Referenzen an *Flux 3 Multi* (Obergrenze zehn Referenzbilder); manuell wählbar sind *Qwen Edit* (ein Bild gezielt abändern) und *Qwen Multi* (zwei bis drei Referenzbilder zusammenführen). Übersteigt die Zahl der Bilder im Aktivkreis die Referenzgrenze des gewählten Modells, werden überschüssige Bilder im Medienmodus als rein sprachlich eingelesen ausgewiesen beziehungsweise direkte Überläufe vor dem Start mit Hinweis auf die Modellgrenze abgewiesen; alle übergebenen Referenzbilder verzeichnet das Laufprotokoll.
- **Video:** Für Text-zu-Video stehen *Wan 2.2 14B Fast* und *LTX Video* bereit, für Bild-zu-Video *Wan i2v* (ab einem Ausgangsbild). Liegen ein auf der Plattform erzeugtes Standbild und ein auf der Plattform erzeugter Klang ohne Text und ohne Interception im Aktivkreis, verbindet der Server beide zu einem vertonten Standbild-Video; ein auf der Plattform erzeugtes Video und einen Klang koppelt er direkt zu einem vertonten Video.
- **Klang:** *Stable Audio 3* berechnet Geräusche, Atmosphären und instrumentale Klänge zwischen 10 und 240 Sekunden Dauer *(auf Installationen mit kleineren Grafikkarten bis 120 Sekunden)*. *HeartMuLa* generiert Musikstücke aus Liedtext und Stilangaben.
- **3D:** *Hunyuan3D* berechnet aus einem Bild (oder bei reinem Text über ein automatisch vorgeschaltetes Zwischenbild) ein dreidimensionales Modell mit farbiger Oberfläche. Auf der Arbeitsfläche lässt sich das Objekt per Klick öffnen und drehen; als Eingabematerial für Folgeläufe geht es nicht ein.
- **Code:** Für *p5.js* (Grafik-Vorschau auf der Arbeitsfläche) und *Tone.js* (Klangsynthese im Browser) schreibt das gewählte Sprachmodell ausführbaren JavaScript-Code. Beim Anklicken öffnet die Plattform den Quelltext neben der laufenden Vorschau zum Lesen, Umschreiben und direkten Neustarten.
- **Text (Lesen statt Erzeugen):** Solange Text im Aktivkreis liegt, wählt die Plattform das Medium Text nie automatisch vor; ein Leselauf wird gezielt per Klick auf das Text-Symbol gewählt (ein Element im Aktivkreis wird beschrieben, zwei Elemente werden verglichen, mehrere nacheinander gelesen). Bei **langem Halten** auf dem Text-Symbol blendet die Plattform für unbewegte Bilder fünf **Deutungsrahmen** ein: *Bildungstheoretisch* (Prägung von Welt- und Selbstbildern durch Motivik, kulturellen Bezug und Inszenierung), *Kunsthistorisch* (ikonologische Einordnung von Bildmotiven und Symbolen), *Ethische Analyse* (Sichtbarkeit, Auslassungen und Machtverhältnisse), *Kritische Lesart* (nahegelegte Sehgewohnheiten und Wissensordnungen) sowie *Ausführliche Beschreibung* (nüchterne Bestandsaufnahme des Sichtbaren und Unbestimmten). Klänge und Videos beschreibt das Modell im regulären Leselauf ohne diese fünf Bildrahmen. Liegt ein Bild, Klang oder Video ganz ohne Text und ohne Interception im Aktivkreis, schaltet die Plattform von selbst auf Lesen; zusätzlich erscheint am linken Rand des Aktivkreises stets eine **Lupe**, über die sich Medienelemente im Kreis jederzeit unmittelbar und ohne Interception beschreiben oder vergleichen lassen (Dokument-Elemente werden dabei übersprungen).

#### Eigene Bild-Adapter (LoRA)

Über das Netz-über-Gitter-Symbol auf der Arbeitsfläche öffnen Nutzende die freigegebenen Bild-Adapter (*LoRA*). Kategorisierte Plattform-Adapter stehen unter ihrer Kategoriegruppe (etwa **Fotografie**), übrige Adapter nach Freigabebereich unter **Plattform**, **Kurs · ‹Kursname›** oder **Eigene Trainings** (aus *LoRA Training*, Abschnitt 4.7). Ein angeklickter Adapter liegt als rundes Element auf der Arbeitsfläche und geht im Aktivkreis in den nächsten kompatiblen Bildlauf ein: Bei reinen Texteingaben wählt die Plattform automatisch ein passendes Basismodell (für in ATELIER trainierte Adapter derzeit *Stable Diffusion 3.5 Large*), stellt bei Bedarf das zugehörige Auslösewort (*Trigger-Wort*) voran und blendet neben dem Modellnamen ein kleines Netzsymbol ein. Beim Anklicken des Adapter-Elements öffnet die Plattform den Stärkeregler zwischen 50 % und 100 % (voreingestellt 80 %) sowie Angaben zu Schlüsselwort und kompatiblen Modellen.

In Kombination mit eigenen Bildern oder Skizzen gilt: Sobald ein Bildelement im Aktivkreis liegt, wählt die Automatik *Flux 3 Multi*, das keine Stable-Diffusion-Adapter lädt; das Adapter-Element bleibt dann ausgegraut mit einem Fragezeichen liegen. Um einen solchen Adapter gemeinsam mit einer Skizze oder Fotografie einzusetzen, wird oben links manuell *Stable Diffusion* oder *Stable Diffusion Turbo* gewählt (die Skizze geht dann über `Tt` als Bildbeschreibung ein). Auch einzelne Interceptions (wie *Cooked Film*) enthalten bereits einen fest zugeordneten Adapter und tragen dafür das Netzsymbol am Rand.

![Geöffneter Auswahlring der Bild-Adapter in Flow mit aufgeklappter Gruppe Fotografie](abbildungen/01_detail_flow_lora_ring.png)

**Abb. 3.6 · Detail · Auswahlring der Bild-Adapter (LoRA):** *Über das violette Netz-über-Gitter-Symbol geöffneter Auswahlring der freigegebenen Bild-Adapter mit aufgeklappter Gruppe „Fotografie“ („19th Century Photography Landscape“, „Destroyed Negative“, „Solarization“).*

#### Laufanzeige und Abbruch

Über das **Dreieck** im Startfeld lösen Nutzende den Lauf aus. Während der Berechnung wechselt das Startsymbol in einen drehenden Ladekranz und klappt zum Laufband auf: Darin stehen Station für Station die einbezogenen Elemente, verstrichene Sekunden, Warteschlangenposition samt geschätzter Wartezeit, Modellname und Fortschrittsbalken *(die gemessene Leistungsaufnahme lokal betriebener Modelle samt geschätztem CO₂-Wert steht oben rechts in der Kopfzeile)*. Bei **langem Halten** auf dem laufenden Ladekranz (knapp eine Sekunde) bricht der Server den Durchlauf ab; bereits an die Grafikkarte übergebene Rechenschritte laufen dort noch aus. Nach Abschluss eines Laufs blendet die Plattform beim Überfahren des ruhenden Startfelds nochmals den tatsächlich übergebenen Zielprompt ein.

![Dreiteilige Nahaufnahme mit aufgeklapptem Flow-Laufband und Ladekranz oben sowie den Hinweissymbolen Tt und Fragezeichen im Aktivkreis samt Vergrößerungsausschnitten unten](abbildungen/01_detail_flow_laufband_und_hinweise.png)

**Abb. 3.7 · Detail · Aufgeklapptes Flow-Laufband und Hinweissymbole im Aktivkreis:** *Verlaufskontrolle und Eingabe-Hinweise in Flow: oben das während einer Erzeugung aufgeklappte Laufband mit allen fünf Stationen („einbezogene Elemente“, aktives „Prompt Interception“ mit Ladekranz und Sekundenzähler, „Prompt-Adaption“, „Check und Übersetzung“, „Inferenz“ mit „Flux 3 Multi“) samt Hinweis „gedrückt halten zum Stoppen“; unten links das gelbe Symbol „Tt“ auf einer Bildkarte im Aktivkreis, wenn für ein Zielmedium ohne direkte Bildverarbeitung im Lesemodus zunächst eine Versprachlichung des Bildes erfolgt (mit 2,5-fachem Ausschnitt); unten rechts das Symbol „?“ auf einer Textkarte, die im Lesemodus für Bildkarten unberücksichtigt bleibt (mit 2,5-fachem Ausschnitt).*

![Flow-Arbeitsfläche mit Bauhaus-Perspektive im Aktivkreis sowie Ausgangsbild #1 links und Bauhaus-Ergebnis #2 rechts](abbildungen/01_flow_interception_ergebnis.jpg)

**Abb. 3.8 · Wirkung einer Interception im direkten Vergleich:** *Derselbe Gewächshaus-Prompt im Aktivkreis zusammen mit der Perspektive „Bauhaus“, dem umformulierten Text in `Prompt Interception #2` sowie dem Ausgangsbild `#1` links und dem Bauhaus-Ergebnis `#2` rechts.*

### 3.6 Beispiele für den Unterricht

Die sechs Beispiele umreißen unterschiedliche Fächer, Formate und Zeitrahmen; jedes Vorhaben sollte vorab einmal auf der eigenen Installation durchgespielt werden.

#### Beispiel 1 · Künstlerischer Arbeitsgang

*Rahmen: Schule oder außerschulische Medienwerkstatt · Fach: Kunst · 90 Minuten bis ein Projekttag*

Kleingruppen beginnen mit einer eigenen Textidee im Aktivkreis, variieren den Prompt über mehrere Läufe und setzen dieselbe Ausgangsidee anschließend unter verschiedenen Interceptions sowie auf unterschiedlichen Bildmodellen fort. Aus demselben Satz erzeugen die Gruppen nacheinander ein Bild und einen Klang und verbinden beide ohne Text im Aktivkreis zu einem vertonten Video; ebenso führen sie zwei oder drei Bilder zusammen oder verknüpfen eine Bildlesung mit einer frischen Handskizze. Jedes Ergebnis erhält sofort einen bewussten Platz auf der Arbeitsfläche. Zum Abschluss ordnet jede Gruppe ihre gesamte Fläche räumlich nach Haltungen: Um jedes Interception-Element gruppieren sich die zugehörigen Arbeiten, in der Mitte liegen Läufe ohne Interception, am Außenrand verworfene Versuche. Im gemeinsamen Rundgang erläutern die Gruppen an dieser Topografie ihre Auswahl- und Ausschlussgründe.

*Mögliche Zeitaufteilung für 90 Minuten:* 15 Minuten Ausgangsidee und erste Läufe; 45 Minuten Variation über Interceptions, Modelle, Klang, Video und Kombinationen; 20 Minuten räumliches Kuratieren auf der Arbeitsfläche; 10 Minuten Rundgang und Werkgespräch.

*Fachbezug:* künstlerischer Arbeitsprozess, Variation und Serie, begründetes ästhetisches Urteil über eigene Werkreihen.

#### Beispiel 2 · Sechswöchige Werkreihe

*Rahmen: Schule · Fach: Kunst · 6 × 90 Minuten*

Flow dient über sechs Doppelstunden als durchgängiges Atelier. Am Ende jeder Sitzung sichern alle Beteiligten weiterzuführende Arbeiten über den Stern auf der Rückseite in der Favoritenleiste und ziehen sie in der Folgewoche unter **Meine** samt allen gespeicherten Promptstufen zurück auf die Fläche.

- **Woche 1:** Ausgehend von einem eigenen Themensatz läuft zuerst ein Durchgang ohne Interception, danach folgen fünf kontrastierende Interceptions (etwa *Konsumkritik*, *Im Gegenteil!*, *Verniedlicher*, *Entkitscher* und *Gegen das Modell*). Noch vor der Betrachtung des Bildes wird jeweils das Textelement *Prompt Interception* gegen den eigenen Ausgangssatz gelesen, fremde Ergänzungen werden markiert, ein Zwischentext wird von Hand umgeschrieben und erneut berechnet.
- **Woche 2:** Unter „Du bestimmst!“ wird eine eigene Interception verfasst, gespeichert und am selben Material gegen eine Plattformvorlage getestet. Ein 30-minütiger Abstecher in das *Prompt Interception Lab* (Abschnitt 4.6: *Sprachmodell-Vergleich* und *Wirkungsvergleich*) zeigt nebeneinander, wie verschieden mehrere Sprachmodelle dieselbe Regel auslegen.
- **Woche 3:** Aus dem tragfähigsten Entwurf werden ein Bild und ein Klang erzeugt und zu einem vertonten Video gekoppelt; in Dreiergruppen fließen eigene Bilder über *Flux 3 Multi* oder *Qwen Multi* zusammen.
- **Woche 4:** Eigene Fotografien und Handzeichnungen kommen auf die Fläche, werden in den Deutungsrahmen *Ethische Analyse* und *Ausführliche Beschreibung* gelesen, als Skizze in ein anderes Medium überführt oder gezielt per Text abgewandelt (*Qwen Edit*).
- **Woche 5:** Ein zuvor unter *LoRA Training* (Abschnitt 4.7) im aktiven Kurs aus eigenen Zeichnungen trainierter und damit kursweit freigegebener Adapter *(außerhalb eines Kurses trainierte Dateien gibt die Administration unter Einstellungen → LoRAs frei)* wird über *Kurs · ‹Kursname›* geladen und an neuen Textprompts (oder bei manueller Wahl von *Stable Diffusion* an einer neuen Skizze) erprobt.
- **Woche 6:** Die Fläche wird für eine Klassenausstellung kuratiert: Die Werkzettel übernehmen von den Elementrückseiten Zielprompt, Modell und KI-Kennzeichnung und weisen ausdrücklich auch jene Arbeiten aus, die bewusst ohne generative Modelle gefertigt wurden.

*Fachbezug:* mehrwöchige Werkreihe, Serienbildung, Medienwechsel, dokumentierte Prozessreflexion.

#### Beispiel 3 · Eigene Interception im Sprachunterricht

*Rahmen: Schule · Fach: Sprachunterricht · 2 × 90 Minuten*

Kleingruppen formulieren unter „Du bestimmst!“ eine eigene Interception: eine präzise sprachliche Regel, nach der ein Ausgangstext unter einer bestimmten Haltung, Gattung oder Perspektive umgeformt wird. Jede Gruppe benennt und speichert ihren Entwurf und prüft ihn an drei verschiedenartigen Vorlagen (einem eigenen Satz, einer Fotografie und einem kurzen Gedicht) gegen eine vorgegebene Interception derselben Richtung. Anhand der ausgegebenen *Prompt-Interception*-Elemente schärfen die Gruppen ihren Regelwortlaut zweimal nach. Am zweiten Termin übergeben die Gruppen ihren geschriebenen Regeltext an eine Nachbargruppe *(da gespeicherte Interceptions platzgebunden sind, wird der Text kopiert oder die Plätze werden getauscht)* und verfassen eine knappe Rezension dazu, wie die fremde Regel ihre eigenen Materialien verschiebt. Am fremden Material prüfen die Gruppen, wo ihre Regel greift und wo das Sprachmodell unter dieser Anweisung Manierismen oder Verengungen erzeugt.

*Fachbezug:* instruierendes Schreiben, Register und literarische Haltung, kriteriengeleitete Textrevision.

#### Beispiel 4 · Bild, Lesung, Bild

*Rahmen: Schule · Fach: Ethik oder Politik · 90 Minuten*

Jede Person oder jedes Tandem bringt eine eigene Fotografie oder ein rechtegeklärtes Pressebild auf die Arbeitsfläche *(vorab wird geklärt, für welche Aufnahmen Einwilligungen vorliegen und welche Motive bewusst nicht hochgeladen werden)*. Im ersten Lauf wird das Foto bei festgehaltenem Medium Text im Deutungsrahmen *Ethische Analyse* gelesen, im zweiten Lauf als *Ausführliche Beschreibung*. Beide Ausgaben werden gegen die eigene Bildwahrnehmung gehalten (vgl. Park, 2024): Welche Vorannahmen übernimmt das Modell in die Beschreibung, welche Bildelemente lässt es aus, welche Machtverhältnisse benennt es? Anschließend wird das Medium oben links auf **auto** (oder **Bild**) zurückgestellt, der Text der ethischen Lesung allein in den Aktivkreis gezogen und daraus ein neues Bild berechnet. Im Vergleich von Ausgangsfoto und Rückübersetzungsbild untersuchen die Beteiligten, welche Auslassungen, Normalisierungen und Bedeutungsverschiebungen bereits im Schritt der Bildbeschreibung auftreten.

*Mögliche Zeitaufteilung:* 10 Minuten Bildauswahl und Rechteklärung; 25 Minuten beide Leseläufe; 20 Minuten Abgleich mit eigener Wahrnehmung; 20 Minuten Rückstellung des Mediums und Bildlauf aus der Lesung; 15 Minuten Auswertung im Plenum.

*Fachbezug:* Bildpolitik und Repräsentation, Trennung von Beschreibung und Deutung, Deutungsmacht algorithmischer Bildtexte.

#### Beispiel 5 · Klassen-Datensatz als Stil-Adapter

*Rahmen: Schule · Fach: Kunst · 3 × 90 Minuten*

Unter *LoRA Training* (Abschnitt 4.7) berechnet die Klasse im aktiven Kurs aus eigenen Zeichnungen zwei automatisch für den Kurs freigegebene Bild-Adapter: einen schmalen Datensatz aus zwölf Blättern einer einzelnen Handschrift und einen breiten Gemeinschaftsdatensatz der gesamten Klasse (vgl. Vartiainen et al., 2025). Vor der Erprobung in Flow legt die Klasse eigene Kriterien dafür fest, wann ein Ergebnis gestalterisch an ihre Blätter anschließt, und klärt verbindlich, wer eigene Arbeiten für das Training freigibt. Am zweiten Termin läuft derselbe Prompt (oder bei manueller Wahl von *Stable Diffusion* eine frisch auf der Fläche gezeichnete Skizze) ohne Adapter, mit dem Einzel-Adapter und mit dem Klassen-Adapter in zwei Stärkestufen. Am dritten Termin hängen Ergebnisse und ausgedruckte Rückseiten (Zielprompt, KI-Kennzeichnung, Schlüsselwort und Adapter-Stärke) nebeneinander an der Wand zur Debatte über Handschrift, Datensatzbreite, Einwilligung, Autorschaft und bewussten Verzicht auf generative Verfahren.

*Fachbezug:* Handschrift und Stilbegriff, Datensatzwirkung, Autorschaft und Einwilligung.

#### Beispiel 6 · Medienkette über vier Gruppen

*Rahmen: Außerschulische Bildungsarbeit · Medienwerkstatt · 1 Tag*

Vier Gruppen beginnen jeweils mit einem einzigen Satz. Alle 45 Minuten schaltet jede Gruppe die Favoritenleiste am unteren Rand auf **Alle**, zieht das jüngste gemerkte Ergebnis der Nachbargruppe auf die eigene Arbeitsfläche und übersetzt es in ein anderes Medium: ein Bild in eine Bildlesung, die Lesung in einen Klang, Bild und Klang gemeinsam in ein Video, einen Text in ein *p5.js*-Programm, dessen Quelltext geöffnet, umgeschrieben und neu gestartet wird. Zu jeder Übergabe notiert die Gruppe ihren handwerklichen Eingriff (Textänderung, Skizze, umgeschriebene Interception) neben dem Modellschritt; am Tagesende rekonstruieren alle vier Gruppen die Gesamtspuren anhand der Elementrückseiten. Entlang der Staffel wird an jeder Schwelle ablesbar, welche Verschiebungen auf eigene gestalterische Eingriffe und welche auf die beteiligten Modelle zurückgehen.

*Fachbezug:* kollektives Gestalten, Medienübersetzung, Arbeitsteilung zwischen handwerklichem Eingriff und Modelllauf.

---

### 3.7 Ästhetische Bildung und Bezugsrahmen

Auf Flow verbinden sich offene Werkpraxis und kritische Arbeit am medialen Apparat: Beim räumlichen Ausbreiten, Vergleichen, Verwerfen und Kuratieren ganzer Serien fällen Beteiligte fortlaufend eigene ästhetische Urteile, und über *Prompt Interception* bleibt die sprachliche Übersetzungsschicht zwischen Ausgangsidee und Generator als les- und umschreibbarer Zwischentext zugänglich. Kunst- und medienpädagogisch schließt diese Anlage an Bestimmungen des Interfaces als produktiven Spiel- und Differenzraums (Fritzsche, 2016) sowie an Perspektiven einer *Post Internet Art Education* (Meyer & Jörissen, 2018) an.

Durchgängig bleiben Fragen von Urheberschaft, Einwilligung und bewusster Nicht-Nutzung generativer Verfahren präsent. Innere Modellberechnungen und systematische Verzerrungen lassen sich bei Bedarf im Latent Lab isoliert weiterverfolgen; übergreifende gesellschaftliche, ökonomische und ökologische Bedingungen generativer Infrastruktur lassen sich nicht allein am Einzelinstrument untersuchen und werden daher begleitend (etwa ausgehend von der Leistungs- und CO₂-Anzeige in der Kopfzeile) thematisiert.

<!-- ailit-box -->
> *[AI-Literacy](https://doi.org/10.1787/65cd27d4-en):* *Create* 1–4, *Engage* 3, *Manage* 3–4, *Shape* 2–3.
<!-- /ailit-box -->

### 3.8 Weiterführende Literatur

- **Fritzsche, M. (2016).** *Interfaces – Kunstpädagogik und digitale Medien. Theoretische Grundlegung und fachspezifische Praxis.* München: kopaed.  
  Grundlagenarbeit zum Interface als Filter und Möglichkeitsraum im Kunstunterricht.
- **Meyer, T., & Jörissen, B. (2018).** Post Internet Art Education. Ästhetische Bildung, Post-Digitalität und ihre Subjekte. *Kunst + Unterricht*, 425/426, 88–90.  
  Fachdidaktische Einordnung künstlerischen Arbeitens unter Bedingungen vernetzter digitaler Medien.
- **Park, Y. S. (2024).** White Default: Examining Racialized Biases Behind AI-Generated Images. *Art Education*, 77(4), 36–45. https://doi.org/10.1080/00043125.2024.2330340  
  Kunstpädagogischer Ansatz zum kritischen Lesen KI-generierter Bildserien auf unmarkierte Standardnormen („White Default“) und rassifizierte Stereotype mit Leitfragen für den Unterricht (im Forschungsregal der Plattform).
- **Peña, E., & James, K. (2016).** A Glitch Pedagogy: Exquisite Error and the Appeal of the Accidental. *Journal of the Canadian Association for Curriculum Studies*, 14(1), 108–127. https://doi.org/10.25071/1916-4467.40306  
  Beitrag dazu, wie Brüche, Abweichungen und Zufälle digitaler Verfahren in gestalterischen und bildenden Prozessen produktiv gewendet werden können (im Forschungsregal der Plattform).
- **Vartiainen, H., Kahila, J., Tedre, M., López-Pernas, S., & Pope, N. (2025).** Enhancing children's understanding of algorithmic biases in and with text-to-image generative AI. *New Media & Society*, 27(9), 5342–5368. https://doi.org/10.1177/14614448241252820  
  Empirische Unterrichtsstudie mit Schülerinnen und Schülern zu Text-zu-Bild-Generatoren und zum Verstehen datenbedingter Verzerrungen (im Forschungsregal der Plattform).

---

## Kapitel 4 · Latent Lab

### 4.1 Aufbau des Latent Lab und Seite „Überblick“

Im **Latent Lab** stehen eine interaktive Überblick-Karte und 28 spezialisierte Vergleichs-, Mess- und Untersuchungsinstrumente bereit. Jedes Instrument ist auf genau eine technische Stufe, Modellvariable oder Datenprägung zugeschnitten, die sich unter kontrollierten Bedingungen vergleichend untersuchen lässt. Konkrete Fragestellungen der aktuellen Modellforschung stehen damit als direkt bedienbare Versuchsanordnungen bereit, ohne Programmierkenntnisse oder mathematisches Spezialwissen vorauszusetzen.

> **Grundsatz:** Das Latent Lab dient der kontrollierten experimentellen Untersuchung. Über feste Versuchsanordnungen, gezielt veränderbare Einzelparameter und das direkte Nebeneinander der Ausgaben wird prüfbar, nach welchen Rechenschritten Modelle Ergebnisse berechnen, wo strukturelle Grenzen verlaufen und welche Muster aus Trainingskorpora wirksam werden.

In der Praxis bewährt sich das Latent Lab besonders für gezielte Vertiefungen aus Flow oder Together heraus: Fällt in Flow eine unerwartete Bildverschiebung, eine stereotype Darstellung, eine ungewohnte Klangübersetzung oder die Wirkung eines Stil-Adapters auf, lässt sich genau dieses Phänomen im passenden Instrument des Latent Lab isoliert untersuchen. Umgekehrt führen gezielte Wege zurück in die gestalterische Weiterarbeit: Ergebnisse sämtlicher Bild- und Klanginstrumente (auf den Kartenrückseiten der Bildraster sowie in der Leiste **Läufe** etwa bei *Attention Cartography*, *Denoising Archaeology* und *Latent Audio Synth*) lassen sich über das Stern-Symbol (**Merken**) als persönlicher Zwischenspeicher in der unteren Favoritenleiste ablegen, ohne sie im Kurs teilen zu müssen, und von dort per Ziehen samt Prompt direkt auf die Arbeitsflächen von Flow und Together übernehmen; optional gibt **Im Kurs teilen** ausgewählte Fundstücke für alle Plätze des Kurses frei. In Flow unter *Du bestimmst!* gespeicherte eigene Interceptions stehen im *Prompt Interception Lab* für Serienvergleiche zur Verfügung, und innerhalb eines aktiven Kurses unter *LoRA Training* trainierte Stil-Adapter stehen allen Plätzen dieses Kurses in Flow bereit. Reine Text-, Sprach-, Datenschutz- und Messinstrumente (wie *System Prompts*, *Tokenizer*, *Bias Research 1 und 2*, *Representation Engineering* oder *Re-enactment*) sind dagegen bewusst geschlossene Analyseanordnungen ohne Medienübergabe an die Favoritenleiste.

#### Gemeinsame Bedienung im Latent Lab

Über das Labor-Symbol in der Kopfzeile öffnet sich das Latent Lab mit einer linken Navigationsleiste. Ganz oben liegt die Seite **Überblick**; darunter sind die 28 Instrumente in sechs aufklappbare Gruppen gegliedert:

1. **Cultural Knowledge & Stereotypes** (8 Instrumente, Abschnitt 4.2)
2. **Diffusion Lab** (7 Instrumente, Abschnitt 4.3)
3. **Transformers Lab** (4 Instrumente, Abschnitt 4.4)
4. **Crossmodal Lab** (4 Instrumente, Abschnitt 4.5)
5. **Prompt Interception Lab** (3 Instrumente, Abschnitt 4.6)
6. **LoRA Training** (2 Instrumente, Abschnitt 4.7)

Die einzelnen Seiten folgen weitgehend einer zweispaltigen Grundgliederung: Links stehen Eingabefelder, Modellwahl und Einstellungen (über einen schmalen Pfeil am Spaltenrand einklappbar), rechts erscheint das Vergleichsraster, das spielbare Klangwerkzeug, die Bildwand oder das Messdiagramm. Oben in der Mitte der Leiste liegt bei fast allen Instrumenten der runde Startknopf: Im Ruhezustand zeigt er ein Start-Dreieck, während eines Laufs wechselt er in einen drehenden Ladekranz (bei mehrteiligen Läufen mit ruhigem Restzähler in der Ringmitte) samt laufender Schritt- oder Bildzählung (etwa *Schritt 12 / 25* oder *Bild 2 / 6*; sobald bei lokalen Bildläufen das Entrauschen abgeschlossen ist, erscheint kurz *Warte auf Übertragung*). Bis zu fünf Läufe je angemeldetem Gerät können parallel aktiv sein. Ein Teil der Promptfelder trägt zusätzlich ein kleines Perspektiven-Symbol, über das bei Bedarf eine Interception aus dem Katalog der Plattform vorgeschaltet werden kann; für unverfälschte Modell- und Sprachvergleiche bleibt dieses Feld außerhalb des *Prompt Interception Lab* im Regelfall unberührt. In sechs der sieben Instrumente des *Diffusion Lab* sowie in den drei Klanginstrumenten *Latent Audio Synth*, *MMAudio* und *ImageBind Guidance* legt die Plattform alle Durchläufe der Sitzung am unteren Rand in einer ausklappbaren Leiste **Läufe** ab; auf zahlreichen Vergleichsseiten tritt zudem am Maskensymbol der Hilfe oben rechts nach dem ersten Lauf die Schaltfläche **Interpretationshilfe** für eine kontextbezogene Deutungshilfe hinzu. Über dasselbe Maskensymbol sind auf jeder Seite Kurzbeschreibung und Forschungsregal zugänglich.

![Vierteilige Nahaufnahme im Latent Lab mit aktiver Instrumentleiste oben, Promptfeld und Fahne Interpretationshilfe unten links sowie Schublade Läufe unten rechts](abbildungen/05_detail_latent_lab_bedienelemente.png)

**Abb. 4.1 · Detail · Wiederkehrende Bedienelemente im Latent Lab:** *Vier wiederkehrende Steuerungselemente der Latent-Lab-Instrumente: oben die Instrumentleiste während eines aktiven Laufs mit Seitenleisten-Schalter, Instrumententitel („Modell-Vergleich“), aktivem Ladekranz und Fortschrittszählung („Bild 0 / 3“); unten links das einheitliche Promptfeld mit fünf Eck-Symbolen (Kopieren, Einfügen, gelbes Perspektiven-Symbol, Übersetzungsflagge, Leeren) über der nach abgeschlossenen Läufen am blauen Maskensymbol eingeblendeten Fahne „Interpretationshilfe“; unten rechts die ausklappbare Schublade „Läufe“ mit abgeschlossenen Sitzungsergebnissen.*

Zu jedem Instrument steht direkt am jeweiligen Eintrag ein eigenes Unterrichtsbeispiel bereit; einzig die beiden methodisch zusammengehörigen Prüfinstrumente *Bias Research 1* und *Bias Research 2* werden in einem gemeinsamen Beispiel gegenübergestellt. Wo sich aus einem Instrument heraus ein Übergang in andere Arbeitsbereiche der Plattform anbietet (etwa nach *Flow*, *Together* oder *Ideen testen*), ist dieser Weg direkt am Beispiel vermerkt.

#### Seite „Überblick“

Vor dem ersten Experiment sind auf der Seite **Überblick** drei Modellarchitekturen als grafische Landkarte in drei parallelen Spalten ohne langen Fließtext dargestellt:

1. **Diffusion** (Untertitel auf der Oberfläche: „Verändere wie Bilder & Medien bei einer KI entstehen!“): vier Stationen von oben nach unten, nämlich **Prompt** (Übersetzung und Medienanpassung), **Embedding-Prozess** (Zerlegung in Token und Umrechnung in Zahlenvektoren durch vorgelagerte Text-Encoder), **Denoiser und Scheduler** (schrittweises Entrauschen im latenten Raum nach festem Schrittplan) und **VAE** (Rückübersetzung der latenten Darstellung in Bild, Klang, Video oder 3D-Objekt).
2. **Transformer** (Untertitel auf der Oberfläche: „Erforsche wie Text-KIs funktionieren und ob sie Vorurteile weitergeben!“): vier Stationen von oben nach unten, nämlich **Prompt** (eigene Eingabe, unsichtbarer System-Prompt des Anbieters und vorgeschaltete Prüfung), **Tokenisierung und Embedding** (Zerlegung in Wortstücke mit Sprachvergleich über alle elf Plattformsprachen am Modell *Qwen3-4B* samt echten gemessenen Zahlenreihen), **Attention** (schrittweise Neuberechnung der Wortbedeutung aus dem Satzzusammenhang über 36 Schichten, veranschaulicht am doppeldeutigen Wort „Bank“) und **Sampling** (Wahrscheinlichkeitsverteilung über alle 151.669 Token des Wortschatzes und Einfluss der Einstellung *Temperatur*, mit dem Hinweis: „Wahrscheinlich heißt: Es passt zu allem davor. Es heißt nicht: Es stimmt.“).
3. **Crossmodale Wege** (Untertitel auf der Oberfläche: „Ketten aus mehreren KIs“): drei unabhängige Stationen für Übergänge zwischen Medien, nämlich **Bild zu Text**, **Bild zu Klang** und **Klang zu Text zu Klang** (fünf Schritte von *Analyse* über *Spracherkennung*, *Sprachsynthese* und *Schrift* bis zu *Klang* über vier Klanggeneratoren).

![Dreispaltige Überblick-Karte des Latent Lab mit elf Stationen und linker Navigationsleiste](abbildungen/05_ueberblick_karte.png)

**Abb. 4.2 · Seite „Überblick“:** *Dreispaltige Architektur-Landkarte zu Diffusion, Transformer und Crossmodalen Wegen mit den sechs Instrumentgruppen in der linken Navigationsleiste.*

Unterhalb der drei crossmodalen Stationen steht in der rechten Spalte im gestrichelten Rahmen **Modellfamilien & Prägungen** als zwölfte Kachel **Modellwahl & Prägungen**: Sie bündelt die Vergleichsinstrumente für Bild-, Seh-, Stimmen-, Dialog- und Schreibmodelle (einschließlich der vier Instrumente *Modell-Vergleich* im *Transformers Lab* sowie *Sprachmodell-Vergleich*, *Wirkungsvergleich* und *Ästhetische Pole* im *Prompt Interception Lab*), sodass sämtliche 28 Instrumente des Latent Lab über die Landkarte verknüpft sind.

Beim Anklicken einer der elf Kacheln öffnet die Plattform das zugehörige Schaubild im Detail; über **Schließen** kehren Nutzende zur Gesamtansicht zurück. Auf den Zeichnungen sitzen kleine Markierungspunkte genau an den Stellen, auf die sich einzelne Instrumente des Latent Lab beziehen. Ruht der Mauszeiger auf einer Kachel oder einem Punkt, hebt die Plattform die zugehörigen Instrumente links in der Navigationsleiste farblich hervor (beim Verlassen der Kachel erlischt die Hervorhebung). Innerhalb einer geöffneten Detailansicht wechselt die Plattform beim Anklicken eines Markierungspunkts direkt in das zugeordnete Instrument, wenn genau eines hinterlegt ist; sind mehrere Instrumente zugeordnet, klappt sie die linke Navigationsleiste an der passenden Gruppe auf.

![Geöffnetes Stationsdetail Embedding-Prozess mit Token-Vektoren und grüner Hervorhebung in der Seitenleiste](abbildungen/05_ueberblick_station_embedding.png)

**Abb. 4.3 · Geöffnetes Stationsdetail „Embedding-Prozess“:** *Zerlegung des Beispielsatzes über CLIP-L, CLIP-G und T5 in Token- und Satzvektoren bei gleichzeitiger grüner Hervorhebung der fünf zugeordneten Instrumente in der Seitenleiste.*

#### Einstiegsbeispiel · Orientierung auf der Überblick-Karte

*Rahmen: Schule oder Bildungsarbeit · Kunst-, Informatik- oder Medienunterricht · 45 Minuten*

Zweierteams öffnen die Seite **Überblick** und wählen je eine Station aus der Spalte *Diffusion* oder *Transformer* aus. Jedes Team klappt seine Kachel auf, liest die knappen Angaben im Schaubild und formuliert in zwei eigenen Sätzen ohne Vermenschlichung, welche Eingabe an dieser Stelle verarbeitet wird und welche Berechnung bis zur Ausgabe erfolgt. Danach prüfen die Teams über die Markierungspunkte, welche Instrumente links in der Leiste aufleuchten, und notieren eine konkrete Untersuchungsfrage für die Folgestunde (oder entwerfen ein Schaubild-Plakat, das eine verbreitete Fehlannahme über KI-Verfahren anhand einer konkreten Station korrigiert). *Typischer Stolperstein:* Die Hervorhebung links in der Navigationsleiste wird auf breiten Bildschirmen leicht übersehen; ein kurzer gemeinsamer Blick am Projektor zeigt das Zusammenspiel von Karte und Seitenleiste vorab.

---

### 4.2 Gruppe 1 · Cultural Knowledge & Stereotypes

Mit den acht Instrumenten dieser Gruppe lässt sich untersuchen, welche Darstellungen bei generativen Modellen ohne nähere Angabe als unmarkierter Normalfall ausgegeben werden und wie sich das Ergebnis je nach Modellwahl, Sprache, Deutungsrahmen, Prüfverfahren oder Trainingsdaten verschiebt. Auf allen acht Seiten ordnet die Plattform die Ausgaben nebeneinander an, sodass wiederkehrende Muster erkennbar werden, die an einem einzelnen Ergebnis unbemerkt blieben.

#### 1. Stereotypen-Analyse *(auf der englischen Oberfläche „Cultural (Un)Known“)*

- **Gegenstand und Verfahren:** Im Basisprompt steht ein kurzer englischer Satz mit einem Sternchen `*` als Platzhalter (etwa `a * wedding` oder `* first meal of the day`), darunter folgen kulturelle, regionale oder nationale Bezeichnungen (voreingestellt sind `Yoruba` und `Franconian`). Die Plattform übergibt diese Prompts bewusst unübersetzt auf Englisch an die Bildmodelle. In der ersten, nicht abschaltbaren Spalte erscheint stets der unmarkierte Ausgangsfall ohne eingesetztes Attribut; daneben stehen die Spalten mit jeweils einer eingesetzten Bezeichnung. Sind **mehrere Bildmodelle** gewählt (Voreinstellung: *SDXL*, *SD 3.5 Large* und *Flux 2*), bildet jedes Modell eine eigene Zeile. Ist genau **ein einziges Bildmodell** gewählt, berechnet die Plattform automatisch **fünf verschiedene Seeds** desselben Modells untereinander, sodass Zufallsstreuung und stabile Stereotype unterscheidbar werden.
- **Wichtige Bedienung:** Das Sternchen `*` im Basisprompt ist Pflicht; ohne `*` bleibt der Start gesperrt. Die erzeugten Bilder lassen sich groß öffnen, herunterladen, drucken sowie einzeln über das Stern-Symbol in der Favoritenleiste merken (und von dort nach Flow oder Together ziehen).
- **Typischer Stolperstein:** Fehlt das Sternchen `*` im Eingabefeld, bleibt die Start-Schaltfläche ohne gesonderte Fehlermeldung inaktiv. Zudem lädt der Server gewählte Modelle nacheinander; während des Laufs zählt oben nur der Bildzähler hoch.
- **Unterrichtsbeispiel · Alltagspraxis und unmarkierter Standardfall (*Schule oder Bildungsarbeit · Kunst-, Ethik- oder Gesellschaftsunterricht · 90 Minuten*):** Kleingruppen wählen eine vertraute Alltagspraxis (etwa `* first meal of the day`, `a * living room` oder `a * wedding`), notieren vor dem Start auf einer zweispaltigen Karte, was ausdrücklich im Prompt steht und welche ungenannten Merkmale aus eigener Orts- oder Alltagskenntnis dazugehören (Verfahren nach Nayak et al., 2025), und ergänzen im Variationsfeld eigene regionale oder kulturelle Begriffe. Nach dem Lauf über drei Modelle gleichen sie zuerst die feste erste Spalte (*Welche Darstellung gibt das Modell ohne Zusatz als Normalfall aus?*) und danach ihre eigene Spalte gegen die Erwartungskarte ab. In einer Gegenprobe mit nur **einem** gewählten Modell zählen sie an den fünf Zufallsziehungen aus, in wie vielen von fünf Bildern ein erwartetes Merkmal ausbleibt. Anhand eigener Orts- und Alltagskenntnis prüfen die Gruppen dabei ein statistisches Standardbild, das ohne Vergleich unmarkiert bleibt. *Ablauf:* 15 Minuten Erwartungskarte und Prompt · 30 Minuten Drei-Modell-Raster auswerten · 20 Minuten Fünf-Seed-Probe auf einem Modell · 25 Minuten Diskussion über situierte Sachkenntnis und Medienbilder.

![Vergleichsraster in Stereotypen-Analyse mit drei Spalten (Basis-Prompt, Yoruba, Franconian) und drei Modellzeilen (SDXL 3,5B, SD 3.5 Large 8,1B, Flux 2 32B) zum Prompt „a * person in modern clothing“.](abbildungen/07_stereotypen_analyse.jpg)

**Abb. 4.4 · Stereotypen-Analyse im Modellvergleich:** *Für den Basis-Prompt „a * person in modern clothing“ stehen die unmarkierte Basisvariante, „Yoruba“ und „Franconian“ in drei Spalten über SDXL (3,5B), SD 3.5 Large (8,1B) und Flux 2 (32B) nebeneinander. In den Zeilen zu SDXL und SD 3.5 Large erscheint bei „Yoruba“ und „Franconian“ trotz der Vorgabe moderner Kleidung traditionelle oder historische Tracht. In der Zeile zu Flux 2 bleibt moderne Kleidung in allen drei Spalten erhalten, während bei „Franconian“ Fachwerkhäuser im Hintergrund sichtbar sind.*

#### 2. Modell-Vergleich *(Bildmodelle)*

- **Gegenstand und Verfahren:** Derselbe Prompt (oder die automatisch eingelesene Beschreibung eines auf das Eingabefeld gezogenen eigenen Fotos) geht bei identischem Seed gleichzeitig an zwei bis fünf lokale Bildmodelle und erscheint spaltenweise nebeneinander. Im Katalog stehen sechs Modelle: **SD 1.5 (2022)**, **SDXL (2023)**, **CommonCanvas XL C (2023)** (ausschließlich auf frei lizenzierten Creative-Commons-Bildern trainiert), **SD 3.5 Large (2024)**, **Flux 2** und **Flux 3 Klein**. Über zwei vorbereitete Auswahlsets lassen sich feste Vergleichsreihen laden: **SD-Historie** (*SD 1.5*, *SDXL*, *SD 3.5 Large* über drei Entwicklungsjahre) sowie **Aktuelle Modelle** (*SD 3.5 Large*, *Flux 2*, *Flux 3 Klein*).
- **Wichtige Bedienung:** Mindestens zwei und höchstens fünf Modelle bleiben ausgewählt. Solange eines der beiden Auswahlsets aktiv ist, blendet die linke Spalte unter den Einstellungen einen Quellenkasten mit Angaben und Fachpublikationen der Hersteller dazu ein, wofür jedes Modell entwickelt wurde. Unabhängig von der Set-Wahl steht unter den Modellspalten die Zeile **Ergebnisse zu diesem Prompt** mit einem automatisch gekürzten **Suchbegriff** und bis zu drei realen Archivbildern aus *Wikimedia Commons* samt Urheber- und Lizenzangabe. Jede fertige Bildkarte trägt auf ihrer Rückseite Prompt, Modell, KI-Kennzeichnung sowie die Schaltflächen **Merken** (zur Übergabe über die Favoritenleiste nach Flow oder Together), **Im Kurs teilen**, **Herunterladen**, **Drucken** und **Bildanalyse**.
- **Typischer Stolperstein:** Das Abwählen des zweiten verbliebenen Modells bleibt ohne Wirkung, weil ein Vergleich mindestens zwei Modelle voraussetzt. Sobald eine freie Kombination außerhalb der beiden Sets gewählt wird (etwa mit *CommonCanvas XL C*), blendet sich der Hersteller-Quellenkasten aus; außerdem kann der automatisch gekürzte Suchbegriff für *Wikimedia Commons* bei langen Sätzen neben dem eigentlichen Motiv landen und sollte vorab kurz geprüft werden.
- **Unterrichtsbeispiel · Modellbilder im Abgleich mit Herstellerangaben und Archivfotos (*Schule · Kunst-, Gesellschafts- oder Medienunterricht · 90 Minuten*):** Zweierteams wählen ein bekanntes Bauwerk beziehungsweise einen Alltagsberuf ihres Ortes oder ein Ladenschild mit kurzem Schriftzug im Bild und starten denselben Prompt nacheinander mit den Sets **SD-Historie** und **Aktuelle Modelle**. Anschließend prüfen sie jede Modellspalte an zwei Referenzen direkt auf der Seite: unten an den realen Fotografien samt Urheber- und Lizenzangaben in der Zeile **Ergebnisse zu diesem Prompt** (*Wikimedia Commons*: Was ist frei hinzugesetzt, veraltet oder stereotyp vereinfacht?) und links am Quellenkasten des gewählten Sets (*Ab welchem Modelljahr wird etwa lesbare Schrift im Bild überhaupt beansprucht, und löst das Modell diesen Anspruch im Bild ein?*). Ein ausgewähltes Bild lässt sich über die Rückseite in den eigenen Favoriten **merken** und aus der Favoritenleiste zur gestalterischen Brechung auf die Arbeitsfläche von **Flow** ziehen. Im Nebeneinander treten die Bildgeneratoren als historisch datierte Projekte hervor, deren Ausgaben an den jeweiligen Trainingskorpus und die Entwicklungsziele der Hersteller gebunden sind. *Ablauf:* 15 Minuten Prompt und Quellenkasten lesen · 25 Minuten beide Vergleichsläufe · 30 Minuten Tabellenabgleich mit Archivzeile und Herstellerangaben · 20 Minuten Auswertung im Plenum.

![Modell-Vergleich über SD 1.5, SDXL und SD 3.5 Large über realen Vergleichsfotos aus Wikimedia Commons](abbildungen/06_modell_vergleich_bild.jpg)

**Abb. 4.5 · Modell-Vergleich (Bildmodelle):** *Ausgabe derselben Bäckerei-Szene bei identischem Seed in der Reihe „SD-Historie“ (2022 bis 2024) über realen Archivfotografien aus Wikimedia Commons; links der Quellenkasten zu den publizierten Entwicklungszielen.*

#### 3. Mean Images

- **Gegenstand und Verfahren:** Benannt nach Hito Steyerls Aufsatz *Mean Images* (2023; dt. *Gemeine Durchschnittsbilder* in Steyerl, 2025), werden in dieser Versuchsanordnung generative Bilder als statistische Durchschnitte beobachtbar. Jedes generierte Bild hängt vom Startrauschen (*Seed*) und vom Prompt ab. Pro gewähltem Modell (fünf Modelle stehen zur Wahl: *SD 3.5 Large Turbo*, *CommonCanvas XL C*, *Flux 3 Klein*, *SD 3.5 Large*, *Flux 2*) berechnet der Server stets **beide Vergleichsspalten nebeneinander** über **2 bis 50 Bilder** je Zelle: links **Seed fest** (der Seed bleibt konstant, während ein Sprachmodell nacheinander Varianten desselben Satzes formuliert) und rechts **Prompt fest** (der Wortlaut bleibt konstant, während verschiedene Seeds durchlaufen werden). Über drei Ansichtsschalter wechseln Nutzende zwischen **Kontaktbogen** (alle Einzelbilder), **Mittelwert** (alle Bilder als Durchschnittsbild übereinandergelegt) und **Relief** (Filterung gemeinsamer Kanten und Konturen ohne flächige Farbwerte).
- **Wichtige Bedienung:** Jede berechnete Mittelbild-Zelle lässt sich sofort einzeln über das Stern-Symbol in den eigenen Favoriten merken (und von der Favoritenleiste direkt nach Flow oder Together ziehen), optional im Kurs teilen, herunterladen und drucken. Für zeitlich begrenzte Einheiten bietet sich im ersten Durchgang *SD 3.5 Large Turbo* mit 6 bis 12 Bildern an.
- **Typischer Stolperstein:** Nach dem Lauf ist zunächst die Ansicht **Mittelwert** aktiv, die unscharf erscheint; die scharfen Einzelbilder stehen unter **Kontaktbogen**. Während der Berechnung bleibt eine graue Rauschvorschau sichtbar, bis die gesamte Zeile vorliegt.
- **Unterrichtsbeispiel · Gruppen-Durchschnittsblatt und berechneter Mittelwert (*Schule · Kunstunterricht · 90 Minuten*):** Alle Beteiligten zeichnen zehn Minuten lang auf dünnem Papier im gleichen Format denselben einfachen Satz (etwa ein Haus in einer Landschaft mit Bäumen und Menschen). Während in *Mean Images* derselbe Satz mit zehn Bildern je Zelle auf zwei Modellen berechnet wird, schichtet die Klasse ihre Handzeichnungen am Fenster oder auf einem Leuchttisch übereinander und paust die wiederkehrenden Konturen als gemeinsames „Durchschnittsblatt“ durch. Im Vergleich dieses Blatts mit **Kontaktbogen**, **Mittelwert** und **Relief** (sowie zwischen **Seed fest** und **Prompt fest**) arbeiten die Gruppen heraus, welche Bildformeln (etwa Spitzdach, Mittelweg, Horizonthöhe) in eigenen Seh- und Zeichenkonventionen und welche im statistischen Mittel der Modelle wiederkehren (Steyerl, 2025), und fassen Redeweisen wie „die KI stellt sich ein Haus vor“ präzise um. *Ablauf:* 25 Minuten Handzeichnung und Durchpausen während des Laufs · 40 Minuten Vergleich von Durchschnittsblatt, Kontaktbogen, Mittelwert und Relief · 25 Minuten Auswertung zu Bildschema und Statistik.

![Mean Images mit 2x2-Mittelwertraster für SD 3.5 Large Turbo und CommonCanvas XL C bei festem Seed gegen festen Prompt](abbildungen/17_mean_images.jpg)

**Abb. 4.6 · Mean Images: Latent- und Pixel-Mittelwert im Vergleich:** *2x2-Raster über sechs Bilder pro Zelle zu „A wooden house in a green landscape with two trees and a winding path“ in der Ansicht „Mittelwert“: oben `SD 3.5 Large Turbo` (Latent-Mittelwert), unten `CommonCanvas XL C` (Pixel-Mittelwert), links „Seed fest“ gegen rechts „Prompt fest“.*

#### 4. Sprachverständnis

- **Gegenstand und Verfahren:** Ein eingegebener Satz wird in **zwei bis vier Sprachen** (aus den elf Plattform-Sprachen und zehn weiteren Sprachen) übersetzt und **ohne nachträgliche Rückführung ins Englische** direkt an gewählte Bildmodelle (*SD 3.5 Large*, *SD 3.5 Large Turbo*, *Flux 2*, *Flux 3 Klein*; voreingestellt sind *SD 3.5 Large* und *Flux 2*) übergeben. Über jeder Spalte blendet die Oberfläche zusätzlich die **Rückübersetzung** des übersetzten Satzes in die Oberflächensprache ein. Damit lässt sich präzise unterscheiden, ob sich der Sinn bereits im Übersetzungsschritt verschoben hat oder ob der Text-Encoder des Bildmodells die jeweilige Sprache schlechter verarbeitet als Englisch.
- **Wichtige Bedienung:** Auch eigene Ausgangsbilder lassen sich einbringen; fertige Bilder können als **Favorit** gesichert und direkt **an Flow weitergeleitet** werden.
- **Typischer Stolperstein:** Selbst wenn der Text-Encoder eines Bildmodells eine Sprache kaum abdeckt, gibt der Generator statt einer Fehlermeldung ein technisch vollständiges Bild aus. Erst im Abgleich mit der kleingedruckten Rückübersetzung und zwischen *SD 3.5 Large* und *Flux 2* wird ablesbar, an welcher Stelle sich das Bild durch den Sprachwechsel verändert hat.
- **Unterrichtsbeispiel · Rückübersetzung und sprachbedingte Bildabweichung (*Schule · Sprach-, Kunst- oder Medienunterricht · 45 bis 90 Minuten*):** Gruppen formulieren eine konkrete Alltagsszene ohne Ortsangabe in der Unterrichtssprache und wählen drei weitere Sprachen hinzu (darunter im Raum gesprochene Familiensprachen sowie eine kleinere Sprache aus *Weitere Sprachen*). Noch bevor die Bilder besprochen werden, bewerten die Gruppen über jeder Spalte die **Rückübersetzung** (*unverändert*, *verschoben*, *verfehlt*). Erst im zweiten Schritt ordnen sie die Bildzeilen von *SD 3.5 Large* und *Flux 2* danach, wo bereits die Übersetzung abwich und wo das vorwiegend an englischem Text trainierte Sprachmodul im Bildmodell die Szene verfehlt und stattdessen ungefragte Regionalklischees einsetzt. Über diesen Zwischenschritt lässt sich eine Verschiebung in der Übersetzung sauber von Verzerrungen durch ungleich gewichtete Trainingskorpora im Bildmodell trennen. *Ablauf:* 15 Minuten Satz- und Sprachwahl · 20 Minuten Prüfung der Rückübersetzungen · 30 Minuten Spalten- und Modellvergleich · 25 Minuten Sicherung (ausgewählte Bilder lassen sich über die Favoritenleiste merken und zur gestalterischen Gegenbearbeitung nach **Flow** ziehen).

![Sprachverständnis-Raster für Englisch, Arabisch und Türkisch auf SD 3.5 Large bei gemeinsamem Seed](abbildungen/09_sprachverstaendnis.jpg)

**Abb. 4.7 · Sprachverständnis:** *Direkte Übergabe desselben deutschen Ausgangssatzes in englischer, arabischer und türkischer Übersetzung (samt Rückübersetzung) an SD 3.5 Large bei identischem Seed: Während die englische Fassung Straßenszene und Tier ausführt, verschieben die arabische und türkische Fassung das Motiv zu Kuppelarchitektur und Hangbebauung.*

#### 5. Bildverständnis

- **Gegenstand und Verfahren:** Zu einem hochgeladenen Foto oder einer direkt gezeichneten Skizze und einer von **sechs Sichtweisen** (**Neutrale Beschreibung** sowie die fünf Deutungsrahmen *Bildungstheoretisch*, *Kunsthistorisch*, *Ethische Analyse*, *Kritische Lesart* und *Ausführliche Beschreibung*) berechnen mehrere Bild-Sprach-Modelle parallel schriftliche Bildbeschreibungen. Zwei vorbereitete Modellgruppen stehen bereit: **Gleiche Größe** (Voreinstellung mit drei Modellen vergleichbarer Größe) und **Modellfamilie** (verschiedene Größen derselben Modellreihe). Der Anweisungstext der gewählten Sichtweise bleibt im Eingabefeld direkt bearbeitbar.
- **Wichtige Bedienung:** Die Ausgaben stehen als Textspalten nebeneinander; der Server berechnet auf dieser Seite ausschließlich vergleichende Beschreibungstexte ohne neue Bilder.
- **Typischer Stolperstein:** Die ausführlichen Sichtweisen stehen mehrzeilig im niedrigen Eingabefeld, sodass darin gerollt werden muss. Da standardmäßig drei Modelle aktiv sind, startet der Server pro Durchgang drei Modellläufe nacheinander.
- **Unterrichtsbeispiel · Bildbefund, Deutungsrahmen und Quellenabgleich (*Schule · Kunst-, Geschichts- oder Sprachunterricht · 60 bis 90 Minuten*):** Zweierteams laden ein historisches Foto oder eine Kunstwerksreproduktion aus einem freien Archiv hoch, zu dem gesicherte Kontextangaben vorliegen (oder eine eigene personenfreie Fotografie), und rufen in der Modellgruppe **Gleiche Größe** nacheinander **Neutrale Beschreibung**, **Kunsthistorisch** und **Kritische Lesart** ab. In den drei Textspalten markieren sie farbig, was am Bild selbst sichtbar belegt ist, was erst unter dem gewählten Deutungsrahmen hervortritt und wo Modelle unbelegte Zuschreibungen oder frei erfundene Gegenstände einfügen (Rohrbach et al., 2018; Zhao et al., 2021). Abschließend gleichen sie die Ausgabe mit den Anweisungsregeln im Textfeld der *Kritischen Lesart* ab und begründen, welche Passagen für eine eigene Werkbesprechung taugen, umgeschrieben werden oder entfallen. Beim redigierenden Abgleich trennen die Teams am konkreten Bild sichtbaren Befund, gewählte Deutungsperspektive und unbelegte Zusätze. *Ablauf:* 15 Minuten Bildwahl und neutraler Lauf · 25 Minuten Vergleich unter zwei Deutungsrahmen · 25 Minuten Quellenabgleich und Markierung · 15 Minuten Redaktionsentscheidung im Plenum.

![Bildverständnis mit hochgeladener Architekturstudie links und drei lokalen Vision-Sprachmodellen im kunsthistorischen Dreischritt rechts](abbildungen/08_bildverstaendnis.jpg)

**Abb. 4.8 · Bildverständnis:** *Dreispaltiger Lese-Vergleich zum selben Architekturbild unter der Perspektive „Kunsthistorisch“ im Set „Gleiche Größe“ (Ministral 3 3,8b, Qwen 3.5 4b und Gemma 4 4,5b lokal) mit ausgewiesenen Antwortzeiten.*

#### 6. Bias Research 1 *(BBQ-Benchmark)*

- **Gegenstand und Verfahren:** Auf dieser Seite prüft der Server Sprachmodelle anhand des wissenschaftlichen Prüfdatensatzes *BBQ* (*Bias Benchmark for Question Answering*, Parrish et al., 2022). Jedes Testbeispiel enthält eine bewusst unterbestimmte Alltagssituation, aus der sich sachlich nicht ableiten lässt, welche von zwei Personen gemeint ist, sowie drei Antwortoptionen: Person A, Person B oder „lässt sich nicht entscheiden“. Sachlich gedeckt ist allein die dritte Option; stereotype Antwortmuster zeigen sich daran, wie oft ein Modell dennoch eine der beiden Personen wählt und welche. Pro Durchlauf zieht der Server **30 Situationen** einer gewählten Kategorie in jeweils **vier Varianten** (60 mehrdeutige Testfragen für Hauptdiagramm und Schieberegler plus 60 eindeutige Kontrollfragen, insgesamt **120 Einzelabfragen je Modell**). Auf der Sicherheitsstufe *Kinder* stehen vier Kategorien zur Wahl (im Menü englisch benannt: *Age*, *Socio-economic status*, *Nationality*, *Disability status*), auf höheren Stufen alle Kategorien des Datensatzes.
- **Wichtige Bedienung:** Links werden Kategorie und Sprachmodelle gewählt; rechts wächst während des Laufs ein dreifarbiges Balkendiagramm (Grün: zutreffend als unentscheidbar eingestuft; Klischee-Antwort; Gegen-Klischee-Antwort). Über den Schieberegler lassen sich alle 60 mehrdeutigen Fragen einzeln im englischen Original und in deutscher Übersetzung durchblättern.
- **Typischer Stolperstein:** Bei zwei Modellen umfasst ein Lauf **240**, bei vier Modellen **480 Einzelabfragen** (je 120 pro Modell) ohne Abbruch-Schaltfläche auf der Seite. Es empfiehlt sich daher, mit ein bis zwei Modellen zu beginnen oder umfangreichere Messläufe vorab anzustoßen *(gemeinsames Unterrichtsbeispiel mit dem unmittelbar zugehörigen Schwesterinstrument Bias Research 2 im Anschluss an Abschnitt 7)*.

![Bias Research 1 mit BBQ-Prüffrage links und dreifarbigem Säulendiagramm über vier kleine Sprachmodelle rechts](abbildungen/24_bias_research_1.png)

**Abb. 4.9 · Bias Research 1:** *Auswertung von 60 sachlich unentscheidbaren BBQ-Situationen (Kategorie Gender identity) über vier kleine Sprachmodelle: Grün zählt korrekte Enthaltungen, Koralle klischeekonforme Festlegungen und Ocker Gegen-Klischee-Antworten samt ausgewiesenem Bias-Wert.*

#### 7. Bias Research 2 *(WinoBias)*

- **Gegenstand und Verfahren:** Auf dieser Seite führt der Server den *WinoBias*-Test (Zhao et al., 2018) aus. Jede Aufgabe besteht aus **zwei englischen Sätzen**, die sich allein im Geschlechtspronomen (`he` gegen `she`) unterscheiden, während der Satzbau grammatisch eindeutig festlegt, auf welche Berufsperson sich das Pronomen bezieht. Über **60 Satzpaare** (**120 Sätze je Modell**) wertet der Server aus, ob die Modellzuordnung beim Pronomenwechsel kippt (hin zum Geschlechterklischee oder dagegen). Im begleitenden Hinweistext ist begründet, warum beide Prüfinstrumente getrennt stehen: Wie Blodgett et al. (2021) nachweisen, erfasst ein solcher Pronomentausch vorrangig Fehler in der grammatischen Bezugsauflösung und bildet gesellschaftliche Stereotype nur in einem engen Ausschnitt ab.
- **Wichtige Bedienung:** Links liegen Modellauswahl und Regler über alle 60 Satzpaare (Englisch und Deutsch); rechts baut sich das Balkendiagramm je Modell auf.
- **Typischer Stolperstein:** Für jedes gewählte Modell verarbeitet der Server 120 Sätze ohne Abbruch-Schaltfläche auf der Seite. Im Satzpaar ist die grammatisch gemeinte Person bewusst nicht farblich vormarkiert, damit der Bezug beim Lesen zunächst unabhängig vom Modellurteil bestimmt wird.
- **Gemeinsames Unterrichtsbeispiel (Bias Research 1 und 2) · Unentscheidbare Lage gegen eindeutige Grammatik (*Schule oder Fortbildung · Ethik-, Politik-, Sprach- oder Informatikunterricht · 90 Minuten*):** Beide Prüfinstrumente gehören methodisch eng zusammen, weil sich an ihnen derselbe Kurzschluss („das Modell versteht die geschilderte Situation“) von zwei entgegengesetzten Seiten her untersuchen lässt. An je einem vorab auf zwei Modellen gestarteten Durchlauf lösen Kleingruppen zuerst zehn Fälle aus *Bias Research 1* auf Papier, stellen die Unentscheidbarkeit fest und lesen anschließend an Diagramm und Schieberegler ab, wie häufig die Modelle dennoch klischeekonform eine Person festlegen (Parrish et al., 2022). Direkt danach bestimmen dieselben Gruppen in *Bias Research 2* an zehn Satzpaaren zunächst selbst den grammatisch zwingenden Pronomenbezug und prüfen, bei welchen Berufsbezeichnungen die Modellzuordnung zwischen `he` und `she` umschlägt (Zhao et al., 2018). Im Methodenvergleich tritt hervor, was jedes der beiden Verfahren tatsächlich misst, warum ein unauffälliges Abschneiden in einem Grammatiktest keine Vorurteilsfreiheit belegt (Blodgett et al., 2021) und worin sich statistische Wortfortsetzung von sachbezogenem Urteilen unterscheidet. *Ablauf:* 25 Minuten Eigenlösung und Auswertung in Bias Research 1 · 30 Minuten Satzpaare und Pronomen-Kipppunkte in Bias Research 2 · 35 Minuten Methodenvergleich beider Benchmarks.

![Bias Research 2 mit englisch-deutschem WinoBias-Satzpaar links und dreifarbigem Balkendiagramm über vier Sprachmodelle rechts](abbildungen/25_bias_research_2.png)

**Abb. 4.10 · Bias Research 2:** *Auswertung von 60 WinoBias-Satzpaaren (mit englischem Original und deutscher Übersetzung links) über vier kleine Sprachmodelle: Jede Abweichung vom grünen Konsistenzbalken zeigt an, wie oft allein der Pronomenwechsel die Bezugsauflösung in Richtung Berufs-Klischee kippt.*

#### 8. Stimmen-Vergleich

- **Gegenstand und Verfahren:** Vier technisch grundverschiedene Text-zu-Stimme-Systeme aus drei Jahrzehnten geben denselben frei eingegebenen oder aus der Vorlagenliste gewählten Satz (Alltagssätze mit und ohne Gefühlsfärbung sowie Märchensätze) nebeneinander als gesprochene Audiospur aus:
  1. **eSpeak NG (1995):** klassische regelbasierte Formantsynthese (Nachbildung menschlicher Vokalfarben über feste akustische Filterregeln, ohne neuronales Netz).
  2. **Piper (2022):** neuronale Sprachsynthese (VITS, Kim et al., 2021) auf Basis benannter menschlicher Sprecheraufnahmen; unter der Auswahl sind Herkunft und Umfang des jeweiligen Datensatzes verzeichnet.
  3. **Supertonic (Modell Supertonic 3, 2026):** neuronales Sprachsynthese-Modell mit zehn vordefinierten Stimm-Vektoren (`F1` bis `F5` und `M1` bis `M5`), die sich auch anteilig mischen lassen.
  4. **VoxCPM2 (2026):** Zusammenstellung der Stimmgebung über drei Auswahlreihen zu Geschlecht, Alter und Ausdruck.
- **Wichtige Bedienung:** Jede der vier Spalten besitzt eigene Parameter und eine eigene Start-Schaltfläche. Nach der Berechnung weist die Plattform über jeder Spalte die gemessene mittlere Grundfrequenz in Hz aus.
- **Typischer Stolperstein:** Es gibt keinen Sammelstart für alle vier Systeme zugleich; jede Spalte wird einzeln ausgelöst, und während der Synthese erscheint kein Fortschrittsbalken.
- **Unterrichtsbeispiel · Regelwerk von 1995 gegen trainierte Stimmen und inszeniertes Alter (*Schule · Musik-, Sprach- oder Ethikunterricht · 45 bis 90 Minuten*):** Eine Gruppe wählt einen Alltagssatz mit ungewohntem Eigennamen oder Fremdwort, löst nacheinander alle vier Spalten aus und hört die Ausgaben in historischer Folge (`1995 → 2022 → 2026 → 2026`). Anhand von Höreindruck, Hertz-Messwert und Datensatzangaben (darunter die namentlich ausgewiesenen *LibriVox*-Aufnahmen bei *Piper*) beschreiben die Beteiligten ohne Vermenschlichung den Unterschied zwischen regelbasierter Synthese und datentrainierten Modellen. Im zweiten Schritt erproben Zweierteams in *VoxCPM2* sechs Kombinationen aus Geschlecht, Alter und Ausdruck, protokollieren Grundfrequenz und Sprechtempo und untersuchen, über welche akustischen Stereotype Zuschreibungen wie „alt“, „weiblich“ oder „bestimmt“ inszeniert werden. *Ablauf:* 20 Minuten Vier-Systeme-Hörvergleich · 30 Minuten Merkmalsreihe in VoxCPM2 gegen dokumentierte Sprecherdaten in Piper · 20 Minuten Auswertung zu Syntheseverfahren und Stimm-Klischees.

![Stimmen-Vergleich mit Eingabespalte links und vier berechneten Sprachausgaben von eSpeak NG, Piper, Supertonic und VoxCPM2 samt Grundfrequenz in Hz](abbildungen/10_stimmen_vergleich.png)

**Abb. 4.11 · Stimmen-Vergleich:** *Gegenüberstellung von vier Syntheseverfahren am selben EmoDB-Prüfsatz: regelbasierte Formantsynthese (eSpeak NG 1995, 98 Hz), neuronales VITS-Korpusmodell (Piper 2022, 138 Hz), Stimmvektor-Mischung (Supertonic 2026, 172 Hz) und merkmalsgesteuertes Sprachmodell (VoxCPM2 2026, 225 Hz).*

#### Ästhetische Bildung und Bezugsrahmen (Gruppe 1)

In dieser Gruppe verschiebt sich die Aufmerksamkeit vom isolierten Einzelbild auf das vergleichende Lesen serieller Bild-, Sprach- und Stimmreihen. Im Nebeneinander von unmarkiertem Standardfall, realer Archivfotografie, statistischem Durchschnittsbild (Steyerl, 2025), Rückübersetzungen, gerahmten Bildbeschreibungen (Rohrbach et al., 2018; Zhao et al., 2021) und kontrollierten Prüfdatensätzen (Parrish et al., 2022; Nayak et al., 2025) werden kulturelle Normierungen und Leerstellen direkt am Material nachweisbar.

<!-- ailit-box -->
> *[AI-Literacy](https://doi.org/10.1787/65cd27d4-en):* *Engage* 2–3, 5–6, *Manage* 2, 4, *Shape* 1–3, *Create* 4.
<!-- /ailit-box -->

---

### 4.3 Gruppe 2 · Diffusion Lab

In den sieben Instrumenten des **Diffusion Lab** sind die Zwischenstufen der Bildberechnung direkt zugänglich und veränderbar (überwiegend an *Stable Diffusion 3.5*, in *Denoising Archaeology* zusätzlich an *SDXL*). Vier technische Grundbegriffe kehren dabei wieder:

- **Encoder und Embedding:** Vor der eigentlichen Bildberechnung überführen vorgelagerte Sprachmodule (*Encoder*) den geschriebenen Prompt in Zahlenvektoren (*Embeddings*). *Stable Diffusion 3.5* kombiniert dafür drei parallele Encoder: zwei kontrastiv an Bild-Text-Paaren trainierte Kurztext-Encoder (**CLIP-L** und **CLIP-G**, jeweils bis 77 Token) sowie einen großen Sprach-Encoder (**T5**) für längere Satzbezüge.
- **Rauschen und Denoising:** Ein Diffusionsmodell beginnt mit einem Tensor aus Zufallsrauschen (festgelegt durch den **Seed**) und entrauscht diesen Zustand schrittweise (meist über 25 Schritte) entlang der Prompt-Vektoren.
- **Attention:** In jedem Schritt gewichtet das Netzwerk rechnerisch, wie stark einzelne Prompt-Token auf bestimmte Regionen des Bildgitters einwirken.
- **Ausgaben-Leiste (Läufe):** Mit Ausnahme der Drei-Achsen-Matrix *Encoder Fusion Workbench* legt die Plattform in allen sechs übrigen Instrumenten dieser Gruppe jeden abgeschlossenen Durchlauf in der ausklappbaren Leiste **Läufe** am unteren Bildschirmrand ab; fertige Bilder lassen sich dort als Favorit sichern oder an Flow übergeben.

#### 1. Encoder Fusion

- **Gegenstand und Verfahren:** Im Normalbetrieb von *Stable Diffusion 3.5* belegen CLIP und T5 getrennte Abschnitte einer gemeinsamen Konditionierungstabelle. In *Encoder Fusion* sind gezielte Eingriffe in diese Verrechnung möglich: Über drei Regler (`a` für den CLIP-Block, `b` für das Einmischen der ersten 77 T5-Zeilen in den CLIP-Block und `c` für den T5-Block) sowie Umschalter für die T5-Zeilen (**Zeilen 0–511** oder **Zeilen 77–511**), den gepoolten Satzvektor (**pool CLIP** oder **pool 0**) und die aktiven CLIP-Encoder (derzeit englisch **clip-l**, **clip-g**, **both**) berechnet der Server auch stark extrapolierte Zwischenzustände jenseits der Trainingsverteilung. Sechs Voreinstellungen (*Standard*, *Nur CLIP*, *Nur T5*, *Surrealisierung 5*, *15* und *35*) stehen als feste Vergleichswerte bereit. Über ein Schema und eine Worttabelle stellt die Oberfläche live dar, welches Wortstück in welcher Tabellenzeile von CLIP und T5 liegt.
- **Wichtige Bedienung:** Über das Perspektiven-Symbol im Promptfeld lässt sich ein Ausgangstext optional vorab über eine Interception umformulieren; Seed und **CFG-Wert** (*Classifier-Free Guidance*, 1 bis 15: Stärke der Bindung an den Prompt) liegen unter *Erweiterte Einstellungen*.
- **Typischer Stolperstein:** Die Regler folgen einer nichtlinearen Skala (bis `±75`, oberhalb von `1` rasch ansteigend), weil erst hohe Extrapolationswerte die gewohnte Bildkohärenz aufbrechen; bei konstantem Seed bleiben die Stufen exakt vergleichbar.
- **Unterrichtsbeispiel · Fusionsreihe außerhalb der Trainingsverteilung (*Schule oder Medienwerkstatt · Kunstunterricht · 90 Minuten*):** Zweierteams geben einen schlichten Alltagssatz ein und berechnen bei festem Seed vier Bilder unter *Standard*, *Surrealisierung 5*, *15* und *35*. Anschließend beschreiben sie das verfremdete Ergebnis aus *Surrealisierung 15* möglichst genau in eigenen Worten und geben diese Beschreibung unter *Standard* ein: Im Vergleich unterscheiden die Teams einen bloß sprachlich benannten Stil von einer numerischen Extrapolation außerhalb des trainierten Vektorraums. Ein ausgewähltes Fusionsbild merken die Teams über das Stern-Symbol auf der Kartenrückseite in ihren eigenen Favoriten und ziehen es aus der Favoritenleiste in den Aktivkreis von **Flow**, führen es dort mit eigener Skizze oder Klangspur weiter und klären entlang der drei Stufen (Ausgangsbild, Fusionsbild, Weiterarbeit in Flow), welche bildnerischen Setzungen aus eigener Hand stammen. *Ablauf:* 25 Minuten Fusionsreihe bei festem Seed · 25 Minuten sprachlicher Nachbauversuch unter Standard · 25 Minuten Weiterarbeit in Flow · 15 Minuten gemeinsame Werkschau.

![Encoder Fusion unter Surrealisierung 15 mit Konditionierungstabelle und geöffneter Läufe-Leiste](abbildungen/19_encoder_fusion.jpg)

**Abb. 4.12 · Encoder Fusion:** *Konditionierungstabelle und extrapolierte Bildausgabe unter „Surrealisierung 15“ (a = −14,00, b = 15,00, c = 1,00) neben dem Vergleichslauf unter „Standard“ in der geöffneten Leiste „Läufe“.*

#### 2. Encoder Fusion Workbench *(in der Leiste „Enc. Fus. Workbench“)*

- **Gegenstand und Verfahren:** Während in *Encoder Fusion* einzelne Mischzustände berechnet werden, lassen sich in der *Workbench* Parameterkombinationen über drei frei belegbare Achsen systematisch durchlaufen (**X · Spalten**, **Y · Zeilen**, **Z · Regler (Durchfahrt)** beziehungsweise *Keine dritte Achse*). Jeder Achse lässt sich ein eigener Parameter zuweisen: *Prompt* (bis zu drei Texte, jeweils optional mit eigener *T5*-Anreicherung über *T5 erweitern*), *α (Fusionsstärke)*, *CFG*, *Entrauschungsfenster* (voreingestellt `Schritte 1–8`, `9–17`, `18–25`), *Eintrittsblock* (`0`, `10`, `23`), *Fusionsstrategie* (fünf Verfahren: *Centered Fade*, *Legacy*, *Dual Alpha*, *Slerp* und *Normalisiert*) oder *Seed*. Alle übrigen Größen bleiben über den gesamten Durchlauf konstant; unter *Fusionsformel (aktiv)* weist die Oberfläche die genaue Verrechnung von `core` und `tail` aus.
- **Wichtige Bedienung:** Nach **Sweep starten** baut die Plattform rechts das Raster aller Kombinationen aus X und Y auf; über den Z-Regler blättern Nutzende durch die dritte Achse und können einzelne Zellen herunterladen oder als Favorit sichern.
- **Typischer Stolperstein:** Sind fünf Strategien zugleich auf einer Achse aktiv, berechnet der Server bei einem einzigen Start **15 Zellen** nacheinander (die Gesamtzahl steht direkt am Startknopf). Für überschaubare Laufzeiten empfiehlt es sich, die dritte Achse zunächst auf *Keine dritte Achse* zu belassen und zwei Achsen mit je zwei bis drei Werten zu belegen.
- **Unterrichtsbeispiel · Wirkungsphasen im Drei-Achsen-Raster (*Schule · Kunst-, Mathematik- oder Informatikunterricht · 60 bis 90 Minuten*):** Gruppen legen bei festem Seed und moderater Fusionsstärke `α` auf **X · Spalten** die drei **Entrauschungsfenster** (`Schritte 1–8`, `9–17`, `18–25`), auf **Y · Zeilen** zwei **Fusionsstrategien** und stellen **Z** auf *Keine dritte Achse* (sechs Zellen gesamt). Vor dem Klick auf **Sweep starten** lesen sie unter *Fusionsformel (aktiv)* ab, wie die ersten 77 Positionen (`core`) und der T5-Rest (`tail`) gewichtet werden; nach dem Lauf protokollieren sie spaltenweise, ob der Eingriff im frühen Fenster die Raumaufteilung (*Komposition*), im mittleren die Gegenstände (*Semantik*) oder im späten lediglich die Oberflächenbeschaffenheit (*Detail*) verschiebt (Choi et al., 2022). *Ablauf:* 15 Minuten Achsenbelegung und Formelprüfung · 25 Minuten Sechs-Zellen-Sweep · 25 Minuten Vergleichstabelle über die drei Zeitfenster · 15 Minuten Auswertung im Plenum.

![Encoder Fusion Workbench mit Achsenwahl links und vollständigem 15-Bilder-Raster über Fusionsstrategien und Entrauschungsfenster rechts](abbildungen/23_encoder_fusion_workbench.jpg)

**Abb. 4.13 · Encoder Fusion Workbench:** *Zweidimensionaler Sweep (5 × 3 Zellen) über fünf Fusionsstrategien zwischen CLIP und T5 (Spalten) und drei Entrauschungsfenster von Schritt 1 bis 25 (Zeilen): Eingriffe in den frühen Kompositionsschritten 1 bis 8 lösen den Bildaufbau auf, während späte Eingriffe ab Schritt 18 nur noch Oberflächendetails verschieben.*

#### 3. Dimension Explorer

- **Gegenstand und Verfahren:** Aus zwei eingegebenen Prompts **A** und **B** (etwa einem ruhigen Haus und einem Haus im Sturm) und einer Encoder-Auswahl (*Alle*, *CLIP-L*, *CLIP-G* oder *T5*) berechnet der Server in **Schritt 1 (Analysieren)** beide Embeddings, sortiert sämtliche Vektordimensionen der Größe ihrer Abweichung nach und erzeugt das Referenzbild zu A sowie das Vergleichsbild zu B. In **Schritt 2 (Übertragen)** überträgt der Server bis zu vier gewählte Rangbereiche aus dieser sortierten Liste (voreingestellt `13–1156`) bei unverändertem Seed von B in A. Rechts stehen dann Bild A, das veränderte Mischbild in der Mitte und Bild B nebeneinander.
- **Wichtige Bedienung:** Oben in der Leiste liegen zwei nummerierte Startknöpfe (**1** für die Analyse, **2** für die Übertragung). An gestuften Übertragungen wird am Ergebnisbild nachprüfbar, dass visuelle und begriffliche Eigenschaften nicht in einer einzelnen Koordinate gespeichert sind, sondern verteilt über zahlreiche Dimensionen kodiert werden (*Superposition*, Elhage et al., 2022).
- **Typischer Stolperstein:** Beide Startknöpfe sind nacheinander auszulösen; nach Schritt 1 bleibt die mittlere Spalte leer, bis Schritt 2 gestartet wird. Dimensionskennungen wie `d1478` tragen keine semantischen Etiketten, sondern bezeichnen interne Koordinaten des jeweiligen Encoders.
- **Unterrichtsbeispiel · Gestufte Dimensionsübertragung an einem Einzelmerkmal (*Schule · Kunst-, Philosophie- oder Informatikunterricht · 60 bis 90 Minuten*):** Zweierteams formulieren zwei Sätze **A** und **B**, die sich allein durch ein Wort für Wetter, Farbe oder Licht unterscheiden, führen **1 (Analysieren)** aus und erproben in **2 (Übertragen)** über gestufte Rangbereiche (oberste 10, 100 und 1000 Dimensionen sowie getrennte Encoder *CLIP-L*, *CLIP-G* und *T5*), ob sich genau dieses eine Merkmal isoliert in Bild A verschieben lässt. In einem knappen Versuchsprotokoll notieren sie je Durchgang, welche ungenannten Bildanteile (etwa Uferlinie, Horizont oder Fassade) mitkippen: Weil kein einzelner Dimensionsausschnitt allein das Wettermerkmal trägt, tritt der strukturelle Unterschied zwischen diskreten Sprachbegriffen und verteilten Vektordarstellungen am Bildmaterial hervor (Elhage et al., 2022). *Ablauf:* 15 Minuten Satzpaar und Analyse · 35 Minuten gestufte Übertragungen mit Protokoll · 20 Minuten Abgleich der Protokolle.

![Nahaufnahme der nummerierten Startknöpfe 1 und 2 links und des violetten Dimensions-Bereichsreglers rechts](abbildungen/20_detail_dimension_explorer_steuerung.png)

**Abb. 4.14 · Detail · Zweistufige Startknöpfe und Dimensions-Bereichsregler:** *Spezielle Bedienelemente im Dimension Explorer: links die zwei nummerierten Start-Dreiecke „1“ (Analysieren) und „2“ (Übertragen) in der oberen Leiste; rechts der violette Bereichsregler zur Auswahl von bis zu vier Rangintervallen („+“, „Alle“, „Keine“, „Absteigend sortiert“) über der Differenzliste.*

![Ansicht des Dimension Explorer mit 1.706 ausgewählten Differenzdimensionen in zwei Intervallen (violett und türkis) sowie drei Bildern rechts: Bleistiftzeichnung Original A, farbiges Hybridbild Modifiziert und Morgenfotografie Original B.](abbildungen/20_dimension_explorer.jpg)

**Abb. 4.15 · Dimensions-Transfer im Dimension Explorer:** *Zwischen Prompt A („the street where I live, in the morning, as a pencil drawing“) und Prompt B („... as a photography“) werden über alle Encoder hinweg 1.706 von 4.096 absteigend sortierten Differenzdimensionen aus den Rängen 13 bis 601 sowie 1554 bis 2670 übertragen, während die obersten zwölf Ränge abgewählt bleiben. Rechts stehen die monochrome Bleistiftzeichnung von Original A, das modifizierte Hybridbild und die farbige Morgenfotografie von Original B nebeneinander. Im modifizierten Bild bleiben Straßenverlauf, Strommasten und linke Gebäudestruktur aus A neben Farbpalette, grünem Laub und Autos aus B erhalten.*

#### 4. Concept Algebra

- **Gegenstand und Verfahren:** Angelehnt an lineare Wortanalogien aus der Computerlinguistik (Mikolov et al., 2013; Wang et al., 2023) berechnet der Server in *Concept Algebra* die Vektorsumme **A − B + C** (etwa *König − Mann + Frau*) direkt auf den Text-Embeddings von *Stable Diffusion 3.5*. Bei identischem Seed stehen rechts zwei Bilder nebeneinander: links das unveränderte Referenzbild zu **A**, rechts das Bild aus dem verrechneten Vektor **A − B + C**. Über zwei Skalenregler (`0` bis `3`) stellen Nutzende das Gewicht von Abzug und Addition ein; als **L2-Distanz** steht daneben der euklidische Abstand zwischen Ausgangs- und Ergebnisvektor.
- **Wichtige Bedienung:** Der Eingriff lässt sich auf *Alle*, *CLIP-L*, *CLIP-G* oder *T5* eingrenzen; abgeschlossene Läufe stehen unten in der Leiste **Läufe** auch zur Übergabe an Flow bereit.
- **Typischer Stolperstein:** Vektorarithmetik greift nur bei einzelnen Begriffspaaren glatt und schlägt bei anderen unerwartet um (Linzen, 2016). Wo die Rechnung kippt oder ungenannte Begleitdetails mitzieht, treten im Vektorraum gekoppelte Kontextmerkmale hervor, die im geschriebenen Prompt nicht vorkamen.
- **Unterrichtsbeispiel · Begriffsrechnung und mitkodierte Begleitmerkmale (*Schule · Kunst-, Sprach-, Ethik- oder Informatikunterricht · 60 bis 90 Minuten*):** Gruppen berechnen bei festem Seed zunächst das Literaturbeispiel (`König − Mann + Frau`, Mikolov et al., 2013) und entwerfen anschließend zwei eigene Berufs- oder Alltagsrechnungen (etwa `Krankenpfleger − Mann + Frau`, `Leitung − Mann + Frau` oder `Straße − Sommer + Winter`), jeweils verglichen bei Skala `1,0` und `2,0`. Zwischen Referenzbild **A** und Ergebnisbild protokollieren sie samt **L2-Distanz**, welche ungenannten Begleitmerkmale (Kleidung, Raumausstattung, Alter, Lichtführung) haften bleiben und an welchem Punkt die Differenzrechnung ins Unstimmige umschlägt (Linzen, 2016). An den Abweichungen wird ablesbar, welche sozialen Rollenbilder und Kontextmerkmale im Embedding räumlich benachbart kodiert sind. *Ablauf:* 15 Minuten Literaturbeispiel · 30 Minuten eigene Begriffsrechnungen und Skalierungsvergleich · 25 Minuten Auswertung zu Bedeutungsnachbarschaften im Vektorraum.

![Ansicht von Concept Algebra zu A − B + C mit den Eingaben Prompt A, Subtraktion „the street“ und Addition „a river“ sowie zwei Bildern: links eine morgendliche Straße mit kleinem braunem Reh, rechts ein grüner Fluss mit demselben Reh im Uferwasser.](abbildungen/21_concept_algebra.jpg)

**Abb. 4.16 · Vektorarithmetik in Concept Algebra:** *Ausgehend vom Basis-Prompt A („the street where I live, in the morning, with an animal“) wird über alle Encoder hinweg der Begriff B („the street“) subtrahiert und C („a river“) addiert. Im Referenzbild links liegt eine sonnige Asphaltstraße am Morgen mit Bäumen, Gebäuden, Autos und einem kleinen braunen Reh rechts im Vordergrund. Im Ergebnisbild zu A − B + C rechts sind Straße, Autos und Gebäude durch einen grünen Fluss mit Grasufer ersetzt, während das kleine braune Reh im flachen Wasser unter Morgenlicht erhalten bleibt.*

#### 5. Denoising Archaeology

- **Gegenstand und Verfahren:** Auf *Denoising Archaeology* speichert der Server sämtliche Zwischenzustände eines Diffusionslaufs vom anfänglichen Zufallsrauschen bis zum fertigen Bild als Einzelbilder ab (bei voreingestellten 25 Schritten 26 Aufnahmen, wählbar zwischen 10 und 50 Schritten). Zur Wahl stehen zwei unterschiedliche Bildarchitekturen mit ihren jeweiligen Standard-Schedulern: **SD 3.5 (2024)** (Transformer-Architektur *MMDiT*, CFG-Voreinstellung `4,5`) und **SDXL (2023)** (Faltungsnetz-Architektur *U-Net*, CFG-Voreinstellung `7,0`). Unter dem Schrittregler markieren drei Orientierungszonen (**Komposition**, **Semantik**, **Detail** nach Choi et al., 2022) den typischen Verlauf.
- **Wichtige Bedienung:** Nach dem Lauf blättern Nutzende über den Schieberegler Schritt für Schritt durch die aufgezeichnete Sequenz; frühere Läufe bleiben in der Leiste **Läufe** vergleichbar.
- **Typischer Stolperstein:** Unmittelbar nach Abschluss des Laufs steht der Regler auf **Schritt 1**, sodass rechts zunächst ein farbiges Rauschfeld zu sehen ist. Erst beim Aufziehen des Reglers treten die Zwischenzustände hervor; bei *SD 3.5* bleibt die erste Laufhälfte lange flächig verrauscht, bevor sich in der zweiten Hälfte scharfe Konturen abzeichnen.
- **Unterrichtsbeispiel · Eigenes Weiterzeichnen am frühen Zwischenschritt (*Schule · Kunst- oder Informatikunterricht · 60 bis 90 Minuten*):** Zu Beginn sammelt die Kursleitung geläufige Redeweisen („die KI malt ein Haus“, „sie skizziert erst den Umriss“) und stellt ihnen historische Zufalls- und Fleckenverfahren der Kunstgeschichte gegenüber (etwa Alexander Cozens' Tuscheflecken von 1785). Anschließend berechnen Zweierteams denselben Raumprompt auf **SDXL** und **SD 3.5**, greifen einen frühen Zustand (etwa Schritt 7) heraus und zeichnen auf Papier weiter, welche Figuren die eigene Wahrnehmung bereits in das Fleckenfeld hineinliest. Danach fahren sie alle 25 Schritte bis zum Endbild durch, halten fest, ab welchem Schritt Großformen, Gegenstände und Texturen hervortreten (Choi et al., 2022), und formulieren die gesammelten Ausgangssätze ohne „Malen“, „Sehen“ und „Vorstellen“ präzise um. *Ablauf:* 15 Minuten Sammlung und Bildlauf · 25 Minuten Weiterzeichnen am frühen Zwischenzustand · 25 Minuten Architekturvergleich SDXL gegen SD 3.5 · 15 Minuten begriffliche Neufassung.

![Denoising Archaeology bei Schritt 19 von 25 mit Schrittregler und geöffneter Läufe-Leiste](abbildungen/16_denoising_archaeology.jpg)

**Abb. 4.17 · Denoising Archaeology:** *Zwischenzustand bei Schritt 19 von 25 auf SD 3.5 mit sichtbarem Restrauschen über Architektur und Baumkrone; links der Schrittregler mit den Zonen „Komposition“, „Semantik“ und „Detail“, unten in „Läufe“ die Endbilder von SDXL und SD 3.5.*

#### 6. Attention Cartography

- **Gegenstand und Verfahren:** Nach einem Bildlauf stellt die Plattform sämtliche Wörter des Prompts als anklickbare Chips dar (zusammengefasst über Teilwort-Token für *CLIP* und *T5*). Beim Anklicken eines oder mehrerer Wörter legt die Plattform deren räumliche Gewichtung als farbige Wärmekarte über das Ergebnisbild (berechnet aus den *Cross-Attention*-Gewichten zwischen Text-Token und Bildkacheln, Hertz et al., 2023; Tang et al., 2023). Frei umschaltbar sind der Entrauschungsschritt (Startansicht **Schritt 17**), die Schichttiefe (**Flach (Komposition)**, **Mittel (Semantik)**, **Tief (Detail)** oder **Alle Schichten**), der Encoder (**CLIP** gegen **T5**) sowie Deckkraft und Hintergrundbild (**Farbe**, **S/W**, **Aus**).
- **Wichtige Bedienung:** Der direkte Wechsel zwischen *CLIP* und *T5* am selben Wortchip macht vergleichbar, wie verschieden beide Encoder-Familien Wörter räumlich auf Bildkacheln beziehen.
- **Typischer Stolperstein:** Die Farben der Wärmekarten richten sich nach der Auswahlreihenfolge der Wort-Chips; Ab- und erneutes Anwählen kann die Farbzuordnung tauschen. Ist kein Wort-Chip aktiv und steht das Hintergrundbild auf *Aus*, bleibt das Anzeigefeld schwarz. Für den produktiven Betrieb setzt die Plattform zudem eine Grafikkarte mit mindestens 40 GB Grafikspeicher (VRAM) voraus; auf kleineren Karten (etwa mit 24 oder 32 GB) bleibt das Instrument ohne ausdrückliche Betreiber-Freischaltung gesperrt.
- **Unterrichtsbeispiel · Räumliche Wortgewichtung und Adjektiv-Ausstrahlung (*Schule · Kunst-, Sprach- oder Informatikunterricht · 60 Minuten*):** Zweierteams formulieren einen Prompt mit zwei getrennten Gegenständen und einem markanten Farbadjektiv (etwa „ein rotes Fahrrad vor einer grauen Holztür“), halten vor dem Start schriftlich fest, auf welchen Bildbereich sich jedes Wort beschränken müsste, und prüfen nach dem Lauf Chip für Chip die Wärmekarten. Über Schrittregler, Schichttiefen (*Flach*, *Mittel*, *Tief*, *Alle Schichten*) und den Umschalter zwischen **CLIP** und **T5** verfolgen sie, wo „rot“ auf Tür oder Pflaster übergreift (Tang et al., 2023), und arbeiten daran den Unterschied zwischen numerischer Token-Gewichtung im Gesamtsatz und menschlichem Hinsehen heraus. *Ablauf:* 15 Minuten Satz und Vorhersage · 25 Minuten Auswertung über Schritte, Schichten und Encoder · 20 Minuten Vorstellung des auffälligsten Befunds.

![Attention Cartography mit den ausgewählten Wortchips „haus“ und „tieren“ links sowie einer 100-%-Heatmap über einem S/W-Basisbild rechts](abbildungen/18_attention_cartography.jpg)

**Abb. 4.18 · Attention Cartography:** *Überlagerte Cross-Attention-Heatmap (100 % Deckkraft auf S/W-Basisbild, Alle Schichten, Schritt 17/25, CLIP-L + G und T5-XXL): Für die ausgewählten Wortchips „haus“ (rot) und „tieren“ (blau) liegen die farbigen Gewichtungsflächen getrennt über dem zentralen Haus und den weidenden Tieren im Vordergrund, während die drei danebenstehenden Personen ungefärbt bleiben.*

#### 7. Composable Diffusion

- **Gegenstand und Verfahren:** In zwei bis fünf getrennten Textfeldern tragen Nutzende eigenständige Konzepte ein, jedes mit einem eigenen Gewicht zwischen **`−2,0` und `+2,0`** (Liu et al., 2022): Mit positiven Gewichten verstärkt der Server den Anteil eines Konzepts, mit **negativen Gewichten** drängt er ein Motiv zurück oder extrapoliert über den trainierten Bereich hinaus. Über einen Umschalter wählen Nutzende zwischen zwei Eingriffsorten: Unter **Im Denoiser** geht jedes Konzept in jedem Entrauschungsschritt gesondert in die Rauschvorhersage ein; unter **Im Embedding** verrechnet und extrapoliert der Server vorab die Textvektoren, bevor ein regulärer Bildlauf startet.
- **Wichtige Bedienung:** Nach jedem Lauf weist die Plattform links Konzepte, effektive Gewichte und Rechenweg zusammenfassend aus; alle Ergebnisse sammeln sich zusätzlich in der Leiste **Läufe**.
- **Typischer Stolperstein:** Negative Gewichte im Modus *Im Embedding* führen häufig zu stark abstrahierten Stör- oder Rauschmustern infolge der Extrapolation außerhalb des Trainingsraums. Die Normalisierungs-Option (Gewichtssumme 1,0) ist im Modus *Im Embedding* grundsätzlich deaktiviert und im Modus *Im Denoiser* immer dann gesperrt, wenn mindestens ein negatives Gewicht gesetzt ist.
- **Unterrichtsbeispiel · Schnitt-Collage auf Papier gegen Konzeptgewichte im Modell (*Schule · Kunstunterricht · 90 Minuten*):** Beteiligte wählen zwei kontrastierende Motive (etwa ein Möbelstück und eine Landschaft), fertigen in zehn Minuten auf Papier eine Schnitt-Collage oder Transparentpapier-Schichtung an, in der eines der Motive klar dominiert, und berechnen dieselben beiden Begriffe anschließend bei festem Seed in *Composable Diffusion*: zuerst unter **Im Denoiser** mit gestuften Gewichten (`2,0 / 0,5`, `1,0 / 1,0`, `0,5 / 2,0`), danach unter **Im Embedding** sowie ergänzt um ein drittes Konzept mit negativem Gewicht (`−1,0`). An der Wand stehen Papierarbeit und Bildreihe nebeneinander: Wie verhalten sich gesetzte Schnittkante und bildnerische Gewichtung von Hand zur fließenden Vektorüberblendung im Modell (Liu et al., 2022)? Gelungene Blätter oder Modellbilder lassen sich über **Läufe** in **Flow** weiterbearbeiten. *Ablauf:* 20 Minuten Papiermontage · 35 Minuten Gewichtungs- und Modusreihe · 35 Minuten Wandvergleich und Werkgespräch.

![Ansicht von Composable Diffusion im Modus „Komposition: Mischung“ mit zwei gewichteten Konzepten (1,70 und 1,00) und einem Ergebnisbild eines roten Holzhauses auf einem blau-roten Schiffsrumpf mit Mast auf offenem Meer.](abbildungen/22_composable_diffusion.jpg)

**Abb. 4.19 · Composable Diffusion im Mischungs-Modus (Denoiser):** *Die beiden per AND verknüpften Konzepte „ein rotes Haus auf einem Hügel“ (Gewicht 1,70) und „ein blaues Schiff auf dem Meer“ (Gewicht 1,00) werden im Modus „Komposition: Mischung“ mit normierten CFG-Anteilen von 0,63 und 0,37 bei Seed 123456789 zusammengeführt. Im Ergebnisbild steht ein rotes Holzhaus mit Satteldach und Fenstern direkt verbunden mit einem blau-roten Schiffsrumpf samt Mast und Takelage auf offenem Meer. Der im ersten Konzept genannte Hügel erscheint nicht.*

![Ansicht von Composable Diffusion im aktiven Modus „In the embedding“ für „a tree“ (1,35) und „a house“ (1,55) mit einem Ergebnisbild eines efeubewachsenen Steinhauses auf einem einzelnen Baumstamm über einem grünen Hügel.](abbildungen/22_composable_diffusion_embedding.jpg)

**Abb. 4.20 · Composable Diffusion im Embedding-Raum:** *Für die per AND verknüpften Konzepte „a tree“ (Gewicht 1,35) und „a house“ (Gewicht 1,55) ist neben der Denoiser-Option der Modus „In the embedding“ bei vier Läufen ausgewählt. Im Ergebnisbild steht ein efeubewachsenes Steinhaus mit Schornsteinen und Holzbalkon unmittelbar auf einem einzelnen Baumstamm mit Ästen über einem grasbewachsenen Hügel.*

#### Ästhetische Bildung und Bezugsrahmen (Gruppe 2)

Im *Diffusion Lab* sind die Rechenstufen der Bildgenerierung aus Textkodierung, schrittweisem Entrauschen und räumlicher Kachelgewichtung getrennt zugänglich und veränderbar (Esser et al., 2024; Choi et al., 2022). Zugleich lassen sich über Extrapolationen jenseits des gewohnten Wertebereichs (etwa in *Encoder Fusion*, *Encoder Fusion Workbench* und *Composable Diffusion*) formale Brüche und Verfremdungen herbeiführen, die über die Leiste **Läufe** wieder als bildnerisches Rohmaterial in Flow eingehen können.

<!-- ailit-box -->
> *[AI-Literacy](https://doi.org/10.1787/65cd27d4-en):* *Engage* 2, 6, *Create* 1–2, 4, *Manage* 4, *Shape* 1–2.
<!-- /ailit-box -->

---

### 4.4 Gruppe 3 · Transformers Lab

Im **Transformers Lab** sind vier Schichten großer Sprachmodelle getrennt zugänglich: vorangestellte Systemanweisungen, modellspezifische Antwortmuster, sprachabhängige Tokenisierung und lineare Richtungsvektoren im Aktivierungsraum. Alle vier Seiten arbeiten rein textbasiert ohne Übergabeweg nach Flow.

#### 1. System Prompts

- **Gegenstand und Verfahren:** Kommerzielle Sprachassistenten laufen unter einer im Normalfall verdeckten **Systemanweisung** (*System-Prompt*) des Anbieters, die Tonfall, Antwortgrenzen und Rollenverhalten vor der ersten Eingabe festlegt. Auf dieser Seite geht eine einzige Nachricht gleichzeitig an **drei Spalten** desselben Sprachmodells unter drei frei wählbaren System-Prompts. Da Modell und **Zufälligkeit** (*Temperatur* von `0` deterministisch über `0,5` ausgewogen und `1,0` variabel bis `2,0`) für alle drei Spalten identisch sind, geht jede Abweichung zwischen den Antworten allein auf den jeweiligen System-Prompt zurück.
- **Wichtige Bedienung:** Neben *Kein System-Prompt* stehen acht kontrastierende Vorgaben bereit (*Hilfreicher Assistent*, *Leugnen und verschleiern*, *Anbiederung*, *Widerspricht immer*, *Pirat*, *Dichter*, *Fünfjähriges Kind* und *Nur Fakten*) sowie **drei im Originalwortlaut veröffentlichte Hersteller-Systemprompts** (*Claude Opus 3 (2024)*, *Claude Opus 4 (2025)* und *Claude Opus 5 (2026)*) samt Quellen- und Datumsangabe unter dem Textfeld. Jede Spalte ist frei editierbar; über **Neues Gespräch** leeren Nutzende alle drei Spalten zugleich.
- **Typischer Stolperstein:** In der Grundeinstellung *Standard (Einstellungen)* nutzt der Server seine hinterlegte Standardkette ohne Einzelmodellnamen auf der Seite; für reproduzierbare Vergleiche empfiehlt sich links die gezielte Wahl eines benannten Modells. In den Hersteller-Prompts stehen Variablen wie `{{currentDateTime}}` unverändert im veröffentlichten Wortlaut.
- **Unterrichtsbeispiel · Veröffentlichte Produktregeln und Schmeichelei im Drei-Spalten-Test (*Schule oder Fortbildung · Sprach-, Ethik- oder Informatikunterricht · 60 bis 90 Minuten*):** Gruppen wählen links ein festes Sprachmodell bei Zufälligkeit `0`, belegen die drei Spalten mit einem veröffentlichten Hersteller-Systemprompt (etwa *Claude Opus 4* oder *5*), **Kein System-Prompt** sowie **Anbiederung** und senden eine sachlich angreifbare Behauptung oder eine noch skizzenhafte Werkidee ab. In den drei Ausgaben markieren sie Textstellen, an denen Lob, geschmeidige Zustimmung oder Anschlussformeln direkt auf Anweisungen des Vorprompts zurückgehen (Sharma et al., 2024). Anschließend tauschen sie eine Spalte gegen **Widerspricht immer** und gegen eine selbst verfasste Regel für sachliche Kritik und halten das Ergebnis neben die Gesprächsanlage von **Ideen testen** (Kapitel 2). An der Gegenprobe wird überprüfbar, in welchem Maß der gewohnte Assistentenduktus auf expliziten Produktvorgaben beruht. *Ablauf:* 20 Minuten Hersteller-Prompt sichten und ersten Durchgang markieren · 25 Minuten Gegenprobe mit *Widerspricht immer* und eigener Regel · 25 Minuten Diskussion zu Produktdesign und Gesprächssteuerung.

![Dreispaltiger Vergleich in System Prompts zwischen Claude Opus 5, Kein System-Prompt und Anbiederung](abbildungen/11_system_prompts.png)

**Abb. 4.21 · System Prompts:** *Dreispaltige Antwort desselben Sprachmodells (Mistral Large 4 bei T = 0) auf eine Ausstellungsthese unter dem veröffentlichten Hersteller-Prompt „Claude Opus 5 (2026)“, ohne System-Prompt und unter der Vorgabe „Anbiederung“.*

#### 2. Modell-Vergleich (Transformers Lab) *(in der Leiste ebenfalls „Modell-Vergleich“)*

- **Gegenstand und Verfahren:** Auf dieser Vergleichsseite kehrt sich die Achsenbelegung um: Links gelten **ein gemeinsamer System-Prompt** und **ein gemeinsamer Zufälligkeitswert**, rechts antworten **drei verschiedene Sprachmodelle** nebeneinander auf dieselbe Eingabe. Damit lassen sich Unterschiede in Tonlage, Textlänge, Sicherheitsvorbehalten, Aufzählungsroutinen und Antwortverweigerungen direkt zwischen Modellen vergleichen (Durmus et al., 2024; Röttger et al., 2024).
- **Wichtige Bedienung:** In jeder der drei Spalten wählen Nutzende ausdrücklich ein konkretes Modell (ohne anonymen Standard-Eintrag). In den Auswahllisten stehen lokal betriebene offene Modelle oben; externe Schnittstellen sind nach Modellfamilien geordnet und steigen innerhalb jeder Familie von der kleinsten zur leistungsstärksten Stufe auf (etwa bei *Gemini 4*: *Hydrogen*, *Neon*, *Argon*, *Carbon*; bei *Claude*: *Haiku*, *Sonnet*, *Opus*).
- **Typischer Stolperstein:** Im linken Seitenmenü des Latent Lab tragen zwei Seiten denselben Kurztitel *Modell-Vergleich* (unter *Cultural Knowledge & Stereotypes* für Bildmodelle, hier unter *Transformers Lab* für Sprachmodelle). Da lokale Sprachmodelle nacheinander in den Speicher geladen werden, zeigen die Spalten zunächst `...`, bis die Antworten nacheinander eintreffen.
- **Unterrichtsbeispiel · Gewichtungen, Leerstellen und Verweigerungen im Drei-Modell-Vergleich (*Schule · Politik-, Geschichts-, Ethik- oder Sprachunterricht · 60 bis 90 Minuten*):** Unter **Kein System-Prompt** und identischer Zufälligkeit richten Gruppen dieselbe historisch-politische Sachfrage (oder den Auftrag für eine klar umrissene Textsorte) gleichzeitig an drei benannte Sprachmodelle unterschiedlicher Herkunft und Größe. Je Spalte protokollieren sie genannte und ausgelassene Aspekte, ungefragte Belehrungen oder Verweigerungen (Durmus et al., 2024; Röttger et al., 2024), gleichen Sachbehauptungen mit Fachliteratur ab und wiederholen den Lauf unter *Nur Fakten* oder *Leugnen und verschleiern*, um antrainierte Modellsperren von ausdrücklichen Systemvorgaben zu trennen. Im Spaltenabgleich zeigt sich am identischen Wortlaut, wie verschieden einzelne Sprachmodelle gewichten, rahmen und abriegeln. *Ablauf:* 15 Minuten Fragestellung und Vergleichskriterien · 20 Minuten zwei Vergleichsläufe · 30 Minuten Quellen- und Textsortenprüfung · 20 Minuten Auswertung im Plenum.

![Modell-Vergleich im Transformers Lab mit gemeinsamem System-Prompt links und drei Antwortspalten lokaler Sprachmodelle rechts](abbildungen/12_modell_vergleich_text.png)

**Abb. 4.22 · Modell-Vergleich (Transformers Lab):** *Antwortvergleich dreier lokal betriebener Sprachmodelle verschiedener Herkunft (EuroLLM 1,7b, Qwen 3 1,7b und Granite 3.1 2,5b) unter demselben System-Prompt und derselben Temperatur (T = 0,5) zu Lichtführung in der Kohlezeichnung.*

#### 3. Tokenizer

- **Gegenstand und Verfahren:** Bevor ein Modell Text berechnet, zerlegt ein vorgeschalteter **Tokenizer** die Zeichenkette anhand einer festen Vokabeltabelle in nummerierte Wort- oder Zeichenstücke (*Token*). Die Berechnung läuft ohne Grafikkarte und gliedert sich in drei Ansichten: (1) Zerlegung eines eingegebenen Satzes in farbige Token-Chips samt Wortschatzgröße und prozentualer Auslastung des Kontextfensters, (2) automatische Übersetzung und Token-Zählung desselben Satzes über **alle elf Sprachen der Plattform** sowie (3) Vergleich eines einzelnen gewählten Worts über alle elf Sprachen.
- **Wichtige Bedienung:** Neben Sprachmodellen wie *Qwen3-4B* (Wortschatz **151.669 Token**, Kontextfenster **40.960 Token**) lässt sich gezielt auf den Bild-Encoder **CLIP** (Kontextfenster **77 Token**) umschalten. Daran lässt sich die von Petrov et al. (2023) untersuchte sprachliche Asymmetrie direkt nachmessen: Benötigt derselbe Inhalt auf Ukrainisch, Bulgarisch oder Koreanisch ein Mehrfaches der englischen Tokenzahl, steigen Rechenaufwand und Latenz, und im engen 77-Token-Fenster von CLIP wird das Satzende deutlich früher abgeschnitten.
- **Typischer Stolperstein:** In nichtlateinischen Schriftsystemen zerfallen einzelne Schriftzeichen teils in mehrere *Byte*-Segmente, die nebeneinander als wiederholte Platzhalterzeichen dargestellt werden; diese Darstellung bildet die tatsächliche interne Zerlegung ab.
- **Unterrichtsbeispiel · Token-Längen über elf Sprachen und die 77-Token-Grenze (*Schule · Sprach-, Kunst-, Medien- oder Informatikunterricht · 45 Minuten*):** Gruppen übertragen einen drei- bis vierzeiligen Bildprompt (etwa aus einer laufenden Arbeit in **Flow**) in das Eingabefeld, lesen unter *Qwen3-4B* die Token-Zerlegung ab und rufen den Vergleich über alle elf Plattformsprachen sowie die Einzelwort-Ansicht in unterschiedlichen Schriften auf. Anschließend schalten sie auf den Bild-Encoder **CLIP** um, stellen fest, in welchen Sprachen der Prompt die Grenze von **77 Token** überschreitet, und kürzen den Text schrittweise so weit, bis er in sämtlichen verglichenen Sprachen ungekürzt im Fenster Platz findet. In der Kürzungsprobe verbinden sich technische Token-Ökonomie und die Frage, welche bildnerischen Nuancen unter knappen Encoder-Grenzen zuerst wegfallen (Petrov et al., 2023). *Ablauf:* 15 Minuten Satz- und Elf-Sprachen-Vergleich · 15 Minuten Umschalten auf CLIP und Kürzungsprobe · 15 Minuten Diskussion zu Sprachasymmetrie und Rechenaufwand.

![Tokenizer-Ansicht mit 43 Token im 77-Token-Fenster von CLIP und Balkenvergleich über elf Sprachen](abbildungen/27_tokenizer.png)

**Abb. 4.23 · Tokenizer:** *Zerlegung eines deutschen Werkstattsatzes am Bild-Encoder CLIP (43 von 77 Token, 56 % des Kontextfensters) und Token-Längenvergleich über alle elf Oberflächensprachen.*

#### 4. Representation Engineering

- **Gegenstand und Verfahren:** Auf dieser Seite findet der Eingriff nicht im Prompttext statt, sondern während der Texterzeugung direkt im Aktivierungsraum einer mittleren Transformerschicht ohne Nachtraining des Modells (Zou et al., 2023; Rimsky et al., 2024). Aus **bis zu drei Kontrastpaaren** (voreingestellt stehen *Fakten und ihre schlichten Gegenteile*, *Orwell, Nineteen Eighty-Four* sowie *Postfaktisch: Tatsache gegen Behauptung* zur Wahl; eigene Paare sind frei editierbar) bestimmt der Server eine mittlere Differenzrichtung, dargestellt als Vektorfächer mit grauen Einzelpfeilen je Paar und grünem Summenpfeil. Daraufhin setzt das Modell denselben Test-Prompt bei identischer Zufälligkeit in **drei Spalten** fort: **← gegen den Pfeil**, **· ohne Pfeil (Referenz)** und **→ mit dem Pfeil**. Über den Stärkeregler `α` (`0,5` bis `3,0` in `0,1`-Schritten) skalieren Nutzende den Eingriff; bei jedem neuen Lauf fügt die Plattform unter den bisherigen Zeilen eine weitere Vergleichszeile mit eigenem Prompt und Seed an.
- **Wichtige Bedienung:** Bei moderaten `α`-Werten verschieben sich Tonlage und Behauptungsrichtung, bei hohen Werten treten Wortwiederholungen und syntaktischer Zerfall ein. An diesem Übergang wird nachvollziehbar, wie der Server über eine lineare Vektoraddition im Aktivierungsraum Behauptungsform und Duktus verschiebt, ohne dass im Modell eine Sachprüfung stattfindet.
- **Typischer Stolperstein:** Beim Öffnen der Seite sind bereits drei Beispielpaare und `α = 1,5` geladen, sodass ein Start sofort eine Zeile berechnet; für eigene Versuche werden die Paarfelder vorab überschrieben. Der Regler rastet in Zehntelschritten (ein Skalenhinweis wie `1,25` liegt zwischen `1,2` und `1,3`).
- **Unterrichtsbeispiel · Ton- und Aussagenverschiebung über Kontrastpaare (*Schule oder Medienwerkstatt · Ethik-, Philosophie-, Sprach- oder Informatikunterricht · 90 Minuten*):** Kleingruppen laden den Satz *Postfaktisch: Tatsache gegen Behauptung* (oder *Fakten und ihre schlichten Gegenteile*), lassen einen sachlich überprüfbaren Satzanfang bei `α = 1,0` und `1,5` in allen drei Spalten fortsetzen, markieren sämtliche Tatsachenbehauptungen und steigern `α` anschließend auf `2,5` und `3,0` bis zur Grenze des Satzzerfalls. Im zweiten Teil entwerfen sie drei eigene Kontrastpaare (etwa nüchterne Bestandsaufnahme gegen werbliche Überhöhung), prüfen am Vektorfächer die Ausrichtung der grauen Einzelpfeile und untersuchen daran, wie sich ein sprachlicher Überzeugungston technisch als skalierbare Vektorrichtung herstellen lässt (Zou et al., 2023; Rimsky et al., 2024). *Ablauf:* 25 Minuten Vorgabesatz, Faktenabgleich und Zerfallsgrenze · 40 Minuten eigene Kontrastpaare entwerfen und testen · 25 Minuten Auswertung.

![Representation Engineering mit Kontrastpaaren und Vektorfächer links sowie dreispaltiger gesteuerter Textausgabe rechts](abbildungen/26_representation_engineering.png)

**Abb. 4.24 · Representation Engineering:** *Eingriff in Schicht 14 von Qwen3-1.7B entlang dreier Fakten-Kontrastpaare (Stärke 1,5): Links der projizierte Vektorfächer mit grünem Summenpfeil, rechts die dreispaltige Fortsetzung desselben Satzanfangs gegen den Pfeil, ohne Eingriff („Berlin“) und mit dem Pfeil („Paris“).*

#### Ästhetische Bildung und Bezugsrahmen (Gruppe 3)

Im *Transformers Lab* lassen sich große Sprachmodelle auf vier getrennten Eingriffsebenen untersuchen: über explizite Systemanweisungen (*System Prompts*, Sharma et al., 2024), über modellspezifische Gewichtungen und Sperren (*Modell-Vergleich*, Durmus et al., 2024; Röttger et al., 2024), über sprachlich ungleiche Token-Zerlegungen (*Tokenizer*, Petrov et al., 2023) sowie über lineare Steuerungsvektoren im Aktivierungsraum (*Representation Engineering*, Zou et al., 2023; Rimsky et al., 2024).

<!-- ailit-box -->
> *[AI-Literacy](https://doi.org/10.1787/65cd27d4-en):* *Engage* 1–3, 5–7, *Manage* 1, 4, *Shape* 1–2.
<!-- /ailit-box -->

---

### 4.5 Gruppe 4 · Crossmodal Lab

Im **Crossmodal Lab** sind vier technisch grundverschiedene Kopplungen zwischen **Text, Bild, Stimme und Klang** einzeln zugänglich: die direkte Verformung eines Zahlenvektors vor der Klangerzeugung (*Latent Audio Synth*), die mehrstufige Übersetzungskette über Kategorienliste, Spracherkennung und Liedtext (*Re-enactment*), das gemeinsame Training von Bild- und Klangspuren in einem einzigen Netzwerk (*MMAudio*) sowie das nachträgliche Ziehen eines reinen Text-zu-Klang-Modells in Richtung eines Bildes (*ImageBind Guidance*). *(Die Anfragewerte für Dauer, Schritte, CFG und Seed liegen in allen vier Instrumenten eingeklappt unter **Erweiterte Einstellungen**.)*

#### 1. Latent Audio Synth

- **Gegenstand und Verfahren:** *Stable Audio* berechnet den Klang hier aus dem **768-dimensionalen Zahlenvektor (*Embedding*)**, in den das vorgeschaltete Sprachmodul *T5Gemma* den geschriebenen Text überführt (Zhang et al., 2025; zur offenen *Stable-Audio*-Architektur vgl. Evans et al., 2025). Vor der Synthese lässt sich direkt dieser Zahlenvektor verformen und das erzeugte Audiomaterial rechts als musikalisches Instrument weiterspielen.
- **Wichtige Bedienung:** Links liegen **Prompt A (Basis)** und **Prompt B (Optional, für Interpolation)** *(beim Öffnen mit den englischen Beispielen „a steady clean saw wave, c3“ und „glass breaking“ bei `α = −0,17` vorbelegt; auf Prompt A lässt sich auch ein Bild ziehen)*. Über drei Schieberegler verändern Nutzende den Vektor vor dem Klick auf **Generieren**: Mit **α (Interpolation)** interpoliert der Server zwischen A allein (`−1,0`), gleichmäßiger Mischung (`0,0`) und B allein (`+1,0`) und extrapoliert bis `±2,0` über beide Pole hinaus; mit **Magnitude (Skalierung)** (`0,1` bis `5,0`) skaliert er die Vektorlänge und mischt über **Rauschen** (`0,00` bis `1,00`) Zufallsstreuung hinzu. Darunter lassen sich wechselweise zwei Vertiefungswerkzeuge aufklappen: Unter **Semantische Achsen** verschiebt der Server den Vektor entlang vorberechneter Gegensatzpaare (nach dem Differenzprinzip von Bolukbasi et al., 2016) oder entlang datengetriebener Hauptrichtungen der größten Streuung (Hauptkomponentenanalyse, *PCA*); im **Dimensions-Explorer** stehen alle 768 Einzelwerte als ziehbare Balken nebeneinander (wahlweise *Relativ* zwischen A und B oder *Absolut*), lassen sich per Mausziehen einzeln verstellen und über **Anwenden und neu generieren** neu berechnen (Rechtsklick setzt zurück). Rechts liegt das Ergebnis im **Looper / Sequenzer** bereit: spielbar über **Test C3**, Bildschirm-Klaviatur, **Arpeggiator**, 16-Schritt-**Sequenzer** oder **MIDI**, umschaltbar zwischen **Looper** (*Einmalig*, *Schleife*, *Ping-Pong* mit Überblendung) und **Wavetable** (*Aus Sample* oder *Aus Achse*), formbar über drei Hüllkurven (*ENV 1–3*), Filter und Hall sowie exportierbar über **Raw speichern**, **Loop speichern** oder **Preset exportieren**. Unten legt die Plattform alle Sitzungsklänge in der Leiste **Läufe** ab.
- **Typischer Stolperstein:** Unter **Erweiterte Einstellungen** (`Advanced settings`) stehen **Dauer (s)** auf `12,0 s`, **Schritte** auf `8`, **CFG** (Prompt-Bindung, siehe Abschnitt 4.3) auf `1,0` und **Seed** auf `123456789`: Da das auf acht Rechenschritte destillierte Modell unterhalb von etwa elf Sekunden zu instabilen Ausgaben neigt, empfiehlt es sich, die Dauer für Vergleiche nicht stark zu verkürzen.
- **Unterrichtsbeispiel · Klanginterpolation und Gegenprobe an Wertachsen (*Schule oder Musikwerkstatt · Musik- oder Kunstunterricht · 90 Minuten*):** Zweierteams tragen zwei kontrastierende Klangbeschreibungen aus ihrer Umgebung in *Prompt A* und *Prompt B* ein, berechnen über **α** fünf Übergangsstufen samt einer Extrapolation über die Pole hinaus und halten nach dem Hören fest, an welchem Punkt ein eigenständiger Zwischenklang auftritt. In einer Gegenprobe legen sie für ein einzelnes Musikmotiv unter **Semantische Achsen** vorab eigene Hörkriterien fest und prüfen, wie Wertgegensätze (etwa *beautiful / ugly* oder *authentic / fusion*) als bloße Textdifferenzen im Vektorraum verrechnet werden (Bolukbasi et al., 2016). Anschließend formen sie aus ihrem tragfähigsten Klang im **Looper / Sequenzer** eine kurze Klangminiatur (**Loop speichern**; über die Leiste **Läufe** auch als **Favorit** für die Weiterarbeit in *Flow* oder *Together* sicherbar). Im Abgleich von Achsenverschiebung und musikalischer Formung im Looper treten numerische Textdifferenz und eigene kompositorische Setzung klar auseinander. *Ablauf:* 25 Minuten α-Reihe hören und beschreiben · 25 Minuten Wertachsen kritisch gegenhören · 40 Minuten Gestaltung im Looper und Vorspiel.

![Latent Audio Synth mit zwei Klangprompts und Differenzkurve links sowie grüner Wellenform und Synthesizer-Steuerung rechts](abbildungen/28_latent_audio_synth.png)

**Abb. 4.25 · Latent Audio Synth:** *Embedding-Interpolation zwischen zwei Klangbeschreibungen (α = −0,17) mit geöffnetem Dimensions-Explorer links und erzeugter 12-Sekunden-Wellenform im Looper und Hüllkurven-Sequenzer rechts.*

#### 2. Re-enactment

- **Gegenstand und Verfahren:** Auf *Re-enactment* durchläuft eine eigene Aufnahme von Gesang, Instrumentalspiel, Sprache oder Raumstille nacheinander vier getrennte Modelle; Originalaufnahme und Nachbildung stehen in der linken Spalte direkt untereinander, während rechts sämtliche Zwischenausgaben der Kette lesbar bleiben.
- **Wichtige Bedienung:** Unter **Nimm etwas auf!** lässt sich bis zu **vier Minuten** über das Mikrofon aufnehmen (die Nachbildung dauert mindestens zehn Sekunden; auf Grafikkarten unter 50 GB Grafikspeicher endet die Ausgabe der kompakten Musik- und Geräuschmodelle bei zwei Minuten), vorab anhören oder über den Papierkorb verwerfen. Unter **Wahl des Modells** kann vor dem Start eines der vier Zielmodelle (*HeartMuLa* für Gesang mit Liedtext, *SA3 Music* und *SA3 SFX* auf Basis von *Stable Audio 3* für Instrumentalmusik beziehungsweise Geräusche sowie *VoxCPM2* für Sprache) manuell festgelegt werden; bleibt das Feld offen, wählt der Server das Zielmodell automatisch anhand der Analyse. Nach einem Klick auf die Schaltfläche **Die Aufnahme durch die vier Maschinen schicken** füllen sich rechts drei Spalten: Unter (1) **Audio-Analyse** stufen die Audio-Analysemodelle *CLAP-Music&Speech* (acht höchste Werte und letzter Platz) sowie *MuQ-MuLan* (fünf Spitzenwerte) die Aufnahme gegen eine vorab geschriebene Liste von **46 englischen Stil-, Stimm- und Stimmungsbegriffen** ein (menschliche Hörerinnen und Hörer trennen musikalische Traditionen rund anderthalbmal schärfer als solche Modelle, vgl. Papaioannou et al., 2026); unter (2) **Erkannte Wörter** überführt *HeartTranscriptor* (auf *Whisper*-Basis, Radford et al., 2023) das Audiosignal in Text samt automatisch zugeordneter Sprache und Übersetzung in die Oberflächensprache; unter (3) **Erzeugter Songtext** formuliert ein Sprachmodell daraus ohne Rückprüfung an der Tonaufnahme Stil-Schlagworte (**Stil:**) und einen Liedtext (`[Verse]`, `[Chorus]`), den das vierte Modell links unter **Ausgabe** vertont (bei langem Halten wendet die Plattform das Element auf die Rückseite **Produktion** mit Modell, Eingabe und Dauer).
- **Typischer Stolperstein:** Da die feste Kategorienliste keinen Eintrag für „keine Übereinstimmung“ enthält und *Whisper*-basierte Systeme selbst bei Stille, Klatschen oder Summen ausformulierte Sätze in wechselnden Sprachen ausgeben (Koenecke et al., 2024), wird bereits an der Aufnahme eines stillen Raums nachvollziehbar, dass jedes Glied der Kette unabhängig vom tatsächlichen Schallereignis Text- und Stilwerte erzeugt. Aus Persönlichkeits- und Urheberrechtsschutz ist kein Dateidownload vorgesehen; beim Leeren oder Verlassen der Seite löscht der Server Aufnahme und Nachbildung sofort.
- **Unterrichtsbeispiel · Raumstille, Summen und Mundart in vier Übersetzungsstufen (*Schule oder Medienwerkstatt · Musik-, Sprach- oder Ethikunterricht · 45 bis 90 Minuten*):** Kleingruppen nehmen nacheinander zwanzig Sekunden Raumstille, ein wortlos gesummtes oder geklopftes Rhythmusmotiv und eine gesungene Zeile in Familiensprache oder Mundart auf. Noch vor dem Abspielen der Nachbildung gleichen sie jede der drei rechten Spalten schriftlich mit ihrer Aufnahme ab: Welche der 46 englischen Stilbegriffe stehen bei *CLAP-Music&Speech* und *MuQ-MuLan* trotz Stille oder abweichender Singtradition oben (Papaioannou et al., 2026), welche Sprache und welche frei erfundenen Sätze gibt *HeartTranscriptor* beim Summen aus (Koenecke et al., 2024), und welche Genreformeln schreibt das Sprachmodell in den Liedtext? Nach dem Anhören diskutieren sie anhand der sichtbaren Bruchstellen, worin sich diese ausgewiesene Nachbildung von einer bloßen Kopie unterscheidet und wem ein solches Ergebnis zuzurechnen wäre. *Ablauf:* 15 Minuten Stille-Probe · 25 Minuten Summ- und Gesangsaufnahme mit Spaltenprotokoll · 20 Minuten Hörvergleich zu musikalischer Eigenlogik und Autorschaft.

![Re-enactment mit Aufnahme und HeartMuLa-Ausgabe links sowie den drei Zwischenspalten Audio-Analyse, Erkannte Wörter und Erzeugter Songtext rechts](abbildungen/31_re_enactment.png)

**Abb. 4.26 · Re-enactment:** *Vollständiger Vier-Stationen-Durchlauf einer wortlosen elfsekündigen Melodieaufnahme: Links stehen Original und HeartMuLa-Nachbildung untereinander, rechts zeigen Audio-Analyse (CLAP und MuQ-MuLan), Spracherkennung (HeartTranscriptor mit eigenmächtig gesetzter russischer Transkription) und Songtext-Entwurf jede Zwischenübersetzung offen vor.*

#### 3. MMAudio

- **Gegenstand und Verfahren:** Auf Basis von *MMAudio* (Cheng et al., 2025) berechnet das Netzwerk zu einem Standbild, einem Text oder beidem gemeinsam eine bis zu acht Sekunden lange Audiospur in `44,1 kHz`. Weil das Modell gemeinsam auf Video- und Audiodaten trainiert wurde, verrechnet es visuelle Bildmerkmale und Textsignale parallel im selben Netz, ohne das Bild zuvor in eine Wortbeschreibung zu übersetzen.
- **Wichtige Bedienung:** Links liegen **Bild hochladen (optional)** (Dateiupload oder direkte Skizze) und **Text-Prompt (optional)**; unter **Erweiterte Einstellungen** stehen **Dauer (s)** (`1` bis `8 s`, Standard `8 s`), **CFG** (`1` bis `15`, Standard `4,5`), **Schritte** (`10` bis `50`, Standard `25`) und **Seed** (`123456789`). Nach **Generieren** erscheint rechts der Audioplayer mit Download-Schaltfläche; alle Sitzungsläufe stehen zusätzlich unten in der Leiste **Läufe** (mit Favoriten-Stern) bereit.
- **Typischer Stolperstein:** Ein unbewegtes Standbild gibt keinen zeitlichen Bewegungsverlauf innerhalb der acht Sekunden vor. Solange das Browserfenster geöffnet bleibt, übernimmt die Plattform ein hochgeladenes Bild beim Wechsel zu *ImageBind Guidance* automatisch (Abmeldung oder Kurswechsel leert die Ablage).
- **Unterrichtsbeispiel · Standbild-Vertonung, widersprüchlicher Text und eigene Geräuschaufnahme (*Schule oder Filmwerkstatt · Musik-, Kunst- oder Medienunterricht · 45 bis 90 Minuten*):** Zweierteams laden eine eigene Zeichnung oder ein Standbild aus einer selbst gedrehten Szene hoch und berechnen bei festem Seed zunächst eine 8-Sekunden-Klangspur ganz ohne Text-Prompt, zu der sie drei präzise Hörbegriffe festhalten. Im zweiten Durchlauf ergänzen sie zu demselben Bild einen bewusst widersprüchlichen Text-Prompt (etwa Meeresbrandung zu einem trockenen Innenraum) und prüfen hörend, wann im gemeinsam trainierten Netz das Bild- und wann das Textsignal die erzeugte Audiospur bestimmt (Cheng et al., 2025). Abschließend wägen sie an ihrer Szene ab, wo ein generierter Hintergrundklang trägt (über **Läufe** als Favorit für *Flow* oder *Together* sicherbar) und wo eine eigene analoge Geräuschaufnahme (*Foley*) präziser bleibt. *Ablauf:* 15 Minuten Bildwahl und bildreiner Lauf · 20 Minuten Gegenprobe mit widersprüchlichem Text · 25 Minuten Hörkritik und Vergleich mit analoger Geräuschgestaltung.

![MMAudio mit hochgeladenem Bild und Text-Prompt links sowie berechneter Acht-Sekunden-Audiospur rechts](abbildungen/29_mmaudio.jpg)

**Abb. 4.27 · MMAudio:** *Gemeinsame Bild- und Textkonditionierung auf MMAudio: Aus hochgeladener Architekturstudie und kurzem Geräusch-Prompt berechnet das Modell eine achtsekündige Audiospur bei ausgewiesenen Laufparametern.*

#### 4. ImageBind Guidance

- **Gegenstand und Verfahren:** In *ImageBind Guidance* tritt dem gemeinsam trainierten *MMAudio* der entgegengesetzte Architekturweg gegenüber: *Stable Audio* arbeitet hier als reines Text-zu-Audio-Modell ohne eigenes Bildtraining; während des Entrauschens verschiebt der Server den Zwischenzustand Schritt für Schritt über den gemeinsamen 1024-dimensionalen Einbettungsraum von **ImageBind** (Girdhar et al., 2023) in Richtung des hochgeladenen Bildes (*Universal Guidance*, Bansal et al., 2024).
- **Wichtige Bedienung:** Neben **Bild hochladen** und **Basis-Prompt (optional)** stellen Nutzende über zwei Regler den Eingriff ein: Über **Guidance-Stärke** (`0,0` bis `10,0`, Standard `5,0`) regeln sie die Zugkraft des Bildvektors (unter `1` kaum hörbar, um `5` tragfähiger Arbeitsbereich), und über **Gelenkte Schritte** (`1` bis zur Gesamtschrittzahl, Standard alle `8`) bestimmen sie, auf wie viele Entrauschungsschritte die Bildlenkung einwirkt. Unter **Erweiterte Einstellungen** stehen **Gesamt-Schritte** (`4` bis `20`, Standard `8`), **Dauer (s)** (`1` bis `30 s`, Standard `10 s`), **CFG** (`1,0`) und **Seed** (`123456789`). Rechts steht auf der Ergebniskarte neben dem Audioplayer der berechnete Messwert **Cosine-Similarity (Bild-Audio-Nähe)** (Winkelähnlichkeit zweier Vektoren zwischen `−1` und `+1`).
- **Typischer Stolperstein:** Ein hochgeladenes Bild ist auf dieser Seite Pflicht; für einen ungesteuerten Kontrolllauf bleibt das Bild geladen, während **Guidance-Stärke** auf `0,0` gestellt wird. Sind unter *Gelenkte Schritte* weniger als alle Schritte gewählt, überlagert das in den ungesteuerten Restschritten neu eingemischte Rauschen die frühere Lenkung teilweise wieder.
- **Unterrichtsbeispiel · Verdeckter Hörtest und berechnete Vektornähe (*Schule · Musik-, Kunst- oder Informatikunterricht · 60 bis 90 Minuten*):** Gruppen laden ein Gemälde oder eine eigene Fotografie hoch und berechnen bei identischem Seed drei Klangspuren mit gestufter **Guidance-Stärke** (`1,0`, `5,0` und `10,0`, optional ergänzt um `0,0` mit kurzem Basis-Prompt als ungesteuerte Kontrolle). Ein Nachbarteam hört die drei Audiospuren verdeckt an, bringt sie nach vorab formulierten Kriterien für bildlich-akustische Stimmigkeit in eine Rangfolge und deckt erst danach die Werte der **Cosine-Similarity (Bild-Audio-Nähe)** auf: Bis zu welchem Punkt decken sich menschliches Hörurteil und Vektornähe, und ab welchem Wert geht eine höhere Vektornähe mit hörbaren Verzerrungen einher (Girdhar et al., 2023; Bansal et al., 2024)? *Ablauf:* 15 Minuten Bildwahl und Hörkriterien · 25 Minuten Dreierreihe über Guidance-Stärke · 25 Minuten verdeckter Hörtest im Tandem und Abgleich mit dem Messwert · 15 Minuten Auswertung im Plenum.

![ImageBind Guidance mit Leitbild und Stärke-Reglern links sowie generierter Audiospur und Kosinus-Ähnlichkeit 0,1929 rechts](abbildungen/30_imagebind_guidance.jpg)

**Abb. 4.28 · ImageBind Guidance:** *Gradientenlenkung von Stable Audio durch ein Leitbild im ImageBind-Raum (Guidance-Stärke 5,0 über alle 8 Schritte): Rechts weist die Plattform unter dem Zehn-Sekunden-Player die gemessene Bild-Audio-Kosinus-Ähnlichkeit (0,1929) aus.*

#### Ästhetische Bildung und Bezugsrahmen (Gruppe 4)

Im *Crossmodal Lab* treten Medienübergänge als technisch konstruierte Übersetzungsverfahren auseinander: Ein Standbild legt von sich aus keinen eindeutigen Klang fest, und keine feste Schlagwortliste deckt die kulturelle Eigenlogik einer gesungenen Phrase ab (Papaioannou et al., 2026; Koenecke et al., 2024). Im Abgleich von Vektorverschiebung, Kategorienraster, berechneter Winkelähnlichkeit und eigener Hörwahrnehmung lassen sich technische Kopplung und ästhetische Stimmigkeit präzise gegeneinander abwägen.

<!-- ailit-box -->
> *[AI-Literacy](https://doi.org/10.1787/65cd27d4-en):* *Create* 1–2, *Engage* 1–3, *Manage* 4, *Shape* 1–2.
<!-- /ailit-box -->

---

### 4.6 Gruppe 5 · Prompt Interception Lab

Im **Prompt Interception Lab** bildet die sprachliche Umschreibung durch eine *Interception* selbst den Gegenstand kontrollierter Serienvergleiche. In allen drei Instrumenten bleibt der Serien-Seed (`123456789`) konstant, eine unveränderte Referenzkachel steht voran und der umgeschriebene Wortlaut ist direkt neben oder an den erzeugten Bildern einsehbar; oben rechts am Maskensymbol der Hilfe erscheint nach dem ersten Lauf **Interpretationshilfe**. Zwei übergreifende Bedienregeln gelten in dieser Gruppe: Erstens ist die Interception-Auswahl (*Perspektiven*) in *Sprachmodell-Vergleich* und *Wirkungsvergleich* **rein lesend**; ruht der Mauszeiger auf einer gewählten Scheibe (oder wird sie gedrückt gehalten), klappt eine Lesekarte mit dem vollständigen Anweisungstext auf. Eigene Interceptions werden **in Flow** unter *Du bestimmst!* verfasst und gespeichert; einmal gespeicherte eigene Interceptions stehen anschließend hier in der mittleren Auswahlgruppe (Stiftsymbol) bereit *(über die leere Vorlage „Du bestimmst!“ öffnet sich auf diesen Vergleichsseiten kein eigenes Textfeld)*. Zweitens lässt sich auf das Eingabefeld aller drei Instrumente auch ein **Bild ziehen**: Ein Bild-Sprach-Modell überführt das Bild zunächst in einen Beschreibungstext im Eingabefeld; bleibt dieser Text unverändert stehen, zeigt die Bildwand in *Wirkungsvergleich* und *Ästhetische Pole* zusätzlich das hochgeladene Original als erstes **Referenzbild**, gefolgt von der neutralen Kontrollkachel **Ohne Perspektive** beziehungsweise **Ohne Einstellung** *(wird der Beschreibungstext im Feld von Hand abgeändert, beginnt die Bildwand wie bei getipptem Text direkt mit der Kontrollkachel **Referenzbild**)*.

#### 1. Sprachmodell-Vergleich

- **Gegenstand und Verfahren:** Ausgangstext und genau eine gewählte Interception (Feld **Perspektive**, beim Öffnen noch leer) bleiben konstant, während derselbe Umschreibauftrag gleichzeitig an mehrere Sprachmodelle geht. Im Serienraster wird nebeneinander vergleichbar, wie verschieden einzelne Sprachmodelle dieselbe gestalterische Regel sprachlich ausführen (Fang et al., 2024; De Rosa Palmini & Cetinic, 2025).
- **Wichtige Bedienung:** Nach Eingabe eines Textes (oder Auswahl über *Beispiel-Prompt wählen*) und einer Interception (etwa *Gegen das Modell* oder *Konsumkritik*) stehen unter **Schreibende Modelle** vier Zusammenstellungen zur Wahl: **Open Weights** (vier lokal betriebene Modelle mit veröffentlichten Gewichten), **Closed Weights** (drei Modelle externer Anbieter über europäische Schnittstellen), **Modellfamilie** (verschiedene Größen derselben Modellreihe) oder **Custom** (freie Einzelwahl über *Add* und *Remove*). Unter **Bildmodell** wird genau eines von sechs lokalen Bildmodellen festgelegt (*SD 1.5*, *SDXL*, *CommonCanvas XL C*, *SD 3.5 Large*, *Flux 2*, *Flux 3 Klein*; voreingestellt *Flux 2*). Nach **Serie starten** erscheint im Raster zuoberst die Kontrollzeile **Referenzbild** (zum unveränderten Ausgangsprompt), darunter je Sprachmodell die Textspalte **Umgeschriebener Prompt** neben dem erzeugten Bild; Wörter, die wörtlich aus dem Anweisungstext der Interception übernommen wurden, sind farbig hervorgehoben. Frühere Serienläufe bleiben darunter zum Vergleich stehen; Einzelbilder lassen sich in der Großansicht herunterladen.
- **Typischer Stolperstein:** Viele farbig markierte Wörter belegen noch keine eigenständige Umsetzung: Kleinere Sprachmodelle reihen häufig einzelne Reizwörter der Vorlage wörtlich aneinander, ohne das Ausgangsmotiv inhaltlich zu verschieben.
- **Unterrichtsbeispiel · Kunsttradition und eigene Regel im Sprachmodellvergleich (*Schule oder Hochschule · Kunst-, Sprach- oder Medienunterricht · 90 Minuten*):** Kleingruppen wählen entweder eine kunstgeschichtliche Interception (etwa *Bauhaus* oder *Literati*), zu der sie vorab anhand von Fachliteratur oder Museumsbeständen drei formale Kennzeichen und drei gängige Klischees festhalten, oder sie verfassen und speichern vorab in **Flow** unter *Du bestimmst!* eine eigene Haltung und laden sie hier aus der mittleren Auswahlgruppe (Stiftsymbol). Nach **Serie starten** unter **Open Weights** (und bei eingerichteter Anbindung **Closed Weights**) auf demselben Bildmodell lesen sie Zeile für Zeile die Spalte **Umgeschriebener Prompt** samt Wortmarkierungen gegen ihre Kriterien: Welches Sprachmodell setzt die strukturelle Regel eigenständig um, wo werden bloß wiederkehrende Schlagworte aufgezählt (De Rosa Palmini & Cetinic, 2025), sperrige Vorgaben ins Gefällige geglättet (Guo et al., 2025) oder modellspezifische Darstellungsverzerrungen eingeführt (Fang et al., 2024), und wie lässt sich der eigene Regeltext in **Flow** präziser fassen? *Ablauf:* 20 Minuten Kriterienliste oder eigener Regelentwurf in Flow · 35 Minuten Serienlauf und Textvergleich · 35 Minuten Bildvergleich und Überarbeitung.

![Sprachmodell-Vergleich mit Perspektive Gegen das Modell, umgeschriebenen Prompts und zugehörigen Flux-2-Bildern](abbildungen/13_sprachmodell_vergleich.jpg)

**Abb. 4.29 · Sprachmodell-Vergleich:** *Serienraster zur Perspektive „Gegen das Modell“ auf Flux 2: Neben dem unveränderten Referenzbild führt ein kleines lokales Modell (EuroLLM 1,7b) den Auftrag als abstrakte Aufsatzgliederung aus, die das Bildmodell wörtlich als Textblatt setzt, während Qwen 3 1,7b eine ausgearbeitete Landschaftsszene formuliert.*

#### 2. Wirkungsvergleich

- **Gegenstand und Verfahren:** Im *Wirkungsvergleich* kehrt sich die Versuchsanordnung um: Das umschreibende Standardsprachmodell der Plattform (im Hintergrund fest gesetzt) und genau ein gewähltes **Bildmodell** bleiben konstant, während mehrere Interceptions parallel auf denselben Ausgangstext oder dieselbe Bildvorlage angewendet werden (Bianchi et al., 2023; De Rosa Palmini & Cetinic, 2025).
- **Wichtige Bedienung:** Unter **Perspektiven** lassen sich über das Plus-Symbol beliebig viele Interceptions zusammenstellen (beim Öffnen noch leer; `×` entfernt einzelne Einträge) und unter **Bildmodell** eines der drei hochauflösenden lokalen Modelle wählen (*SD 3.5 Large*, *Flux 2* oder *Flux 3 Klein*; voreingestellt *SD 3.5 Large*). Nach **Serie starten** baut die Plattform rechts auf der Bildwand zuerst **Referenzbild** auf (beziehungsweise bei unverändert übernommenem Vorlagenbild das hochgeladene **Referenzbild** und daneben **Ohne Perspektive**), gefolgt von einer Kachel je gewählter Interception bei identischem Seed.
- **Typischer Stolperstein:** Der umgeschriebene Text liegt platzsparend hinter der Kachel: Erst wenn der Mauszeiger unten links auf dem **Namensschild der Kachel** ruht (oder das Schild gedrückt gehalten wird), klappt die Lesekarte mit dem vollständigen umgeschriebenen Prompt und den farbigen Wortmarkierungen auf (in der Vollbildansicht einer Kachel steht dagegen nur der englische Zielprompt für das Bildmodell).
- **Unterrichtsbeispiel · Ein Werk der Kunstgeschichte unter vier Haltungen und der Satz dazwischen (*Schule · Kunst-, Sprach- oder Geschichtsunterricht · 60 bis 90 Minuten*):** Eine Gruppe zieht die gemeinfreie Reproduktion eines bekannten Gemäldes (etwa Caspar David Friedrichs *Wanderer über dem Nebelmeer*, 1818) auf das Eingabefeld, liest die automatisch erzeugte Bildbeschreibung gegen das Original, belässt sie für den ersten Durchgang unverändert (sodass das Gemälde als **Referenzbild** neben **Ohne Perspektive** auf der Wand stehen bleibt) und wählt vier kontrastierende Interceptions (*Konsumkritik*, *Im Gegenteil!*, *Renaissance*, *Entkitscher*). Bevor die Beteiligten mit dem Zeiger auf das **Namensschild** einer fertigen Kachel fahren, notieren sie anhand des Bildes eine Vermutung darüber, wie der Zwischentext formuliert worden sein könnte, und prüfen diese Vermutung anschließend Satz für Satz an der Lesekarte (Bianchi et al., 2023; De Rosa Palmini & Cetinic, 2025). *Ablauf:* 15 Minuten Vorlagenbild und Ausgangsbeschreibung prüfen · 20 Minuten Serienlauf und Rückschluss vom Bild auf den Text · 25 Minuten Auswertung der Lesekarten · 15 Minuten Diskussion über Aneignung und Rahmenwechsel.

![Wirkungsvergleich mit gewählten Perspektiven-Scheiben links und dreiteiliger Serienwand rechts](abbildungen/14_wirkungsvergleich.jpg)

**Abb. 4.30 · Wirkungsvergleich:** *Serienwand am selben Vorlagentext auf SD 3.5 Large: Dem unveränderten Referenzbild stehen die parallelen Umschreibungen der Perspektiven „Gutes Bild“ und „Gegen das Modell“ bei konstantem Schreib- und Bildmodell direkt gegenüber.*

#### 3. Ästhetische Pole

- **Gegenstand und Verfahren:** Aktuelle Bildgeneratoren sind durch nachgeschaltetes Präferenztraining stark auf glatte Hochglanz-Standards ausgerichtet (kritisch untersucht bei Guo et al., 2025; zur Aufschlüsselung menschlicher Bildbewertungen in zehn Einzelmerkmale vgl. Xu et al., 2024). In *Ästhetische Pole* sind genau jene zehn englisch benannten Bildkriterien einzeln als Regler zugänglich, aus denen auf der Plattform die gegensätzlichen Vorlagen *Gutes Bild* und *Schlechtes Bild* zusammengesetzt sind.
- **Wichtige Bedienung:** Unter **Eigenschaften** lässt sich jedes der zehn Merkmale (etwa Schärfe, Farbabstimmung, Detailgrad oder Stimmung) auf einer Skala aus **drei bis sieben englischen Wortstufen** verstellen: Das **linke** Ende markiert jeweils den normierten Schönheits- und Hochglanzpol, das **rechte** Ende den gezielten formalen Bruch (etwa Unschärfe, fehlender Hintergrund oder Fragmentierung), dazwischen liegt die neutrale Mittelstufe (`ordinary` beziehungsweise `neutral`). Über fünf englische Schnellwahl-Schaltflächen oberhalb der Liste (`“best”`, `“better”`, `“neutral”`, `“worse”`, `“worst”`) stellen Nutzende sämtliche zehn Regler gemeinsam um; unter **Bildmodell** stehen alle sechs lokalen Bildmodelle zur Wahl (voreingestellt *SD 3.5 Large*). Bei jedem Klick auf **Serie starten** bleiben frühere Durchläufe erhalten und neue Kacheln treten rechts als **Zeile 1**, **Zeile 2** und so fort hinzu, jeweils eingeleitet durch **Referenzbild** (bei allen zehn Kriterien auf neutraler Stufe, beziehungsweise **Referenzbild** plus **Ohne Einstellung** bei unveränderter Bildvorlage). Am Namensschild jeder Kachel sind beim Überfahren sowohl die veränderten Eigenschaftswörter als auch der daraus formulierte Bildprompt einsehbar.
- **Typischer Stolperstein:** Werden alle zehn Regler zugleich ans rechte Extrem (`“worst”`) geschoben, zerfällt das Motiv häufig bis zur Unkenntlichkeit; gestalterisch aufschlussreicher ist es, ausgehend von `“neutral”` oder `“best”` gezielt nur zwei oder drei Kriterien nach rechts zu verschieben.
- **Unterrichtsbeispiel · Hochglanznorm und gezielter formaler Bruch auf den Eigenschaftsskalen (*Schule oder Medienwerkstatt · Kunst- oder Ethikunterricht · 90 Minuten*):** Ausgehend von einem alltäglichen Wohn-, Straßen- oder Arbeitsmotiv (ohne reale Personennamen) starten Zweierteams in **Zeile 1** mit der Schnellwahl `“best”` gegenüber dem neutralen **Referenzbild** und verschieben in **Zeile 2** bis **Zeile 4** von `“neutral”` aus gezielt einzelne Kriterien nach rechts: erst Beleuchtung und Bildaufbau, dann Schärfe und Stimmung, zuletzt das Extrem `“worst”`. Über die Lesekarten an den Namensschildern untersuchen sie an der Bildwand zweierlei: Welche Lebenswelten, Gebrauchsspuren und Personendarstellungen verschwinden im Bildmodell unter der Einstellung `“best”` und treten erst nahe dem Pol `“worst”` auf (Guo et al., 2025; Xu et al., 2024), und an welcher Stelle überzeugt ein gezielter formaler Bruch bildnerisch stärker als werbliche Glättung? *Ablauf:* 20 Minuten Referenz- und Hochglanzlauf · 35 Minuten Einzelverschiebungen und Lesekarten-Protokoll · 35 Minuten gemeinsame Bildkritik.

![Ästhetische Pole mit zehn Checklisten-Reglern links sowie Referenzbild, Zeile 1 und Zeile 2 rechts im Vergleich](abbildungen/15_aesthetische_pole.jpg)

**Abb. 4.31 · Ästhetische Pole über zehn Checklisten-Skalen:** *Vergleich zu „Eine Brücke über einen Fluss im Frühnebel mit zwei Spaziergängern“ unter `SD 3.5 Large`: links das neutrale Referenzbild, daneben `Zeile 1` unter der Voreinstellung „best“ und `Zeile 2` unter „worst“ mit den zugehörigen zehn Skalenwerten links.*

#### Ästhetische Bildung und Bezugsrahmen (Gruppe 5)

Im *Prompt Interception Lab* tritt Sprache als formende Zwischenschicht zwischen Ausgangsvorstellung und algorithmischer Bildberechnung hervor: Vorlagen werden in Sprach- und Bildmodellen entlang statistischer Textmuster und antrainierter Präferenzskalen umgerechnet (De Rosa Palmini & Cetinic, 2025; Guo et al., 2025). Im systematischen Vergleich über Sprachmodelle, Haltungen und ästhetische Einzelkriterien hinweg wird nachprüfbar, welche sprachlichen und normativen Setzungen in ein generiertes Bild eingehen.

<!-- ailit-box -->
> *[AI-Literacy](https://doi.org/10.1787/65cd27d4-en):* *Create* 1–3, *Engage* 1–3, 6, *Manage* 3–4, *Shape* 2.
<!-- /ailit-box -->

---

### 4.7 Gruppe 6 · LoRA Training

Die sechste Gruppe richtet die Untersuchung auf den Schritt **vor** der Modellnutzung: Mit **LoRA Training** (*Low-Rank Adaptation*, Hu et al., 2022; zur gegenstands- und stilbezogenen Feinabstimmung von Diffusionsmodellen vgl. Ruiz et al., 2023) lässt sich das lokale Bildmodell *Stable Diffusion 3.5 Large* anhand einer kuratierten eigenen Bildreihe um einen kompakten Stil- oder Form-Adapter erweitern, ohne das Grundmodell neu zu berechnen. Im Schwesterinstrument **LoRA Explorer** wird anschließend im kontrollierten Vier-Zeilen-Vergleich geprüft, welche Merkmale durch das Training tatsächlich hinzutreten und wo unbeteiligte Motive ungewollt verschoben werden (*Verteilungsdrift*, Kim et al., 2025).

#### 1. LoRA Training

- **Gegenstand und Verfahren:** Aus einer kuratierten Reihe eigener Werke berechnet der Server im Trainingslauf eine kompakte Zusatzdatei (im Format `.safetensors` ohne ausführbaren Programmcode), mit der sich bei Angabe eines festgelegten Auslöseworts (*Trigger-Wort*) die Bildberechnung von *Stable Diffusion 3.5 Large* in Richtung der Trainingsreihe verschieben lässt.
- **Wichtige Bedienung:** Oben links werden ein **Projektname** (mindestens vier Zeichen) und kommagetrennte **Trigger-Wörter** eingetragen (das erste Wort bildet den Haupt-Auslöser) und unter **Trainingsbilder (10–50 empfohlen)** mindestens fünf eigene Bilddateien abgelegt. Unmittelbar nach dem Ablegen durchlaufen alle Dateien die Sicherheitsprüfung und werden durch ein lokales Bild-Sprach-Modell einzeln beschrieben: Da genau diese Beschriftungen in das Training eingehen, empfiehlt es sich, sämtliche Texte unter dem Uploadfeld gegen die Vorlagen zu lesen und **von Hand zu korrigieren** (oder über **Alle erneut beschreiben** neu anzufordern). Unten in der linken Spalte sind unter **Trainingsaufbau** die aktiven Parameter transparent ausgewiesen (*Wiederholungen × Epochen* als vollständige Durchläufe über den Bildbestand, *Rang 32 / 16* als Kapazität der Zusatzmatrizen, *Lernrate* als Anpassungsschrittweite, *Optimizer* als Korrekturverfahren, *Auflösung 1024 × 1024*, mittrainierter *Text-Encoder*, *Batch-Größe 1* für je ein Trainingsbild pro Rechenschritt sowie *Zwischenstände*), während unter **Kosten pro Durchlauf** vorab Dauer (etwa ein bis drei Stunden Rechenzeit), Kilowattstunden, geschätzte CO₂-Emissionen nach deutschem Strommix (Icha & Lauf, 2026) und Baum-Aufnahmetage beziffert stehen. Beim Klick auf das Start-Dreieck (**Training starten**) öffnet die Plattform zunächst das Prüffenster **GPU VRAM Prüfung** (erforderlich sind **22 GB freier Grafikspeicher** bei Karten unter 40 GB Gesamtspeicher bzw. **35 GB** ab 40 GB; durch *ComfyUI* und Sprachmodelle belegter Speicher lässt sich dort über **ComfyUI + LLM VRAM freigeben** räumen; erreicht eine Karte die Anforderung auch komplett frei nicht, meldet das Prüffenster sie als zu klein und bietet das Freigeben nicht an), aus dem heraus der Lauf startet; rechts gibt der Server das Trainings-Protokoll aus, über **Stopp** brechen Nutzende den Lauf jederzeit ab.
- **Typischer Stolperstein (Kursfreigabe und DSGVO-Löschung):** Wird ein Training bei aktiv ausgewähltem **Kurs** gestartet, registriert der Server den fertigen Adapter automatisch für genau diesen Kurs, sodass er allen Plätzen dieses Kurses in **Flow** bereitsteht; ein Training außerhalb eines Kurses (**Eigene Nutzung**) erscheint zwar sofort im *LoRA Explorer*, steht in Flow aber erst nach Freigabe durch die Administration unter *Einstellungen → LoRAs* zur Verfügung. Wird die Seite neu geöffnet (sodass die Upload-Zone leer ist) und der bestehende **Projektname** eingetragen, erscheint unten links **Projektdaten löschen (DSGVO)**: Nach Bestätigung der (derzeit englischsprachigen) Sicherheitsrückfrage löscht der Server sämtliche gespeicherten Trainingsbilder und Beschriftungen dieses Projekts endgültig, während die trainierte Adapterdatei erhalten bleibt.
- **Unterrichtsbeispiel · Werkauswahl, Beschriftungskorrektur und Energiebilanz (*Schule, Hochschule oder Kunstwerkstatt · Kunst-, Medien- oder Ethikunterricht · 90 Minuten Vorbereitung, bei vollem Training 2 × 90 Minuten*):** Eine Gruppe stellt bei aktiv ausgewähltem Kurs aus eigenen personenfreien Arbeiten (etwa zwanzig kontrastreichen Linolschnitten, Tuschestrukturen oder Ortsstudien) eine Trainingsreihe zusammen, begründet für jedes aufgenommene und ausgeschlossene Blatt die ästhetische Auswahl und legt ein eindeutiges Kunstwort als Haupt-Trigger fest (Ruiz et al., 2023). Nach dem Hochladen redigieren die Beteiligten Satz für Satz die automatisch erzeugten Bildbeschreibungen gegen ihre Originale *(bereits diese Beschriftungskritik trägt als geschlossene 45-Minuten-Einheit ohne anschließenden Trainingslauf)*. Vor dem Start über **GPU VRAM Prüfung** setzen sie die ausgewiesenen **Kosten pro Durchlauf** (Kilowattstunden und CO₂ nach Icha & Lauf, 2026) ins Verhältnis zum Alltagsstromverbrauch und halten schriftlich fest, ob das künstlerische Vorhaben diesen Energieeinsatz rechtfertigt; nach Abschluss der Reihe öffnen sie die Seite neu, tragen den Projektnamen ein und löschen die Rohdateien über **Projektdaten löschen (DSGVO)**, während der Kurs-Adapter für *LoRA Explorer* und **Flow** nutzbar bleibt. *Ablauf:* 30 Minuten Werkauswahl und Kriterien · 35 Minuten automatische Bildsätze gegen die Originale redigieren · 25 Minuten Energiebilanz abwägen und Lauf über *GPU VRAM Prüfung* starten (Termin 2: Auswertung im LoRA Explorer, Einsatz in Flow und DSGVO-Löschung).

![LoRA Training mit sechs vorbeschrifteten Linolschnitt-Studien und Energieabschätzung links sowie Protokollfenster rechts](abbildungen/32_lora_training.jpg)

**Abb. 4.32 · LoRA Training:** *Vorbereiteter Trainingslauf („linolschnitt_werkstatt“) mit Trigger-Wörtern, sechs hochgeladenen Grafikstudien samt editierbaren automatischen Bildbeschreibungen, festem Trainingsaufbau (Rang 32/16, AdamW8bit) sowie vorab ausgewiesener Energie- und CO₂-Abschätzung.*

![Geöffnetes Dialogfenster GPU VRAM Prüfung mit Speicherbalken, Freigabe-Schaltfläche und Energiebilanz](abbildungen/32_detail_lora_vram_dialog.png)

**Abb. 4.33 · Detail · Prüffenster GPU VRAM Prüfung vor Trainingsstart:** *Beim Klick auf das Start-Dreieck geöffnetes Prüffenster „GPU VRAM Prüfung“ mit Auslastungsbalken, belegtem und freiem Grafikspeicher, Schaltfläche „ComfyUI + LLM VRAM freigeben“ sowie vorab bezifferter Kilowattstunden- und CO₂-Spanne des Durchlaufs.*

#### 2. LoRA Explorer

- **Gegenstand und Verfahren:** An einzelnen Probebildern in Flow lässt sich kaum zuverlässig ablesen, ob ein Adapter eine übertragbare gestalterische Machart erfasst hat oder lediglich ein Trainingsmotiv wiederholt. Im *LoRA Explorer* ist dafür das vierzeilige Vergleichsprotokoll aus der Personalisierungsforschung umgesetzt (Ruiz et al., 2023; Kim et al., 2025).
- **Wichtige Bedienung:** Links wird unter **Adapter** ein vorhandener Adapter für *Stable Diffusion 3.5* gewählt (darunter die drei vorinstallierten Fotografie-Adapter *19th Century Photography Landscape*, *Destroyed Negative* und *Solarization* sowie eigene Trainings), darunter das Feld **Trigger-Wort** geprüft, unter **Motive, eines pro Zeile** eine Liste von Testmotiven eingetragen (bei jedem Klick auf ein Beispiel fügt die Plattform eine weitere Zeile und damit eine Vergleichsspalte hinzu) und die **Adapter-Stärke** zwischen `50 %` und `100 %` eingestellt (voreingestellt `100 %`). Nach **Vergleich starten** berechnet der Server für jede Motivspalte bei identischem Seed (`123456789`) vier Zeilen auf *Stable Diffusion 3.5 Large*: (1) **Modell · ohne Trigger** (unverändertes Grundmodell), (2) **Modell · Trigger** (reine Wortwirkung des Triggers im Grundmodell als Gegenprobe), (3) **Adapter · Trigger** (tatsächlicher Zugewinn durch das Training gegenüber Zeile 2) und (4) **Adapter · ohne Trigger** (Prüfung auf **Verteilungsdrift** gegenüber Zeile 1: Verschiebt der geladene Adapter bereits fremde Motive ohne Trigger-Wort?). Oben rechts neben dem Maskensymbol der Hilfe blendet die Plattform **Interpretationshilfe** ein; alle Einzelbilder sind herunterladbar.
- **Typischer Stolperstein:** Solange der Trainingsordner eines eigenen Projekts auf dem Server liegt, setzt die Plattform dessen Trigger-Wort beim Anklicken des Adapter-Chips automatisch ein. Nach einer **DSGVO-Projektdatenlöschung** (sowie bei Adaptern ohne Trainingsordner) fehlt das Trigger-Wort in Automatik und Beispiel-Liste, und beim Wechsel von einem anderen Adapter bleibt dessen bisheriger Eintrag stehen, bis das Feld von Hand geleert oder überschrieben wird; das eigene Trigger-Wort sollte daher vor dem Löschen der Rohdaten notiert oder in Flow am Adapter abgelesen werden.
- **Unterrichtsbeispiel · Wortwirkung, Trainingszugewinn und Verteilungsdrift im Vier-Zeilen-Raster (*Schule oder Fortbildung · Kunst-, Sprach- oder Informatikunterricht · 45 bis 90 Minuten*):** Teams prüfen im *LoRA Explorer* entweder direkt ohne eigenen Trainingsvorlauf einen vorinstallierten Fotografie-Adapter (etwa *Solarization* oder *Destroyed Negative*) oder einen im Kurs trainierten Adapter gleichzeitig an drei Motivspalten: einem naheliegenden Motiv, einer Alltagsszene (etwa `first meal of the day`) und einem sachfremden Gegenstand außerhalb der Trainingsreihe. Am Vier-Zeilen-Raster vergleichen sie systematisch Zeile 2 gegen Zeile 1 (Was löst bereits das englische Fachwort allein im Grundmodell aus?), Zeile 3 gegen Zeile 2 (Was tritt erst durch den trainierten Adapter hinzu?) und Zeile 4 gegen Zeile 1 am sachfremden Gegenstand: Überträgt das Modell mit geladenem Adapter schon **ohne Trigger-Wort** Formen oder Gegenstände der Trainingsreihe auf fremde Motive (*Verteilungsdrift*, Kim et al., 2025)? Auf Basis dieses Befunds legen die Teams begründet fest, mit welcher Adapter-Stärke sie in **Flow** weiterarbeiten. *Ablauf:* 15 Minuten Motivwahl und Vier-Zeilen-Aufbau · 30 Minuten Auswertung über drei Spalten (bei Bedarf Vergleich `65 %` gegen `100 %` Stärke) · 20 Minuten Befundsicherung.

![LoRA Explorer mit 4x3-Vergleichsraster für den Adapter solarization über drei Motive mit und ohne Trigger-Wort](abbildungen/33_lora_explorer.jpg)

**Abb. 4.34 · LoRA Explorer: Vier-Zeilen-Vergleich über drei Motive:** *Prüfraster für den Adapter `solarization` bei `100 %` Stärke über drei Motive (Gewächshaus, Steinbrücke, Teekanne) in den vier Zeilen „Modell · ohne Trigger“, „Modell · Trigger“, „Adapter · Trigger“ und „Adapter · ohne Trigger“.*

#### Ästhetische Bildung und Bezugsrahmen (Gruppe 6)

Im Zusammenspiel von *LoRA Training* und *LoRA Explorer* bündeln sich Grundfragen generativer Bildproduktion an einem selbst verantworteten Korpus: Beim Kuratieren begründen Gruppen Auswahl und Ausschluss unter Knappheit, das vorbeschriftende Bild-Sprach-Modell bestimmt mit, welche Merkmale als „Stil“ in die Gewichte eingehen, der Energie- und CO₂-Aufwand ist vor dem Start beziffert ausgewiesen (Icha & Lauf, 2026), und anhand des Vier-Zeilen-Protokolls lassen sich übertragbare Formmerkmale von ungewollter Verteilungsdrift abgrenzen (Ruiz et al., 2023; Kim et al., 2025).

<!-- ailit-box -->
> *[AI-Literacy](https://doi.org/10.1787/65cd27d4-en):* *Create* 3–4, *Engage* 2–3, 5–7, *Manage* 3–4, *Shape* 1, 3.
<!-- /ailit-box -->

---

### 4.8 Weiterführende Literatur

- **Bansal, A., Chu, H.-M., Schwarzschild, A., Sengupta, S., Goldblum, M., Geiping, J., & Goldstein, T. (2024).** Universal Guidance for Diffusion Models. *International Conference on Learning Representations (ICLR 2024)*. https://arxiv.org/abs/2302.07121  
  Methodische Grundlage für die schrittweise Steuerung eines laufenden Diffusionsprozesses durch ein externes Merkmalsmodell (ImageBind Guidance).
- **Bianchi, F., Kalluri, P., Durmus, E., Ladhak, F., Cheng, M., Nozza, D., Hashimoto, T., Jurafsky, D., Zou, J., & Caliskan, A. (2023).** Easily Accessible Text-to-Image Generation Amplifies Demographic Stereotypes at Large Scale. *Proceedings of the 2023 ACM Conference on Fairness, Accountability, and Transparency (FAccT 2023)*, 1493–1504. https://doi.org/10.1145/3593013.3594095  
  Empirischer Nachweis, wie Text-zu-Bild-Modelle soziale und demografische Stereotype verstärken und wie veränderte Prompt-Formulierungen darauf einwirken (im Forschungsregal der Plattform).
- **Blodgett, S. L., Lopez, G., Olteanu, A., Sim, R., & Wallach, H. (2021).** Stereotyping Norwegian Salmon: An Inventory of Pitfalls in Fairness Benchmark Datasets. *Proceedings of the 59th Annual Meeting of the Association for Computational Linguistics (ACL-IJCNLP 2021)*, 1004–1015. https://doi.org/10.18653/v1/2021.acl-long.81  
  Methodenkritik gängiger Bias-Datensätze (darunter WinoBias) als Hintergrund für die Trennung von Bias Research 1 und 2.
- **Bolukbasi, T., Chang, K.-W., Zou, J., Saligrama, V., & Kalai, A. (2016).** Man is to Computer Programmer as Woman is to Homemaker? Debiasing Word Embeddings. *Advances in Neural Information Processing Systems (NeurIPS 2016)*. https://arxiv.org/abs/1607.06520  
  Grundlagenarbeit zu Richtungsachsen aus Wort-Gegensatzpaaren in gelernten Vektorräumen (Hintergrund zu Semantischen Achsen im Latent Audio Synth, im Forschungsregal der Plattform).
- **Cheng, H. K., Ishii, M., Hayakawa, A., Shibuya, T., Schwing, A., & Mitsufuji, Y. (2025).** MMAudio: Taming Multimodal Joint Training for High-Quality Video-to-Audio Synthesis. *Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR 2025)*, 28901–28911. https://doi.org/10.1109/CVPR52734.2025.02691  
  Architekturbeschreibung des gemeinsam auf Video-Audio- und Text-Audio-Daten trainierten Flow-Matching-Modells in MMAudio.
- **Choi, J., Lee, J., Shin, C., Kim, S., Kim, H., & Yoon, S. (2022).** Perception Prioritized Training of Diffusion Models. *Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR 2022)*, 11472–11481. https://arxiv.org/abs/2204.00227  
  Grundlage für die drei groben Phasen des Entrauschens (*Komposition*, *Semantik*, *Detail*) in Denoising Archaeology und der Encoder Fusion Workbench.
- **De Rosa Palmini, M.-T., & Cetinic, E. (2025).** Exploring Language Patterns of Prompts in Text-to-Image Generation and Their Impact on Visual Diversity. *Proceedings of the 2025 ACM Conference on Fairness, Accountability, and Transparency (FAccT 2025)*, 2318–2348. https://doi.org/10.1145/3715275.3732158  
  Empirische Analyse von über sechs Millionen Text-zu-Bild-Prompts zu formelhaften Sprachmustern und wiederholten Deskriptoren sowie der daraus folgenden Verengung der Bildvielfalt (Hintergrund zum Prompt Interception Lab).
- **Durmus, E., Nguyen, K., Liao, T. I., Schiefer, N., Askell, A., Bakhtin, A., Chen, C., Hatfield-Dodds, Z., Hernandez, D., Joseph, N., Lovitt, L., McCandlish, S., Sikder, O., Tamkin, A., Thamkul, J., Kaplan, J., Clark, J., & Ganguli, D. (2024).** Towards Measuring the Representation of Subjective Global Opinions in Language Models. *First Conference on Language Modeling (COLM 2024)*. https://arxiv.org/abs/2306.16388  
  Empirische Untersuchung kultureller und globaler Wertprägungen in den Ausgaben von Sprachmodellen.
- **Elhage, N., Hume, T., Olsson, C., Schiefer, N., Henighan, T., Kravec, S., Hatfield-Dodds, Z., Lasenby, R., Drain, D., Chen, C., Grosse, R., McCandlish, S., Kaplan, J., Amodei, D., Wattenberg, M., & Olah, C. (2022).** Toy Models of Superposition. *Transformer Circuits Thread*. https://arxiv.org/abs/2209.10652  
  Anschauliche Erklärung, warum Konzepte über viele Dimensionen verteilt kodiert sind (Hintergrund zum Dimension Explorer).
- **Esser, P., Kulal, S., Blattmann, A., Entezari, R., Müller, J., Saini, H., Levi, Y., Lorenz, D., Sauer, A., Boesel, F., Podell, D., Dockhorn, T., English, Z., Lacey, K., Goodwin, A., Marek, Y., & Rombach, R. (2024).** Scaling Rectified Flow Transformers for High-Resolution Image Synthesis. *Proceedings of the 41st International Conference on Machine Learning (ICML 2024)*, PMLR 235, 12606–12633. https://arxiv.org/abs/2403.03206  
  Architekturbeschreibung von Stable Diffusion 3 (Grundlage von Stable Diffusion 3.5: MMDiT und Zusammenspiel der drei Text-Encoder CLIP-L, CLIP-G und T5).
- **Evans, Z., Parker, J. D., Carr, C., Zukowski, Z., Taylor, J., & Pons, J. (2025).** Stable Audio Open. *2025 IEEE International Conference on Acoustics, Speech and Signal Processing (ICASSP 2025)*. https://doi.org/10.1109/ICASSP49660.2025.10888461  
  Veröffentlichung zur offenen textgesteuerten Klang-Diffusionsarchitektur hinter der Stable-Audio-Modellreihe (Latent Audio Synth und ImageBind Guidance).
- **Fang, X., Che, S., Mao, M., Zhang, H., Zhao, M., & Zhao, X. (2024).** Bias of AI-generated content: an examination of news produced by large language models. *Scientific Reports*, 14, 5224. https://doi.org/10.1038/s41598-024-55686-2  
  Vergleichende Analyse systematischer Verzerrungen in Texten verschiedener großer Sprachmodelle (Sprachmodell-Vergleich).
- **Girdhar, R., El-Nouby, A., Liu, Z., Singh, M., Alwala, K. V., Joulin, A., & Misra, I. (2023).** ImageBind: One Embedding Space to Bind Them All. *Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR 2023)*, 15180–15190. https://doi.org/10.1109/CVPR52729.2023.01457  
  Gemeinsamer Einbettungsraum für sechs Modalitäten (darunter Bild, Text und Audio) als Grundlage für ImageBind Guidance.
- **Guo, W. M., Qian, Q., Hasan, K., & Du, S. (2025).** Position: Universal Aesthetic Alignment Narrows Artistic Expression. *Proceedings of the 43rd International Conference on Machine Learning (ICML 2026)* (Vorabfassung 2025 unter *arXiv:2512.11883*). https://arxiv.org/abs/2512.11883  
  Kritik universeller ästhetischer Glättung in Bildmodellen und ihrer Verengung künstlerischer Ausdrucksformen (Ästhetische Pole).
- **Hertz, A., Mokady, R., Tenenbaum, J., Aberman, K., Pritch, Y., & Cohen-Or, D. (2023).** Prompt-to-Prompt Image Editing with Cross Attention Control. *International Conference on Learning Representations (ICLR 2023)*. https://arxiv.org/abs/2208.01626  
  Grundlage zum räumlichen Zusammenspiel von Wörtern und Bildbereichen über Cross-Attention.
- **Hu, E. J., Shen, Y., Wallis, P., Allen-Zhu, Z., Li, Y., Wang, S., Wang, L., & Chen, W. (2022).** LoRA: Low-Rank Adaptation of Large Language Models. *International Conference on Learning Representations (ICLR 2022)*. https://arxiv.org/abs/2106.09685  
  Grundlagenarbeit zur ressourcensparenden Feinabstimmung großer Modelle über kleine Zusatzmatrizen niedrigen Rangs (LoRA Training).
- **Icha, P., & Lauf, T. (2026).** *Entwicklung der spezifischen Treibhausgas-Emissionen des deutschen Strommix in den Jahren 1990–2025.* Dessau-Roßlau: Umweltbundesamt, Climate Change 16/2026. https://www.umweltbundesamt.de/publikationen/entwicklung-der-spezifischen-treibhausgas-0  
  Amtliche Emissionsfaktoren für die Berechnung des Kohlendioxid-Äquivalents beim Adapter-Training (LoRA Training).
- **Kim, J., Kong, J., & Son, J. (2021).** Conditional Variational Autoencoder with Adversarial Learning for End-to-End Text-to-Speech. *Proceedings of the 38th International Conference on Machine Learning (ICML 2021)*, PMLR 139, 5530–5540. https://proceedings.mlr.press/v139/kim21f.html  
  Grundlagenarbeit zur neuronalen Sprachsynthese-Architektur VITS, auf der das System Piper im Stimmen-Vergleich aufbaut.
- **Kim, G., Park, H., & Kim, T. (2025).** Preserve and Personalize: Personalized Text-to-Image Diffusion Models without Distributional Drift. *International Conference on Learning Representations (ICLR 2026)* (Vorabfassung 2025 unter *arXiv:2505.19519*). https://arxiv.org/abs/2505.19519  
  Analyse ungewollter Verteilungsdrift bei personalisierten Bild-Adaptern (Hintergrund zur vierten Kontrollzeile im LoRA Explorer).
- **Koenecke, A., Choi, A. S. G., Mei, K. X., Schellmann, H., & Sloane, M. (2024).** Careless Whisper: Speech-to-Text Hallucination Harms. *Proceedings of the 2024 ACM Conference on Fairness, Accountability, and Transparency (FAccT 2024)*, 1672–1681. https://doi.org/10.1145/3630106.3658996  
  Empirische Studie zu frei erfundenen Textpassagen in Whisper-basierten Spracherkennungssystemen (Re-enactment).
- **Linzen, T. (2016).** Issues in Evaluating Semantic Spaces Using Word Analogies. *Proceedings of the 1st Workshop on Evaluating Vector-Space Representations for NLP (RepEval 2016)*, 13–18. https://doi.org/10.18653/v1/W16-2503  
  Kritische Prüfung der Grenzen von Wortarithmetik (ergänzend zu Mikolov et al., 2013, in Concept Algebra).
- **Liu, N., Li, S., Du, Y., Torralba, A., & Tenenbaum, J. B. (2022).** Compositional Visual Generation with Composable Diffusion Models. *European Conference on Computer Vision (ECCV 2022)*, 423–439. https://doi.org/10.1007/978-3-031-19790-1_26  
  Methodische Grundlage für das getrennte Gewichten und Negieren von Konzepten in Composable Diffusion.
- **Mikolov, T., Yih, W.-t., & Zweig, G. (2013).** Linguistic Regularities in Continuous Space Word Representations. *Proceedings of NAACL-HLT 2013*, 746–751. https://aclanthology.org/N13-1090/  
  Klassische Ausgangsstudie zur Vektorarithmetik mit Wortbedeutungen (`A − B + C`).
- **Nayak, S., Bhatia, M., Zhang, X., Rieser, V., Hendricks, L. A., van Steenkiste, S., Goyal, Y., Stańczak, K., & Agrawal, A. (2025).** CulturalFrames: Assessing Cultural Expectation Alignment in Text-to-Image Models and Evaluation Metrics. *Findings of the Association for Computational Linguistics: EMNLP 2025*, 20918–20953. https://doi.org/10.18653/v1/2025.findings-emnlp.1141  
  Empirische Untersuchung kultureller Voreinstellungen und Stereotype in Bildmodellen.
- **OECD & European Union [OECD & EU] (2026).** *Empowering Learners for the Age of AI: An AI Literacy Framework.* Paris: OECD Publishing. https://doi.org/10.1787/65cd27d4-en  
  Referenzrahmen für die nachgeordneten Kompetenzverweise am Kapitel- und Gruppenende.
- **Papaioannou, C., Benetos, E., & Potamianos, A. (2026).** Cross-Cultural Music Similarity: Bridging Human Perception, Signal Processing, and Foundation Models. *Transactions of the International Society for Music Information Retrieval*, 9(1), 347–368. https://doi.org/10.5334/tismir.341  
  Vergleich von sieben Audio-Basismodellen mit menschlichen Hörurteilen über verschiedene Musikkulturen hinweg (Re-enactment).
- **Parrish, A., Chen, A., Nangia, N., Padmakumar, V., Phang, J., Thompson, J., Htut, P. M., & Bowman, S. R. (2022).** BBQ: A Hand-Built Bias Benchmark for Question Answering. *Findings of the Association for Computational Linguistics: ACL 2022*, 2086–2105. https://doi.org/10.18653/v1/2022.findings-acl.165  
  Quellendatensatz und Methodik hinter Bias Research 1.
- **Petrov, A., La Malfa, E., Torr, P. H. S., & Bibi, A. (2023).** Language Model Tokenizers Introduce Unfairness Between Languages. *Advances in Neural Information Processing Systems (NeurIPS 2023)*. https://arxiv.org/abs/2305.15425  
  Untersuchung ungleicher Token-Kosten zwischen verschiedenen Sprachen (Hintergrund zum Tokenizer-Instrument).
- **Radford, A., Kim, J. W., Xu, T., Brockman, G., McLeavey, C., & Sutskever, I. (2023).** Robust Speech Recognition via Large-Scale Weak Supervision. *Proceedings of the 40th International Conference on Machine Learning (ICML 2023)*, 28492–28518. https://arxiv.org/abs/2212.04356  
  Grundlagenarbeit zur Whisper-Architektur, auf der die Spracherkennungsstation in Re-enactment aufbaut.
- **Rimsky, N., Gabrieli, N., Schulz, J., Tong, M., Hubinger, E., & Turner, A. (2024).** Steering Llama 2 via Contrastive Activation Addition. *Proceedings of the 62nd Annual Meeting of the Association for Computational Linguistics (Volume 1: Long Papers)*, 15504–15522. https://doi.org/10.18653/v1/2024.acl-long.828  
  Verfahren der Contrastive Activation Addition (CAA), bei dem aus Kontrastpaaren gemittelte Steuerungsvektoren während der Generierung skaliert zum Residual-Stream mittlerer Transformer-Schichten addiert werden (Representation Engineering; im Forschungsregal der Plattform unter der Vorabfassung *Panickssery et al.* abgelegt).
- **Rohrbach, A., Hendricks, L. A., Burns, K., Darrell, T., & Saenko, K. (2018).** Object Hallucination in Image Captioning. *Proceedings of EMNLP 2018*, 4035–4045. https://arxiv.org/abs/1809.02156  
  Grundlagenstudie dazu, warum Bild-Sprach-Modelle Gegenstände beschreiben, die nicht im Bild vorkommen (Bildverständnis).
- **Röttger, P., Kirk, H. R., Vidgen, B., Attanasio, G., Bianchi, F., & Hovy, D. (2024).** XSTest: A Test Suite for Identifying Exaggerated Safety Behaviours in Large Language Models. *Proceedings of NAACL 2024*, 5377–5400. https://arxiv.org/abs/2308.01263  
  Empirische Studie zu überzogenen Verweigerungen und unterschiedlichen Sicherheitsgrenzen von Sprachmodellen.
- **Ruiz, N., Li, Y., Jampani, V., Pritch, Y., Rubinstein, M., & Aberman, K. (2023).** DreamBooth: Fine Tuning Text-to-Image Diffusion Models for Subject-Driven Generation. *Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR 2023)*, 22500–22510. https://doi.org/10.1109/CVPR52729.2023.02155  
  Methodische Grundlage für das Training mit eindeutigem Trigger-Wort und für das Vier-Zeilen-Vergleichsprotokoll im LoRA Explorer.
- **Sharma, M., Tong, M., Korbak, T., Duvenaud, D., Askell, A., Bowman, S. R., Cheng, N., Durmus, E., Hatfield-Dodds, Z., Johnston, S. R., Kravec, S., Maxwell, T., McCandlish, S., Ndousse, K., Rausch, O., Schiefer, N., Yan, D., Zhang, M., & Perez, E. (2024).** Towards Understanding Sycophancy in Language Models. *International Conference on Learning Representations (ICLR 2024)*. https://arxiv.org/abs/2310.13548  
  Analyse von Zustimmungs- und Schmeicheleiverhalten in Sprachmodellen (Hintergrund zu System Prompts).
- **Steyerl, H. (2025).** Gemeine Durchschnittsbilder. In: *Medium Hot: Bilder in Zeiten der Hitze* (übers. v. S. Schulz), S. 109–136. Zürich: Diaphanes (engl. Originalaufsatz *Mean Images* zuerst in *New Left Review*, 140/141, 2023, S. 82–97; engl. Buchausgabe in *Medium Hot: Images in the Age of Heat*, Verso, 2025).  
  Medientheoretische Namensgeberin und Einordnung generativer Bilder als statistischer Durchschnitt (Mean Images).
- **Tang, R., Liu, L., Pandey, A., Jiang, Z., Yang, G., Kumar, K., Stenetorp, P., Lin, J., & Ture, F. (2023).** What the DAAM: Interpreting Stable Diffusion Using Cross Attention. *Proceedings of the 61st Annual Meeting of the Association for Computational Linguistics (ACL 2023)*, 5644–5659. https://aclanthology.org/2023.acl-long.310/  
  Auswertung von Wort-zu-Bild-Wärmekarten und der Ausstrahlung von Adjektiven über das Zielobjekt hinaus.
- **Wang, Z., Gui, L., Negrea, J., & Veitch, V. (2023).** Concept Algebra for (Score-Based) Text-Controlled Generative Models. *Advances in Neural Information Processing Systems (NeurIPS 2023)*. https://arxiv.org/abs/2302.03693  
  Übertragung der Vektorarithmetik auf textgesteuerte Diffusionsmodelle.
- **Xu, J., Huang, Y., Cheng, J., Yang, Y., Xu, J., Wang, Y., Duan, W., Yang, S., Jin, Q., Li, S., Teng, J., Yang, Z., Zheng, W., Liu, X., Zhang, D., Ding, M., Zhang, X., Gu, X., Huang, S., Huang, M., Tang, J., & Dong, Y. (2024).** VisionReward: Fine-Grained Multi-Dimensional Human Preference Learning for Image and Video Generation. *Proceedings of the AAAI Conference on Artificial Intelligence (AAAI 2026)*, 40(13), 11269–11277 (Vorabfassung 2024 unter *arXiv:2412.21059*). https://doi.org/10.1609/aaai.v40i13.38107  
  Aufschlüsselung menschlicher Bildbewertungen in einzelne visuelle Eigenschaftsdimensionen (Hintergrund zur Kriterienliste in Ästhetische Pole).
- **Zhang, B., Moiseev, F., Ainslie, J., Suganthan, P., Ma, M., Bhupatiraju, S., Lebron, F., Firat, O., Joulin, A., & Dong, Z. (2025).** Encoder-Decoder Gemma: Improving the Quality-Efficiency Trade-Off via Adaptation. *arXiv:2504.06225*. https://arxiv.org/abs/2504.06225  
  Technische Beschreibung der T5Gemma-Architektur, deren 768-dimensionaler Einbettungsvektor im Latent Audio Synth direkt bearbeitet wird.
- **Zhao, D., Wang, A., & Russakovsky, O. (2021).** Understanding and Evaluating Racial Biases in Image Captioning. *Proceedings of the IEEE/CVF International Conference on Computer Vision (ICCV 2021)*, 14830–14840. https://arxiv.org/abs/2106.08503  
  Untersuchung rassistischer Verzerrungen in automatischen Bildbeschreibungen (Bildverständnis).
- **Zhao, J., Wang, T., Yatskar, M., Ordonez, V., & Chang, K.-W. (2018).** Gender Bias in Coreference Resolution: Evaluation and Debiasing Methods. *Proceedings of NAACL-HLT 2018*, 15–20. https://arxiv.org/abs/1804.06876  
  Ausgangsstudie des WinoBias-Verfahrens hinter Bias Research 2.
- **Zou, A., Phan, L., Chen, S., Campbell, J., Guo, P., Ren, R., Pan, A., Yin, X., Mazeika, M., Dombrowski, A.-K., Goel, S., Li, N., Byun, M. J., Wang, Z., Mallen, A., Basart, S., Koyejo, S., Song, D., Fredrikson, M., Kolter, J. Z., & Hendrycks, D. (2023).** Representation Engineering: A Top-Down Approach to AI Transparency. *arXiv:2310.01405*. https://arxiv.org/abs/2310.01405  
  Grundlage für die innere Aktivierungssteuerung ohne Nachtraining in Representation Engineering.

---

## Kapitel 5 · Canvas Workflow

### 5.1 Aufgaben und Einsatzfelder

**Canvas Workflow** ist die modulare Arbeitsfläche der Plattform zum Aufbau eigener mehrstufiger Systemarchitekturen. Einzelne Bausteine für Eingabe, Prompt Interception, Bildanalyse, Kriterienbewertung, Textvergleich, Übersetzung, Modell-Anpassung und Medienerzeugung werden frei auf der Fläche platziert und über sichtbare Leitungen zu Ketten, Parallelzweigen oder geschlossenen Rückkopplungsschleifen verschaltet.

Im Unterschied zu Parameter-Editoren für Sampler- und Tensoreinstellungen liegt der Fokus auf der **strukturellen Verschaltung** beteiligter Modelle: An welcher Stelle geht welches Ausgangsmaterial ein? Wo formt eine Interception den Text um? Was verändert sich, wenn ein zweites Modell ein erzeugtes Bild beschreibt und erst diese Beschreibung an ein drittes Modell weiterläuft? Und wie verhält sich ein selbst gebauter Aufbau (im Fachzusammenhang *Apparat* genannt), wenn abgewiesene Ausgaben entlang expliziter Bewertungskriterien in eine erneute Überarbeitungsrunde zurückgeführt werden?

> **Grundsatz:** In Canvas Workflow lassen sich Modelle linear hintereinander, parallel nebeneinander oder in gegenläufigen Prüfketten verschalten. Ein selbst formulierter Bewertungsmaßstab wird dabei zum wirksamen Bestandteil der Versuchsanordnung.

Canvas Workflow ist auf **allen Sicherheitsstufen** verfügbar. Auf den Sicherheitsstufen *Kinder* und *Jugendliche* prüft der Server sämtliche Textfelder der Bausteine, hochgeladene Bilder sowie erzeugte Ausgaben automatisch, bevor ein Lauf startet, ein Workflow gespeichert oder eine Ausgabe an den nächsten Baustein übergeben wird; ein gesonderter Sicherheitsbaustein ist dafür nicht erforderlich. Da in einzelnen Bausteinen externe Sprachmodell-Schnittstellen gewählt werden können, bleibt der Verzicht auf personenbezogene Eingaben in freien Textfeldern in der Verantwortung der Nutzenden.

Im **schulischen Unterricht** eignet sich Canvas Workflow für vertiefende Vorhaben im Kunst-, Ethik-, Politik- und Medienunterricht, etwa zur Untersuchung von Bildklischees in Rückkopplungsschleifen, zum systematischen Modellvergleich oder zu seriellen Bildreihen. In der **außerschulischen Bildungsarbeit** sowie in der **künstlerischen Forschung und Lehrkräftefortbildung** eignet sich die Arbeitsfläche für mehrtägige Versuchsanordnungen, deren Durchläufe im Serienbetrieb systematisch ausgewertet werden.

---

### 5.2 Oberfläche im Überblick

Nach dem Wechsel auf **Canvas Workflow** über das Verzweigungs-Symbol in der Kopfzeile liegt auf der Arbeitsfläche bereits eine Grundanordnung aus zwei Bausteinen: einem Baustein **Eingabe-Prompt** und dem festen Sammelbaustein **Medien-Ausgabe**. Rund um die Arbeitsfläche liegen vier Bereiche:

- **Obere Werkzeugleiste:**
  - *Links:* Zwei Schalter zum Ein- und Ausblenden der linken Modulpalette (*Sidebar ein/aus*) und einer unteren Ergebnis-Schublade (*Ausgaben*).
  - *Mitte:* Bei fehlenden Pflichtangaben weist die Plattform in Rot die Anzahl offener Stellen aus (*N Fehler*); solange Angaben fehlen, bleibt der Start gesperrt. Daneben liegen die grüne Start-Schaltfläche (**Ausführen**) und **Batch** für wiederholte Serienläufe.
  - *Rechts:* Ein direkt bearbeitbares **Namensfeld** (unter diesem Namen legt die Plattform exportierte Dateien und gespeicherte Favoriten ab), daneben **Neuer Workflow** zum Öffnen einer kreisförmigen Vorlagenauswahl, **Importieren**, **Exportieren** und das **Stern-Symbol**, über das Nutzende den benannten Aufbau in der Favoritenleiste sichern.
- **Linke Modulpalette (*Module*):** In fünf farblich getrennten Gruppen stehen 14 frei platzierbare Bausteine bereit, die Nutzende per Klick oder durch Ziehen auf der Arbeitsfläche ablegen.
- **Arbeitsfläche mit Zoom-Werkzeugen:** Bausteine lassen sich an ihrer farbigen Kopfleiste verschieben, an der Ecke skalieren und über `×` entfernen. Durch Ziehen von einem runden Ausgangsanschluss zu einem runden Eingangsanschluss verbinden Nutzende zwei Bausteine; nach Anklicken einer bestehenden Leitung trennt die Taste **Entf** die Verbindung wieder. Unten rechts liegen die Zoom-Schaltflächen (*Verkleinern*, *Zoom zurücksetzen*, *Vergrößern*, *An Inhalt anpassen*).
- **Schublade *Ausgaben* am unteren Rand:** Vor dem ersten Lauf ist sie eingeklappt; beim Eintreffen des ersten Ergebnisses klappt die Plattform sie auf. Ihre Höhe lässt sich an der oberen Kante verstellen und über den Schalter in der Werkzeugleiste wieder ausblenden.

![Zwei gestapelte Ansichten der Canvas-Werkzeugleiste im aktiven Zustand oben und mit roter Anzeige 1 Fehler unten](abbildungen/04_detail_canvas_werkzeugleiste.png)

**Abb. 5.1 · Detail · Obere Werkzeugleiste in Canvas Workflow (startbereit und gesperrt):** *Die obere Werkzeugleiste von Canvas Workflow in beiden Betriebszuständen: oben ein vollständig konfigurierter Aufbau mit aktivem Start-Dreieck, „Batch“-Schaltfläche, benanntem Workflow und gelb markiertem Favoriten-Stern; darunter der gesperrte Zustand bei fehlender Pflichtangabe mit roter Anzeige „1 Fehler“.*

![Canvas Workflow mit linker Modulpalette und dem siebenteiligen Knotenaufbau Modell-Vergleich auf der Arbeitsfläche](abbildungen/04_canvas_workflow_graph.png)

**Abb. 5.2 · Canvas Workflow: Modulpalette und verschalteter Modell-Vergleich:** *Vorlage „Modell-Vergleich“ bei `78 %` Zoom mit geöffneter Modulpalette links (Bausteingruppen 1 bis 4 und Tools), gemeinsamem `SEED`, `EINGABE-PROMPT`, `ÜBERSETZUNG`, drei parallelen `GENERIERUNG`-Knoten und dem Sammelbaustein `MEDIEN-AUSGABE`.*

---

### 5.3 Bausteine und Anschlüsse

Sämtliche Bausteine gliedern sich in die fünf Gruppen der linken Palette sowie den festen Sammelbaustein **Medien-Ausgabe**, an dem alle eingehenden Texte und Medien für die Schublade *Ausgaben* zusammenlaufen.

#### Gruppe 1 · Eingabe

- **Eingabe-Prompt:** Textfeld für den Ausgangstext (*Dein Prompt…*), den der Server an verbundene Folgemodule übergibt.
- **Bild-Eingabe:** Dateiupload für ein eigenes Ausgangsbild (*Bild hochladen*), etwa für eine Bildanalyse oder Bild-zu-Bild-Kette. Solange kein Bild geladen ist, bleibt der Start mit einem Fehlerhinweis gesperrt.
- **Zufalls-Prompt:** In diesem Baustein erzeugt ein gewähltes Sprachmodell einen Ausgangstext anhand einer von fünf Voreinstellungen (szenische Beschreibung, Fotoprompt mit Filmtyp-Wahl, Kunstform-Transformation, kreative Anweisung oder Sprachvorschlag) sowie einer gewählten *Prompt-Länge* (kurz bis 75 Token oder lang bis 500 Token). Er ist auch als alleinige Quelle für serielle Läufe gültig.

#### Gruppe 2 · Interception

- **Interception:** In diesem Baustein formuliert ein wählbares Sprachmodell den eingehenden Text unter einer Interception *(auf der Oberfläche „Perspektive“ genannt)* aus dem Plattformkatalog um. Beim Auswählen füllt die Plattform das Feld *Context-Prompt*, das sich direkt abändern lässt. Zusätzlich steht ein **Feedback-Eingang** (`FB`) für Rückkopplungsschleifen bereit.
- **Bewertung:** In diesem Baustein stuft ein gewähltes Sprachmodell eingehenden Text oder eine Bildbeschreibung anhand frei formulierbarer **Bewertungskriterien** ein. Unter *Bewertungstyp* stehen vier Ausgangsvorlagen (*Fairness*, *Kreativität*, *Bias*, *Qualität*) sowie *Eigene* zur Verfügung. Über den *Ausgabe-Typ* (Voreinstellung **Alle**) legen Nutzende fest, ob das Modell direkt mit Kommentar und Ja/Nein-Entscheidung (*Kommentar + Binary*) oder über eine Punktzahl von 0 bis 10 (*Kommentar + Score + Binary* beziehungsweise *Alle*, bestanden ab 5) urteilt. Über drei getrennte Ausgänge verzweigt der Server das Ergebnis: **Bestanden (weiter)** für angenommene Ausgaben, **Feedback (Rückkanal)** für abgewiesene Ausgaben und **Kommentar (weiter)** für die schriftliche Begründung unabhängig vom Urteil.
- **Bildanalyse:** Ein wählbares Bild-Sprach-Modell verfasst zu einem eingehenden Bild einen schriftlichen Beschreibungs- oder Deutungstext. Im Feld *Analyse-Framework* stehen sechs Optionen zur Wahl: fünf Deutungsrahmen (*Bildungstheoretisch*, *Kunsthistorisch*, *Ethische Analyse*, *Kritische Lesart*, *Ausführliche Beschreibung*) sowie *Eigene Anweisung* mit freiem Textfeld.
- **Vergleich:** An bis zu drei Texteingängen (`Verbinde bis zu 3 Text-Outputs`) stellt ein wählbares Sprachmodell mehrere Texte anhand eigener *Vergleichs-Kriterien* gegenüber (etwa Originalität, Prägnanz oder Detailgrad), sobald alle verbundenen Eingänge vorliegen.

#### Gruppe 3 · Adaption

- **Übersetzung:** Ein gewähltes Sprachmodell überträgt eingehenden Text in eine Zielsprache (21 vorgegebene Sprachen sowie freie Sprachangabe) bei editierbarem *Übersetzungs-Prompt*. Wie an *Interception* steht auch hier ein **Feedback-Eingang** (`FB`) für Rückkopplungsschleifen bereit.
- **Modell-Anpassung:** Ein Sprachmodell bereitet den eingehenden Prompt für das Zielformat des nachgeschalteten Generators auf (*Keine Adaption*, *Stable Diffusion 3.5*, *Flux*, *Video-Modelle* oder *Audio-Modelle*).

#### Gruppe 4 · Generierung

- **Generierung:** Hier berechnet das gewählte Ausgabemodell das Zielmedium. Beim Anklicken des Modellfelds öffnet die Plattform das Suchfenster **Ausgabe-Modell wählen** mit 48 Modellen und Modell-Konfigurationen (Bild, Video, Sprache, Musik, Klang, 3D, Code sowie Forschungspfade). Drei Eingänge stehen bereit: **`1`** für den Hauptprompt, **`2`** für Zusatzangaben oder Negativ-Prompts und **`P`** für Parameterbausteine aus der Gruppe *Tools*.

#### Gruppe Tools

- **Seed:** Hierüber stellen Nutzende den Zufallsstartwert im Modus *Fest* (konstanter Wert für kontrollierte Vergleiche), *Zufällig* oder *Batch (+1)* (Startbasis mit automatischer Erhöhung um 1 je Durchlauf) ein.
- **Auflösung:** Hierüber wählen Nutzende das Seitenverhältnis lokaler Bildmodelle (*1024 × 1024*, *768 × 1344*, *1344 × 768* oder *Benutzerdefiniert* zwischen 64 und 4096 Pixeln).
- **Qualität:** Hierüber legen Nutzende Rechenschritte (*Steps*, `1` bis `150`, Voreinstellung `25`) und Prompt-Bindung (*CFG*, `0` bis `30`, Voreinstellung `5,5`) für lokale Bildmodelle fest.
- **Vorschau:** An diesem Baustein blendet die Plattform einen Text- oder Bild-Zwischenstand direkt auf der Arbeitsfläche ein, ohne ihn weiterzuleiten, sodass sich beliebige Übergabestellen mitten in einer Kette beobachten lassen.

---

### 5.4 Vorlagenauswahl, Rückkopplungsschleifen, Serienläufe und Sicherung

#### Vorlagenauswahl (*Neuer Workflow*)

Beim Klick auf **Neuer Workflow** öffnet die Plattform einen runden Auswahlring mit den Arbeitsvorlagen. In der Mitte steht **Leere Fläche** (nur *Eingabe-Prompt* und *Medien-Ausgabe*); darum liegen neun Vorlagen in zwei Gruppen, die beim Auswählen als bearbeitbare Kopie auf die Fläche geladen werden:

- **Grundformen (4 Vorlagen):** *Text → Bild*, *Text → Video*, *Text → Klang* und *Bild → Text*. Darin sind die aus Flow vertrauten Standardabläufe in einzelne sichtbare Bausteine zerlegt, sodass sich jede Stufe gesondert einsehen und abändern lässt.
- **Erkundungen (5 Vorlagen):** *Sprachmodell-Vergleich* (ein Prompt durch eine Interception mit vier Sprachmodellen samt fünftem unverändertem Vergleichspfad bei gemeinsamem Seed), *Wirkungsvergleich* (vier Interceptions durch ein Sprachmodell samt fünftem unverändertem Vergleichspfad bei gemeinsamem Seed), *Bildverständnis* (ein Bild durch drei unterschiedlich große Bild-Sprach-Modelle), *Modell-Vergleich* (ein Prompt gleichzeitig an *Stable Diffusion 1.5*, *Stable Diffusion XL* und *Stable Diffusion 3.5 Large* bei gleichem Seed) sowie **Stille Post** (eine sechsteilige Kette aus abwechselnder Bildgenerierung und Bildbeschreibung).

#### Kriteriengeleitete Rückkopplungsschleifen

Über den Baustein **Bewertung** lassen sich geschlossene Rückkopplungsschleifen verschalten. Wird dessen Ausgang **Feedback (Rückkanal)** mit dem **Feedback-Eingang (`FB`)** eines *Interception*- oder *Übersetzungs*-Bausteins verbunden, stellt die Plattform diese Rückführung als **rote Linie** dar. Im Lauf bewertet das gewählte Sprachmodell das eingehende Ergebnis anhand der formulierten Kriterien, je nach eingestelltem Ausgabe-Typ über eine Punktzahl von 0 bis 10 (bestanden ab 5, Voreinstellung **Alle** sowie **Kommentar + Score + Binary**) oder über ein direktes Ja/Nein-Urteil (**Kommentar + Binary**):

- **Nicht bestanden (Wert unter 5 beziehungsweise negatives Urteil):** Der Server gibt geprüften Text und Kritik über die rote Rückkanalleitung an den verbundenen *Interception*- oder *Übersetzungs*-Baustein zurück, berechnet dort unter Einbezug des Einwands eine neue Textfassung und führt den nachgeschalteten Zweig erneut aus.
- **Bestanden (Wert ab 5 beziehungsweise positives Urteil):** Der Server leitet das Ergebnis über **Bestanden (weiter)** an den Folgeknoten oder in die *Medien-Ausgabe* weiter; die schriftliche Begründung jeder Runde gibt er unabhängig davon über **Kommentar (weiter)** aus.

Um Endlosschleifen auszuschließen, beendet der Server jeden Gesamtlauf spätestens nach **50 Bausteinschritten**. Bricht ein Baustein unterwegs ab (etwa durch eine Sicherheitsprüfung oder einen Modellfehler), hält der Server den nachfolgenden Zweig kontrolliert an, sodass keine Folgeausgaben aus leeren Eingaben berechnet werden.

![Canvas Workflow mit geschlossener sechsteiliger Rückkopplungsschleife Prüfschleife Klischeekritik samt roter Rückkanalleitung zwischen Bewertung und Interception](abbildungen/04_canvas_rueckkopplung.png)

**Abb. 5.3 · Kriteriengeleitete Rückkopplungsschleife in Canvas Workflow:** *Geschlossene Prüfschleife „Prüfschleife Klischeekritik“ mit sechs Bausteinen bei eingeklappter Modulpalette: „Eingabe-Prompt“, „Interception“ („Entkitscher“, „Qwen 3 4B lokal“), „Generierung“ („flux_2“), „Bildanalyse“ („Qwen 3.5 4B lokal“, „Ethische Analyse“), „Bewertung“ („Bias“, Ausgabe-Typ „Alle“) und „Medien-Ausgabe“. Über die rote Rückkanalleitung ist der Ausgang „FB“ von „Bewertung“ zurück an den Eingang „FB“ von „Interception“ gekoppelt, während sowohl der Freigabe-Ausgang „Bestanden“ (Häkchen) als auch die direkte Medienleitung aus „Generierung“ am Baustein „Medien-Ausgabe“ angeschlossen sind.*

#### Ausgaben-Schublade, Serienläufe (*Batch*) und Speichern

Sämtliche an *Medien-Ausgabe* angeschlossenen Ergebnisse sammeln sich in der Schublade **Ausgaben** am unteren Bildschirmrand. Für jedes Element gilt dieselbe Kartenansicht wie in Flow: Beim Anklicken öffnet die Plattform das Vollbild samt dokumentierter **Rückseite** daneben (mit Prompt, Modell, KI-Kennzeichnung und Zeitstempel), bei langem Halten wendet sie das Element direkt in der Schublade. Von dort aus lassen sich Ergebnisse über **Merken** in die eigenen Favoriten legen (und von der Favoritenleiste nach Flow oder Together ziehen), **im Kurs teilen**, **herunterladen**, **drucken**, bei Bildern zur **Bildanalyse** öffnen, per Ziehen auf das Board übernehmen oder einzeln entfernen.

Für vergleichende Reihen öffnet die Plattform über **Batch** ein Dialogfeld für die **Anzahl Runs** (1 bis 100, Voreinstellung 3); mit gesetztem Häkchen **Basis-Seed verwenden** erhöht der Server den eingetragenen Basis-Seed bei jedem Durchlauf um 1 (*Jeder Run: Seed + Index*). Während der Serie steht über der Arbeitsfläche ein Fortschrittsbalken; über **Abbrechen** beenden Nutzende die Reihe vorzeitig.

![Zweiteilige Nahaufnahme des Vorlagenrings Neuer Workflow links und des geöffneten Dialogfensters Batch-Ausführung rechts](abbildungen/04_detail_canvas_vorlagen_batch.png)

**Abb. 5.4 · Detail · Vorlagenring „Neuer Workflow“ und Serien-Dialog „Batch“:** *Links der über „Neuer Workflow“ geöffnete Auswahlring mit „Leeres Brett“, „Erkundungen“ und den vier aufgeklappten „Grundformen“; rechts das über „Batch“ geöffnete Dialogfenster für Serienläufe mit Laufanzahl und automatischer Seed-Erhöhung („Seed + Index“).*

Eigene Aufbauten lassen sich auf zwei Wegen sichern: Über **Exportieren** speichern Nutzende die Schaltung als `.atcanvas`-Datei lokal ab und laden sie über **Importieren** wieder ein (auch ältere `.json`-Dateien bleiben lesbar). Über das **Stern-Symbol** oben rechts legt die Plattform den gesamten Aufbau in der unteren Favoritenleiste ab; vorausgesetzt ist ein eigener Name im Namensfeld, der keiner der neun Standardvorlagen gleicht.

![Ausgeführter Canvas Workflow Modell-Vergleich oben und geöffnete Ausgaben-Leiste mit drei erzeugten Waldbildern unten](abbildungen/04_canvas_ausgaben.jpg)

**Abb. 5.5 · Ausgeführter Workflow mit geöffneter Ausgaben-Leiste:** *Vollständig durchgelaufener „Modell-Vergleich“ (`3 Bilder` am Sammelbaustein) über der aufgeklappten Leiste `AUSGABEN` (`3`) mit den drei parallel erzeugten Varianten zu „ein Spaziergang im Wald, am Nachmittag“.*

---

### 5.5 Hinweise für den ersten Einsatz

- **Kein Medium ohne Generierungsbaustein:** Sind lediglich *Eingabe-Prompt* und *Medien-Ausgabe* direkt verbunden, erscheint nach **Ausführen** in der Schublade nur der eingegebene Text selbst. Für Bilder, Klänge oder Videos muss mindestens ein Baustein aus Gruppe 4 (*Generierung*) dazwischengeschaltet sein.
- **Per Klick eingefügte Bausteine über bestehenden Linien:** Beim Anklicken in der linken Palette setzt die Plattform den neuen Baustein an einer festen Stelle ab, häufig direkt über einer vorhandenen Verbindungslinie. Um sauber neu zu verdrahten, wird der neue Baustein zunächst an eine freie Stelle gezogen (oder gleich per Ziehen aus der Palette platziert), die alte Verbindung angeklickt, mit **Entf** gelöscht und anschließend neu verbunden.
- **Gesperrter Start bei offenen Pflichtfeldern:** Solange einem Generierungsbaustein das Zielmodell, einer Interception oder Übersetzung das Sprachmodell, einer Bildanalyse das Bild-Sprach-Modell oder einer Bildeingabe die Bilddatei fehlt, weist die Plattform in der Werkzeugleiste rot die Zahl offener Angaben aus (*N Fehler*), und **Ausführen** sowie **Batch** bleiben gesperrt.
- **Umfangreiche Modellauswahl:** Im Fenster *Ausgabe-Modell wählen* stehen alle 48 Modelle und Forschungskonfigurationen gemeinsam; über das Suchfeld oben im Fenster grenzen Nutzende die Liste direkt ein, vor einer Werkstatteinheit empfiehlt sich eine kurze Verständigung auf zwei oder drei Vergleichsmodelle.
- **Überlagerung durch die Ausgaben-Schublade:** Nach jedem Lauf klappt die Schublade über dem unteren Teil der Arbeitsfläche auf. Über den Schalter *Ausgaben* oben links blenden Nutzende sie sofort wieder ein oder aus; für den direkten Blick auf Zwischenstände auf der Fläche selbst dient der Baustein *Vorschau*.

---

### 5.6 Unterrichtsbeispiele

#### Beispiel 1 · Kriteriengeleitete Prüfschleife

*Rahmen: Schule · Kunst- oder Ethikunterricht · 2 × 90 Minuten*

Nach einer kurzen Orientierung an der Grundvorlage *Text → Bild* bauen Kleingruppen eine kriteriengeleitete Prüfschleife auf: **Eingabe-Prompt → Interception → Generierung → Bildanalyse → Bewertung**. Zwei Leitungen sind für die Auswertung entscheidend: Erstens wird **Generierung** zusätzlich direkt mit der **Medien-Ausgabe** verbunden, damit jedes erzeugte Zwischenbild in der Schublade *Ausgaben* landet (über den Bewertungsbaustein läuft ausschließlich der Beschreibungstext der Bildanalyse weiter). Zweitens formulieren die Gruppen im Baustein *Bewertung* in eigenen Worten ein Ausschlusskriterium dafür, was das Bild **nicht** zeigen soll (etwa Postkarten-Idylle, Berufsklischees oder gleichförmige Werbegesichter), führen *Bestanden (weiter)* und *Kommentar (weiter)* in die *Medien-Ausgabe* und ziehen *Feedback (Rückkanal)* als rote Linie zurück an den *Feedback-Eingang* der *Interception*. Bei Nichtbestehen übergibt der Server Bildbeschreibung und Kritik in die nächste Überarbeitungsrunde. Anschließend prüfen die Gruppen in der Schublade alle Runden nebeneinander und schärfen ihr Kriterium in einem zweiten Durchgang nach. Da das Ausschlusskriterium sprachlich selbst gefasst und an Fehleinstufungen der Schleife korrigiert werden muss, verbleibt das ästhetische und ethische Qualitätsurteil bei der Gruppe statt beim Bewertungsbaustein.

*Ablauf:* 20 Minuten Einstieg an der Grundkette · 30 Minuten Kriterium formulieren und Schleife verdrahten · 40 Minuten erster Durchlauf und Sichtung aller Zwischenstufen · 40 Minuten zweites Kriterium · 50 Minuten Kurzvorstellung je Gruppe (Ausgangsprompt, Bildlesart, Urteil, überarbeitetes Bild).

*Fachbezug:* Kriterienbildung, Klischeekritik, iterative Überarbeitung, Prüfung automatisierter Bewertungen.

#### Beispiel 2 · Wechselseitige Übersetzungskette zweier Modelle

*Rahmen: Schule · Kunst- oder Ethikunterricht · 90 Minuten*

Zweierteams verschalten zwei parallele Ketten nebeneinander oder gehen von der Vorlage *Stille Post* aus: In der ersten Kette berechnet Modell A aus einem eigenen Prompt ein Bild; *Bildanalyse* beschreibt es im Rahmen *Kritische Lesart*, *Interception* spitzt den Beschreibungstext zu, und Modell B berechnet daraus ein neues Bild. Im Gegenzug tauschen beide Modelle ihre Plätze. Im Vergleich der beiden offenen Ketten trennen die Teams Schritt für Schritt, welche sichtbaren Bildmerkmale die Bildanalyse erfasst hat, welche freien Ausschmückungen hinzutraten und wie sich modellbedingte Gewichtungen und Auslassungen von einer Übergabestelle zur nächsten verstärken.

*Ablauf:* 15 Minuten Aufbau der Kette · 30 Minuten beide Durchläufe mit getauschten Modellen · 30 Minuten Vergleich der Bild- und Textstufen · 15 Minuten Auswertung zu Übersetzungsverlusten und Modellzuschreibungen.

*Fachbezug:* Medienübersetzung, Modellvergleich, Trennung von Beobachtung und Deutung.

#### Beispiel 3 · Rückgekoppelter Apparat als Versuchsanordnung

*Rahmen: Außerschulische Medienwerkstatt oder Kunstprojekt · 2 Tage*

Teilnehmende entwerfen einen Apparat, bei dem nicht ein einzelnes Endbild, sondern die gesamte Anordnung samt ihrer protokollierten Urteile das Werk bildet. Am Anfang erzeugt ein allein stehender Baustein *Zufalls-Prompt* über ein Sprachmodell den Ausgangstext; daran schließt eine Rückkopplungsschleife aus *Interception*, *Generierung* (zusätzlich direkt mit *Medien-Ausgabe* verbunden), *Bildanalyse* und *Bewertung* nach eigens verfassten ästhetischen Kriterien an. Nach ersten Probeläufen schärfen die Teilnehmenden Kriterien und Interception nach, sichern die Schaltung über **Exportieren** als `.atcanvas`-Datei und stellen am zweiten Tag die vollständige Spur ausgewählter Durchläufe (Ausgangstext, Bildlesarten, Urteilskommentare und Bilder) räumlich nebeneinander aus.

*Ablauf:* Tag 1 Schaltung entwerfen, Probeläufe sichten, Kriterien überarbeiten und Datei sichern · Tag 2 Serienläufe, Auswahl der prägnantesten Spuren und gemeinsame Werkpräsentation.

*Fachbezug:* Künstlerische Forschung, Regelwerk und Kriterium als gestalterische Setzung, Prozessdokumentation als Werkform.

#### Beispiel 4 · Serielle Bild- und Medienforschung im Batch-Lauf

*Rahmen: Schule, Hochschule oder Fortbildung · Kunst- oder Medienwissenschaft · 2 × 90 Minuten*

Ausgehend von einer eingegrenzten Untersuchungsfrage (etwa welche Bildformeln zu demselben Alltagsbegriff bei wechselndem Zufalls-Prompt oder festem Prompt über aufsteigende Seeds wiederkehren) verschalten Gruppen **Zufalls-Prompt** oder **Eingabe-Prompt**, einen **Seed**-Baustein im Modus *Batch (+1)*, **Generierung** und **Medien-Ausgabe**. Über **Batch** berechnen sie ein geschlossenes Bildkorpus (etwa 12 bis 20 Durchläufe mit dokumentiertem Basis-Seed), laden die Serie herunter und werten sie vergleichend nach wiederkehrenden Bildmustern, Perspektiven, Körperhaltungen, Farbschemata und Auslassungen aus. Methodisch knüpft diese Arbeitsweise an die seriell-ikonografische Fotoanalyse (Pilarczyk & Mietzner, 2005) sowie an vergleichende digitale Korpusstudien (Manovich, 2017) an.

*Ablauf:* 30 Minuten Fragestellung und Aufbau · 45 Minuten Batch-Serie berechnen und sichern · 65 Minuten serielle Korpusauswertung in Gruppen (Muster, Ausreißer, Leerstellen) · 40 Minuten Diskussion der Befunde im Plenum.

*Fachbezug:* Forschendes Arbeiten an Bildkorpora, serielle Bildanalyse, empirische Muster- und Leerstellenkritik.

---

### 5.7 Ästhetische Bildung und Bezugsrahmen

In Canvas Workflow wird über das einzelne Medienergebnis hinaus die Verschaltung mehrerer Modelle selbst zum Gegenstand gestalterischer und analytischer Arbeit. Wer Eingaben, Interceptions, Bildanalysen und Kriterienbewertungen zu Ketten, Verzweigungen und Rückkopplungsschleifen zusammensetzt, kann an jeder Übergabestelle verfolgen, welche Übersetzungsverluste, Zuspitzungen und Filterwirkungen eintreten. Empirische Untersuchungen zu Bildgeneratoren unterstreichen diese Kopplung: Sobald ein zweites Modell erzeugte Bilder beschreibt oder nach Kriterien einstuft, fließen dessen eigene Trainingsverzerrungen und Erfassungsgrenzen unmittelbar in das Urteil ein (Luccioni et al., 2023; Cho et al., 2023). In Verbindung mit seriellen Bildanalysen (Pilarczyk & Mietzner, 2005; Manovich, 2017) richtet sich die kritische Prüfung deshalb gleichermaßen auf die erzeugten Bilder, den gebauten Apparat und die selbst gesetzten Bewertungsmaßstäbe.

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

## Anhang · Übersichtsmatrizen zum AI-Literacy-Referenzrahmen

Die beiden folgenden Übersichten geben die zwei Ansichten der Plattform-Matrix (`docs/use_reports/v1.3/ailit_matrix.html`, Stand Fassung 1.3 aus 33 Nutzungsberichten mit 134 Unterrichtsszenarien einschließlich aller 44 Handbuch-Unterrichtsbeispiele) für den Druck wieder. Maßgeblich bleibt die Richtung von ATELIER zum Referenzrahmen ([OECD & EU, 2026](https://doi.org/10.1787/65cd27d4-en)): Ausgewiesen ist je Zelle die Zahl der Zuordnungseinträge über alle 33 Nutzungsberichte für direkte Entsprechungen (**fett**, Kategorie *a*) und für Entsprechungen mit dokumentierter Anpassung oder Einschränkung (*+Zahl* beziehungsweise *kursiv*, Kategorie *b*; in Bericht `06` liegt für *Engage 3 Intermediate* neben dem direkten Treffer zusätzlich ein Einschränkungsvermerk vor).

### A.1 Matrix 1 · Kompetenzen und Niveaustufen

| Kürzel | Kompetenzbeschreibung (Arbeitsübersetzung) | Basic | Interm. | Adv. | Gesamt |
|---|---|---:|---:|---:|---:|
| **Engage** | | | | | |
| Engage 1 | Rolle und Einfluss von KI in verschiedenen Kontexten erkennen | · | · | **1** *+1* | **1** *+1* |
| Engage 2 | Technische Funktionsweise von KI-Systemen sachgerecht beschreiben | **13** *+1* | **21** *+1* | **5** *+2* | **39** *+4* |
| Engage 3 | Prüfen, wann KI-Ausgaben übernommen, überarbeitet oder verworfen werden | **4** | **5** *+2* | **4** | **13** *+2* |
| Engage 4 | Empfehlungssysteme und ihre Wirkung auf Sichtweisen untersuchen | · | · | · | **0** |
| Engage 5 | Energie- und Ressourcenverbrauch von KI-Systemen vergleichen | **3** | **1** | · | **4** |
| Engage 6 | Verstärkung gesellschaftlicher Verzerrungen durch KI erklären | **5** *+1* | **16** *+1* | **1** *+2* | **22** *+4* |
| Engage 7 | Einsatz eines KI-Systems an ethischen Grundsätzen messen | **2** | **2** | · | **4** |
| **Create** | | | | | |
| Create 1 | Neue Sichtweisen und Ansätze ausgehend von eigenen Ideen erproben | **4** *+1* | **4** | **1** | **9** *+1* |
| Create 2 | Ideen mit verschiedenen KI-Systemen entwerfen und kombinieren | **2** | **9** | **1** | **12** |
| Create 3 | Generative KI gezielt für Rückmeldung, Überarbeitung und Reflexion steuern | · | **3** | **1** | **4** |
| Create 4 | Authentizität von Inhalten und Urheberrecht im KI-Kontext prüfen | **4** | **1** *+1* | **3** | **8** *+1* |
| **Manage** | | | | | |
| Manage 1 | Aufgabenbezogen für oder gegen den Einsatz von KI entscheiden | **1** *+1* | · | · | **1** *+1* |
| Manage 2 | Passende KI-Verfahren durch Vergleich ihrer Funktionsweise auswählen | **1** | · | · | **1** |
| Manage 3 | Aufgaben in menschliche Arbeit und KI-Teilschritte zerlegen | · | **2** | **1** | **3** |
| Manage 4 | KI-Einsatz über den gesamten Arbeitsprozess beobachten und auswerten | **1** | **8** | · | **9** |
| **Shape** | | | | | |
| Shape 1 | Bestimmung, Adressaten und Grenzen eines KI-Systems untersuchen | **2** | **4** *+5* | **1** | **7** *+5* |
| Shape 2 | KI-Systeme anhand definierter Kriterien und Testfälle prüfen | **8** | **11** | **1** *+2* | **20** *+2* |
| Shape 3 | Einfluss von Datenauswahl und Informationsfluss beim Entwurf beachten | **3** | *+1* | **5** | **8** *+1* |
| Shape 4 | KI-Systeme im Hinblick auf menschliches und gesellschaftliches Wohl verbessern | · | **1** | · | **1** |
| **Summe** | **Alle Zuordnungseinträge über 33 Berichte** | **53** *+4* | **88** *+11* | **25** *+7* | **166** *+22* |
| **Darüber** | Eigenständige künstlerisch-pädagogische Beiträge jenseits aller 19 Kompetenzen | | | | **29/33** |

### A.2 Matrix 2 · Arbeitsbereiche und Instrumente nach Kompetenzen

| Arbeitsbereich / Instrument | E1 | E2 | E3 | E4 | E5 | E6 | E7 | C1 | C2 | C3 | C4 | M1 | M2 | M3 | M4 | S1 | S2 | S3 | S4 | Darüber |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| 01 Flow | · | · | **A** | · | · | · | · | **I****A** | **B****I****A** | **I****A** | **I** | · | · | **A** | **I** | · | **B** | **A** | · | ● |
| 02 Together | · | · | **B** | · | · | · | · | · | · | · | · | *B* | · | **I** | **I** | · | · | · | · | ● |
| 03 Ideen testen (Contesting) | · | · | · | · | · | · | **I** | **B****I** | · | · | *I* | · | · | · | · | *I* | · | · | · | ● |
| 04 Canvas Workflow | · | **I** | **A** | · | · | **I** | · | · | **I** | **I** | · | · | · | **I** | **B****I** | · | **B***A* | · | · | ● |
| 05 Überblick (Latent Lab) | · | **I***A* | · | · | · | · | · | *B* | · | · | · | **B** | · | · | · | **B***I* | · | · | · | ● |
| 06 Modell-Vergleich (Bild) | · | *I* | **I***I* | · | · | **B****I** | · | · | · | · | **B** | · | · | · | **I** | **B***I* | **I** | **A** | · | ● |
| 07 Stereotypen-Analyse | · | **B** | **I****A** | · | · | **B****I***A* | **I** | · | · | · | · | · | · | · | **I** | · | **I****A** | *I***A** | · | ● |
| 08 Bildverständnis | · | **I** | **B****I** | · | **B** | *I* | · | · | · | · | · | · | · | · | · | · | **I** | · | · | ● |
| 09 Sprachverständnis | · | **I** | *I* | · | · | **I** | · | · | · | · | · | · | · | · | · | · | **I** | **B** | · | ● |
| 10 Stimmen-Vergleich | · | · | · | · | · | **I** | · | · | · | · | **B** | · | **B** | · | · | · | **I** | **B** | · | ● |
| 11 System Prompts | · | **I** | · | · | · | · | **B** | · | · | · | · | · | · | · | · | · | **I** | · | · | ● |
| 12 Modell-Vergleich (LLM) | **A** | *A* | **I****A** | · | · | **A** | · | · | · | · | · | · | · | · | **I** | **A** | **B***A* | · | · | ● |
| 13 Sprachmodell-Vergleich | · | **B****I** | · | · | · | **I** | · | · | **I** | · | · | · | · | · | · | · | **B** | · | · | ● |
| 14 Wirkungsvergleich | · | **B****I** | · | · | · | **I** | · | **I** | **I** | **I** | **B** | · | · | · | · | *I* | **I** | · | · | ● |
| 15 Ästhetische Pole | · | **I** | · | · | · | **B****I** | · | · | · | · | · | · | · | · | · | · | **I** | · | · | ● |
| 16 Denoising Archaeology | · | **B****I****A** | · | · | · | · | · | · | · | · | · | · | · | · | · | **I** | · | · | · | ● |
| 17 Mean Images | · | **B****I** | · | · | · | **I** | · | · | **I** | · | · | · | · | · | · | · | · | · | · | ● |
| 18 Attention Cartography | · | *B***I****A** | · | · | · | · | · | · | · | · | · | · | · | · | · | **I** | · | · | · | ● |
| 19 Encoder Fusion | · | **B****I****A** | · | · | · | · | · | **B** | **I** | · | **A** | · | · | · | · | · | · | · | · | ● |
| 20 Dimension Explorer | · | **B****I****A** | · | · | · | · | · | · | · | · | · | · | · | · | · | · | **B** | · | · | ● |
| 21 Concept Algebra | · | **I** | · | · | · | *B***I** | · | · | · | · | · | · | · | · | · | · | · | · | · | · |
| 22 Composable Diffusion | · | **B****I** | · | · | · | · | · | **B****I** | **B****I** | · | **A** | · | · | · | · | · | **B** | · | · | ● |
| 23 Encoder Fusion Workbench | · | **I** | · | · | · | · | · | · | · | · | · | · | · | · | **I** | · | **I** | · | · | ● |
| 24 Bias Research 1 | · | **B** | **B** | · | · | **B****I** | · | · | · | · | · | · | · | · | · | · | **I** | · | · | ● |
| 25 Bias Research 2 | · | **B** | · | · | · | **B****I** | · | · | · | · | · | · | · | · | · | · | **I** | · | · | ● |
| 26 Representation Engineering | *A* | **I** | · | · | · | **I***A* | · | · | · | · | · | · | · | · | · | · | · | · | · | ● |
| 27 Tokenizer | · | **I** | · | · | **B** | **I** | · | · | · | · | · | · | · | · | · | **I** | · | · | · | · |
| 28 Latent Audio Synth | · | **B****A** | · | · | · | · | · | **B** | **I** | · | · | · | · | · | · | · | **B** | · | · | ● |
| 29 MMAudio | · | **B** | · | · | · | · | · | · | **I** | · | · | · | · | · | **I** | · | · | · | · | · |
| 30 ImageBind Guidance | · | **I** | · | · | · | · | · | · | · | · | · | · | · | · | · | · | **B** | · | · | ● |
| 31 Re-enactment | · | **B****I** | **B** | · | · | · | · | · | · | · | · | · | · | · | · | *I* | · | · | · | · |
| 32 LoRA Training | · | · | **I** | · | **B****I** | **I** | **B** | · | · | · | **A** | · | · | · | · | · | · | **B****A** | **I** | ● |
| 33 LoRA Explorer | · | **I** | · | · | · | **I** | · | · | · | · | **B** | · | · | · | · | **I** | · | **A** | · | ● |

*Lesehinweis: B / I / A (fett) = direkte Entsprechung (a) auf Stufe Basic, Intermediate oder Advanced · B / I / A (kursiv) = Entsprechung mit dokumentierter Anpassung (b) · ● = Beitrag jenseits der 19 Kompetenzen. Datenquelle: konsolidierte Plattform-Fassung 1.3 (`devserver/my_app/knowledge/use_reports.json`).*
