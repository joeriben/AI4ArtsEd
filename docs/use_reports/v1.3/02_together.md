# 02 Together — `/together`

Used 2026-11-02, 19:50–20:06 CET, UI language English, not signed in. Headless browser on the dev machine: the audio could not be heard, only its generation and playback state observed (see v1.0/00_README.md).

Revised 2026-11-21 against the surface of that day (V 1.1) and 2026-11-23 from the verified teacher handbook against `develop` commit `a5deff4f` (V 1.2). Consolidated 2026-11-28 against the approved teacher handbook, updated 2026-11-29 for arrow note labels, and updated 2026-12-03 for the three-column table architecture (`Own shelf`, open center column, `Agent shelf · History`) and discarded-reading filtering (V 1.3; changes: VERSIONSBERICHT_V1.3.md).

## 1. What I did

1. Opened `/together` (signed in). The workspace opened as a three-column stage: foldable "Own shelf" on the left, central column with a quiet `46 px` stage bar (green plus on the left, surface settings gear on the right) above the open writing line, and foldable "Agent shelf · History" on the right alongside the Help mask and bottom Favorites bar.
2. Placed a room setting note via the green plus ("Text") onto the center stage and asked for literature-backed entry points and a five-phase seminar structure for four group tables in front of a shared pinboard. Together answered in the two-column dialogue zone ("Own contribution" on the left, "Together" on the right), placed the complete five-phase plan card directly in view on the upper CSS-Grid stage without scrolling or zooming, and filed the two referenced essays immediately into the right "Agent shelf · History" under *Literature & scenarios* while hiding discarded background readings.
3. Clicked the first essay entry (*Colombo, Niederer & De Gaetano, 2023*) in "Agent shelf · History" to read its inline excerpt, then clicked `←` to transfer it into the left "Own shelf" as a compact rotatable `FlowCard` whose back face (450 ms hold) displayed the excerpt and full citation.
4. Sent a follow-up question asking how open visual findings at the pinboard turn into a research question without rigid timing. Together filed the unkept Turn-1 plan card into the right "Agent shelf · History" under *Plans* (`#1`), kept the user's own room note on the center stage, added the newly referenced Turn-2 essay under *Literature & scenarios* (`#2`), and answered below in four clear sentences.
5. Dragged the `#1` essay entry from "Agent shelf · History" across the column gap onto the center stage via the floating preview card: it opened as a full stage card and entered `context.recalled_items` on the next turn, whereas closing (`×`) it returned it to its `#1` slot in "Agent shelf · History".
6. Pressed "Copy plan" on the plan card to copy the plain-text sequence to the clipboard, and tested "Reply → Note" under the reply, which filed the reply as a rotatable memo card into "Own shelf".

Runs: 3 chat turns, 1 upload, 2 image looks (server-side), ~8 speech syntheses.

## 2. What the controls did

- Three-column stage (`resona.vue`, 2026-12-04): left foldable "Own shelf" (`ColumnFold.vue`), center column split into a viewport-bound CSS-Grid stage (`.stage-shell` / `.stage-deck`, `height: auto` per card, collapsing to a quiet `46 px` bar when empty, without offscreen world coordinates or zoom buttons) and a lower frameless two-column dialogue zone (`ResonaVoice.vue` with `flow`), and right foldable "Agent shelf · History" (`ColumnFold.vue`). Every item stands in exactly one zone at any moment (`user` | `center` | `agent`).
- Two-column dialogue zone and header voice switch ("Turn the voice off" / "Let this platform speak"): displays "Own contribution" with a vertical amber accent bar on the left and "Together" (`68-74ch` reading measure) on the right above a full-width open writing line. Sentences build strictly one after another in sync with speech (`splitForSpeech` in `useSpeech.ts` closes sentences cleanly after two-letter German verb particles such as "ab.", "an.", "um.", "zu."); when speech is off, muted or finished, the active impulse stands complete until the next message replaces it. Clicking "Reply → Note" files the reply directly into "Own shelf" as a rotatable memo card; clicking the speaker icon stops or replays the turn.
- Open writing line: full-width frameless line with blinking amber cursor (`useDirectWriting.ts`); Enter sends; direct typing works anywhere on the page when no fullscreen overlay or note textarea is focused.
- Direct literature filing, primary stage artifacts and Teleport drag: unreferenced exploratory readings (`read_knowledge`, `read_scenario`, `read_webpage`) are filtered out in `resona_entities.py` (`select_shown_readings`, deduplicated once per work via `doc:{doc_id}`). Referenced literature and scenarios file immediately in the same turn into "Agent shelf · History" under Literature & scenarios (multi-line titles without truncation, inline excerpt expansion on click, `←` keep into "Own shelf"), while primary artifacts (Plan drafts, Workflows, generated Media) appear on `.stage-deck`. Dragging any item floats a `Teleport` preview card across column gaps and opens a dashed drop slot ("Keep in own shelf") at the top of "Own shelf". Closing (`×`) an agent card on `.stage-deck` returns it to its `#turn` slot in "Agent shelf · History"; pulling an item from "Agent shelf · History" onto `.stage-deck` sends it in `context.recalled_items` on the next turn, whereas moving it directly into "Own shelf" stays silent.
- Green plus and surface gear (top bar of `.stage-shell`): the green plus opens a two-way arc (`['upload', 'text']`): "Upload" opens the image file picker to attach a checked thumbnail to the next message; "Text" creates an editable note (`source: 'mine'`) on `.stage-deck` whose text travels in `context.brought_items`. Dragging images, texts or favorites onto `.stage-shell` places them directly as stage cards; all images pass the safety check of the active level.
- Six element types: (1) Plan cards ("Copy plan", "Plan → Note", `←`, `×`, flip-to-back provenance), (2) foldable Memo cards with flip-to-back provenance and timestamp, (3) Entity/evidence cards (`apparatus`, `note`, `document`, `page`, `scenario`) with author/year, title and clean excerpt preview on the front and full passage/scenario + source on the back, (4) generated or brought Media elements (fullscreen + flip-to-back Favorite, Download, Image Analysis), (5) Compositions (`Bild+Klang` / `Video+Klang`), and (6) Apparatus runs (compact Canvas graphs).
- Situation mode (`chat_routes.py`), Surface settings gear (model row + workshop journal pause/resume, "Clear surface", "New dialogue"), Help mask (top right) and Favorites bar (bottom, "Mine" / "All").

