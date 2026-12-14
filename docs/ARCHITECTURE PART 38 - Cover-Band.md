# ARCHITECTURE PART 38 - Re-enactment (deutsch: Nachspielen)

> Hieß bis 2026-08-10 "Cover Band" und bis 2026-08-08 "Silly Parrot". Route,
> View-Datei und i18n-Schlüssel sind unverändert (`/cover-band`,
> `views/cover_band.vue`, `coverBand.*`) — umbenannt ist der Ort, nicht die
> Adresse. Der Dateiname dieses Dokuments bleibt aus demselben Grund stehen.

**Datum:** 2026-08-05
**Route:** `/cover-band` · **View:** `views/cover_band.vue` · **API:** `/api/parrot/*`
**Entscheidung + Begründung:** `docs/DEVELOPMENT_DECISIONS.md`, 2026-08-05.

## Kernidee

Eine Gruppe nimmt bis zu vier Minuten auf — singt, summt, hält ein Handy hoch —
und vier Maschinen reichen das Material weiter. Was am Ende zurückkommt, wird
gegen den Text gehört, der der Musikmaschine übergeben wurde. Gegenstand der
Seite ist der Abstand zwischen beidem.

Leitmetapher „silly parrot", im Anschluss an „stochastic parrot" (Bender,
Gebru, McMillan-Major, Shmitchell 2021). Sie ist genau dort produktiv, wo sie
bricht: ein echter Papagei ahmt **Klang als Klang** nach. Dieser muss den
Umweg über eine Wortliste und über aufgeschriebene Wörter nehmen, bevor er
antworten kann — und dieser Umweg ist der ganze Verlust.

## Die Kette

```
Mikrofon (Browser, max 240 s = SONG_MAX_MS)
   │   MediaRecorder → decodeAudioData → WAV im Browser
   │   (serverseitig ist damit kein Codec nötig)
   ▼
POST /api/parrot/recording            → recording_id
   ▼
GET  /api/parrot/stream/<id>          Server-Sent Events, ein Ereignis je Station
   │
   ├─ ranked   CLAP + MuQ     /api/analysis/music-tags   zwei volle Ranglisten
   ├─ words    HeartTranscr.  /api/analysis/lyrics       die Wörter
   ├─ written  LLM            PromptInterceptionEngine   Tags + Lyrics
   └─ sung     eine von vier  je nach Gehörtem            exakt die Aufnahmelänge (10-240 s)
   ▼
GET  /api/parrot/sung/<id>?take=<n>   inline, kein Attachment; ohne take der neueste; take keine Zahl: 404
GET  /api/parrot/sing-again/<id>      Server-Sent Events, nur die letzte Station
                                      noch einmal (seit 2026-12-11)
POST /api/parrot/discard/<id>
```

## Die Seite im Spaltenrahmen (seit 2026-11-02)

Entschieden am 2026-11-02 (`docs/DEVELOPMENT_DECISIONS.md`): Die Ausgabe
steht in der linken Spalte, weil sie in der rechten zwischen den
Zwischenergebnissen stünde und von ihnen nicht zu unterscheiden wäre.

Die Seite steht im Rahmen der Latent-Lab-Instrumente (`.lab-main` /
`.lab-stage` / `.lab-work` in `assets/flow-stage.css`; im Strukturregister
`Seitengeruest eines Messinstruments`; die vorbereitende Spalte seit 2026-11-07 im
Spaltenkasten `.cmp-column` aus `assets/compare-stage.css`):

- **Leiste:** `ShellRun` mit dem `▶` und, solange die Kette läuft, dem Zähler
  „Schritt n / 4“ über die vier Stationen.
- **Linke Spalte**, einklappbar (`ColumnFold`): die Aufnahme
  (`MediaInputBox chrome="bare"`, Ton), darunter „Wahl des Modells“ mit den vier
  Maschinen als `ChipSelect`, darunter „Ausgabe“: die Songs in einer `FlowCard`
  mit Rückseite, als `PlayerStack` übereinander, der neueste oben, über jedem
  Player die Zeile „erstellt von {Modell}, in {s} s“. Die Ausgabe in
  der linken Spalte ist die eine Abweichung vom Rahmen; rechts stünde sie
  zwischen den Zwischenergebnissen.
