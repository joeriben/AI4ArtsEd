# ATELIER · Handbuch für Lehrkräfte

<p class="subtitle">Pädagogisch-künstlerische Experimentierplattform des UNESCO Chair in Digital Culture and Arts in Education für den explorativen Einsatz von generativer Künstlicher Intelligenz in der kulturell-ästhetischen Medienbildung</p>
<p class="cover-context">ATELIER wurde im Teilprojekt Allgemeine Pädagogik (TPap) an der Friedrich-Alexander-Universität Erlangen-Nürnberg im Forschungsverbund <strong>AI4ArtsEd</strong> (<em>Artificial Intelligence for Arts Education</em>; Verbundpartner sind die Friedrich-Alexander-Universität Erlangen-Nürnberg, die Universität zu Köln, die Pädagogische Hochschule Karlsruhe und das Deutsche Forschungszentrum für Künstliche Intelligenz, DFKI) entwickelt. Ergänzend ist das Teilprojekt <em>ComeArts Across</em> des Verbunds <strong>COMeARTS</strong> im Kompetenzverbund <em>lernen:digital</em> ausschließlich für ausgewählte medienübergreifende Klanginstrumente der Instrumentengruppe <em>Crossmodal Lab</em> (Kapitel 4.5) verantwortlich.</p>
<p class="cover-funding">Artificial Intelligence for Arts Education, Teilprojekt Allgemeine Pädagogik. 01JKT2408A · Das Verbundprojekt <strong>AI4ArtsEd</strong> (Teilprojekt Allgemeine Pädagogik, Förderkennzeichen <strong>01JKT2408A</strong>) wird im Rahmen der Förderrichtlinie „Kulturelle Bildung in gesellschaftlichen Transformationen“ vom <strong>Bundesministerium für Bildung, Familie, Senioren, Frauen und Jugend (BMBFSFJ)</strong> gefördert (Bewilligung ursprünglich durch das Bundesministerium für Bildung und Forschung, BMBF).</p>
<p class="meta"><strong>Versionshinweis:</strong> V. 1.0 · 08.12.2026 (<code>ATELIER 2.0.0-alpha.2</code>). Dieses Handbuch wurde automatisiert aus dem strukturierten Dokumentationsbestand unter <code>docs/ssot/</code> erstellt. Text und Abbildungen entsprechen dem Entwicklungsstand am Redaktionsdatum; einzelne Arbeitsbereiche (insbesondere <em>Together</em>, Kapitel 1) entwickelt das Projektteam laufend weiter.</p>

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

Zwischen den fünf Bereichen bestehen direkte Übergänge: Über ein bereichsübergreifendes Favoritensystem (Abschnitt 4) sichern Nutzende ausgewählte Bilder, Klänge, Videos, Code-Elemente und Canvas-Workflows aus *Ideen testen*, *Flow*, den Bild- und Klanginstrumenten des *Latent Lab* (ausgenommen *Stimmen-Vergleich* und *Re-enactment*) sowie *Canvas Workflow* in der unteren Favoritenleiste, geben sie bei Bedarf im Kurs frei und ziehen sie von dort über Sitzungen hinweg unmittelbar auf die Arbeitsflächen von *Flow* und *Together*; in *Flow* selbst verfasste und gespeicherte Interceptions stehen im *Latent Lab* für systematische Modell- und Wirkungsvergleiche bereit; und selbst trainierte *LoRA*-Adapter lassen sich sowohl in *Flow* einsetzen als auch im *Latent Lab* vergleichend prüfen.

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

<!-- figure:fig_00_detail_kopfleiste_navigation -->
![Vergrößerte Navigationsleiste der Kopfzeile mit beschriftetem Haus-Symbol links und den fünf Arbeitsbereichssymbolen Together, Ideen testen, Flow, Latent Lab und Canvas Workflow](abbildungen/00_detail_kopfleiste_navigation.png)

**Abb. I.1 · Detail · Die fünf zentralen Arbeitsbereichssymbole in der Kopfzeile:** *Vergrößerte Mitte der durchgehenden Kopfzeile mit dem Haus-Symbol der Startseite links und den fünf zugeordneten Arbeitsbereichssymbolen daneben: 1 · Together (aktiv hervorgehoben), 2 · Ideen testen (Contesting), 3 · Flow, 4 · Latent Lab und 5 · Canvas Workflow.*
<!-- /figure -->

