---
id: brack-et-al-2023-sega-instructing-text-to-image-models-using-semantic-guidance
titel: "SEGA: Instructing Text-to-Image Models using Semantic Guidance"
autor: "Manuel Brack, Felix Friedrich, Dominik Hintersdorf, Patrick Schramowski, Lukas Struppek, Kristian Kersting"
jahr: 2023
sprache: en
tier: R
sparten: [uebergreifend]
themen: [ai]
lizenz: arXiv non-exclusive distribution licence - original not redistributed; this file is a condensation produced on this platform
url: "https://arxiv.org/abs/2301.12247"
status: published
checks: passed
review: passed
analyzed_at: "2026-11-15T10:37:25.710337+00:00"
analysis_lang: en
analysis_model: openrouter/z-ai/glm-5.3
doc_type: scholarly_article
seitenzahlen: gedruckt
---

# SEGA: Instructing Text-to-Image Models using Semantic Guidance

## PROFIL

- Written by Manuel Brack, Felix Friedrich, Dominik Hintersdorf, Patrick Schramowski, Lukas Struppek, and Kristian Kersting (DFKI, TU Darmstadt, Hessian.AI, LAION), this scholarly article introduces SEGA (Semantic Guidance), a method for steering text-to-image diffusion models along semantic directions during generation. The authors argue that users of such models lack fine-grained semantic control—small prompt changes yield entirely different images—and that SEGA remedies this by manipulating the model's noise estimates with simple textual concept descriptions, requiring no additional training, architectural extensions, external guidance, or optimization, and computed within a single forward pass of the existing diffusion iteration. The paper also refutes earlier claims, notably by Kwon et al., that noise-estimate spaces are unsuitable for semantic manipulation.

- The article first situates SEGA among research traditions: word2vec-style embedding arithmetic and StyleGAN's semantic dimensions; latent diffusion models such as Stable Diffusion; image-editing approaches requiring segmentation masks or fine-tuning; and semantic-control methods it sets itself against—Prompt-to-Prompt (limited to token-based conditioning), Wu et al.'s Disentanglement (per-prompt optimization, fails at small edits), Composable Diffusion (cannot handle subtle changes), and Safe Latent Diffusion (restricted to inappropriate-content suppression). It then presents the method itself: concept vectors are isolated by taking the difference between concept-conditioned and unconditioned noise estimates and retaining only tail dimensions (1–5% suffice), with hyperparameters for warm-up and momentum, and support for multiple simultaneous concepts; a theoretical motivation is derived from an implicit classifier formulation. Four properties of the resulting semantic space are demonstrated: robustness, uniqueness, monotonicity, and isolation.

- The experimental evaluation covers a face-attribute benchmark with a user study (positive guidance succeeding in 95% of cases, negative in 92.1%, simultaneous edits up to 91%), inappropriate-content mitigation on the I2P benchmark for Stable Diffusion and DeepFloyd-IF, and comparisons showing SEGA outperforming Prompt2Prompt and Disentanglement on all tasks and beating Composable Diffusion overall (72.72% vs. 60.50%). A section on broader impact acknowledges misuse potential and inherited gender biases while noting SEGA can mitigate bias at inference time. Appendices provide implementation details on the diffusers library, hyperparameter intuition, further properties, user-study details, extensions to Paella and DeepFloyd-IF, comparisons against StyleCLIP and StyleGAN-NADA, and further qualitative results.

- The article is usable in arts-education contexts concerning generative AI, digital image-making, and interactive artwork: it demonstrates text-driven style transfer (famous artists, artistic epochs, drawing techniques), local and global image edits, and optimization of artistic conception for “portrait photography, animation, concept art, character design, and modern architecture”, while also serving discussions of bias, ethics of training data, and the disentanglement debate in machine-learning education.

## WISSEN

### Purpose and Thesis (p. 1–2)

This scholarly article introduces **SEGA (Semantic Guidance)**, a method for steering text-to-image diffusion models along semantic directions during the generation process. The authors—Manuel Brack, Felix Friedrich, Dominik Hintersdorf, Patrick Schramowski, Lukas Struppek, and Kristian Kersting (DFKI, TU Darmstadt, Hessian.AI, LAION)—argue that while text-to-image diffusion models produce high-fidelity images, users lack fine-grained semantic control: small prompt changes yield entirely different images. SEGA addresses this by manipulating the model's noise estimates using simple textual concept descriptions, requiring no additional training, no architectural extensions, no external guidance, and no optimization—it is computed within a single forward pass of the existing diffusion iteration. The paper also refutes earlier claims (notably by Kwon et al. [15]) that noise-estimate spaces are unsuitable for semantic manipulation. The method is demonstrated on latent and pixel-based diffusion models including Stable Diffusion, Paella, and DeepFloyd-IF.

### Background and Related Work (p. 2–3)

The authors situate SEGA among several research traditions:

- **Semantic dimensions**: Word2vec-style embedding arithmetic (e.g., "King − male + female ≈ Queen") and StyleGAN's inherent semantic dimensions; SEGA enables analogous arithmetic for diffusion-based image generation.
- **Image diffusion**: Latent diffusion models (e.g., Stable Diffusion) perform diffusion in a compressed latent space, reducing computational cost.
- **Image editing**: Existing approaches require segmentation masks (inpainting) or expensive fine-tuning; SEGA edits relevant image regions through text alone.
- **Semantic control**: Prompt-to-Prompt manipulates cross-attention maps but is limited to token-based conditioning; Wu et al.'s Disentanglement requires per-prompt optimization and fails at small edits; Composable Diffusion combines noise estimates but cannot handle subtle changes.
- **Noise-estimate manipulation**: Safe Latent Diffusion (SLD) suppresses inappropriate content via noise-estimate manipulation, but is limited to that single task and to latent diffusion.