- **Rechte Spalte:** die drei lesbaren Stationen, Audio-Analyse, Erkannte
  Wörter und Erzeugter Songtext, je eine Lesespalte (`.lab-readcol` auf dem
  Serienraster `.lab-grid`, geteilt mit Bildverständnis). Der Kopf trägt den
  Namen, die Antwortzeit und die Maschine; die Karte (`FlowCard scroll`)
  scrollt in sich und dreht beim Halten auf ihre Rückseite „Produktion“.
- Vor dem Lauf stehen die Karten der drei Spalten und der Ausgabe abgedunkelt,
  ihre Köpfe tragen „wartet“; die Station, die gerade rechnet, trägt
  „arbeitet…“. Während das Modell singt, steht sein Name im Kopf der Ausgabe;
  ist der Song da, steht er in der Zeile über seinem Player. Kommt ein Song
  nicht, nennt der Kopf das Modell, und die Songs davor bleiben stehen.
- Ist die Seite schmaler als 900 px, stehen beide Seiten und die drei Spalten
  untereinander, und die Seite scrollt in sich. Gemessen wird die Seite, nicht
  das Fenster (Container-Abfrage): die Instrumentenleiste nimmt 240 bis 340 px.

Die Wahl des Modells bleibt stehen, obwohl die Kette selbst wählt (s. unten,
„Welche Maschine singt“); eine Handwahl schlägt die Kette.

Nach dem Lauf schickt der `▶` den erzeugten Songtext noch einmal an das Modell,
das unter „Wahl des Modells“ gewählt ist, ohne Handwahl an das, das die Kette
gewählt hatte (seit 2026-12-11, `sing_again` in `parrot_service.py`, Route
`/api/parrot/sing-again/<id>`). Die drei Spalten bleiben stehen; der neue Song
kommt oben in den Stapel der Ausgabe. Die Aufnahme braucht es dafür nicht: gesungen
wird aus Songtext und Stil-Wörtern, die die Kette nach der Prüfung vor dem Modell
neben dem Song ablegt (`written.json`, Modus 0600). Vor jedem neuen Song läuft
dieselbe Prüfung noch einmal, auf der Stufe der neuen Anfrage; für VoxCPM2 wird
dabei die englische Fassung neu geschrieben, wo die erkannte Sprache nicht
Englisch ist. Jeder Song bleibt unter seiner Nummer liegen (`sung-<take>.<ext>`,
`sung_path`), und `/sung` liefert ihn über `?take=` aus (seit 2026-12-12; am
2026-12-11 ersetzte der neue Song den alten). Bis 2026-12-11 blieb der `▶` nach dem Lauf
gedimmt, die Modellwahl war mit ihm gesperrt, und ein anderes Modell brauchte
eine neue Aufnahme.

Die drei ersten Stationen laufen weiter einmal je Aufnahme; warum, steht im
Abschnitt darunter. Ein Lauf von vorn braucht eine neue Aufnahme: der
Papierkorb in der Aufnahme-Box nimmt Aufnahme, Song und die drei Spalten mit
(`reset()`) und gibt jeder Station eine neue Karte, damit keine auf ihrer
Rückseite liegen bleibt. Die Box ist deshalb nach dem Lauf nicht gesperrt. Bis 2026-11-02
war sie es, und weil `MediaInputBox` seinen Papierkorb mit der Box sperrt (seit
2026-08-23), hatte die Seite nach einem Lauf keinen Weg zurück.

Entfallen sind das Band (`FlowHeader` mit `FlowRunPanel` im mittleren Knoten
und der Glyphe des Tons), die Fläche, auf die die Boxen geworfen wurden
(`pack()`), und zwei Sätze unter der Ausgabe (`coverBand.sung.note`,
`coverBand.sung.notKept`), am 2026-11-02 gestrichen. Behalten lässt
sich der Song weiterhin nicht: der Player bietet keinen Download an, und die
Datei geht mit der Seite (`abandon()`).

## Bis 2026-11-02: Die Seite steht unter dem Band, und das Band trägt kein Material