<!-- figure:fig_00_startseite -->
![Startseite von ATELIER mit Kopfzeile, Titelbereich, fünf Arbeitsbereichskarten und Förderlogos](abbildungen/00_startseite.png)

**Abb. I.2 · Startseite und Kopfleiste von ATELIER:** *Einstiegsansicht unter „Eigene Nutzung“ mit den sechs Navigationssymbolen in der Mitte der Kopfzeile, den übergreifenden Werkzeugen rechts, den fünf Bereichskarten (Together, Contesting, Flow, Latent Lab, Canvas) sowie den Projekt- und Förderangaben unten rechts.*
<!-- /figure -->

### 3. Zugang, Kurse und Rahmenbedingungen

#### Anmeldung

Ohne Anmeldung sind ausschließlich Startseite, Anmeldeseite, Impressum und Datenschutzerklärung erreichbar (sowie über einen Einmal-Link eine Seite zur Passwortvergabe). Auf der Anmeldeseite unterscheidet das System zwei Zugangswege:

- **Kursleitung:** Lehrkräfte und Kursleitungen melden sich mit Benutzername oder E-Mail-Adresse und Passwort an. Konten für Kursleitungen werden von der Administration der jeweiligen Installation eingerichtet; eine offene Selbstregistrierung ist nicht vorgesehen.
- **Teilnehmende:** Schülerinnen, Schüler und Kursteilnehmende benötigen weder eigenes Konto noch Passwort. Sie tragen auf dem Reiter **Platz** den fünfstelligen Platz-Code ein, den die Kursleitung für das jeweilige Gerät ausgibt (ohne leicht verwechselbare Zeichen wie `0`/`O` oder `1`/`I`).

Nach der Anmeldung blendet die Plattform im Auswahlmenü links in der Kopfzeile den gewählten Kurs, den angemeldeten Platz oder bei Kursleitungen **Eigene Nutzung** ein. Über dieses Menü wechseln Kursleitungen zwischen eingerichteten Kursen und eigener Nutzung, öffnen „Mein Bereich“ oder „Bereich der Kursleitung“ und melden sich ab. Auf schmalen Bildschirmen verkürzt sich das Feld auf sein Symbol; das Menü bleibt unverändert nutzbar. Die Plattform lässt sich im eigenen Kabel- oder Funknetz einer Schule oder Hochschule vollständig ohne externes Tunnel-Konto betreiben (Standardport `17801`; für Mikrofonaufnahmen und das Kopieren in die Zwischenablage wird im Einrichtungsnetz ein lokaler HTTPS-Zugang mit dem Zertifikat der Einrichtung vorgeschaltet). Eine Anmeldung bleibt ohne Aktivität 24 Stunden bestehen, verlängert sich bei Nutzung automatisch und endet spätestens 30 Tage nach dem Anmelden.

<!-- figure:fig_00_anmeldung -->
![Anmeldeseite von ATELIER mit geöffnetem Reiter Kursleitung neben dem Reiter Platz](abbildungen/00_anmeldung.png)

**Abb. I.3 · Anmeldeseite mit getrenntem Zugang für Kursleitung und Platz:** *Öffentlich erreichbare Anmeldeansicht mit Umschaltung zwischen dem persönlichen Kontozugang unter „Kursleitung“ (E-Mail oder Benutzername und Passwort, ohne Selbstregistrierung) und der namensfreien Anmeldung über einen fünfstelligen Code auf dem Reiter „Platz“.*
<!-- /figure -->

#### Kurse, Plätze und Termine

Über „Bereich der Kursleitung“ legen sich die Kursübersicht und die einzelnen Kursseiten als Ebene über die geöffnete Arbeitsfläche; nach dem Schließen bleibt der vorherige Arbeitsstand erhalten. Ein Kurs wird in fünf Schritten eingerichtet:

