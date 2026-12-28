# 03 Challenge — `/challenge`

Used 2026-11-02, 20:06–20:14 CET, UI language English, not signed in. Headless browser on the dev machine; speech generated but not heard (see v1.0/00_README.md).

Revised 2026-11-21 against the surface of that day (V 1.1) and 2026-11-23 from the verified teacher handbook against `develop` commit `1c1dba91` (V 1.2). Consolidated 2026-11-28 against the approved teacher handbook and `develop` (V 1.3; changes: VERSIONSBERICHT_V1.3.md).

## 1. What I did

1. Opened `/challenge`. [2026-11-23: signing in is required; without a sign-in the browser redirects to the login page.] Minimal dark workspace with Help mask (top right), Favorites bar (bottom), and an open frameless writing line in the middle marked only by a blinking orange cursor. No sidebar, no file upload, no mode buttons; [2026-12-19: the Surface settings gear is present at the bottom from page load, while "New dialog" inside it appears once a conversation exists (`v-if="personaChat.hasConversation"`).] On arrival the Help panel opens automatically with the page's own text: "If we want to be creative, or to get something right, we need imagination, because without an idea nothing happens. But working artistically means working further on our own idea and developing it. An AI must not take our imagination away, but it can help us develop our ideas further. This page puts up resistance to your ideas. It challenges you to understand your own ideas better, and it can also support you in that. -- But you have to convince it - that is not easy!" and "Two things can be learned here: to put an idea into words, sharpen it and give reasons for what you want to achieve and why, and to see how a chatbot reacts if it is not told to be pleasing and charming."
2. Typed "AI images are art." and pressed Enter. The reply streamed paragraph by paragraph (up to three sentences per paragraph, `PARAGRAPH_MAX = 3`), synced to speech when the header voice switch is on (or stepped in reading cadence when voice is off), leaving only the final paragraph standing on screen when finished while retaining the full conversation in the background store.
3. Answered with a concrete observation ("One of the harbour pictures we made in Flow today: the film looked boiled, magenta and teal, and I kept looking at the blistered edges rather than the harbour."). The model picked up the exact observation, referenced Bill Morrison's *Decasia*, reversed the hierarchy between damage and harbour, and triggered a video generation without being prompted.
4. A floating media element appeared (`Wan 2.2 T2V 14B Fast`, live percentage and progressive preview), yielding a 10-second video matching the spoken reasoning.
5. [2026-11-23: `[PROMPT: ...]` markers mentioned in the system prompt are parsed and stripped from spoken prose and are not rendered as visible UI chips. By contrast, the generated media element uses the platform's standard `FlowCard` / `MediaCardFront` / `MediaCardBack` / `MediaFullscreen`: clicking a finished image opens fullscreen with the back side beside it, and long-pressing flips any element on the surface, displaying the model's exact prompt, model name, AI marking and timestamp together with Keep and Share with course (for image, video, audio, music and 3D), Download, Print and Image Analysis.]
6. Dragged the media element across the workspace by its header and resized it from its corner.

Runs: 2 chat turns, 1 unsolicited media generation started by the chatbot, ~10 speech syntheses.

## 2. What the controls did

- Writing line: open line with blinking orange cursor; direct typing without clicking (unless fullscreen is open); Enter sends.
- Paragraph-by-paragraph voice/text display: synced to speech when the header voice switch is on; stepped in reading cadence (`PARAGRAPH_MAX = 3`) when voice is off. Only the last paragraph stays visible at the end of each turn, while the full dialogue stays in session memory so earlier turns remain in context and the model can be asked to summarise them.
- Speaker icon under the standing reply (visible when speech is enabled): "Stop" while speaking, "Play voice" / "Tap to hear" afterwards (with an English fallback notice for languages without a dedicated local voice).
- Floating media element (`FlowCard`): appears whenever the model triggers generation of an image, video, sound, music or 3D object; shows model name, progress percentage and preview; draggable by its bar, resizable at the corner, removable via `×`. Clicking opens fullscreen with the back side beside it; long-pressing flips the element directly on the surface. Back side shows the generated prompt, model, AI marking, timestamp and actions: Keep and Share with course (image, video, audio, music, 3D), Download, Print and Image Analysis (images). The platform also passes the most recently generated image to the model in subsequent turns, and lists the images on the surface, from which the model can generate a new one with Flux 3 Multi.
- Surface settings gear (bottom, present from page load): shows the configured model and, once a conversation exists, offers "New dialog", which saves the previous dialogue in the session, clears the conversation and removes floating media elements immediately (no confirmation modal).
- Help mask (top right; on Challenge, the platform does not persist the Help dialogue across reloads, and Help directs creative claims or prompts entered in Help back to the central cursor line in two to three sentences) and Favorites bar (bottom, "Mine" / "All").