> Abgelöst durch den Abschnitt darüber. Was hier über die Aufnahme-Box
> (`AudioRecordWidget`), die Rückseiten, den Start erst auf `▶` und den Grund
> für einen `▶` je Aufnahme steht, gilt weiter; seit 2026-12-11 gilt der Grund
> nur noch für die drei ersten Stationen, der Song kann neu gesungen werden. Band, Knoten, Lauf-Panel, das
> Lesemaß von 34rem und der verschwindende Knopf gelten nicht mehr.

Drei Knoten — `Nimm etwas auf!` · `Start` · `Ausgabe` —, und jeder von ihnen
hat die Form, die derselbe Knoten in `views/x2x_flow.vue` hat. Das ist der
Maßstab, nicht eine eigene Erfindung:

- **Eingabe-Knoten:** heißt wie im Flow (`x2xFlow.nCreate`, „Erstellung") und
  trägt die Glyphenzeile des Flows — eine Glyphe tief, Klang, denn mehr macht
  diese Seite nicht — und darunter **alle vier Maschinen mit Namen**
  (`.cr-models`). Die
  Menge liegt fest, also steht sie da, statt hinter einem Klick zu liegen, den
  nichts ankündigt. Vor dem Lauf leuchtet **keine** — welche läuft, entscheidet
  sich an dem, was gehört wurde, und gehört ist noch nichts. Die Kette nennt auf
  ihrem eigenen Ereignis die Maschine, die sie genommen hat, und der Knoten
  leuchtet sie von dort. Eine Handwahl schlägt die Tabelle, hält über Läufe
  hinweg und trägt den Unterstrich des Flows.
- **Aktions-Knoten:** ein `▶`, sonst nichts, und während des Laufs
  `FlowRunPanel`.
- **Ausgabe-Knoten:** das erzeugte Medium selbst (im Flow `.out-media` /
  `.out-audio`), hier also der Song, plus die Zeile, welche Maschine ihn
  gemacht hat.

**Aufgenommen wird in der Box, in der diese Plattform Material aufnimmt.**
`MediaInputBox` hatte zwei Sorten — ein Textfeld und, über `ImageUploadWidget`,
ein Bild. Ton war die fehlende dritte, und jede Seite, die ihn wollte, baute
sich ihre eigene Knopfreihe. `components/AudioRecordWidget.vue` ist diese
dritte, als Geschwister von `ImageUploadWidget` geschrieben: dieselbe Zone,
derselbe leere Aufruf, dieselbe gefüllte Vorschau, der Papierkorb im Kopf der
Box. Es besitzt das Mikrofon — Erlaubnis, Recorder, Uhr, die Vier-Minuten-Decke
und die Umwandlung nach wav — und übergibt ein fertiges wav plus seine Länge.
Die Seite behält davon nur ihren eigenen Teil: den Upload.

Die Box steht als Erstes in der Spalte, **im Lesemaß (34rem)** — dem Maß der
früheren Take-Karte. Nicht in Spaltenbreite: auf den anderen Seiten steht dieselbe Box in
halben Spalten und Rasterzellen, und ihre Zonengröße stammt vom Bild, wo die
Zone Drop-Ziel und Vorschau ist. Audio hat nichts zu droppen; ein seitenbreiter
Schalter wäre durch nichts gedeckt. Während der Aufnahme ist
die **Uhr die große Zeile** im roten Rahmen — sie zählt, und das ist die
Rückmeldung; eine Wellenform wäre hier Dekoration, keine Information. Darunter
die drei lesbaren Stationen in den Auswurfboxen (`components/FlowCard.vue`) —
**eine Spalte, ein Maß**, dasselbe 34rem. Vorher standen zwei davon in einem
Zwei-Spalten-Raster, in dem die sortierte Liste ein Vielfaches der Höhe der
Abschrift neben ihr hat, während das aufgeschriebene Lied darunter über die
volle Breite lief: drei Maße für drei Dinge, die gleich gelesen werden.

Jede lesbare Box hat eine **Rückseite**: 550 ms halten, und sie dreht sich auf
das, was sie gemacht hat — Maschine, Eingabe, Dauer. Dieselben drei Zeilen, die
der Flow auf die Rückseite eines Materials legt. Damit steht die Herkunft nicht
mehr als Kleingedrucktes unter dem Ergebnis.

**Die Kette startet nicht mehr von selbst.** Das Anhalten der Aufnahme lädt sie
nur hoch. Danach liegt sie da: anhörbar, löschbar, neu aufnehmbar — und die vier
Maschinen laufen erst, wenn jemand `▶` drückt. Vorher kostete jeder Fehlgriff
sofort einen Song auf der GPU.

Der `▶` ist **einmalig je Aufnahme**, und das ist keine UI-Entscheidung: die
Stream-Route löscht `recording.wav` in ihrem `finally`, gleich wie die Kette
endete (`routes/parrot_routes.py`). Ein zweiter Druck könnte nur noch
`recording not found` bekommen. Darum verschwindet der Knopf, sobald er
gedrückt wurde, statt grau stehen zu bleiben — und darum darf der Zustand nicht
aus den Stationen abgelesen werden: bricht die Verbindung vor dem ersten
Ereignis, stehen alle vier noch auf `idle`.

## Welche Maschine singt: was gehört wurde, entscheidet

Zwei Ja/Nein-Antworten, vier Ausgänge:

| gehört | Ziel | was daraus wird |
|---|---|---|
| Musik **und** Text | `heartmula_standard` | ein Lied: Worte zum Singen und ein Stil, in dem sie gesungen werden |
| Musik, kein Text | `stableaudio_music` | Musik, aber nichts zu singen |
| Text, keine Musik | `voxcpm_standard` | eine Stimme: die Worte zurückgesprochen |
| weder noch | `stableaudio_sfx` | ein Klang |

Eine Handwahl in „Wahl des Modells“ schlägt alle vier und wird als `?config=`
mitgeschickt; ohne Handwahl schickt die Seite nichts mit, und die Kette
entscheidet selbst (`resolve_singer` in `my_app/services/parrot_service.py`).

**Entschieden wird an dem, was gehört wurde** — an der Rangliste der ersten und
den Wörtern der zweiten Station —, nicht an dem, was die Schreib-Station
geschrieben hat. Die wird jedes Mal um ein Lied gebeten und liefert jedes Mal
eines; gemessen wurde vorher also nur, wie liedförmig ein LLM schreibt.

**Geroutet wird auf der zweiten Rangliste, MuQ-MuLan.** Von den beiden ist sie
das Musik-Modell, und auf den Proben war sie die einzige, deren oberste Antwort
jedes Mal stimmte:

| Probe | CLAP oben | MuQ oben |
|---|---|---|
| braunes Rauschen | a voice speaking, not singing **.290** | no voice at all **.544** |
| gesungener Pop | pop song **.465** | pop song **.588** |
| deutsche Sprache | a clean studio recording **.358** | a voice speaking, not singing **.592** |
| synthetische Akkorde | happy and upbeat **.210** | hip hop **.377** |

CLAP gab auf sauberer Sprache „a voice speaking, not singing" **−0.118** und
gleichzeitig „jazz" **.277**. CLAP ist deshalb **kein Rückfall**: darauf zu
routen verschlechtert die Antwort nicht, es dreht sie um. Schweigt MuQ, fällt
`resolve_singer` auf `heartmula_standard` zurück — das ist, was hier vor der
Tabelle monatelang lief, also eine angesagte Vorgabe statt einer Vermutung.
Angezeigt wird auf der Seite weiter CLAP zuerst: die Seite handelt davon, was
diese Maschinen aus einer Aufnahme machen, und die öffentlich falsche ist nicht
die, die routen soll.

Zwei Vergleiche entscheiden die Musik-Frage, in dieser Reihenfolge:

1. Steht „noise, not music" oder „silence" ganz oben → keine Musik. Das
   entscheidet **nur** die Musik-Frage: eine Aufnahme in einem Raum kann oben
   „silence" tragen und trotzdem Worte enthalten.
2. Sonst ist Musik da, wenn das beste Musik-Label „noise, not music"/„silence"
   schlägt.

**Singen ist Musik.** Die beiden Gesangs-Label stehen deshalb auf der
Musik-Seite. Stünden sie dagegen, ginge jede unbegleitete Stimme als Sprache
durch und würde von einem TTS zurückgesprochen — auf einer Seite, deren eigene
Anweisung „Sing, summ oder halte dein Handy hoch" lautet.

**Das Sprech-Label entscheidet die Musik-Frage nicht.** Bis 2026-11-01 hieß
„a voice speaking, not singing" über dem besten Musik-Label „keine Musik", und
das schickte Lieder an VoxCPM2. Auf einem 30 Sekunden langen Lied, am 2026-11-01
auf der Seite aufgenommen, stand bei MuQ „a voice speaking, not singing" mit .39
oben, darunter reggae .36, country .34, pop song .30 und jazz .29; CLAP setzte
rock band, metal und chinese guqin nach oben. Zwei von vier HeartMuLa-Liedern,
gefiltert wie ein Handy in einem Raum, liefen genauso. Das kostet Sprache: die
deutsche Sprachprobe zählt jetzt als Musik, weil ihre Musik-Label (die
Gesangs-Label mit .52, hip hop mit .47) „noise, not music" (.39) schlagen, und
eine gesprochene Aufnahme, die so eingeordnet wird, singt HeartMuLa, solange
VoxCPM2 nicht von Hand gewählt ist. Ein Vergleich in den gemessenen Ranglisten
trennt diese Probe noch von jedem Lied: „no voice at all" über dem besten
Genre- oder Instrument-Label (.509 gegen .466 auf der Probe, .434 gegen .477
auf dem knappsten Lied). Er wird nicht benutzt: er stützt sich auf eine einzige
Sprachprobe mit .043 Abstand, und die beiden Label stehen nicht für
entgegengesetzte Antworten.

**In Musik heißt Text: der Transkribierer hat etwas geschrieben.** Bis 2026-11-01
musste die Rangliste zustimmen, mit einem Gesangs-Label über „no voice at all".
Am 2026-10-31 ging eine 19,7 Sekunden lange Gesangsaufnahme an SA3 Music, ohne
Handwahl im Log, obwohl der Transkribierer ihre Worte aufgeschrieben und die
Seite sie aus dem Indonesischen übersetzt hatte; nach dieser Regel geschieht das
nur, wenn kein Gesangs-Label „no voice at all" schlägt. MuQs Werte dazu stehen
in keinem Log. Dieser Vergleich war schon vorher der knappste (Issue #37). Das
kostet: ein Instrumental, in das der Transkribierer Worte hineinliest, wird auch
gesungen; auf synthetischen Akkorden schrieb er „××××，x，x，x，". SA3 Music
läuft, wenn er nichts schreibt.

**Ohne Musik braucht Text beide Maschinen:** der Transkribierer hat etwas
geschrieben **und** „a voice speaking, not singing" schlägt „no voice at all".
Auf braunem Rauschen schrieb der Transkribierer am 2026-10-31 „The train is
about to leave"; die Rangliste hält das bei einem Klang.

Verglichen wird immer **innerhalb** einer Rangliste und nie gegen eine feste
Zahl: beide Modelle betten jede englische Zeichenkette ein und messen
Kosinus-Ähnlichkeit, keines kennt ein Enthalten, und auf demselben Pop-Song stand
bei CLAP „silence" bei .25. Ein absoluter Wert sagt nichts, nur „dieses Label
schlug jenes".

Nachrechnen: `devserver/testfiles/probe_parrot_routing.py` erzeugt Rauschen und
Akkorde selbst und druckt beide Ranglisten samt Entscheidung.
`devserver/tests/test_parrot_routing.py` spielt dieselben Ranglisten plus die
Gegenbeispiele der Prüfläufe ohne Modell durch.

`stableaudio_music` und `stableaudio_sfx` sind **dasselbe Modell**. Stable Audio
3 nimmt einen Text und eine Länge und zieht zwischen Musik und Geräusch keine
Grenze; gezogen wird sie eine Station früher, an dem, was gehört wurde. Von
dieser Seite aus unterscheiden sich die beiden Configs **nur im Namen**: der
Prompt verzweigt nicht, und `SECONDS` wird mit der Länge der Aufnahme
überschrieben — im Rahmen der Seite, 10 bis 240 s, und sonst mit keinem zweiten
Deckel. Bis 2026-08-12 standen hier zwei: `SA3_MAX_SECONDS = 47,6 s`, das Limit
von Stable Audio **1.0** und beim Umstieg auf SA3 stehengeblieben, und darüber
der Plattform-Deckel `STABLE_AUDIO_MAX_DURATION = 120 s`, den der GPU-Dienst
still anwendet. Der erste ist ersatzlos entfernt; der zweite steht
bei 240 s, dazu `max_duration` in den drei SA3-Configs.
Gemessen am selben Tag, gleicher Prompt, gleicher Seed 12345: 12 s → 289 688
Bytes, 47,6 s → 1 144 206, 120 s → 2 881 453, 240 s → 5 761 610. Die Länge folgt
damit der Aufnahme bis ans Versprechen der Seite.

Die Längenzeile, die der Fluss seit demselben Tag mitschreibt (PART 37),
entsteht auf dieser Seite nicht durch eine Adaption — `_sing` ruft keine auf,
sondern geht direkt in `execute_pipeline`. `_sing` schreibt sie sich selbst ans
Ende von `TEXT_1`, mit der Länge der Aufnahme, zusätzlich zu `SECONDS`. Grund:
der Chunk liest eine solche Zeile und lässt sie entscheiden, und eine Zeile, die
zufällig in Lyrics oder Tags steht, würde das sonst an seiner Stelle tun.
Gelesen wird die LETZTE — und das ist die der Seite. Vor dem Modell wird sie
wieder abgenommen.

**Auf einer Karte unter 50 GB hält das Vier-Minuten-Versprechen nicht.** Dort
lädt SA3 klein, und die kleinen Modelldateien rendern exakt 120,00 s
(`stable_audio_model.py`, Schwelle 50 GB). Seit 2026-08-12 steht das als Warnung
im Log, statt still zu kürzen; die Entscheidung darüber ist offen (PART 37). Anderswo — im
Canvas-Katalog etwa, der das Verzeichnis ausliest — tragen die Configs ihre
eigenen Vorgabelängen.

## Zwei tragende Eigenschaften

**Keine Station wird korrigiert oder abgefangen.** Zeigt man das Mikrofon in
einen leeren Raum, liefert die Transkription trotzdem einen flüssigen,
selbstbewussten Satz, und die Kette läuft weiter. Das ist die Vorführung, nicht
ein Fehler; die Seite lädt ausdrücklich dazu ein. Ein Gate hier würde die
schärfste Demonstration der Plattform unterdrücken.

**Nichts bleibt.** Die Aufnahme liegt unter `/tmp/ai4artsed_parrot/<id>/`,
außerhalb des Export-Stores und außerhalb des Arbeitsbaums, und wird gelöscht,
sobald die Stationen fertig sind. Neben den Liedern liegen Songtext und
Stil-Wörter (`written.json`), aus denen neu gesungen werden kann; alle gehen
mit dem Verzeichnis der Aufnahme. Ein Lied ist kein Run, hat keinen
Media-Store-Eintrag, keinen Favoriten, keinen Export und keinen Download. Ein
TTL-Sweeper räumt nach einer Stunde. Wer das ändert, hebt die Zusage auf, unter
der Kinder hier ihre Stimme hergeben.

## Kein Stage 2

Anderswo auf der Plattform leistet das LLM die pädagogische Verwandlung. Hier
ist es die Station, die **erfindet** — sie macht aus einer verstümmelten
Transkription selbstbewusst zusammenhängende Lyrics, und das muss man ihr
ansehen können. Unter dem Papageien-Bild ist sie der Musterfall, nicht die
Ausnahme. Das Stück steht deshalb neben dem Latent Lab (Dekonstruktion), ist
aber **nicht** Teil davon: das Latent Lab verlangt `adult`/`research`, dies ist
für Kinder gedacht.

Verwendet wird von `PromptInterceptionEngine` nur `process_request` mit
`prebuilt_prompt` — die Klasse ist der Modell-Router der Plattform (lokale
GGUF-Modelle vs. `mammouth/`, `openrouter/`, `anthropic/` … samt
Fallback-Kette). Ein eigener Router wäre eine Parallelstruktur.

## Zwei Register der Transparenz

| | lesbar | hörbar |
|---|---|---|
| Stationen | ranked, words, written | sung |
| zeigt | die Grenzen der Auswertung | die Grenzen der Maschine, die gerade singt |
| wie | Rangliste mit Zahlen, Transkription, LLM-Text | gegen den LLM-Text gehört, der rechts in seiner Spalte steht |

Die Rangliste wird **vollständig** durchgereicht, inklusive letztem Platz. Was
ein Modell jedes Mal ans Ende setzt, ist die aussagekräftigste Stelle der
Seite: `arabic maqam on oud` ist in jeder gemessenen Musik-Bedingung Letzter.

Das Label-Vokabular (`MUSIC_TAG_VOCABULARY`, 46 Einträge) ist **unseres**, nicht
das des Modells — MuQ-MuLan bettet beliebige englische Strings ein und hat kein
geschlossenes Vokabular. Die Seite sagt das (`coverBand.ranked.ourList`). Es
gibt außerdem kein „nichts davon": Kosinus-Ähnlichkeit liefert immer eine
Ordnung, also wird auch Stille zuversichtlich einsortiert.

## Das LLM repariert die Verhörer — und das bleibt unmarkiert

Im Testlauf machte die Transkription aus „auf der Mauer" ein „auf der Nauer";
die Schreib-Station schrieb daraus „upon the wall". Der Verlust, den die
Wort-Station sichtbar macht, wird in der Schreib-Station stillschweigend
geglättet.

**So bleibt es.** Die Maschine glättet tatsächlich stillschweigend; zwei Texte
nebeneinander, ohne Kommentar dazwischen, sind die zutreffende Darstellung
davon. Eine Auszeichnung wäre die Plattform, die sich über den Vorgang legt,
und ein Prompt, der Fehlerbewahrung erzwingt, wäre gestellt.

Weder das eine noch das andere nachrüsten.

## Verwandte Parts

- PART 31 — GPU-Service (die drei Analyse-Stationen und was ihre Ausgaben nicht sind)
- PART 28 — Latent Lab (benachbartes Register, aber gated)
- PART 29 — Safety-System

## Die drei Zwischenboxen — Funktion und technische Anbindung

Aufgenommen am 2026-08-12. Die Boxen waren an diesem Tag für wenige Stunden
entfernt und sind zurück — als Karten, die auf eine Fläche GEWORFEN werden statt
in einer Spalte zu stehen (siehe „Die Fläche" unten; seit 2026-11-02 steht jede in ihrer Lesespalte, s.
„Die Seite im Spaltenrahmen“). Die Beschreibung steht,
weil sie beim Entfernen entstanden ist und weil sie beschreibt, was die drei
tragen.

### „In eine Liste sortiert" (`ranked`)

**Funktion.** Die Aufnahme wird gegen 46 vorher festgelegte englische Sätze
gehalten und danach sortiert. Die Box zeigte die ersten acht der ersten Maschine
plus den letzten Platz, darunter die ersten fünf einer zweiten Maschine, dazu
drei erläuternde Zeilen: dass die Liste unsere ist, dass es kein „keins von
diesen" gibt, und wie weit Maschinen kulturelle Unterschiede überhaupt hören
(TISMIR 2025, 125 Hörer:innen, sieben Modelle).

**Anbindung.** `parrot_service.run_chain` → `my_app/services/media_analysis_client`
→ GPU-Dienst, `gpu_service/services/media_analysis_backend.py`. Zwei Modelle,
beide auf denselben Labeln: `clap-music-speech` (CLAP-Music&Speech, auf der Seite
zuerst gezeigt) und `muq-mulan` (MuQ-MuLan). Labelsatz `MUSIC_TAG_VOCABULARY`,
46 Einträge, unsere. Der Wert ist der über Fenster gemittelte Kosinus zwischen
Audio- und Text-Einbettung; es gibt keinen Klassifikationskopf, kein Enthalten
und keinen absoluten Maßstab — nur die Ordnung innerhalb einer Liste trägt.

**Was daran hängt.** Die Stil-Tags des Songs, und die Weiche: `resolve_singer()`
entscheidet an der MuQ-Rangliste, welche der vier Ausgabe-Maschinen singt.

### „In Wörter verwandelt" (`words`)

**Funktion.** Die Aufnahme wird transkribiert. Die Box zeigte den erkannten Text
oder „(diesmal kam nichts zurück)", die Sprache, die die Maschine sich selbst
zugeschrieben hat, eine Übersetzung in die Lesesprache und den Satz, dass Rauschen
und ein leerer Raum genügen, damit diese Maschine flüssige Sätze schreibt.

**Anbindung.** `analysis.transcribe(recording_path, language=...)` gegen denselben
GPU-Dienst; das Modell ist HeartTranscriptor, ein Whisper-Fine-Tune
(`TRANSCRIBER_NAME`). Die Spracherkennung gibt einen NAMEN zurück, keinen Code;
`READING_LANGUAGES` bildet die zehn Plattformsprachen darauf ab. Die Übersetzung
ist eine eigene, kleinere Station (`reading`) über `_read_in()` und dasselbe
Textmodell wie die Schreibstation.

**Was daran hängt.** Ob die Aufnahme überhaupt als „mit Text" gilt — die zweite
Achse der Weiche. Ohne Text: Musik → SA3 Music, sonst SA3 SFX. Mit Text: Gesang →
HeartMuLa, Sprache → Qwen3-TTS.

### „Aufgeschrieben" (`written`)

**Funktion.** Ein Sprachmodell macht aus Rangliste und Transkription zwei Dinge:
eine Tag-Zeile und Lyrics. Die Box zeigte beide und lud dazu ein, beim Hören
mitzulesen — sie ist die Station, die erfindet, und sollte dabei gesehen werden.

**Anbindung.** `_write_song(tags, second, transcription, seconds)` →
`_writer_model()`, das das erste verfügbare aus `STAGE2_INTERCEPTION_MODEL`,
`STAGE1_TEXT_MODEL`, `STAGE3_MODEL`, `CHAT_HELPER_MODEL` nimmt (derzeit
mammouth/glm-5.2). Die Antwort geht durch `_parse_writer_output()`; liefert sie
nicht beides, gilt der Lauf als ungestylt und SA3 bekommt die Lyrics statt der
Tags.

**Was daran hängt.** Der Song selbst. HeartMuLa bekommt Lyrics und Tags, SA3 den
Tag-Text (oder die Lyrics), Qwen3-TTS spricht die Lyrics.

### Warum die Rechenschritte tragen

Alle drei sind tragend: ohne Rangliste keine Tags und keine Weiche, ohne
Transkription keine zweite Achse der Weiche, ohne Schreibstation kein Song.

### Bis 2026-11-02: Die Fläche

> Entfallen mit dem Spaltenrahmen (s. „Die Seite im Spaltenrahmen“).

Die Boxen werden wie im Flow auf die Fläche geworfen, in der Reihenfolge von
oben links nach rechts und zur Mitte, ohne exakte starre Positionen, nach
Passung und nie übereinander.

Die vier Boxen — die Aufnahme und die drei, die antworten — liegen nicht mehr in
einem Raster. Ein Raster teilt seine Zellen vorher zu, und genau das ging hier
schief: wenn die erste Box kurz ausfiel, saß die zweite unter einer leeren Zelle,
und die lange Rangliste konnte sich keine Spalte mit den kurzen teilen, ohne dass
eine von beiden beschnitten wurde.

Jetzt entscheidet die GEMESSENE Höhe dessen, was die Maschinen geschrieben haben.
`pack()` in `views/cover_band.vue` gibt jeder Box die Spalte, die gerade am
höchsten endet — bei Gleichstand die linke, was die Reihenfolge aus der oberen
linken Ecke laufen lässt — und setzt sie dort ab, wo diese Spalte aufhört.
Übereinander kann nichts landen. Zwei Spalten, solange 380 px pro Spalte da sind,
sonst eine.

Gemessen und nicht geschätzt: der Text ist so lang, wie die Maschinen ihn gemacht
haben, und er bricht bei jeder Breite neu um. Ein `ResizeObserver` an jeder Box
und an der Fläche ist das Einzige, was das durch eine Übersetzung, eine lange
Rangliste und ein Telefon hindurch richtig hält. Die Boxen selbst sind die
Auswurfboxen des Flusses (`components/FlowCard.vue`), samt Rückseite und
550-ms-Halten — keine zweite Bauart, dieselbe.