1. In der Kursübersicht unter „Kursname“ einen Namen eintragen, die gewünschte Sicherheitsstufe wählen und den Kurs anlegen.
2. Den neuen Kurs öffnen, im Abschnitt „Plätze“ bei „Anzahl Geräte“ eine Zahl zwischen 1 und 100 eintragen und die Codes erzeugen.
3. Jeder Platz erhält eine Nummer und einen dauerhaft sichtbaren fünfstelligen Code direkt in seiner Zeile. Die Code-Liste lässt sich kopieren, ausdrucken oder im Vollbild über einen Projektor zeigen. Welche Person an welchem Gerät arbeitet, hält die Einrichtung bei Bedarf lokal fest; zu Plätzen speichert die Plattform keine Namen.
4. Einzelne Codes oder alle Codes eines Kurses lassen sich jederzeit ersetzen. Ein Gerät, das noch mit einem alten Code angemeldet ist, wird dabei abgemeldet; bereits als Favoriten gemerkte Ergebnisse (Abschnitt 4) und selbst gespeicherte Interceptions (Abschnitt 3.4) bleiben dem Platzkonto jedoch erhalten, ebenso stehen im Kurs trainierte *LoRA*-Adapter (Abschnitt 4.7) weiterhin dem gesamten Kurs bereit *(die Anordnung auf der Arbeitsfläche in Flow besteht nur für die laufende Browser-Sitzung, siehe Abschnitt 3.3)*.
5. Im Abschnitt „Termine“ werden die Unterrichtszeiten bei der Administration angefragt, entweder als Einzeltermin oder als wiederkehrende Reihe mit Startdatum, Enddatum, Uhrzeiten und Wochentagen. Alle Zeitangaben tragen die lokale Zeitzone des Browsers. Zu Beginn eines freigegebenen Termins öffnet sich der Kurs standardmäßig automatisch (Autostart). Soll der Zugang erst im Raum manuell freigegeben werden, lässt sich der Autostart vor Terminbeginn abschalten und der Kurs während des Zeitfensters über die Schaltfläche **Offener Zugang** (`Open access`) öffnen. Außerhalb freigegebener Termine bleibt die Anmeldung über Platz-Codes gesperrt.

Auf der Kursseite stehen außerdem ein derzeit noch nicht geschaltetes Kontrollkästchen für eine künftige Einsicht der Kursleitung in die Arbeiten der Plätze (bei neu angelegten Kursen vorbelegt, vor einer späteren Einführung an den Plätzen sichtbar ausgewiesen) sowie der Abschnitt „Perspektiven in diesem Kurs“ bereit. Dort legt die Kursleitung fest, welche vorgegebenen Interceptions für den Kurs sichtbar sind und in welcher Reihenfolge (`↑` / `↓`) sie stehen. Eigene gespeicherte und veröffentlichte Interceptions der Kursleitung lassen sich in dieser Liste bereits vormerken, werden an den Plätzen derzeit jedoch noch nicht in die Auswahl ausgespielt. Bleibt die Liste vorgegebener Einträge leer, sind alle vorgegebenen Interceptions verfügbar. Sobald mindestens eine vorgegebene Interception eingetragen ist, stehen an den Plätzen unter den Vorgaben ausschließlich die dort eingeschalteten Einträge bereit; einzelne Einträge lassen sich jederzeit ein- oder ausschalten, ohne ihren Listenplatz zu verlieren. Sind alle eingetragenen Vorgaben ausgeschaltet, erscheinen im Kurs keine vorgegebenen Interceptions. Im Abschnitt „Gefahrenzone“ kann die Kursleitung einen Kurs samt seiner Plätze und gespeicherten Werke endgültig löschen; die vorgegebenen Interceptions der Plattform bleiben davon unberührt.

<!-- figure:fig_00_kursverwaltung_termine -->
![Kursverwaltung zu Medienwerkstatt Druckgrafik mit Kurseinstellungen, Terminen und Termin-Anfrageformular](abbildungen/00_kursverwaltung_termine.png)

