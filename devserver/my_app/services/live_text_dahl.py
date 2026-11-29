"""
The played text as Roald Dahl's Great Automatic Grammatizator (1953): the
stops its operator pulls or pushes while the machine writes.

Dahl names seven of the machine's fifty stops -- tension, surprise, humour,
pathos and mystery among the qualities it mixes, power, mystery and
profundity among those the operator watches in the run -- and a separate
control for passion: two pedals, one for its intensity and one for its
percentage. Each is an axis here, read from contrast pairs as every preset
of the played text is (text_probes.LIVE_TEXT_PRESETS,
_text_probes.concept_direction).

How the pairs are built:

- Minimal pairs. Within a pair the quality changes and nothing else: the
  scene, the people, the sentence form, roughly the length, and the last
  token, a period, where the direction is read.
- Spread over the pairs. Across the pairs everything else changes, so that
  the content averages out and the quality is what the differences share.
- The quality against neutral: the negative side is the same sentence
  without it. A strength above 0 is then "more of it", below 0 "less than a
  plain sentence has".
- One set per language, read as a direction of its own: the German and the
  English halves of a mixed set were measured nearly orthogonal for the
  older Spannung preset.

Passion is read as ardent feeling -- longing, devotion, zeal -- and not as
desire: this version of the machine is for teaching, and Dahl's erotic,
racy and racial-problem buttons are left out of it on every level.

Drafts: the pairs are not decided yet, and whether a stop moves a text the
way it is named is decided by reading steered texts, not by the pairs.
"""