## 3. What came out

- Genuine pedagogical resistance: the model refuses to generate on command on the first turn, challenges vague claims, asks for concrete observations and references art/film/music history when engaging deeply.
- When convinced, it chooses both medium and model itself and explains in one sentence why the moment was worth materializing; both the spoken reasoning and the prompt on the card's back can be examined side by side.
- Because only the last paragraph stays visible on screen, earlier arguments exist only in the moment of listening/reading (or on explicit request to the model to summarise the conversation so far).

## 4. How long it took

Not measurable in the original 2026-11-02 run due to a shared ComfyUI replay queue.

## 5. Where a newcomer stumbles

- No visible chat transcript: only the last paragraph remains visible after each turn (both with voice on and with voice off in reading cadence), so participants take notes or ask the model to summarise the thread.
- Generating on command fails by design on the first turn until a concrete artistic observation or reason is articulated.
- Unsolicited media (especially video) can take longer than expected; the element shows progress and can be moved or closed with `×`.
- Multiple voices in one room require headphones, plenary projection or turning off the header voice switch.

## 6. What the help text should tell a user

The Help panel already states the core pedagogical principle (resistance to ideas, sharpening and justifying an artistic intention, encountering a non-sycophantic chatbot). It should add practical handling: type a claim directly into the blinking orange cursor line and press Enter; answers appear paragraph by paragraph (with speech synced when the header voice switch is on) and only the last paragraph remains on screen, so note key arguments or ask the model to recap; the chatbot decides on its own whether to refuse or materialize an image, sound, video or 3D object; click or long-press any generated element to view its back with the prompt, model, AI marking, Keep, Share with course, Download, Print and Image Analysis (images); kept items can be dragged from the Favorites bar onto Flow or Together; use the gear at the bottom for "New dialog".

## 7. Use possibilities, action-oriented

- Submit a pointed claim about art or AI and defend it across two to three turns against counter-questions, noting which exact words the chatbot picks up.
- Describe an observed detail from a work of one's own; if the chatbot materializes a response, flip the card to read its prompt, compare it with the original, or keep a generated image in Favorites and drag it onto Flow to rework it against the grain.
- Ask the chatbot midway through to summarise the conversation so far and compare its summary against the group's own notes.
- Discuss why a deliberate refusal to generate can clarify when a work is better made without AI.

## 8. Teaching scenarios

**S1 — Claim and counter** (formal, ethics, language or art, 45–60 min). Pairs write one pointed claim about art, design or generative AI on paper, enter it in Challenge, listen closely and note the counter-question and any cultural references directly on paper. They answer with a concrete example from their own observation or earlier work on the platform and record how the chatbot responds (sharpening, objecting or materializing). Pairs then swap notes and mark which counter-questions deepened the argument and which stayed evasive. By comparing their initial statement with its revised version, pairs trace where reasoned counter-questions pointed to unstated assumptions in the opening claim. Sequence: 10 min draft claim; 15 min two to three turns with live note-taking; 15 min swap and review notes; 15 min plenary on argumentation and the chatbot's resistance. Subject link: argumentation, sharpening position and counter-position, grounding claims in concrete observation. Uncertainty: room acoustics require headphones, sequential plenary turns or muted header voice switch.