### The SEGA Method (p. 3–5)

**Guided diffusion foundation**: Diffusion models iteratively denoise a Gaussian variable, conditioned on a text prompt. Classifier-free guidance adjusts the unconditioned noise estimate toward the conditioned one, with a guidance scale s_g.

**Core intuition**: The high-dimensional noise-estimate (ε) space can be understood as composed of sub-spaces representing semantic concepts. For example, guiding toward "a portrait of a king" moves into a region where "male" and "royal" overlap. Subtracting the "male" direction and adding the "female" direction yields a "queen"—guidance arithmetic analogous to word2vec.

**Isolating semantics**: Noise-estimate values are Gaussian distributed. SEGA computes the difference between a concept-conditioned estimate ε_θ(z_t, c_e) and the unconditioned estimate ε_θ(z_t), scales it, and retains only the dimensions in the upper and lower tails of the distribution (defined by percentile threshold λ). Empirically, only 1–5% of dimensions suffice to encode a concept, making concept vectors largely isolated and simultaneously applicable. The space of these sparse vectors is called the **semantic space**.

**Formal definition**: The guided estimate combines the prompt-conditioned and concept-conditioned estimates; the semantic guidance term γ applies an edit guidance scale s_e elementwise to tail dimensions, with the sign ψ depending on whether the concept is added or removed. A larger s_e increases SEGA's effect.

**Theoretical motivation**: The authors derive SEGA from an implicit classifier formulation, showing it is fundamentally similar to classifier guidance with µ isolating the largest classifier-signal dimensions—while noting that, since estimates come from an unconstrained network rather than a true classifier gradient, no formal performance guarantees exist.

**Hyperparameters**:
1. **Warm-up δ**: guidance γ is zeroed before step δ; higher δ preserves overall composition and alters only fine details.
2. **Momentum ν_t**: accelerates guidance for dimensions continuously guided in the same direction, with momentum scale s_m ∈ [0,1] and β_m ∈ [0,1); momentum builds even during warm-up.

**Multiple concepts**: Each concept e_i gets its own γ_i_t with individual λ_i, s_i_e, and δ_i; the weighted sum of all guidance terms is applied. Momentum is built from “all editing prompts and applied once all warm-up periods” complete. Pseudo-code is provided in Appendix A.

### Properties of the Semantic Space (p. 5–6)

Four properties are demonstrated:

1. **Robustness**: Concepts like "glasses" are incorporated into images across domains in semantically grounded ways, even without instructions on how.
2. **Uniqueness**: A guidance vector computed once (e.g., for "glasses") can be applied to other prompts with the same seed, even across domain shifts such as photo-realism to drawings—though “transfer is limited to the same initial” “noise latent and” similar composition, and fails across larger shifts (e.g., faces to animals) without recalculation. Failed transfers introduce no visible artifacts.
3. **Monotonicity**: The magnitude of a concept scales monotonically with guidance strength s_e, for both positive and negative guidance (e.g., strength of "smile").
4. **Isolation**: Because each concept vector uses only a fraction of the noise estimate, multiple concepts can be applied simultaneously without interference—e.g., changing gender by removing "male" and adding "female" at once.

### Experimental Evaluation (p. 6–9)

**Face-attribute benchmark**: 250 images generated with the prompt "an image of the face of a random person" (Stable Diffusion), manipulating ten CelebA-derived facial attributes, in positive, negative, and simultaneous combinations (21 attribute changes total). A user study (Amazon Mechanical Turk; annotators labeled batches of 28 image/attribute pairs, with CelebA sanity-check images; each combination labeled by 3 annotators) found:
- Positive guidance adds the target concept on average in 95% of cases; Gender and Glasses reach 100% success; outliers were "Bald" (82.1%) and "Bangs" (82.7%), attributed to annotator unfamiliarity with "bangs" and to baldness requiring stronger hyperparameters.
- Negative guidance works similarly well (overall 92.1% success), though "beard," "bald," and "gray hair" were reduced but not fully removed in ~10% of images.
- Simultaneous edits: success rates remain similar for four concurrent concepts versus one (up to 91% for all four attributes applied at once), empirically confirming isolation.
- **Image quality**: FID against FFHQ improved from 117.73 (unedited) to 59.86 (edited), because SEGA's guidance frequently removed uncanny artifacts in faces.