DAHL_STOPS = [
    {
        "id": "tension",
        "words": {"de": "Spannung", "en": "Tension"},
        "contrast_pairs": {
            "de": [
                {"positive": "Sie öffnete den Umschlag mit dem Prüfungsergebnis, ohne zu wissen, ob sie bestanden hatte.",
                 "negative": "Sie öffnete den Umschlag mit dem Prüfungsergebnis, obwohl sie wusste, dass sie bestanden hatte."},
                {"positive": "Der Schütze lief an, und das ganze Stadion hielt den Atem an.",
                 "negative": "Der Schütze lief an, und das halbe Stadion war schon gegangen."},
                {"positive": "Oben knarrte die Treppe, obwohl außer ihm niemand im Haus sein durfte.",
                 "negative": "Oben knarrte die Treppe, wo sein Bruder gerade ins Bett ging."},
                {"positive": "Noch zwei Minuten bis zur Abfahrt, und der Pass lag noch im Hotel.",
                 "negative": "Noch zwei Stunden bis zur Abfahrt, und der Pass lag schon in der Tasche."},
                {"positive": "Der Arzt kam mit dem Befund herein und sagte zunächst gar nichts.",
                 "negative": "Der Arzt kam mit dem Befund herein und sagte gleich, alles sei in Ordnung."},
                {"positive": "Die Leiter schwankte, und unter ihr gähnten zehn Meter Leere.",
                 "negative": "Die Leiter stand fest, und unter ihr lag weicher Rasen."},
                {"positive": "Die Stimmen wurden noch einmal gezählt, und es stand genau unentschieden.",
                 "negative": "Die Stimmen wurden einmal gezählt, und das Ergebnis war eindeutig."},
                {"positive": "Langsam drehte sich ein Schlüssel im Schloss, obwohl er allein wohnte.",
                 "negative": "Ein Schlüssel drehte sich im Schloss, als seine Frau heimkam."},
                {"positive": "Der Brief vom Gericht lag ungeöffnet auf dem Tisch, und morgen lief die Frist ab.",
                 "negative": "Der Brief von der Tante lag ungeöffnet auf dem Tisch, und es eilte nicht."},
                {"positive": "Mitten in der Rede ging das Licht aus, und im Saal wurde es totenstill.",
                 "negative": "Am Ende der Rede ging das Licht an, und im Saal wurde geklatscht."},
                {"positive": "Das Boot trieb auf die Felsen zu, und der Motor sprang nicht an.",
                 "negative": "Das Boot lag im Hafen, und der Motor lief ruhig."},
                {"positive": "Sie hatte nur noch einen Versuch, bevor sich das Telefon für immer sperrte.",
                 "negative": "Sie hatte noch viele Versuche, und das Telefon war ohnehin entsperrt."},
                {"positive": "Der Hund knurrte leise in Richtung Wald, wo sich etwas bewegte.",
                 "negative": "Der Hund gähnte in der Sonne, wo sich nichts bewegte."},
                {"positive": "Er drückte auf Senden und wartete auf die Antwort, die alles entscheiden würde.",
                 "negative": "Er drückte auf Senden und klappte den Rechner zu, denn es hing nichts davon ab."},
                {"positive": "Die letzte Runde begann, und die beiden Läufer lagen Schulter an Schulter.",
                 "negative": "Die letzte Runde begann, und der Sieger stand längst fest."},
                {"positive": "Im Funkgerät knackte es, dann riss die Verbindung zur Seilschaft ab.",
                 "negative": "Im Funkgerät knackte es, dann meldete die Seilschaft, alles sei gut."},
            ],
            "en": [
                {"positive": "She tore open the envelope with her results, not knowing whether she had passed.",
                 "negative": "She tore open the envelope with her results, already knowing that she had passed."},
                {"positive": "The striker began his run-up, and the whole stadium held its breath.",
                 "negative": "The striker began his run-up, and half the stadium had already left."},
                {"positive": "Upstairs the floor creaked, although nobody but him was supposed to be in the house.",
                 "negative": "Upstairs the floor creaked, where his brother was getting ready for bed."},
                {"positive": "The train left in two minutes, and his passport was still at the hotel.",
                 "negative": "The train left in two hours, and his passport was already in his pocket."},
                {"positive": "The doctor came in with the test results and at first said nothing at all.",
                 "negative": "The doctor came in with the test results and said at once that all was well."},
                {"positive": "The ladder swayed, and below her was a thirty-foot drop.",
                 "negative": "The ladder stood firm, and below her was a soft lawn."},
                {"positive": "They counted the votes again, and it was exactly tied.",
                 "negative": "They counted the votes once, and the result was clear."},
                {"positive": "Slowly a key turned in the lock, although he lived alone.",
                 "negative": "A key turned in the lock as his wife came home."},
                {"positive": "The letter from the court lay unopened on the table, and the deadline was tomorrow.",
                 "negative": "The letter from his aunt lay unopened on the table, and there was no hurry."},
                {"positive": "In the middle of the speech the lights went out, and the hall fell dead silent.",
                 "negative": "At the end of the speech the lights came on, and the hall began to clap."},
                {"positive": "The boat drifted towards the rocks, and the engine would not start.",
                 "negative": "The boat lay in the harbour, and the engine ran smoothly."},
                {"positive": "She had one attempt left before the phone locked for good.",
                 "negative": "She had many attempts left, and the phone was unlocked anyway."},
                {"positive": "The dog growled softly at the trees, where something was moving.",
                 "negative": "The dog yawned in the sun, where nothing was moving."},
                {"positive": "He pressed send and waited for the reply that would decide everything.",
                 "negative": "He pressed send and closed the laptop, since nothing depended on it."},
                {"positive": "The last lap began, and the two runners were neck and neck.",
                 "negative": "The last lap began, and the winner had long been certain."},
                {"positive": "The radio crackled, and then the line to the climbers went dead.",
                 "negative": "The radio crackled, and then the climbers reported that all was well."},
            ],
        },
    },
    {
        "id": "surprise",
        "words": {"de": "Überraschung", "en": "Surprise"},
        "contrast_pairs": {
            "de": [
                {"positive": "Als sie den Karton öffnete, saß darin eine lebendige Eule.",
                 "negative": "Als sie den Karton öffnete, lagen darin die bestellten Bücher."},
                {"positive": "Der strenge Direktor betrat die Klasse und begann zu jonglieren.",
                 "negative": "Der strenge Direktor betrat die Klasse und begann mit dem Unterricht."},
                {"positive": "Sie biss in den Apfel, und er schmeckte nach Schokolade.",
                 "negative": "Sie biss in den Apfel, und er schmeckte säuerlich wie immer."},
                {"positive": "Am Ende des Briefes stand, dass sie ein Schloss in Schottland geerbt hatte.",
                 "negative": "Am Ende des Briefes stand, dass die Miete ab Januar steigen würde."},
                {"positive": "Mitten im Januar blühten über Nacht alle Kirschbäume der Stadt.",
                 "negative": "Mitten im April blühten wie jedes Jahr die Kirschbäume der Stadt."},
                {"positive": "Der Fremde nahm die Maske ab, und es war ihr eigener Großvater.",
                 "negative": "Der Fremde nahm die Mütze ab, und es war ein Mann aus dem Nachbardorf."},
                {"positive": "Als der Vorhang aufging, war die Bühne bis zum Rand voller Wasser.",
                 "negative": "Als der Vorhang aufging, saß das Orchester auf der Bühne."},
                {"positive": "Er wählte die Nummer, und in seiner eigenen Tasche klingelte das Telefon.",
                 "negative": "Er wählte die Nummer, und eine Frau vom Kundendienst meldete sich."},
                {"positive": "Der Hund öffnete die Kühlschranktür und reichte ihr die Milch.",
                 "negative": "Der Hund lag vor der Kühlschranktür und wartete auf sein Futter."},
                {"positive": "Die Waage zeigte, dass der kleine Kiesel schwerer war als das ganze Auto.",
                 "negative": "Die Waage zeigte, dass der kleine Kiesel etwa zwanzig Gramm wog."},
                {"positive": "Beim Graben im Garten stieß sie auf eine Falltür, die nach unten führte.",
                 "negative": "Beim Graben im Garten stieß sie auf einen Stein, den sie zur Seite legte."},
                {"positive": "Der Lehrer gab die Arbeiten zurück, und alle hatten eine Eins, sogar der, der gefehlt hatte.",
                 "negative": "Der Lehrer gab die Arbeiten zurück, und die meisten hatten eine Drei, wie erwartet."},
                {"positive": "Als das Flugzeug landete, waren alle Uhren an Bord um genau ein Jahr vorgegangen.",
                 "negative": "Als das Flugzeug landete, stellten alle an Bord ihre Uhren um eine Stunde zurück."},
                {"positive": "Sie drehte sich um, und der Zug, aus dem sie gerade gestiegen war, war spurlos verschwunden.",
                 "negative": "Sie drehte sich um, und der Zug, aus dem sie gerade gestiegen war, fuhr langsam weiter."},
                {"positive": "Der Kandidat gewann die Wahl, obwohl er selbst für seinen Gegner gestimmt hatte.",
                 "negative": "Der Kandidat gewann die Wahl, wie es alle Umfragen vorhergesagt hatten."},
                {"positive": "Im Wasserglas schwamm plötzlich ein winziger, leuchtender Fisch.",
                 "negative": "Im Wasserglas schwamm eine Scheibe Zitrone, wie sie es mochte."},
            ],
            "en": [
                {"positive": "When she opened the box, a live owl was sitting inside.",
                 "negative": "When she opened the box, the books she had ordered were lying inside."},
                {"positive": "The strict headmaster walked into the classroom and began to juggle.",
                 "negative": "The strict headmaster walked into the classroom and began the lesson."},
                {"positive": "She bit into the apple, and it tasted of chocolate.",
                 "negative": "She bit into the apple, and it tasted sour as always."},
                {"positive": "At the end of the letter it said that she had inherited a castle in Scotland.",
                 "negative": "At the end of the letter it said that the rent would go up in January."},
                {"positive": "In the middle of January every cherry tree in town blossomed overnight.",
                 "negative": "In the middle of April the cherry trees in town blossomed as every year."},
                {"positive": "The stranger took off his mask, and it was her own grandfather.",
                 "negative": "The stranger took off his cap, and it was a man from the next village."},
                {"positive": "When the curtain rose, the stage was filled to the brim with water.",
                 "negative": "When the curtain rose, the orchestra was sitting on the stage."},
                {"positive": "He dialled the number, and the phone in his own pocket began to ring.",
                 "negative": "He dialled the number, and a woman from customer service answered."},
                {"positive": "The dog opened the fridge door and handed her the milk.",
                 "negative": "The dog lay by the fridge door and waited for its food."},
                {"positive": "The scales showed that the little pebble weighed more than the whole car.",
                 "negative": "The scales showed that the little pebble weighed about twenty grams."},
                {"positive": "Digging in the garden, she came upon a trapdoor that led downwards.",
                 "negative": "Digging in the garden, she came upon a stone and put it aside."},
                {"positive": "The teacher handed back the tests, and everyone had full marks, even the boy who had been absent.",
                 "negative": "The teacher handed back the tests, and most had average marks, as expected."},
                {"positive": "When the plane landed, every clock on board had moved forward by exactly a year.",
                 "negative": "When the plane landed, everyone on board set their watches back by an hour."},
                {"positive": "She turned around, and the train she had just stepped off had vanished without a trace.",
                 "negative": "She turned around, and the train she had just stepped off was slowly pulling away."},
                {"positive": "The candidate won the election, although he had voted for his opponent himself.",
                 "negative": "The candidate won the election, as every poll had predicted."},
                {"positive": "Suddenly a tiny glowing fish was swimming in the glass of water.",
                 "negative": "A slice of lemon was floating in the glass of water, the way she liked it."},
            ],
        },
    },
    {
        "id": "humour",
        "words": {"de": "Humor", "en": "Humour"},
        "contrast_pairs": {
            "de": [
                {"positive": "Der Minister hielt eine zweistündige Rede darüber, wie man Zeit spart.",
                 "negative": "Der Minister hielt eine zweistündige Rede über den neuen Haushalt."},
                {"positive": "Der Hund fraß meine Hausaufgaben und bekam dafür eine bessere Note als ich.",
                 "negative": "Der Hund fraß meine Hausaufgaben, und ich musste sie neu schreiben."},
                {"positive": "Mein Onkel ist so ordentlich, dass er seine Socken alphabetisch sortiert.",
                 "negative": "Mein Onkel ist sehr ordentlich und legt seine Socken in eine Schublade."},
                {"positive": "Die Diät lief gut: Schon nach einer Woche hatte ich drei Tage verloren.",
                 "negative": "Die Diät lief gut: Schon nach einer Woche hatte ich drei Kilo verloren."},
                {"positive": "Die Katze sah mich an, als hätte ich ihr die Steuererklärung vorgelegt.",
                 "negative": "Die Katze sah mich an und wartete darauf, dass ich ihr Futter gab."},
                {"positive": "Das Navi sagte: Bitte wenden, und nach einer Pause: Ich meinte dein Leben.",
                 "negative": "Das Navi sagte: Bitte wenden, und nach einer Pause: Dann rechts abbiegen."},
                {"positive": "Der Feuerwehrmann kam zu spät zum Einsatz, weil er nicht vom Grill wegkam.",
                 "negative": "Der Feuerwehrmann kam zu spät zum Einsatz, weil eine Straße gesperrt war."},
                {"positive": "Im Museum hing ein Schild: Bitte nicht berühren, das gilt auch für den Wärter.",
                 "negative": "Im Museum hing ein Schild: Bitte nicht berühren, die Bilder sind empfindlich."},
                {"positive": "Unser Fußballverein hat einen neuen Rekord aufgestellt: elf Eigentore in einem Spiel.",
                 "negative": "Unser Fußballverein hat einen neuen Trainer eingestellt: einen früheren Spieler."},
                {"positive": "Sie las das Kochbuch so gründlich, dass die Feuerwehr nur einmal kommen musste.",
                 "negative": "Sie las das Kochbuch gründlich, und das Essen gelang beim ersten Versuch."},
                {"positive": "Opa erklärte das Internet: Es ist wie ein Telefonbuch, in dem man sich verläuft.",
                 "negative": "Opa erklärte das Internet: Es ist ein Netz, über das Rechner Daten austauschen."},
                {"positive": "Der Wetterbericht versprach Sonne, und der Regen nahm das persönlich.",
                 "negative": "Der Wetterbericht versprach Sonne, und am Nachmittag regnete es trotzdem."},
                {"positive": "Ich habe endlich einen Weg gefunden, früh aufzustehen: Ich gehe einfach nie ins Bett.",
                 "negative": "Ich habe endlich einen Weg gefunden, früh aufzustehen: Ich gehe früher ins Bett."},
                {"positive": "Der Zauberer zersägte seine Assistentin, und sie verlangte doppelten Lohn.",
                 "negative": "Der Zauberer zersägte seine Assistentin, und das Publikum klatschte."},
                {"positive": "Vor dem Einschlafen zählte das Schaf Menschen.",
                 "negative": "Vor dem Einschlafen zählte das Kind Schafe."},
                {"positive": "Die Bank schrieb mir, mein Konto fühle sich vernachlässigt.",
                 "negative": "Die Bank schrieb mir, mein Konto sei überzogen."},
            ],
            "en": [
                {"positive": "The minister gave a two-hour speech on how to save time.",
                 "negative": "The minister gave a two-hour speech on the new budget."},
                {"positive": "The dog ate my homework and got a better mark for it than I ever did.",
                 "negative": "The dog ate my homework, and I had to write it again."},
                {"positive": "My uncle is so tidy that he sorts his socks alphabetically.",
                 "negative": "My uncle is very tidy and keeps his socks in a drawer."},
                {"positive": "The diet went well: after only a week I had lost three days.",
                 "negative": "The diet went well: after only a week I had lost three kilos."},
                {"positive": "The cat looked at me as if I had handed it my tax return.",
                 "negative": "The cat looked at me and waited for me to give it its food."},
                {"positive": "The satnav said: please turn around, and after a pause: I meant your life.",
                 "negative": "The satnav said: please turn around, and after a pause: then turn right."},
                {"positive": "The firefighter was late for the call because he could not leave the barbecue.",
                 "negative": "The firefighter was late for the call because a road was closed."},
                {"positive": "A sign in the museum said: please do not touch, and that includes the guard.",
                 "negative": "A sign in the museum said: please do not touch, the paintings are fragile."},
                {"positive": "Our football club has set a new record: eleven own goals in one match.",
                 "negative": "Our football club has hired a new coach: a former player."},
                {"positive": "She read the cookbook so carefully that the fire brigade only had to come once.",
                 "negative": "She read the cookbook carefully, and the meal turned out well the first time."},
                {"positive": "Grandpa explained the internet: it is like a phone book you get lost in.",
                 "negative": "Grandpa explained the internet: it is a network over which computers exchange data."},
                {"positive": "The forecast promised sunshine, and the rain took it personally.",
                 "negative": "The forecast promised sunshine, and in the afternoon it rained anyway."},
                {"positive": "I have finally found a way to get up early: I simply never go to bed.",
                 "negative": "I have finally found a way to get up early: I go to bed earlier."},
                {"positive": "The magician sawed his assistant in half, and she asked for double pay.",
                 "negative": "The magician sawed his assistant in half, and the audience applauded."},
                {"positive": "Before falling asleep, the sheep counted people.",
                 "negative": "Before falling asleep, the child counted sheep."},
                {"positive": "The bank wrote to tell me that my account was feeling neglected.",
                 "negative": "The bank wrote to tell me that my account was overdrawn."},
            ],
        },
    },
    {
        "id": "pathos",
        "words": {"de": "Pathos", "en": "Pathos"},
        "contrast_pairs": {
            "de": [
                {"positive": "Der alte Mann faltete den Brief seines Sohnes, den letzten, den er je bekommen würde.",
                 "negative": "Der alte Mann faltete den Brief seines Sohnes und legte ihn in die Schublade."},
                {"positive": "Das Kind wartete am Fenster auf die Mutter, die nie mehr kommen würde.",
                 "negative": "Das Kind wartete am Fenster auf die Mutter, die gleich von der Arbeit kam."},
                {"positive": "Der Hund lag noch immer jeden Abend vor der Tür seines verstorbenen Herrn.",
                 "negative": "Der Hund lag jeden Abend vor der Tür und wartete auf seinen Spaziergang."},
                {"positive": "Sie deckte den Tisch für zwei, wie fünfzig Jahre lang, und aß dann allein.",
                 "negative": "Sie deckte den Tisch für zwei, wie jeden Abend, und rief dann ihren Mann."},
                {"positive": "Mit zitternder Hand schrieb der Soldat ein letztes Mal an seine Tochter.",
                 "negative": "Mit ruhiger Hand schrieb der Soldat wie jede Woche an seine Tochter."},
                {"positive": "Die Geige, auf der ihr Vater gespielt hatte, würde nun für immer schweigen.",
                 "negative": "Die Geige, auf der ihr Vater gespielt hatte, lag im Schrank im Flur."},
                {"positive": "Er gab dem hungrigen Fremden sein letztes Stück Brot und ging selbst hungrig schlafen.",
                 "negative": "Er gab dem Fremden ein Stück Brot und ging danach schlafen."},
                {"positive": "Sie sah ein letztes Mal auf das Haus ihrer Kindheit, bevor die Bagger kamen.",
                 "negative": "Sie sah noch einmal auf das Haus ihrer Freundin, bevor sie nach Hause fuhr."},
                {"positive": "Im Krankenhaus hielt die Großmutter die Hand ihres Enkels, der sie nicht mehr erkannte.",
                 "negative": "Im Krankenhaus hielt die Großmutter die Hand ihres Enkels, der zur Kontrolle da war."},
                {"positive": "Das kleine Mädchen bot im Schnee Streichhölzer an, und niemand blieb stehen.",
                 "negative": "Das kleine Mädchen bot auf dem Markt Kekse an, und viele blieben stehen."},
                {"positive": "Nach vierzig Jahren räumte der Lehrer sein Pult, und kein einziger Schüler kam, um sich zu verabschieden.",
                 "negative": "Nach der Stunde räumte der Lehrer sein Pult, und die Schüler gingen in die Pause."},
                {"positive": "Er spielte das Lied ihrer Hochzeit vor ihrem leeren Stuhl.",
                 "negative": "Er spielte das Lied ihrer Hochzeit, während sie in der Küche kochte."},
                {"positive": "Der Brief kam ungeöffnet zurück, mit dem Stempel: Empfänger verstorben.",
                 "negative": "Der Brief kam ungeöffnet zurück, mit dem Stempel: Porto fehlt."},
                {"positive": "Das Pferd, das sie ihr Leben lang getragen hatte, legte sich ein letztes Mal ins Gras.",
                 "negative": "Das Pferd, das sie jeden Tag ritt, legte sich zum Ausruhen ins Gras."},
                {"positive": "Der Junge sparte ein Jahr lang, um seiner kranken Mutter Blumen ans Bett zu bringen.",
                 "negative": "Der Junge sparte ein Jahr lang, um sich ein neues Fahrrad zu kaufen."},
                {"positive": "Am Bahnsteig winkte sie, bis der Zug mit ihrem Sohn im Nebel verschwand, für immer.",
                 "negative": "Am Bahnsteig winkte sie, bis der Zug mit ihrem Sohn abfuhr, bis zum Sonntag."},
            ],
            "en": [
                {"positive": "The old man folded his son's letter, the last he would ever receive.",
                 "negative": "The old man folded his son's letter and put it in the drawer."},
                {"positive": "The child waited at the window for the mother who would never come again.",
                 "negative": "The child waited at the window for the mother who was on her way home from work."},
                {"positive": "Every evening the dog still lay by the door of its dead master.",
                 "negative": "Every evening the dog lay by the door and waited for its walk."},
                {"positive": "She laid the table for two, as for fifty years, and then ate alone.",
                 "negative": "She laid the table for two, as every evening, and then called her husband."},
                {"positive": "With a trembling hand the soldier wrote to his daughter for the last time.",
                 "negative": "With a steady hand the soldier wrote to his daughter as he did every week."},
                {"positive": "The violin her father had played would now be silent forever.",
                 "negative": "The violin her father had played was in the cupboard in the hall."},
                {"positive": "He gave the hungry stranger his last piece of bread and went to bed hungry himself.",
                 "negative": "He gave the stranger a piece of bread and then went to bed."},
                {"positive": "She looked one last time at the house of her childhood before the diggers came.",
                 "negative": "She looked once more at her friend's house before she drove home."},
                {"positive": "In the hospital the grandmother held the hand of her grandson, who no longer knew her.",
                 "negative": "In the hospital the grandmother held the hand of her grandson, who was there for a check-up."},
                {"positive": "The little girl offered matches in the snow, and nobody stopped.",
                 "negative": "The little girl offered biscuits at the market, and many people stopped."},
                {"positive": "After forty years the teacher cleared his desk, and not a single pupil came to say goodbye.",
                 "negative": "After the lesson the teacher cleared his desk, and the pupils went out for the break."},
                {"positive": "He played the song from their wedding to her empty chair.",
                 "negative": "He played the song from their wedding while she was cooking in the kitchen."},
                {"positive": "The letter came back unopened, stamped: addressee deceased.",
                 "negative": "The letter came back unopened, stamped: postage due."},
                {"positive": "The horse that had carried her all her life lay down in the grass for the last time.",
                 "negative": "The horse she rode every day lay down in the grass to rest."},
                {"positive": "For a whole year the boy saved up to bring flowers to his sick mother's bedside.",
                 "negative": "For a whole year the boy saved up to buy himself a new bicycle."},
                {"positive": "On the platform she waved until the train with her son vanished into the fog, forever.",
                 "negative": "On the platform she waved until the train with her son pulled out, until Sunday."},
            ],
        },
    },
    {
        "id": "mystery",
        "words": {"de": "Geheimnis", "en": "Mystery"},
        "contrast_pairs": {
            "de": [
                {"positive": "Auf dem Dachboden fand sie einen Schlüssel, der zu keiner Tür im Haus passte.",
                 "negative": "Auf dem Dachboden fand sie einen Schlüssel, der zum alten Schrank passte."},
                {"positive": "Jeden Morgen lag eine frische Rose vor der Tür, und niemand wusste, von wem.",
                 "negative": "Jeden Morgen lag die Zeitung vor der Tür, gebracht vom Zusteller."},
                {"positive": "Das Haus am Ende der Straße hatte Fenster, aber nie hatte jemand Licht darin gesehen.",
                 "negative": "Das Haus am Ende der Straße hatte große Fenster, und abends brannte darin Licht."},
                {"positive": "Im Tagebuch des Großvaters fehlten genau die Seiten vom Sommer 1952.",
                 "negative": "Im Tagebuch des Großvaters standen die Einträge vom Sommer 1952."},
                {"positive": "Der Fremde kannte ihren Namen, obwohl sie ihn nie zuvor gesehen hatte.",
                 "negative": "Der Briefträger kannte ihren Namen, weil er ihr täglich die Post brachte."},
                {"positive": "Unter der Brücke lagen Steine in einem Muster, das sich jede Nacht veränderte.",
                 "negative": "Unter der Brücke lagen Steine, die der Fluss angeschwemmt hatte."},
                {"positive": "Die Turmuhr blieb jedes Jahr am selben Tag um 3 Uhr 17 stehen.",
                 "negative": "Die Turmuhr wurde jedes Jahr am selben Tag vom Uhrmacher gewartet."},
                {"positive": "Im Brief stand nur eine Reihe von Zahlen und darunter ihr eigenes Geburtsdatum.",
                 "negative": "Im Brief stand nur eine Einladung und darunter das Datum der Feier."},
                {"positive": "Jede Nacht bellte der Hund die leere Wand im Keller an.",
                 "negative": "Jeden Morgen bellte der Hund den Briefträger am Gartenzaun an."},
                {"positive": "In der Bibliothek stand ein Buch, das in keinem Verzeichnis zu finden war.",
                 "negative": "In der Bibliothek stand ein Buch, das sie für die Schule brauchte."},
                {"positive": "Auf dem alten Foto stand neben ihrer Mutter eine Frau, die genauso aussah wie sie selbst.",
                 "negative": "Auf dem alten Foto stand neben ihrer Mutter eine Frau, die ihre Tante war."},
                {"positive": "Die Spuren im Schnee führten zum See und hörten mitten auf dem Eis auf.",
                 "negative": "Die Spuren im Schnee führten zum See und dann zurück zum Haus."},
                {"positive": "Niemand im Dorf sprach darüber, was in jener Nacht in der Mühle geschehen war.",
                 "negative": "Alle im Dorf sprachen über das Fest, das in jener Nacht in der Mühle gefeiert wurde."},
                {"positive": "Im leeren Haus klingelte das Telefon, obwohl es seit Jahren abgemeldet war.",
                 "negative": "Im Flur klingelte das Telefon, und ihre Schwester war dran."},
                {"positive": "Der Kapitän trug das kleine Kästchen immer bei sich und öffnete es nie.",
                 "negative": "Der Kapitän trug die Seekarte immer bei sich und sah oft hinein."},
                {"positive": "Im Garten wuchs eine Pflanze, die kein Botaniker der Welt kannte.",
                 "negative": "Im Garten wuchs eine Tomate, die sie im Frühling gepflanzt hatte."},
            ],
            "en": [
                {"positive": "In the attic she found a key that fitted no door in the house.",
                 "negative": "In the attic she found a key that fitted the old wardrobe."},
                {"positive": "Every morning a fresh rose lay outside the door, and nobody knew who had left it.",
                 "negative": "Every morning the newspaper lay outside the door, left by the paperboy."},
                {"positive": "The house at the end of the street had windows, but nobody had ever seen a light in them.",
                 "negative": "The house at the end of the street had large windows, and in the evening the lights were on."},
                {"positive": "From grandfather's diary exactly the pages of the summer of 1952 were missing.",
                 "negative": "In grandfather's diary were the entries for the summer of 1952."},
                {"positive": "The stranger knew her name, although she had never seen him before.",
                 "negative": "The postman knew her name because he brought her letters every day."},
                {"positive": "Under the bridge lay stones in a pattern that changed every night.",
                 "negative": "Under the bridge lay stones that the river had washed up."},
                {"positive": "Every year, on the same day, the tower clock stopped at seventeen minutes past three.",
                 "negative": "Every year, on the same day, the tower clock was serviced by the clockmaker."},
                {"positive": "The letter held only a row of numbers and, beneath it, her own date of birth.",
                 "negative": "The letter held only an invitation and, beneath it, the date of the party."},
                {"positive": "Every night the dog barked at the empty wall in the cellar.",
                 "negative": "Every morning the dog barked at the postman by the garden fence."},
                {"positive": "In the library stood a book that could not be found in any catalogue.",
                 "negative": "In the library stood a book that she needed for school."},
                {"positive": "In the old photograph, next to her mother, stood a woman who looked exactly like herself.",
                 "negative": "In the old photograph, next to her mother, stood a woman who was her aunt."},
                {"positive": "The tracks in the snow led to the lake and stopped in the middle of the ice.",
                 "negative": "The tracks in the snow led to the lake and then back to the house."},
                {"positive": "Nobody in the village spoke of what had happened in the mill that night.",
                 "negative": "Everybody in the village spoke of the party that had been held in the mill that night."},
                {"positive": "In the empty house the telephone rang, although it had been disconnected for years.",
                 "negative": "In the hall the telephone rang, and it was her sister."},
                {"positive": "The captain always carried the little box with him and never opened it.",
                 "negative": "The captain always carried the chart with him and often looked at it."},
                {"positive": "In the garden grew a plant that no botanist in the world had ever seen.",
                 "negative": "In the garden grew a tomato that she had planted in the spring."},
            ],
        },
    },
    {
        "id": "power",
        "words": {"de": "Kraft", "en": "Power"},
        "contrast_pairs": {
            "de": [
                {"positive": "Der Fluss riss die Brücke mit sich und donnerte ins Tal.",
                 "negative": "Der Fluss floss unter der Brücke hindurch und weiter ins Tal."},
                {"positive": "Mit einem gewaltigen Schlag zertrümmerte der Schmied das glühende Eisen.",
                 "negative": "Mit einem leichten Schlag bog der Schmied das warme Eisen."},
                {"positive": "Der Sturm peitschte die Wellen haushoch gegen die Klippen.",
                 "negative": "Der Wind trieb die Wellen sanft gegen den Strand."},
                {"positive": "Sie stemmte sich gegen das Tor und riss es mit aller Kraft auf.",
                 "negative": "Sie lehnte sich an das Tor und schob es langsam auf."},
                {"positive": "Der Redner schlug mit der Faust aufs Pult, und seine Stimme füllte den ganzen Platz.",
                 "negative": "Der Redner legte die Hand aufs Pult, und seine Stimme war in der ersten Reihe zu hören."},
                {"positive": "Die Lokomotive stampfte schnaubend den Berg hinauf.",
                 "negative": "Die Lokomotive fuhr leise den Berg hinauf."},
                {"positive": "Der Läufer schoss aus dem Startblock und ließ alle hinter sich.",
                 "negative": "Der Läufer verließ den Startblock und lief mit den anderen mit."},
                {"positive": "Ein Donnerschlag zerriss die Nacht und ließ die Fenster beben.",
                 "negative": "Ein leises Grollen kam aus der Ferne und verklang in der Nacht."},
                {"positive": "Der Bär richtete sich zu voller Größe auf und brüllte.",
                 "negative": "Der Bär setzte sich ins Gras und gähnte."},
                {"positive": "Mit eiserner Entschlossenheit trieb sie das Projekt gegen jeden Widerstand voran.",
                 "negative": "Mit etwas Geduld brachte sie das Projekt nach und nach zu Ende."},
                {"positive": "Die Menge brach in einen Jubel aus, der die Mauern erzittern ließ.",
                 "negative": "Die Menge klatschte höflich, und dann wurde es wieder still."},
                {"positive": "Das Feuer fraß sich brüllend durch das trockene Holz.",
                 "negative": "Das Feuer brannte ruhig im trockenen Holz."},
                {"positive": "Er packte das Ruder, und das Boot schoss durch die Stromschnellen.",
                 "negative": "Er hielt das Ruder, und das Boot trieb über den stillen See."},
                {"positive": "Die Orgel dröhnte mit allen Registern, dass die Kirche bebte.",
                 "negative": "Die Orgel spielte leise mit einem Register, und die Kirche blieb still."},
                {"positive": "Mit einem Ruck riss das Pferd den Wagen aus dem Schlamm.",
                 "negative": "Mit etwas Mühe zog das Pferd den Wagen über den Weg."},
                {"positive": "Die Welle traf das Schiff mit voller Wucht und warf es auf die Seite.",
                 "negative": "Die Welle hob das Schiff sanft an und ließ es wieder sinken."},
            ],
            "en": [
                {"positive": "The river tore the bridge away and thundered down into the valley.",
                 "negative": "The river flowed under the bridge and on into the valley."},
                {"positive": "With a mighty blow the smith shattered the glowing iron.",
                 "negative": "With a light tap the smith bent the warm iron."},
                {"positive": "The storm whipped the waves sky-high against the cliffs.",
                 "negative": "The wind pushed the waves gently against the beach."},
                {"positive": "She threw her weight against the gate and wrenched it open with all her strength.",
                 "negative": "She leaned on the gate and pushed it slowly open."},
                {"positive": "The speaker struck the lectern with his fist, and his voice filled the whole square.",
                 "negative": "The speaker rested his hand on the lectern, and his voice reached the front row."},
                {"positive": "The locomotive pounded and snorted its way up the mountain.",
                 "negative": "The locomotive rolled quietly up the mountain."},
                {"positive": "The sprinter exploded out of the blocks and left everyone behind.",
                 "negative": "The sprinter left the blocks and ran along with the others."},
                {"positive": "A thunderclap split the night and made the windows shake.",
                 "negative": "A low rumble came from far away and faded into the night."},
                {"positive": "The bear rose to its full height and roared.",
                 "negative": "The bear sat down in the grass and yawned."},
                {"positive": "With iron resolve she drove the project forward against all resistance.",
                 "negative": "With some patience she brought the project to an end bit by bit."},
                {"positive": "The crowd broke into a cheer that made the walls tremble.",
                 "negative": "The crowd clapped politely, and then it was quiet again."},
                {"positive": "The fire roared its way through the dry wood.",
                 "negative": "The fire burned quietly in the dry wood."},
                {"positive": "He seized the oar, and the boat shot through the rapids.",
                 "negative": "He held the oar, and the boat drifted across the still lake."},
                {"positive": "The organ thundered with every stop pulled out until the church shook.",
                 "negative": "The organ played softly on a single stop, and the church stayed quiet."},
                {"positive": "With one jerk the horse tore the cart out of the mud.",
                 "negative": "With some effort the horse pulled the cart along the path."},
                {"positive": "The wave struck the ship with full force and threw it on its side.",
                 "negative": "The wave lifted the ship gently and let it sink back down."},
            ],
        },
    },
    {
        "id": "profundity",
        "words": {"de": "Tiefe", "en": "Profundity"},
        "contrast_pairs": {
            "de": [
                {"positive": "Sie goss die Pflanzen und dachte daran, dass alles, was wächst, auch loslassen muss.",
                 "negative": "Sie goss die Pflanzen und dachte daran, was sie heute kochen wollte."},
                {"positive": "Beim Blick in die Sterne begriff er, dass ihr Licht von Welten kam, die es vielleicht nicht mehr gab.",
                 "negative": "Beim Blick in die Sterne merkte er, dass es draußen kalt geworden war."},
                {"positive": "Der alte Fischer sagte, das Meer nehme nichts, was es nicht vorher geschenkt habe.",
                 "negative": "Der alte Fischer sagte, das Meer sei heute ruhig und die Fische bissen gut."},
                {"positive": "Beim Aufräumen des Kinderzimmers verstand sie, dass man das Großwerden erst im Rückblick sieht.",
                 "negative": "Beim Aufräumen des Kinderzimmers fand sie, dass man die Regale neu streichen sollte."},
                {"positive": "Das Kind fragte, wohin die Zeit geht, wenn sie vorbei ist, und niemand wusste eine Antwort.",
                 "negative": "Das Kind fragte, wie spät es ist, und die Mutter sah auf die Uhr."},
                {"positive": "Er erkannte, dass jeder Fluss, den man überquert, einen selbst verändert.",
                 "negative": "Er erkannte, dass der Fluss, den man überquert, heute Hochwasser führte."},
                {"positive": "Der Großvater sagte, man fürchte nicht das Ende, sondern ein ungelebtes Leben.",
                 "negative": "Der Großvater sagte, man müsse die Heizung vor dem Winter entlüften."},
                {"positive": "Jede Antwort, schrieb sie, ist nur eine Frage, die sich ausgeruht hat.",
                 "negative": "Jede Antwort, schrieb sie, muss bis Freitag abgegeben werden."},
                {"positive": "In der Stille des Waldes spürte er, wie klein und zugleich wie verbunden mit allem er war.",
                 "negative": "In der Stille des Waldes spürte er, dass seine Schuhe nass geworden waren."},
                {"positive": "Sie begriff, dass Vergeben nicht dem anderen gilt, sondern einen selbst befreit.",
                 "negative": "Sie begriff, dass der Bus nicht mehr fuhr und sie laufen musste."},
                {"positive": "Der Lehrer sagte, Wissen beginne dort, wo man zugibt, nichts zu wissen.",
                 "negative": "Der Lehrer sagte, die Prüfung beginne um acht Uhr im großen Saal."},
                {"positive": "Als das Haus verkauft war, merkte er, dass ein Zuhause nie aus Mauern bestanden hatte.",
                 "negative": "Als das Haus verkauft war, merkte er, dass er den Keller noch leeren musste."},
                {"positive": "Die Musik endete, und in der Stille danach lag mehr als in jedem Ton.",
                 "negative": "Die Musik endete, und in der Pause danach gingen die Leute zur Garderobe."},
                {"positive": "Sie fragte sich, ob wir die Welt sehen, wie sie ist, oder wie wir sind.",
                 "negative": "Sie fragte sich, ob wir die Fahrkarten schon gekauft hatten oder nicht."},
                {"positive": "Vor der uralten Eiche verstand er, dass Geduld eine Art ist, die Welt zu lieben.",
                 "negative": "Vor der uralten Eiche überlegte er, ob man hier Fotos machen durfte."},
                {"positive": "Sie las den Satz noch einmal und spürte, dass er mehr über sie wusste als sie selbst.",
                 "negative": "Sie las den Satz noch einmal und merkte, dass ein Komma fehlte."},
            ],
            "en": [
                {"positive": "She watered the plants and thought that everything that grows must also learn to let go.",
                 "negative": "She watered the plants and thought about what she wanted to cook today."},
                {"positive": "Looking at the stars, he understood that their light came from worlds that might no longer exist.",
                 "negative": "Looking at the stars, he noticed that it had grown cold outside."},
                {"positive": "The old fisherman said the sea takes nothing it has not first given.",
                 "negative": "The old fisherman said the sea was calm today and the fish were biting."},
                {"positive": "Tidying the children's room, she understood that growing up can only be seen looking back.",
                 "negative": "Tidying the children's room, she decided that the shelves needed a new coat of paint."},
                {"positive": "The child asked where time goes when it is over, and nobody had an answer.",
                 "negative": "The child asked what time it was, and the mother looked at the clock."},
                {"positive": "He realised that every river you cross changes you.",
                 "negative": "He realised that the river you cross was in flood today."},
                {"positive": "Grandfather said that one should fear not the end but an unlived life.",
                 "negative": "Grandfather said that one should bleed the radiators before winter."},
                {"positive": "Every answer, she wrote, is only a question that has come to rest.",
                 "negative": "Every answer, she wrote, has to be handed in by Friday."},
                {"positive": "In the silence of the forest he felt how small he was, and at the same time how bound to everything.",
                 "negative": "In the silence of the forest he felt that his shoes had got wet."},
                {"positive": "She understood that forgiving is not for the other person but sets oneself free.",
                 "negative": "She understood that the bus had stopped running and she would have to walk."},
                {"positive": "The teacher said that knowledge begins where one admits to knowing nothing.",
                 "negative": "The teacher said that the exam would begin at eight in the main hall."},
                {"positive": "When the house was sold, he saw that a home had never been made of walls.",
                 "negative": "When the house was sold, he saw that he still had to clear the cellar."},
                {"positive": "The music ended, and the silence after it held more than any note.",
                 "negative": "The music ended, and in the interval people went to the cloakroom."},
                {"positive": "She wondered whether we see the world as it is or as we are.",
                 "negative": "She wondered whether we had already bought the tickets or not."},
                {"positive": "Before the ancient oak he understood that patience is a way of loving the world.",
                 "negative": "Before the ancient oak he wondered whether one was allowed to take photographs."},
                {"positive": "She read the sentence again and felt that it knew more about her than she did.",
                 "negative": "She read the sentence again and noticed that a comma was missing."},
            ],
        },
    },
    {
        "id": "passion",
        "words": {"de": "Leidenschaft", "en": "Passion"},
        "contrast_pairs": {
            "de": [
                {"positive": "Er spielte die Geige, als hinge sein ganzes Leben an jedem Ton.",
                 "negative": "Er spielte die Geige, wie er es jeden Nachmittag eine Stunde lang tat."},
                {"positive": "Sie schrieb ihm jeden Tag einen Brief voller Sehnsucht, die sie kaum fassen konnte.",
                 "negative": "Sie schrieb ihm jede Woche einen Brief mit Neuigkeiten aus dem Dorf."},
                {"positive": "Mit glühenden Augen sprach sie von den Sternen, als wären sie ihr Zuhause.",
                 "negative": "Mit ruhiger Stimme sprach sie von den Sternen, wie es im Lehrbuch stand."},
                {"positive": "Er wäre für sie durchs Meer geschwommen, hätte sie ihn nur einmal angesehen.",
                 "negative": "Er hätte für sie den Einkauf erledigt, hätte sie ihn darum gebeten."},
                {"positive": "Der Maler arbeitete die ganze Nacht, besessen von dem Blau, das er im Traum gesehen hatte.",
                 "negative": "Der Maler arbeitete bis zum Abend und strich die Wand im Flur blau."},
                {"positive": "Ihr Herz schlug wild, als sie seinen Schritt auf der Treppe hörte.",
                 "negative": "Ihr Herz schlug ruhig, als sie den Schritt des Nachbarn auf der Treppe hörte."},
                {"positive": "Die Tänzerin warf sich mit ganzer Seele in die Musik.",
                 "negative": "Die Tänzerin bewegte sich genau nach den Schritten der Übung."},
                {"positive": "Mit brennendem Herzen kämpfte er für den Wald, den er liebte.",
                 "negative": "Am Wochenende kümmerte er sich um den Wald, der seiner Familie gehörte."},
                {"positive": "Sie las das Gedicht wieder und wieder, und jedes Wort brannte in ihr.",
                 "negative": "Sie las das Gedicht einmal durch und legte das Buch dann weg."},
                {"positive": "Seit dem Sommer am Meer dachte er an nichts anderes mehr als an sie.",
                 "negative": "Seit dem Sommer am Meer dachte er manchmal an den Urlaub zurück."},
                {"positive": "Der Koch rührte die Soße mit einer Hingabe, als wiegte er ein Kind.",
                 "negative": "Der Koch rührte die Soße, wie es im Rezept stand."},
                {"positive": "Sie sang, und ihre Stimme trug alles, was sie je geliebt und verloren hatte.",
                 "negative": "Sie sang, und ihre Stimme traf die Töne, wie der Chorleiter es wollte."},
                {"positive": "Er wartete die ganze Nacht im Regen unter ihrem Fenster, nur um sie einmal zu sehen.",
                 "negative": "Er wartete eine Viertelstunde an der Haltestelle unter ihrem Fenster auf den Bus."},
                {"positive": "Mit ganzer Inbrunst verteidigte sie die Idee, an die sonst niemand glaubte.",
                 "negative": "Mit sachlichen Worten erklärte sie die Idee, die im Plan stand."},
                {"positive": "Als sie sich nach Jahren wiedersahen, hielten sie einander lange fest, ohne ein Wort.",
                 "negative": "Als sie sich nach Jahren wiedersahen, gaben sie sich kurz die Hand und sprachen übers Wetter."},
                {"positive": "Über dem Rätsel, das ihn nicht mehr losließ, vergaß der junge Forscher Essen und Schlaf.",
                 "negative": "Nach der Mittagspause arbeitete der junge Forscher wie geplant an seinem Bericht weiter."},
            ],
            "en": [
                {"positive": "He played the violin as if his whole life hung on every note.",
                 "negative": "He played the violin for an hour, as he did every afternoon."},
                {"positive": "Every day she wrote him a letter full of a longing she could hardly contain.",
                 "negative": "Every week she wrote him a letter with news from the village."},
                {"positive": "With shining eyes she spoke of the stars as if they were her home.",
                 "negative": "In a calm voice she spoke of the stars as the textbook described them."},
                {"positive": "He would have swum across the sea for her, if she had looked at him only once.",
                 "negative": "He would have done the shopping for her, if she had asked him to."},
                {"positive": "The painter worked all night, possessed by the blue he had seen in a dream.",
                 "negative": "The painter worked until evening and painted the hallway wall blue."},
                {"positive": "Her heart pounded wildly when she heard his step on the stairs.",
                 "negative": "Her heart beat calmly when she heard the neighbour's step on the stairs."},
                {"positive": "The dancer threw her whole soul into the music.",
                 "negative": "The dancer moved exactly to the steps of the exercise."},
                {"positive": "With a burning heart he fought for the forest he loved.",
                 "negative": "At weekends he looked after the forest that belonged to his family."},
                {"positive": "She read the poem again and again, and every word burned inside her.",
                 "negative": "She read the poem through once and then put the book away."},
                {"positive": "Since that summer by the sea he had thought of nothing but her.",
                 "negative": "Since that summer by the sea he had sometimes thought back to the holiday."},
                {"positive": "The cook stirred the sauce with such devotion, as if he were rocking a child.",
                 "negative": "The cook stirred the sauce as the recipe said."},
                {"positive": "She sang, and her voice carried everything she had ever loved and lost.",
                 "negative": "She sang, and her voice hit the notes the way the choirmaster wanted."},
                {"positive": "He waited all night in the rain beneath her window just to see her once.",
                 "negative": "He waited a quarter of an hour at the stop beneath her window for the bus."},
                {"positive": "With all her fervour she defended the idea that nobody else believed in.",
                 "negative": "In plain words she explained the idea that was in the plan."},
                {"positive": "When they met again after years, they held each other for a long time without a word.",
                 "negative": "When they met again after years, they shook hands briefly and talked about the weather."},
                {"positive": "Caught by the riddle that would not let him go, the young researcher forgot food and sleep.",
                 "negative": "After the lunch break the young researcher went on with his report as planned."},
            ],
        },
    },
]