**S2 — When the chatbot answers with a picture or video** (non-formal or formal, art workshop or art class, 90 min–3 h). Participants bring a work of their own (drawing, photograph or Flow result) and describe the exact detail that held their attention. Whenever the chatbot materializes a response, participants drag the element beside the workspace, click or flip it to read the model's prompt on the back, and compare original, intention and model output side by side. If the chatbot triggers no media sample and persists with counter-questions or a refusal, participants treat those objections themselves as the critical test of their draft. Side by side, they weigh what was reversed, whether an unrequested output belongs in their own series, and when a refusal is the stronger cue to continue without AI. Selected media can be kept via the star icon on the card back (and optionally shared with the course) and dragged from the bottom Favorites bar onto the Flow workspace for deliberate reworking. Sequence: 20 min intro and work selection; 45 min dialogues and back-side inspection; 25 min side-by-side wall or screen review on authorship and decision-making (in a three-hour workshop format, plus 60 to 90 minutes of their own artistic elaboration in Flow or in the studio). Subject link: authorship, reception aesthetics, deliberate choices for or against AI in creative work.

**S3 — Studio critique between live notes and model recap** (formal, art, media studies or language teaching, 90 min). Groups of three work with headphones or muted speech output on a design draft of their own (such as a paper sketch, spatial concept or studio statement) using distributed roles without room audio recording: one person presents and defends the project across four turns in Challenge, a second notes key counter-questions and turning points briefly as keywords and marginal sketches on paper, and a third observes where the draft gains precision or where the chatbot falls back on generic questioning. Because the surface leaves only the final paragraph on screen after each turn, groups ask the chatbot on turn five for a summary of the conversation so far and place that recap beside their own handwritten notes. Comparing both records, each group clarifies which objections warrant a revised second draft on paper (or subsequently in Flow) and which nuances or contested points disappeared in an ephemeral interface without scrollback and in the model's condensed recap. Sequence: 15 min review own draft and assign roles; 25 min four-turn critique with paper notes plus recap request; 20 min compare handwritten log against model summary; 30 min revise the draft on paper or in Flow and share decisions in plenary. Subject link: studio critique, live note-taking vs. automated summary, interface design without scrollback.

## 9. AI-Lit mapping (built from S1–S3)

**(a) Direct correspondence**

- Engage 7 Intermediate — "Learners identify when AI use may have unintended impacts or implications that are different from a user’s immediate goals." S2: the chatbot generates an unrequested piece (or refuses) and participants examine what was reversed; S3: because the surface retains only the last paragraph, groups compare their handwritten live notes against the chatbot's turn-five summary and examine how ephemeral display and automated condensation alter an argument.
- Create 1 Basic — "Learners explore how different AI tools can expand their thinking or spark new ideas." S1 and S2: by pushing back with counter-questions, art-historical references and unexpected media counter-examples instead of flattering agreement, Challenge prompts learners to rethink and sharpen their original idea.
- Create 1 Intermediate — "Learners compare AI-generated suggestions to their own ideas during a brainstorming process." S2: participants set the chatbot's materialized piece and its back-side prompt directly against their own work and intention.

**(b) Correspondence with documented modification**

- Shape 1 Intermediate — "Learners describe the purpose, intended users and basic constraints of a specific AI tool." Modification: the purpose and surface rules (resistance to ideas, last paragraph only, autonomous generation or refusal) stand in the header-anchored Quick Guide panel, while their performative effect on an argument is experienced directly through use (S3). Ex negativo, encountering a non-sycophantic dialogue makes the hidden default politeness of commercial chatbots perceptible (cf. Sharma et al. 2024).
- Create 4 Intermediate — "Learners consider when attribution, permission or avoidance of AI is appropriate for a creative task and apply these choices in their own work." Modification: S2 confronts learners with both unrequested generations (deciding whether to adopt, rework in Flow or reject them, using back-side prompt/AI marking for attribution) and deliberate refusals (deciding to make the work without AI).

**Beyond the framework**: Challenge turns the resistance of a non-sycophantic chatbot into a direct aesthetic experience, shifting participants from triggering pleasing outputs to defending and sharpening their own artistic reasons under counter-pressure (cf. Sharma et al., 2024).

**Non-fits**: Engage 1, 2, 3, 4, 5, 6, Manage 1–4, Shape 2–4, Create 2, 3 — no datasets, bias measurements, multi-step workflow decomposition or fact-checking against external sources in these scenarios. (Engage 4 is not covered by Challenge or by reports 05–33.)