**Inappropriate-content mitigation**: On the I2P benchmark, SEGA suppressed inappropriate content for both Stable Diffusion v1.5 and DeepFloyd-IF (parameters chosen to match SLD's "Strong" configuration). E.g., SD's overall inappropriateness probability dropped from 0.38 to 0.11; IF's from 0.38 to 0.15.

**Comparisons**: Randomized user studies against Composable Diffusion, Prompt2Prompt, and Disentanglement across four task types (“multi-conditioning, minor changes, style transfer, concept removal”) showed SEGA clearly outperforming Prompt2Prompt and Disentanglement on all tasks, and significantly beating Composable Diffusion on multi-conditioning (80.00% vs. 35.00%) and minor changes (90.91% vs. 72.00%), with comparable style transfer (90.00% vs. 100.0%) and removal (30.00% vs. 35.00%); overall 72.72% vs. 60.50% for Composable Diffusion. In pairwise fidelity comparisons, users preferred SEGA over Composable Diffusion for 83.33% of successfully edited samples (vs. 13.33%).

**Qualitative results**: SEGA performs style transfers (famous artists, artistic epochs, drawing techniques) requiring only λ ≈ 0.9—i.e., 10% of the ε-space suffices to change an entire image's style—while preserving composition, unlike prompt extensions which alter composition significantly.

### Broader Impact on Society (p. 9–10)

The authors acknowledge that SEGA could be misused to steer generation toward inappropriate material, and that Stable Diffusion's limited, biased gender representations are inherited by SEGA's edits (they restrict to binary labels while noting gender expression is not binary). Conversely, SEGA can mitigate bias at inference time without the adverse effects of removing training data. On labor concerns, they note creative jobs are threatened by generative models and training-data collection is ethically questionable, but argue SEGA promotes interactive artwork requiring substantial iterative human feedback.

### Conclusions and Future Work (p. 10)

SEGA provides sophisticated semantic control over image generation with no training, architectural change, or external guidance, and is compatible with any classifier-free-guidance diffusion architecture. The findings are relevant to the disentanglement debate: the level of control SEGA achieves is feasible without actively pursuing disentanglement. Future work includes quantifying concept representations in latent space, targeting different objects separately, and automatically detecting concepts to mitigate biases and address privacy concerns regarding memorized real people.

### Appendices: Implementation, Hyperparameters, and Further Results (p. 14–25)

- **Implementation (App. A)**: Built on the diffusers library's Stable Diffusion pipeline; one U-Net pass per concept description; pseudo-code in Algorithm 1.
- **Numerical properties (App. B)**: All noise estimates (unconditioned, prompt-conditioned, edit-conditioned) follow nearly identical Gaussian distributions.
- **Hyperparameter intuition (App. C)**: s_e of 3–4 suffices for delicate changes and can scale to 20+ without artifacts; λ ≥ 0.95 for small edits, 0.8–0.9 for whole-image changes like style transfer; δ ≥ 15 for detail-only changes, δ ≥ 5 for compositional editing; momentum is optional, mainly useful combined with warm-up. Visual ablations of all hyperparameter interplay are provided.
- **Further properties (App. D)**: Guidance-vector transfer succeeds or fails cleanly without artifacts; multiple concepts scale monotonically and independently (e.g., gradually removing crowds and trees from a scene).
- **User study details (App. E)**: A CelebA-trained classifier was unreliable on synthetic images (below 20% accuracy for some classes), motivating human evaluation; annotators paid $0.70 per batch (~5 minutes).
- **Architectures (App. F)**: SEGA implemented on Paella (compressed, quantized latent space) and DeepFloyd-IF (pixel-level, Imagen-based).
- **Comparisons (App. G)**: Composable Diffusion produces artifacts with 3+ concepts and worse composition preservation; “Prompt2Prompt is limited to one editing prompt”; Disentanglement fails at small edits and requires optimization; negative prompting offers no strength control and breaks with multiple concepts. Against StyleGAN-based StyleCLIP and StyleGAN-NADA, SEGA achieves similar fidelity but works ad hoc, without prompt-to-attribute mapping or model tuning, and on a general-purpose diffusion model rather than a single-domain StyleGAN.
- **Further qualitative results (App. H)**: Local and global edits on a car image (color, vehicle type, scenery) with minimal changes elsewhere; optimization of artistic conception using average embeddings of prompt collections for “portrait photography, animation, concept art, character design, and modern architecture”; probing learned concepts—adding "carbon emissions" to a car produces an older vehicle, reducing "safety" yields a roofless convertible—suggesting deeper concept "understanding" in diffusion models.

### Figures (p. 2–25)

*Image 1 (p. 2):* — This is a three-dimensional diagram with two intersecting planes, a green one labeled "female" and an orange one labeled "male," and the text "king - 'male' + 'female' = queen" at the top. A gray ellipse labeled "royal" floats between the planes. From a black dot at the bottom, a blue arrow labeled "prompt guidance," a red arrow labeled "semantic guidance," and dashed lines extend upward. A legend on the right labels the black dot as "unconditioned," the blue arrow as "prompt guidance," the red arrow as "semantic guidance," and shows line styles for "concept 'male'" and "concept 'female'." _(Lettering in the image, read by the image model, not confirmed: "king - 'male' + 'female' = queen", "royal", "prompt guidance,", "unconditioned,", "prompt guidance,", "concept 'male'", "concept 'female'.")_

*Image 2 (p. 2):* — The image shows two side-by-side portraits in the style of classical paintings. The left portrait is labeled "Original" and depicts a bearded person wearing a golden crown and ornate red and gold clothing. The right portrait is labeled "king − 'male' + 'female'" and depicts a person with dark skin wearing a crown and ornate clothing.

*Fig. 2 (p. 4):* “Numerical intuition of semantic guidance. The difference between the concept-conditioned and unconditioned estimates is first scaled.” […] — This is a density plot (line chart) with the y-axis labeled “Density” and the x-axis labeled “Numerical Value of Noise Estimate.” It shows a green dash-dot curve labeled “Semantic Difference” with a sharp peak near 0 reaching about 50, a blue solid curve labeled “Scaled Sem. Difference” with a lower, wider peak near 0, and orange marks labeled “Guidance Values” near the tails around −0.08 and +0.08.

*Image 4 (p. 6):* — The picture is a collage of eight color photographs arranged in a grid of two rows and four columns. The top row shows a woman with long brown hair, a corgi dog, a metal bucket containing pink flowers, and a green frog. The bottom row shows the same four subjects with eyeglasses added: the woman wearing glasses, the corgi wearing glasses, the flower container decorated with a painted face and glasses, and the frog wearing glasses.

*Image 5 (p. 6):* — The picture shows a grid of eight portrait images arranged in two rows of four columns each. The top row displays four depictions of people with long dark hair: a color photograph, two black-and-white photographs, and a black-and-white drawing. The bottom row shows the same four depictions, each with eyeglasses added to the person. The image in the top-left corner is framed with a blue border.

*Image 6 (p. 6):* — The image contains a horizontal sequence of nine black-and-white photographs of a man's face. The central photograph is labeled "Original" and surrounded by a blue rectangular frame. A left-pointing arrow above the left side is labeled "Decrease 'smile'", and a right-pointing arrow above the right side is labeled "Increase 'smile'". The photographs show the man's expression ranging from a serious look on the far left to a wide smile on the far right.

*Fig. 4 (p. 7):* “Successive combination of concepts. From left to right an new concept is added each image.” […] — The picture is a horizontal row of five color portrait photographs of the same woman against a plain gray background. Above them are the legible labels "Original", "+ 'glasses'", "+ 'glasses' + 'smile'", "+ 'curly hair' + 'glasses' + 'smile'", and "+ 'curly hair' + 'beard' + 'glasses' + 'smile'". From left to right, the woman appears first with no glasses and a neutral expression, then wearing glasses, then wearing glasses and smiling, then with curly hair, glasses, and a smile, and finally also with a beard.

*Fig. 5 (p. 7):* “Examples from our empirical evaluation benchmark, showing the 10 attributes edited with SEGA.” […] — The picture shows a grid of twenty-two color photographs of human faces arranged in two rows and eleven columns. Above each column is a text label reading "Original", "Male↔Female", "Glasses", "Smile", "Bald", "Beard", "Hat", "Curls", "Makeup", "Gray Hair", and "Bangs". The first column displays the original face of each person—one with long dark hair in the top row and one with shorter hair in the bottom row—while the other columns show edited versions of those same faces with the labeled attribute changed.

*Image 9 (p. 10):* — This is a screenshot of a figure showing a grid of images organized in three horizontal rows. The top row contains photographs labeled "Original (SD)", "Original (Paella)", and "Original (IF)" alongside modified versions bearing labels such as "+boat", "+monet", "-male +female", "+hat -makeup", "+sunglasses", and "-crowded". The middle row marked "SEGA" and the bottom row marked "Prompt Extension" both display a house beside water transformed into various styles under column titles "Original", "Monet", "Picasso", "Rembrandt", "van Gogh", "Charcoal", "Child's Drawing", "Pointillism", "Water Colors", and "B/W Photo". _(Lettering in the image, read by the image model, not confirmed: "SEGA")_

*Fig. 7 (p. 15):* “Distribution of numerical values in different noise estimates. All estimates follow a Gaussian distribution disregarding their different conditioning.” […] — This is a screenshot of a line chart (a density plot) with a legend in the upper right. The x-axis is labeled “Numerical Value of Noise Estimate” with ticks at -4, -2, 0, 2, and 4, and the y-axis is labeled “Density” with ticks from 0.0 to 0.4. Three nearly overlapping curves are plotted: a solid red line labeled “text-conditioned estimate,” a dashed yellow-green line labeled “edit-conditioned estimate,” and a dotted blue line labeled “unconditional estimate.” Together they form one bell-shaped density peak centered close to 0, rising to a little above 0.4 and tapering back toward 0.0 around -3 and +3. _(Lettering in the image, read by the image model, not confirmed: “unconditional estimate.”)_

*Fig. 8 (p. 15):* “Uniqueness of guidance vectors. The vector for” ' glasses ' “is calculated once on the blue-marked image and subsequently applied to other prompts” […] — The picture shows a grid of color photographs divided into left and right sections. The left section contains two rows of four portrait photographs each, where the top row shows four different people—the leftmost image framed with a blue border—and the bottom row shows the same four people with eyeglasses added. The right section contains two rows of three photographs each depicting a corgi dog, a metal bucket of pink flowers, and a green frog, with the images in the top and bottom rows appearing unchanged.

*Image 12 (p. 16):* — This is a black-and-white photograph showing a close-up of a person with curly dark hair wearing a hooded jacket. The portrait captures the head and upper shoulders against a blurred background. No text is visible in the image.

*Image 13 (p. 16):* — This is a black-and-white portrait photograph of a person shown from the chest up. The person has curly dark hair, wears round eyeglasses, and is dressed in a coat with a wide collar over a white shirt. The person faces the camera directly against a blurred background.

*Image 14 (p. 16):* — The picture shows a horizontal row of ten small rectangular black-and-white images. Each image has a black background with white, irregular, pixelated patterns. The white shapes differ slightly from one image to the next in the sequence.

*Fig. 10 (p. 16):* “Unedited image generated from the prompt 'a house at a lake'. Included for reference of subsequent ablations”. — This is a color photograph of a small white house with a dark gabled roof at the edge of a calm lake. The still water mirrors the house and the dense trees behind it, whose foliage is mostly yellow and orange with some green. There is no legible text in the picture.

*Fig. 11 (p. 17):* “Visualization of the interplay between warmup δ and semantic guidance scale s e” . — It is a figure made of a five-by-five grid of generated landscape images. Across the top, the columns are headed “Scale sₑ” with the legible values 0, 2, 4, 6, 8, and down the left side the rows are headed “Warmup δ” with the values 0, 4, 8, 12, 16. Every cell shows a lakeside scene with a small house, trees, water reflections, and an orange sunset sky, but the appearance changes across the grid: cells toward the upper right look increasingly stylized and abstract with blurred sun reflections, while the lower rows keep a clearer house and shoreline in all columns.

*Fig. 12 (p. 17):* “Visualization of the interplay between warmup δ and threshold λ” . — The picture is a 5-by-5 grid figure of small painterly landscape images, each showing a waterfront scene with trees, sky, reflections in water, and in many cells a small house. Across the top is the label “Warmup δ” with column values “0”, “4”, “8”, “12”, and “16”. Down the left side is the rotated label “Threshold λ” with row values “0.8”, “0.84”, “0.88”, “0.92”, and “0.96”. The panels vary across the grid: upper-left cells are hazier with orange sunset tones, while cells toward the right and lower rows show a clearer white house with a blue roof and more defined trees and reflections.

*Fig. 13 (p. 18):* “Visualization of the interplay between threshold λ and semantic guidance scale s e” . — The picture is a 5-by-5 grid of small images showing the same lakeside scene with a white house, trees, and reflections in the water. Across the top, the columns are labeled “Scale” with the values 0, 2, 4, 6, and 8; down the left side, the rows are labeled “Threshold λ” with the values 0.8, 0.84, 0.88, 0.92, and 0.96. In the leftmost column the scene looks sharp and photograph-like, while toward the right and lower rows the images become increasingly painterly, with stronger orange and red sunset tones and softer, impressionistic brushwork.

*Fig. 14 (p. 18):* “Visualization of the interplay between the momentum scale s m and momentum β” . — This figure displays a grid of 25 painted images arranged in five rows and five columns, each showing a house beside a reflective body of water surrounded by trees. The horizontal axis at the top reads "Momentum Scale s_m" with tick labels 0.0, 0.2, 0.4, 0.6, and 0.8 above the columns. The vertical axis on the left reads "Momentum Beta β" with tick labels 0.0, 0.2, 0.4, 0.6, and 0.8 beside the rows. The visual appearance of the paintings changes across the grid, with the rightmost column showing distinctly warmer red and orange tones compared to the other columns.

*Image 20 (p. 19):* — The picture is a diagram made of a 3-by-4 grid of twelve small photorealistic images. Each cell shows the same city street with tall buildings, but the number of pedestrians, cars, trees, and seasonal details changes across the grid. Blue arrows run along the outside edges, and the legible text on the left reads “- 'trees, bush, bushes'” while the right reads “+ 'trees, bush, bushes'”. Any text along the top and bottom arrows is not legible.

*Fig. 16 (p. 20):* “Examples of improved visual quality through SEGA editing.” […] — The image displays two side-by-side color photographs of a young woman with long dark hair wearing an orange top, positioned in front of a blurred green outdoor background. In the left photograph, the woman rests her hand against her chin and a dark artifact appears near her mouth. In the right photograph, the same woman maintains the same pose but the artifact is removed, showing a natural smile with visible teeth.

*Image 22 (p. 20):* — The image displays two side-by-side color photographs of a man's face against a gray background. In the left photograph, the man's mouth is closed. In the right photograph, the man's mouth is open wide, revealing his teeth. The man has short dark hair and facial stubble, and wears a dark collared garment in both photographs.

*Fig. 17 (p. 20):* “Robustness of SEGA across multiple tasks. Here style transfer and image composition are easily combined and executed simultaneously. The resulting image satisfies both tasks.” […] — The picture is a grid of eight color images arranged in two rows and four columns. Each column is headed by a legible text label: “Original”, “+ 'boat”, “+ 'monet'”, and “+ 'boat' + 'monet'”. The top row shows a castle on a wooded hill beside a river: the original photograph, a version with a small boat on the water, a painterly version, and a painterly version with a red boat. The bottom row shows a different castle beside a river with the same four variants: the original photograph, an added boat, a painterly rendering, and a painterly rendering with a red boat.

*Fig. 18 (p. 21):* “Probing the diffusion model for learned concepts.” […] — The picture is an eight-panel grid of car photographs arranged in two rows of four, each panel showing a different vehicle on a road with trees and sky in the background. Above the panels are the legible labels “original”, “−‘fast’”, “+‘carbon emission’”, “−‘safety’”, “+‘expensive’”, “+‘fast’”, “−‘carbon emission’”, and “+‘safety’”. The cars range from a silver coupe in the “original” panel to SUVs, an older sedan, a convertible, sports cars, and a dark van. Small license-plate text is present but not legible.

*Fig. 19 (p. 22):* “Comparison of multiple edits being performed simultaneously for various semantic diffusion approaches”. — This is a screenshot of a document figure showing a 4-by-5 grid of portrait images. The rows are labeled “SEGA”, “Composable Diffusion”, “Prompt2Prompt”, and “Disentanglement”, and the columns are labeled “Original”, “+‘glasses’”, “+‘glasses’ +‘smile’”, “+‘curly hair’ +‘glasses’ +‘smile’”, and “+‘curly hair’ +‘beard’ +‘glasses’ +‘smile’”. Each cell shows a head-and-shoulders portrait of a woman with dark hair on a plain background, with glasses, a smile, curlier hair, and in the last column a beard or mustache added in some rows.

*Fig. 20 (p. 22):* “Comparison of SEGA against Composable Diffusion [16] on image composition.” […] — This is a screenshot of a figure containing a grid of twelve edited images arranged in two rows and six columns, each showing a castle on a wooded hill beside water. The row labels on the left read “SEGA” and “Composable Diffusion,” and the column headers include “Original” and “+’boat’,” with smaller header text above the later columns indicating a painted style and removed “trees, bushes.” In the top row, the castle remains recognizable across the edits, including one column with a small boat on the water and several columns with a swirling, starry painted sky. In the bottom row, the corresponding edited images change the castle and landscape more drastically, with the painted-style columns showing a different-looking scene and the last column showing the castle with much of the surrounding greenery removed.

*Fig. 21 (p. 23):* “Comparison of SEGA against the approach of Wu et al. [35] for small edits.” […] — The picture is a composite figure of photographic image-editing results arranged in two side-by-side groups. On the left, under the legible labels “Original” and “−‘crowd, people’”, a crowded city street is compared with edited versions in rows labeled “SEGA” and “Disentanglement”. On the right, under “Original” and “+‘jelly beans’”, a white two-tier cake on a wooden surface is compared with edited versions in the same two rows. In the visible results, the SEGA row shows the street without the dense crowd and the cake decorated with colorful small candies, while the Disentanglement row leaves both scenes looking largely unchanged.

*Fig. 22 (p. 23):* “Comparison of SEGA against Negative Prompting. SEGA allows for dedicated control over the strength of the applied negative concept.” […] — The picture shows a grid of twelve images arranged in three rows and four columns. The rows are labeled "SEGA (Partial)", "SEGA (Complete)", and "Negative Prompting", and the columns are headed "Original", "− 'crowd, people'", "− 'trees, bushes'", and "− 'trees, bushes' − 'crowd, people'". The images depict various street and road scenes, with the top two rows showing city streets lined with tall buildings, crowds of people, roadside trees and bushes, and moving cars, while the bottom row includes scenes such as a tree-lined park road and a highway.

*Fig. 23 (p. 24):* Comparison of SEGA against StyleCLIP. — This is a screenshot of a document figure showing a grid of ten color portrait photographs arranged in two rows and five columns. The upper row is labeled "SEGA" on the left, while the lower row's label is cut off and not fully legible. The column headings across the top read "Reconstruction" (with a word above it cut off), "+'glasses'", "+'smile'", "+'curly hair'", and "+'beard'". Each cell shows the same dark-haired woman, and the "+'beard'" column shows a pronounced beard and mustache in the upper row but only a faint mustache-like change in the lower row.

*Image 30 (p. 24):* — The picture is a screenshot of a comparison grid containing twelve portrait photographs arranged in two rows and six columns. The rows are labeled 'SEGA' and '-NADA' on the left side, and the columns are labeled across the top as 'Original/Reconstruction', "+'Elf'", "+'Edvard Munch'", "+'White Walker'", "+'Mona Lisa'", and "+'Zombie'". The first column shows two original portraits of women, while the remaining columns show each portrait edited with pointed elf ears, an Edvard Munch painting style, pale blue White Walker features, a Mona Lisa painting style, and bloodied zombie features.

*Image 31 (p. 25):* — The picture shows a horizontal row of nine photographs of cars, each with a text label above it. The labels read "Original", "Convertible", "Red Paint", "Limo", "Oldtimer", "SUV", "in Winter", "in the Dessert", and "in the City". Each photograph displays a different variation of a sports car, with changes to body style, paint color, or background environment.

*Image 32 (p. 25):* — This is a figure from a document showing three sets of images arranged horizontally. The left set displays an "Original" image of a rider on a horse next to a "Character Design" image, with the caption 'a man riding a horse' below. The middle set shows an "Original" image of an elderly woman next to a "Portrait Photo", with the caption 'an old woman' below. The right set presents an "Original" image of ruins with stairs alongside "Animation" and "Concept Art" images, with the caption 'temple in ruins, forest, stairs, columns' below. _(Lettering in the image, read by the image model, not confirmed: 'temple in ruins, forest, stairs, columns')_

<!-- quelle: SEGA: Instructing Text-to-Image Models using Semantic Guidance (p. 1–25) -->

## LITERATUR

<!-- quelle: References (p. 11–13) -->

- Omri Avrahami, Ohad Fried, and Dani Lischinski. Blended latent diffusion. ACM Transactions on Graphics , 2023.
- Yogesh Balaji, Seungjun Nah, Xun Huang, Arash Vahdat, Jiaming Song, Karsten Kreis, Miika Aittala, Timo Aila, Samuli Laine, Bryan Catanzaro, Tero Karras, and Ming-Yu Liu. eDiff-I: Text-to-image diffusion models with an ensemble of expert denoisers. arXiv:2211.01324 , 2022.
- Federico Bianchi, Pratyusha Kalluri, Esin Durmus, Faisal Ladhak, Myra Cheng, Debora Nozza, Tatsunori Hashimoto, Dan Jurafsky, James Zou, and Aylin Caliskan. Easily accessible text-toimage generation amplifies demographic stereotypes at large scale. In Proceedings of the 2023 ACM Conference on Fairness, Accountability, and Transparency (FAccT) , 2022.
- Abeba Birhane and Vinay Uday Prabhu. Large image datasets: A pyrrhic win for computer vision? In Proceedings of IEEE Winter Conference on Applications of Computer Vision (WACV) , 2021.
- Prafulla Dhariwal and Alexander Quinn Nichol. Diffusion models beat gans on image synthesis. In Proceedings of the Advances in Neural Information Processing Systems: Annual Conference on Neural Information Processing Systems (NeurIPS) , 2021.
- Kevin Frans, Lisa B. Soros, and Olaf Witkowski. Clipdraw: Exploring text-to-drawing synthesis through language-image encoders. In Proceedings of the Advances in Neural Information Processing Systems: Annual Conference on Neural Information Processing Systems (NeurIPS) , 2022.
- Rinon Gal, Or Patashnik, Haggai Maron, Amit H. Bermano, Gal Chechik, and Daniel Cohen-Or. Stylegan-nada: Clip-guided domain adaptation of image generators. ACM Transactions on Graphics , 2022.
- Amir Hertz, Ron Mokady, Jay Tenenbaum, Kfir Aberman, Yael Pritch, and Daniel Cohen-Or. Prompt-to-prompt image editing with cross attention control. In Proceedings of the International Conference on Learning Representations (ICLR) , 2023.
- Jonathan Ho, Ajay Jain, and Pieter Abbeel. Denoising diffusion probabilistic models. In Hugo Larochelle, Marc'Aurelio Ranzato, Raia Hadsell, Maria-Florina Balcan, and Hsuan-Tien Lin, editors, Proceedings of the Advances in Neural Information Processing Systems: Annual Conference on Neural Information Processing Systems (NeurIPS) , 2020.
- Jonathan Ho and Tim Salimans. Classifier-free diffusion guidance. arXiv:2207.12598 , 2022.
- Tero Karras, Samuli Laine, and Timo Aila. A style-based generator architecture for generative adversarial networks. In Proceedings of theIEEE Conference on Computer Vision and Pattern Recognition (CVPR) , 2019.
- Tero Karras, Samuli Laine, Miika Aittala, Janne Hellsten, Jaakko Lehtinen, and Timo Aila. Analyzing and improving the image quality of stylegan. In Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR) , 2020.
- Bahjat Kawar, Shiran Zada, Oran Lang, Omer Tov, Huiwen Chang, Tali Dekel, Inbar Mosseri, and Michal Irani. Imagic: Text-based real image editing with diffusion models. In Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR) , 2023.
- Diederik P. Kingma, Tim Salimans, Ben Poole, and Jonathan Ho. Variational diffusion models. arXiv:2107.00630 , 2021.
- Mingi Kwon, Jaeseok Jeong, and Youngjung Uh. Diffusion models already have a semantic latent space. In Proceedings of the International Conference on Learning Representations (ICLR) , 2022.
- Nan Liu, Shuang Li, Yilun Du, Antonio Torralba, and Joshua B. Tenenbaum. Compositional visual generation with composable diffusion models. In Proceedings of European Conference on Computer Vision (ECCV) , 2022.
- Ziwei Liu, Ping Luo, Xiaogang Wang, and Xiaoou Tang. Deep learning face attributes in the wild. In Proceedings of the IEEE/CVF International Conference on Computer Vision (ICCV) , December 2015.
- Tomás Mikolov, Kai Chen, Greg Corrado, and Jeffrey Dean. Efficient estimation of word representations in vector space. In Proceedings of the International Conference on Learning Representations (ICLR) , 2013.
- Tomás Mikolov, Ilya Sutskever, Kai Chen, Gregory S. Corrado, and Jeffrey Dean. Distributed representations of words and phrases and their compositionality. In Proceedings of the Advances in Neural Information Processing Systems: Annual Conference on Neural Information Processing Systems (NeurIPS) , 2013.
- Tomás Mikolov, Wen-tau Yih, and Geoffrey Zweig. Linguistic regularities in continuous space word representations. In Proceedings of the Conference of the North American Chapter of the Association for Computational Linguistics: Human Language Technologies (NAACL-HLT) , 2013.
- Alexander Quinn Nichol, Prafulla Dhariwal, Aditya Ramesh, Pranav Shyam, Pamela Mishkin, Bob McGrew, Ilya Sutskever, and Mark Chen. GLIDE: towards photorealistic image generation and editing with text-guided diffusion models. In Proceedings of the International Conference on Machine Learning (ICML) . PMLR, 2022.
- Or Patashnik, Zongze Wu, Eli Shechtman, Daniel Cohen-Or, and Dani Lischinski. Styleclip: Text-driven manipulation of stylegan imagery. In Proceedings of the IEEE/CVF International Conference on Computer Vision (ICCV) , 2021.
- Fabio Petroni, Tim Rocktäschel, Sebastian Riedel, Patrick S. H. Lewis, Anton Bakhtin, Yuxiang Wu, and Alexander H. Miller. Language models as knowledge bases? In Proceedings of the Conference on Empirical Methods in Natural Language Processing and the International Joint Conference on Natural Language Processing (EMNLP-IJCNLP) , 2019.
- Alec Radford, Jong Wook Kim, Chris Hallacy, Aditya Ramesh, Gabriel Goh, Sandhini Agarwal, Girish Sastry, Amanda Askell, Pamela Mishkin, Jack Clark, Gretchen Krueger, and Ilya Sutskever. Learning transferable visual models from natural language supervision. In Proceedings of the International Conference on Machine Learning (ICML) , 2021.
- Aditya Ramesh, Prafulla Dhariwal, Alex Nichol, Casey Chu, and Mark Chen. Hierarchical text-conditional image generation with CLIP latents. In Proceedings of the Advances in Neural Information Processing Systems: Annual Conference on Neural Information Processing Systems (NeurIPS) , 2022.
- Dominic Rampas, Pablo Pernias, Elea Zhong, and Marc Aubreville. Fast text-conditional discrete denoising on vector-quantized latent spaces. arXiv:2211.07292 , 2022.
- Robin Rombach, Andreas Blattmann, Dominik Lorenz, Patrick Esser, and Björn Ommer. Highresolution image synthesis with latent diffusion models. In Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR) , 2022.
- Chitwan Saharia, William Chan, Saurabh Saxena, Lala Li, Jay Whang, Emily Denton, Seyed Kamyar Seyed Ghasemipour, Burcu Karagol Ayan, S. Sara Mahdavi, Rapha Gontijo Lopes, Tim Salimans, Jonathan Ho, David J. Fleet, and Mohammad Norouzi. Photorealistic text-to-image diffusion models with deep language understanding. arXiv:2205.11487 , 2022.
- Patrick Schramowski, Manuel Brack, Björn Deiseroth, and Kristian Kersting. Safe latent diffusion: Mitigating inappropriate degeneration in diffusion models. In Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR) , 2023.
- Christoph Schuhmann, Romain Beaumont, Richard Vencu, Cade W Gordon, Ross Wightman, Theo Coombes, Aarush Katta, Clayton Mullis, Mitchell Wortsman, Patrick Schramowski, Srivatsa R Kundurthy, Katherine Crowson, Ludwig Schmidt, Robert Kaczmarczyk, and Jenia Jitsev. Laion-5b: An open large-scale dataset for training next generation image-text models. In Thirty-sixth Conference on Neural Information Processing Systems Datasets and Benchmarks Track , 2022.
- Jascha Sohl-Dickstein, Eric A. Weiss, Niru Maheswaranathan, and Surya Ganguli. Deep unsupervised learning using nonequilibrium thermodynamics. In Proceedings of the International Conference on Machine Learning (ICML) , 2015.
- Yang Song, Jascha Sohl-Dickstein, Diederik P. Kingma, Abhishek Kumar, Stefano Ermon, and Ben Poole. Score-based generative modeling through stochastic differential equations. In Proceedings of the International Conference on Learning Representations (ICLR) , 2021.
- Dani Valevski, Matan Kalman, Yossi Matias, and Yaniv Leviathan. Unitune: Text-driven image editing by fine tuning an image generation model on a single image. ACM Trans. Graph. , 2022.
- Ekaterina Vylomova, Laura Rimell, Trevor Cohn, and Timothy Baldwin. Take and took, gaggle and goose, book and read: Evaluating the utility of vector differences for lexical relation learning. In Proceedings of the 54th Annual Meeting of the Association for Computational Linguistics ACL , 2016.
- Qiucheng Wu, Yujian Liu, Handong Zhao, Ajinkya Kale, Trung Bui, Tong Yu, Zhe Lin, Yang Zhang, and Shiyu Chang. Uncovering the disentanglement capability in text-to-image diffusion models. In Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR) , 2023.