**Abb. I.4 · Kursverwaltung: Einstellungen und Terminfreigabe:** *Oberer Abschnitt der geöffneten Kursansicht („Medienwerkstatt Druckgrafik“) mit Kursname, Sicherheitsstufe (`youth`), Terminübersicht (`FREIGEGEBEN` und `ANGEFRAGT` samt `Autostart`), Termin-Anfrageformular für Einzel- und Serientermine sowie anonymer Raumbelegungsanzeige.*
<!-- /figure -->

<!-- figure:fig_00_kursverwaltung_plaetze -->
![Kursverwaltung mit drei fünfstelligen Platz-Codes, Code-Aktionsleiste und kuratierten Kurs-Perspektiven Bauhaus und Renaissance](abbildungen/00_kursverwaltung_plaetze.png)

**Abb. I.5 · Kursverwaltung: Platz-Codes und kuratierte Perspektiven:** *Unterer Abschnitt derselben Kursansicht mit Geräteanzahl, dauerhaft sichtbaren fünfstelligen Codes für `Platz 1` bis `Platz 3`, den Schaltflächen „Kopieren“, „Drucken“, „Vollbild“ und „Alle Codes ersetzen“ sowie der Auswahl und Reihenfolge freigeschalteter Perspektiven (`Bauhaus`, `Renaissance`).*
<!-- /figure -->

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
- **Einstellungen** *(Zahnradsymbol)*: Konfigurationsbereich für die Administration. Für angemeldete Administrationskonten stehen dort am Ende der Reiterleiste auch **Terminplanung** (`Scheduling`) und **Mitgliederverwaltung** (`Member management`); ein roter Zähler am Zahnrad zeigt an, wie viele Terminanfragen warten. In sämtlichen Sprachmodell-Auswahllisten stehen lokal betriebene Modelle oben, während externe Anbieter nach Modellfamilien geordnet sind und innerhalb jeder Familie aufsteigend von der kleinsten zur leistungsstärksten Stufe führen (etwa bei *Gemini 4* von *Hydrogen* über *Neon* zu *Carbon*, bei *Claude* von *Haiku* über *Sonnet* zu *Opus*).
- **Sprachauswahl:** Umschalter der Oberfläche zwischen elf Sprachen (Arabisch, Bulgarisch, Deutsch, Englisch, Spanisch, Französisch, Hebräisch, Koreanisch, Türkisch, Ukrainisch und Traditionelles Chinesisch).
- **Sprachausgabe:** Ein- und Ausschalter für das automatische Vorlesen von Hilfetexten und Gesprächsantworten.
- **Rechtliches (§):** Direktzugang zu Impressum und Datenschutzerklärung.
- **Hintergrundton:** Anpassung von Helligkeit und Farbtemperatur der dunklen Oberfläche an die Lichtverhältnisse im Raum (von tiefem Schwarz bis zu helleren neutralen, kühlen oder warmen Abstufungen).
- **Statusanzeigen:** Am äußersten rechten Rand stehen bei ausreichender Bildschirmbreite Angaben zur Position in der gemeinsamen Rechenwarteschlange, zur geschätzten Wartezeit, zur gemessenen Leistungsaufnahme lokal betriebener Modelle samt geschätztem CO₂-Wert, zum Datenschutzstatus und zur aktiven Sicherheitsstufe. Pro angemeldetem Platz oder Konto lässt der Server bis zu fünf gleichzeitige Läufe zu (ein begonnener Lauf läuft beim Seitenwechsel im Hintergrund weiter); da sich alle Geräte einer Installation die Rechenwarteschlange teilen, lässt sich daran der Zeitbedarf im Raum abschätzen.

<!-- figure:fig_00_detail_kopfleiste -->
![Zweiteilige Nahaufnahme der Kopfzeile mit geöffnetem Kontomenü oben sowie sechs Werkzeugsymbolen und sechsteiligem Statusfeld unten](abbildungen/00_detail_kopfleiste.png)

