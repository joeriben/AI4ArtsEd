# 29 MMAudio — `/latent-lab/mmaudio`

Used 2026-11-03, 00:28–00:54 CET, UI language English, not signed in. Headless browser on the server: I could not listen to the clips; what I report is what the surface showed and what the server recorded.

Revised 2026-11-21 against the surface of that day (V 1.1) and 2026-11-23 from the verified teacher handbook against `develop` commit `a5deff4f` (V 1.2). Consolidated 2026-11-28 against the approved teacher handbook and `develop` (V 1.3; changes: VERSIONSBERICHT_V1.3.md).

## 1. What I did

1. Opened `/latent-lab/mmaudio` (tooltip "Image/text to audio (CVPR 2025)"). Preparing column: "Upload image (optional)" with the Upload / Sketch modes and a drop zone ("Click here or drag an image here — PNG, JPG, WEBP (max 10MB)"), "Example prompts" (crackling campfire), "Text prompt (optional)", "Negative prompt", Advanced settings (Duration 8, range 1–8; CFG 4.5; Steps 25, range 10–50 in steps of 5; seed 123456789; "Random variation" checkbox), and a reference Cheng et al. (2025), "MMAudio: Taming Multimodal Joint Training for High-Quality Video-to-Audio Synthesis", arXiv:2412.15322. [2026-11-21: the field "Negative prompt" left the surface on 2026-11-03 at 01:49, after this run (commit 5b97fc86); since 2026-11-08 the reference is a note of two paragraphs with two references (commit 3c30e8d1); the prompt field carries icons to choose a perspective, to translate the text into English, to copy, to paste and to delete, and the image box icons to copy, to paste and to delete.] Right: an empty result area; during a run a line with the prompt and "Duration (s): 8 / CFG: 4.5 / Steps: 25 / Seed: —". [2026-11-21: this line stood at the head of the result area before any run as well.]
2. Uploaded a picture generated earlier on the Dimension Explorer surface (a stormy lake under dark clouds, 1024 × 1024 px, 1362.9 KB; the zone showed "Original: 1024×1024px, Size: 1362.9KB"). Wrote the prompt "wind and waves on a lake before a storm". Duration 8 (default). Generate at 00:28:43.
3. Result: an audio player "0:00 / 0:08" with the thumbnail of the picture, the line "wind and waves on a lake before a storm · Duration (s): 8 · CFG: 4.5 · Steps: 25 · Seed: 123456789".
4. Removed the picture (the Delete button of the image box; the zone returned to "Click here or drag an image here") and generated from the prompt alone at 00:49:10. Result at 00:54:01: a second player "0:00 / 0:08", same line, seed 123456789. The second card stands above the first.

Runs: 2 clips of 8 s.

## 2. What the controls did

- Upload / Sketch: the upload takes a file or a drawn sketch; the box shows size and pixel size; Delete clears it. While the browser session stays open (until sign-out or course change), the uploaded or sketched picture is shared automatically with ImageBind Guidance (`useCrossmodalPicture`).
- Prompt: free text (the field "Negative prompt" left the surface on 2026-11-03); Example prompts fills the prompt. The prompt field's placeholder says that a picture dragged onto the field is turned into a verbal description of the picture (seen 2026-11-21, not tried).
- Advanced settings: duration up to 8 s, CFG, steps in steps of 5, seed, random variation.
- Generate: one clip; the header names the weight file ("mmaudio-large-44k-v2 · local"); the result is a standard audio player with the picture (if any), Download and the settings line, and each generated clip is also listed in the bottom "Runs" (`Läufe`) drawer with Favorite star and Download.
- Help: not used.

## 3. What came out

- Two 8-second files (`run_1793662683340_2e4e96`, `run_1793663641188_282952`), 44 kHz model. I could not hear them. The surface gives no waveform and no description of the sound; the only readable difference between the two cards is the thumbnail on the first.
- The same seed (123456789) for both runs, since "Random variation" was off; a listener could therefore compare the two clips for what the picture added to the prompt.
- Duration is capped at 8 s on this surface.

## 4. How long it took