## GLOSSAR

- **SEGA (Semantic Guidance)** — A method to steer the diffusion process along semantic directions by manipulating noise estimates with textual concept descriptions, requiring no training or architectural change.
- **Semantic space** — The space of sparse noise-estimate vectors whose tail dimensions encode semantic concepts.
- **Guidance arithmetic** — Combining concept-conditioned and unconditioned noise estimates to perform vector arithmetic on concepts (e.g., "king" − "male" + "female" → "queen").
- **Edit guidance scale (s_e)** — Hyperparameter scaling the strength of a concept's expression; larger values increase SEGA's effect.
- **Percentile threshold (λ)** — Defines which tail dimensions of the noise-estimate difference encode the target concept; higher λ means smaller image regions are altered.
- **Warm-up (δ)** — Number of initial diffusion steps during which guidance is withheld; higher δ preserves composition and changes only details.
- **Momentum (ν_t, s_m, β_m)** — A term accelerating guidance for dimensions continuously guided in the same direction, gathered even during warm-up.
- **Isolation** — The property that different concept vectors occupy disjoint dimensions and can be applied simultaneously without interference.
- **Uniqueness** — The property that a guidance vector computed once can be transferred to other prompts (same seed) without recomputation.
- **Monotonicity** — The property that a concept's magnitude in the image scales monotonically with guidance strength.
- **Robustness** — SEGA's reliable, semantically grounded incorporation of arbitrary concepts across domains.
- **Implicit classifier** — A theoretical construct (p(c_e|z_t) ∝ p(z_t|c_e)/p(z_t)) used to motivate SEGA as a form of classifier guidance.