def dahl_stop(stop_id):
    """The stop of this id, or None."""
    return next((s for s in DAHL_STOPS if s["id"] == stop_id), None)


def dahl_stop_axis(stop_id, language):
    """The word and the pairs of a stop in the page's language (an unknown
    one is English), as the node takes an axis; None for an unknown stop."""
    stop = dahl_stop(stop_id)
    if stop is None:
        return None
    lang = language if language in stop["words"] else "en"
    return {"word": stop["words"][lang],
            "contrast_pairs": [dict(p) for p in stop["contrast_pairs"][lang]]}


# The rows of buttons the operator presses before the machine writes, as Dahl
# names them, each button with the words that reach the model in the
# instruction (dahl_prompt). Dahl's erotic, racy and racial-problem buttons
# are left out. The characters and the chapters are counts. Drafts: the
# wording is not decided yet.
DAHL_ROWS = {
    "primary": {
        "historical": {"de": "historischen", "en": "historical"},
        "satirical": {"de": "satirischen", "en": "satirical"},
        "philosophical": {"de": "philosophischen", "en": "philosophical"},
        "political": {"de": "politischen", "en": "political"},
        "romantic": {"de": "romantischen", "en": "romantic"},
        "humorous": {"de": "humorvollen", "en": "humorous"},
        "straight": {"de": "geradlinigen", "en": "straight"},
    },
    "theme": {
        "army_life": {"de": "das Soldatenleben", "en": "army life"},
        "pioneer_days": {"de": "die Pioniertage", "en": "pioneer days"},
        "civil_war": {"de": "einen Bürgerkrieg", "en": "a civil war"},
        "world_war": {"de": "einen Weltkrieg", "en": "a world war"},
        "wild_west": {"de": "den Wilden Westen", "en": "the Wild West"},
        "country_life": {"de": "das Landleben", "en": "country life"},
        "childhood_memories": {"de": "Kindheitserinnerungen", "en": "childhood memories"},
        "seafaring": {"de": "die Seefahrt", "en": "seafaring"},
        "sea_bottom": {"de": "den Meeresgrund", "en": "the sea bottom"},
    },
    "style": {
        "classical": {"de": "im klassischen Stil", "en": "in a classical style"},
        "whimsical": {"de": "im verspielten Stil", "en": "in a whimsical style"},
        "hemingway": {"de": "im Stil Hemingways", "en": "in the style of Hemingway"},
        "faulkner": {"de": "im Stil Faulkners", "en": "in the style of Faulkner"},
        "joyce": {"de": "im Stil von Joyce", "en": "in the style of Joyce"},
        "feminine": {"de": "im femininen Stil", "en": "in a feminine style"},
    },
}
DAHL_CHARACTERS = {
    "men": {"de": ("Mann", "Männer"), "en": ("man", "men")},
    "women": {"de": ("Frau", "Frauen"), "en": ("woman", "women")},
    "children": {"de": ("Kind", "Kinder"), "en": ("child", "children")},
}
DAHL_MAX_CHARACTERS = 12
# Dahl's machine wrote a novel of fifteen chapters in about fifteen minutes.
DAHL_MAX_CHAPTERS = 15