## 3. What came out

- Open conceptual or pedagogical questions receive a concise 3-to-5-sentence conceptual impulse without unasked step-by-step lesson recipes; structured plan cards or apparatus runs are laid out when concrete material or planning is requested.
- Picture reading uses a local vision model and stays literal, naming what is present and what is absent.
- Only referenced works (deduplicated per `doc_id`, capped at three per turn) appear on the center table; items pulled back from "Agent shelf · History" onto the center table travel as `recalled_items` on the next turn.
- The workshop journal records work-related decisions, goals and outcomes without personal data and restores both the three-column board state and journal state on revisit.

## 4. How long it took

Not measurable in the original 2026-11-02 run due to a shared ComfyUI replay queue.

## 5. Where a newcomer stumbles

- A vague greeting draws a brief holding question, and open conceptual questions receive conceptual clarity rather than an unasked step-by-step recipe until concrete planning is requested.
- Unkept agent cards leave the center table on the next turn and file into "Agent shelf · History"; keep active cards via `←` or replies via "Reply → Note" in "Own shelf".
- Pulling an item from "Agent shelf · History" onto the center table re-activates it for the next turn, whereas moving it directly into "Own shelf" is a silent personal keep.
- Uploaded or dropped images undergo silent local vision inspection without a percentage bar; switch off header voice output when several groups share one room.
- Confusing "Clear surface" (keeps dialogue and journal) with "New dialogue" (permanently deletes dialogue and journal).

## 6. What the help text should tell a user

The Help panel's own text names the three phases (planning with educators, workshop facilitation, review afterwards) and the two learning goals. Practical handling: Together adapts automatically to planning (educator without active course) vs. workshop mode (inside a course); the stage separates the left "Own shelf" (kept rotatable cards), the center column (viewport-bound stage above for user material and primary drafts, two-column frameless exchange and full-width writing line below) and the right "Agent shelf · History" (referenced literature and scenarios filed immediately with inline excerpt expansion, plus unkept drafts from earlier turns grouped by type); keep worthwhile items via `←`, dragging into the top drop slot, or "Reply → Note"; pull items from "Agent shelf · History" onto the center stage when the next turn should pick them up again, or move them directly to "Own shelf" for quiet personal filing; use "Clear surface" to empty shelves and stage without losing the journal, and "New dialogue" only when starting a fresh project.

## 7. Use possibilities, action-oriented

- Start a workshop by placing room photos or notes onto the center table, review the 1 to 3 shown references or proposed plan card, keep useful ones in "Own shelf" via `←` and let the rest file cleanly into "Agent shelf · History" on the next turn.
- Photograph a drawing of one's own, attach or drag it onto the center table, ask what the machine sees, save the literal reading via "Reply → Note" into "Own shelf" and compare what was seen, missed or invented.
- Pull an earlier literature reference or plan row out of "Agent shelf · History" back onto the center table during a later workshop phase so the model picks up that thread again.
- Request a small comparative apparatus run or a Bild+Klang / Video+Klang coupling directly on the center table during group work.
- Use Together without an active course in teacher training as a planning partner whose proposed sequence is critically revised against pedagogical judgement.