**Abb. I.6 · Detail · Kontomenü links sowie Werkzeuge und Statusfeld rechts in der Kopfzeile:** *Zweiteilige Nahaufnahme der durchgehenden Kopfzeile: oben das geöffnete Kontomenü unter „Eigene Nutzung“ mit direktem Wechsel zwischen eingerichteten Kursen („Medienwerkstatt Druckgrafik“, „Werkstatt Bild & Klang“), „Mein Bereich“ und „Bereich der Kursleitung“ sowie „Abmelden“; darunter rechts in der Kopfzeile die sechs übergreifenden Werkzeuge (Dokumentation, Einstellungen, Sprachwahl, Sprachausgabe, Rechtliches §, Hintergrundton) und das sechsteilige Statusfeld zu Warteschlange, Wartezeit, Leistungsaufnahme, CO₂-Schätzung, Datenschutz und Sicherheitsstufe.*
<!-- /figure -->

Über **Hilfe** *(Maskensymbol)* ist ein Gesprächsfenster mit einer kurzen Einordnung der aktuellen Seite und einem Fragefeld erreichbar. Beim ersten Besuch einer Seite mit eigener Beschreibung klappt dieses Fenster automatisch auf, ohne den Schreibfokus von der Arbeitsfläche abzuziehen. Im Gespräch beantwortet das Sprachmodell Fragen auf Basis der aktuellen Arbeitsseite und bis zu 6.000 Zeichen des zuletzt ausgeführten Prompts; ergänzend greift es auf ein integriertes Forschungsregal mit 40 wissenschaftlichen Aufsätzen und elf UNESCO-Referenzdokumenten zu (dieses Forschungsregal ist über Hilfe und Together abrufbar). Tippt jemand versehentlich einen Gestaltungs-Prompt oder eine Arbeitsaufgabe in das Hilfefeld, verweist das Sprachmodell in zwei bis drei Sätzen auf das passende Eingabefeld der jeweiligen Seite; auf **Ideen testen** bleibt der Hilfeverlauf zudem flüchtig und wird beim Neuladen nicht gespeichert. Werden persönliche Probleme zur Sprache gebracht, verweist das Sprachmodell an die Kursleitung und führt das Gespräch auf die fachliche Arbeit zurück.

Eine durchgehende **Favoritenleiste** am unteren Bildschirmrand dient zugleich als persönlicher Zwischenspeicher und als geteiltes Kursarchiv für ausgewählte Ergebnisse. Dort erscheinen stets die Einträge des in der Kopfzeile gewählten Kurses oder der eigenen Nutzung. Das **Stern-Symbol** (*Merken*) sichert ein Ergebnis zunächst ausschließlich für den eigenen Platz oder das eigene Konto unter **Meine**, ohne es im Kurs zu veröffentlichen; erst über die Schaltfläche **Im Kurs teilen** (neben dem Stern sowie direkt auf den eigenen Kacheln der Favoritenleiste) erscheint ein gemerktes Werk auch unter **Alle** für die Kursleitung und alle Plätze des Kurses und lässt sich auf dieselbe Weise wieder aus der Kursfreigabe zurücknehmen. Favoriten bleiben auch über mehrere Wochen und nach einem Code-Wechsel erhalten; reine Textkarten (wie Bildlesungen in Flow) sowie 3D-Objekte sind vom Favorisieren ausgenommen. Aus der Favoritenleiste lassen sich gemerkte Elemente bereichsübergreifend direkt auf die Arbeitsflächen von Flow und Together ziehen, und in Canvas Workflow lassen sich benannte Abläufe als Ganzes merken sowie gezielt im Kurs teilen.

<!-- figure:fig_00_detail_hilfe_favoriten -->
![Zweiteilige Nahaufnahme des geöffneten Hilfefensters mit blauem Maskensymbol oben sowie der aufgeklappten Favoritenleiste mit drei gesicherten Bildkacheln unten](abbildungen/00_detail_hilfe_favoriten.png)

**Abb. I.7 · Detail · Hilfefenster und befüllte Favoritenleiste:** *Bereichsübergreifende Begleitwerkzeuge: oben das über das blaue Maskensymbol geöffnete Hilfefenster mit seitenbezogener Einführung und Rückfragefeld; unten die am Bildschirmrand aufgeklappte Favoritenleiste mit Zähler („3“), Umschalter zwischen „Meine“ und „Alle“ sowie drei gesicherten Bildarbeiten samt Teilen-Status und Entfernen-Schaltfläche.*
<!-- /figure -->

---