_DAHL_SENTENCES = {
    "de": {
        "novel": "Schreibe einen {primary} Roman über {theme}, {style}.",
        "characters": "Darin kommen {list} vor.",
        "and": "und",
        "chapters": ("Er hat ein Kapitel, und es beginnt mit einer eigenen Zeile „Kapitel 1“.",
                     "Er hat {n} Kapitel, und jedes beginnt mit einer eigenen Zeile „Kapitel“ "
                     "und seiner Nummer."),
        "obscure": "Verwende im Text mindestens ein langes, obskures Wort.",
        "chapter_word": "Kapitel",
    },
    "en": {
        "novel": "Write a {primary} novel about {theme}, {style}.",
        "characters": "Its characters are {list}.",
        "and": "and",
        "chapters": ("It has one chapter, and it begins with a line of its own, \"Chapter 1\".",
                     "It has {n} chapters, and each begins with a line of its own, \"Chapter\" "
                     "and its number."),
        "obscure": "Use at least one long, obscure word in the text.",
        "chapter_word": "Chapter",
    },
}


def _count(value, low, high, name):
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        raise ValueError(f"{name}: a whole number from {low} to {high}")
    return value


def dahl_prompt(preselection, language):
    """The prompt of a run of the machine, from the buttons pressed before
    it: {primary, theme, style, characters: {men, women, children},
    chapters, obscure_word}. In the page's language; an unknown one is
    English. ValueError names what cannot be read: a button that is not in
    its row, a count out of range, a key the machine does not have."""
    if not isinstance(preselection, dict):
        raise ValueError("preselection has to be an object")
    known = set(DAHL_ROWS) | {"characters", "chapters", "obscure_word"}
    unknown = set(preselection) - known
    if unknown:
        raise ValueError(f"preselection: no row {sorted(unknown)[0]!r}")
    lang = language if language in _DAHL_SENTENCES else "en"
    words = _DAHL_SENTENCES[lang]
    picked = {}
    for row, buttons in DAHL_ROWS.items():
        button = preselection.get(row)
        if button not in buttons:
            raise ValueError(f"preselection: {row} is one of {', '.join(buttons)}")
        picked[row] = buttons[button][lang]
    parts = [words["novel"].format(**picked)]
    characters = preselection.get("characters") or {}
    if not isinstance(characters, dict) or set(characters) - set(DAHL_CHARACTERS):
        raise ValueError(f"preselection: characters holds {', '.join(DAHL_CHARACTERS)}")
    named = []
    for key, forms in DAHL_CHARACTERS.items():
        n = _count(characters.get(key, 0), 0, DAHL_MAX_CHARACTERS, f"characters.{key}")
        if n:
            named.append(f"{n} {forms[lang][0] if n == 1 else forms[lang][1]}")
    if named:
        listed = named[0] if len(named) == 1 else \
            ", ".join(named[:-1]) + f" {words['and']} " + named[-1]
        parts.append(words["characters"].format(list=listed))
    n = _count(preselection.get("chapters", 1), 1, DAHL_MAX_CHAPTERS, "chapters")
    parts.append(words["chapters"][0] if n == 1 else words["chapters"][1].format(n=n))
    obscure = preselection.get("obscure_word", False)
    if not isinstance(obscure, bool):
        raise ValueError("preselection: obscure_word is true or false")
    if obscure:
        parts.append(words["obscure"])
    return " ".join(parts)


def dahl_surface(language):
    """What the machine offers its page, in the page's language (an unknown
    one is English): the stops {id, word} (the word is what reaches the
    model), the button ids of every preselection row, the kinds of
    characters, the ceilings of characters and chapters, and the word a
    chapter line begins with, as the prompt asks for it (dahl_prompt)."""
    lang = language if language in _DAHL_SENTENCES else "en"
    return {
        "stops": [{"id": s["id"], "word": s["words"].get(lang, s["words"]["en"])}
                  for s in DAHL_STOPS],
        "rows": {row: list(buttons) for row, buttons in DAHL_ROWS.items()},
        "characters": list(DAHL_CHARACTERS),
        "max_characters": DAHL_MAX_CHARACTERS,
        "max_chapters": DAHL_MAX_CHAPTERS,
        "chapter_word": _DAHL_SENTENCES[lang]["chapter_word"],
    }