## 8. Teaching scenarios

**S1 — Planning with the companion** (non-formal or formal, media workshop or project morning, 2 h). A group begins without a fixed topic. At a shared screen participants describe what devices, analog materials, interests and time are actually in the room. Together places a structured plan card on the workspace pointing to platform surfaces; the accompanying remark is read aloud while the group reads the plan card step by step, cuts or revises unconvincing steps, and copies the agreed agenda via "Copy plan". After the practical work phase on the chosen surfaces, the group returns to Together, drags two selected favorites onto the workspace and reviews where its actual work diverged from the plan. Comparing the finished work with the initial plan card, the group reconstructs its own decisions, productive detours and discarded steps. Sequence: 15 min enter room situation, read and revise plan together; 85 min practical work on chosen platform surfaces; 20 min return to Together and compare plan against actual outcome. Subject link: project planning, self-organisation, critically reviewing AI proposals. Uncertainty: concrete room material triggers a plan more reliably than a vague greeting; verified in `resona.vue` (`1c1dba91`) on 2026-11-23.

**S2 — What the machine saw** (formal, art, 45–90 min). Pairs draw a real or imagined place on paper, optionally adding a short handwritten word, photograph the drawing on a tablet, upload or drag it onto the workspace and ask what the machine sees. They save the literal vision reading as a memo card via "Reply → Note" and sort its statements into three columns on paper: accurately recognised, missed, and invented (connecting to research on invented image descriptions such as Rohrbach et al. 2018). In a double lesson, pairs draw a targeted second version to test which visual changes alter the machine's reading. Between the drawn atmosphere and the literal inventory of single shapes, pairs observe how closely human seeing remains tied to spatial and embodied understanding. Sequence: 15 min drawing; 10 min photograph, upload and read; 20 min line-by-line comparison against the drawing (plus optional 30 min revision and second run). Subject link: picture description, perception and naming, comparing human and machine readings. Uncertainty: verified image safety check and silent local vision inspection in `resona.vue` (`1c1dba91`) on 2026-11-23.

**S3 — Teacher's planning desk** (formal, teacher training or faculty workshop, 60 min). Educators work in pairs without an active course (consulting/planning mode). They describe their subject, time frame, artistic-pedagogical question and school conditions, copy the proposed plan via "Copy plan", and critique it against their own classroom experience: which transitions hold, which named platform surfaces they have actually tried, and where the plan is too brief or over-ambitious. In plenary, pairs present their own revisions and reasons rather than the machine's original draft. Pairs test the generated outline against their own artistic and didactic judgement and justify every cut or revision for a concrete class or workshop setting. Sequence: 15 min dialogue and copy; 20 min didactic review and revision; 25 min plenary exchange on the limits of AI-assisted lesson planning. Subject link: lesson planning, didactic judgement, reflective preparation (educator professionalisation; intentionally excluded from student AI-Lit expectations below).

## 9. AI-Lit mapping (built from participant scenarios S1–S2; S3 is educator professionalisation)

**(a) Direct correspondence**

- Engage 3 Basic — "Learners understand why AI-generated outputs should be verified and recognise how they can verify the content themselves." S2: pairs check the machine's reading line by line against their own drawing, marking what was seen, missed or invented.
- Manage 3 Intermediate — "Learners break a problem into component parts and consider ways AI might help with specific steps." S1: learners take the session plan's step-by-step decomposition of their workshop, inspect each step and decide which platform surfaces actually help.
- Manage 4 Intermediate — "Learners compare AI outputs to desired results and know when to redirect AI systems or improve outputs themselves." S1: learners compare the proposed plan against what their group actually wants to do, revise or cut steps themselves before starting, and review divergences against saved favorites in the closing round.

**(b) Correspondence with documented modification**

- Manage 1 Basic — "Learners identify a variety of AI systems and the tasks they are designed to support." Modification: the systems identified are the platform's own areas named on the plan card; learners encounter them by carrying out S1 rather than surveying external tools.

**Beyond the framework**: Together puts the social role of an AI system inside a collective artistic-pedagogical group at the centre — deciding when the machine stays silent, which notes deserve to remain on the workspace and how human leadership stays intact (cf. Vartiainen et al. 2025; Rohrbach et al. 2018).

**Non-fits**: Engage 1, 2, 4, 5, 6, 7, Manage 2, Shape 1–4, Create 1–4 — the scenarios focus on collective planning, review and checking literal image readings rather than media production, dataset analysis or internal model mechanics. (Engage 4 is not covered by Together or by reports 05–33 and remains a task for accompanying discussion.)