Not measurable. A workshop replay backend on the same machine, running since 2026-11-01, fed the shared ComfyUI queue with 27B language-model jobs throughout; every run here waited behind it, so the durations I measured say nothing about the instrument.

## 5. Where a newcomer stumbles

- Nothing says that an image, a prompt, or both may be given, except the word "optional" on both labels and, since 2026-11-08, the Help text; the Example prompts are text only.
- "Seed: —" during the run and the number afterwards: the seed is drawn or fixed, but nothing says which until the result.
- The result card shows no waveform; two clips look identical except for the thumbnail.
- The 8-second cap is visible as the range of the duration field and, since 2026-11-08, in the Help text.
- The model name in the header ("mmaudio-large-44k-v2") was the only hint at what runs on 2026-11-03; since 2026-11-08 the note names the model and what it was built for.

## 6. What the help text should tell a user

Give a picture, a short text, or both; the model generates up to eight seconds of sound that fits what it sees and reads, and the player shows the clip with the picture and the settings. If something is changed, the next run keeps the seed; an unchanged second run draws a new one unless "Manual seed setting" is checked. Therefore, a run with and without the picture can be compared for what the picture adds. The model was built for sound to video and here receives a still picture, so what it hears in a picture is a still frame's worth.

## 7. Use possibilities, action-oriented

- One picture, no prompt; the same picture with a prompt that contradicts it (a quiet lake with "thunder"); listen for which wins.
- One prompt, no picture; then with three different pictures; listen for what each picture adds.
- Keep the seed and change only the steps (10, 25, 50).
- A drawing from Sketch mode instead of a photograph.

## 8. Teaching scenarios

**S1 — What sounds in a still image, when text overrides it, and where own Foley wins** (formal or non-formal, music, art or media education, 90 min). Working with **headphones** (or headphone splitters), pairs upload a drawing of their own or a still frame from a scene they filmed themselves and generate at a fixed seed an 8-second audio clip without any text prompt, noting three fitting listening terms. On a second run with the same still image, they enter a deliberately contradictory text prompt (such as ocean surf for a dry indoor room) and check by ear whether the visual or the textual signal dominates in the jointly trained network (Cheng et al., 2025). In a third step, pairs craft an eight-second analogue Foley track for the same still image using simple room objects (paper, wood, water, footsteps), save their most telling MMAudio clip in the **Runs** bar via **Keep** and **Share with course** under **All** (also reusable in **Flow**), and compare analogue Foley and generated sound in plenary. Testing image-only generation against contradictory text and own Foley breaks the assumption that a still picture carries one natural soundtrack. Sequence: 15 min select still image and run image-only clip on headphones; 20 min counter-run with contradictory text prompt; 30 min craft own analogue Foley with room objects; 25 min listening comparison via All and room speakers. Subject link: audiovisual joint training (MMAudio), image-sound counterpoint, generated audio vs. analogue Foley.

**S2 — Same seed, different input** (formal, computer science, 45 min). The class keeps the seed, runs one prompt three times with three pictures, and listens for what stays and what changes; then once with a different seed. Subject link: seed, determinism, conditioning.

**S3 — Foley from stills** (non-formal, film workshop, 2 h). Groups take five stills from a short film they made, generate a clip per still, and lay the clips under the film; they discuss where the generated sound fits and where a recorded one would be needed. Subject link: sound design. Uncertainty: 8-second clips; a still frame gives no motion cue.

## 9. AI-Lit mapping (built from S1–S3)

**(a) Direct correspondence**

- Create 2 Intermediate — "Learners experiment with AI tools (e.g., text, image or music generators) to develop diverse ideas and produce varied outputs." S1 and S3: clips from pictures and prompts.
- Manage 4 Intermediate — "Learners compare AI outputs to desired results and know when to redirect AI systems or improve outputs themselves." S3: where the generated sound fits and where a recorded one is needed.
- Engage 2 Basic — "Learners know AI is a non-human tool that produces outputs based on patterns of data and lacks authentic context or understanding." S1: the model "hears" a still frame's worth; the contradiction test shows pattern-following.

**(b) Correspondence with documented modification**

None.

**Non-fits**: Engage 1, 3, 4, 5, 6, 7, Manage 1, 2, 3, Shape 1–4, Create 1, 3, 4.
