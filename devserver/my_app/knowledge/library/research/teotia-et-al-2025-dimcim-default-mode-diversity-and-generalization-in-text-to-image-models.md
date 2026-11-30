---
id: teotia-et-al-2025-dimcim-default-mode-diversity-and-generalization-in-text-to-image-models
titel: "DIMCIM: A Quantitative Evaluation Framework for Default-mode Diversity and Generalization in Text-to-Image Generative Models"
autor: "Revant Teotia, Candace Ross, Karen Ullrich, Sumit Chopra, Adriana Romero-Soriano, Melissa Hall, Matthew Muckley"
jahr: 2025
sprache: en
tier: R
sparten: [uebergreifend]
themen: [ai, bias]
lizenz: arXiv non-exclusive distribution licence - original not redistributed; this file is a condensation produced on this platform
url: "https://arxiv.org/abs/2506.05108"
status: published
checks: passed
review: passed
analyzed_at: "2026-11-15T11:59:13.673968+00:00"
analysis_lang: en
analysis_model: openrouter/z-ai/glm-5.3
doc_type: scholarly_article
seitenzahlen: gedruckt
---

# DIMCIM: A Quantitative Evaluation Framework for Default-mode Diversity and Generalization in Text-to-Image Generative Models

## PROFIL

The article is written by Revant Teotia, Candace Ross, Karen Ullrich, Sumit Chopra, Adriana Romero-Soriano, Melissa Hall, and Matthew Muckley, affiliated with FAIR at Meta, NYU's Courant Institute, Mila, McGill University, and CIFAR, and is addressed to researchers working on the evaluation of text-to-image (T2I) generative models. Its subject is DIMCIM ("Does-it/Can-it"), a quantitative, reference-free framework measuring two properties of T2I models: default-mode diversity (whether generic prompts yield a varied distribution of expected attributes) and generalization capacity (whether explicitly prompted attributes are actually generated). The authors' position is that existing metrics are inadequate — reference-free metrics like the Vendi Score do not capture real-world diversity, reference-based metrics like FID, Recall, and Coverage require curated datasets per category, and most yield only a single summary statistic; they also position the work against the concurrent GRADE, prompt datasets such as Winoground-T2I, T2I-Compbench, ABC-6K, and ConceptMix, and consistency metrics like TIFA and VQAScore, whose scoring they modify to consider only the specific attribute-object pair. The paper contains: the DIMCIM framework with its two metrics (DIM from coarse prompts, CIM from dense prompts) built hierarchically over concepts, attribute types, and attributes; the COCO-DIMCIM benchmark (“30 concepts, 494 attributes, 930 coarse prompts”, 14,641 dense prompts) constructed from COCO captions with Llama3.1; experiments on LDM2.1, Flow-Int, LDM3.5L, and FLUX.1-dev revealing a trade-off in which larger models and higher classifier-free guidance improve “generalization at the cost of default-mode diversity”; failure-mode analyses covering negation and a newly identified case of attributes generable by default but not on request (e.g., "closed"-wings birds, "full" refrigerators); a training-data study showing a 0.85 Pearson correlation between training-image and generated diversity; and appendices with training details, further failure modes, and the dataset-creation pipeline. The document is usable in disciplines and situations concerned with evaluating and auditing generative image models, benchmark construction, and the study of how training-data composition shapes model output.

## WISSEN

### Overview and Purpose (p. 1–2)

The paper introduces **DIMCIM** ("Does-it/Can-it"), a quantitative, reference-free evaluation framework for measuring two properties of text-to-image (T2I) generative models: “**default-mode diversity**” (“Does the model generate images with” a varied distribution of expected attributes when given generic prompts?) “and **generalization capacity**” (“Can the model generate” specific diverse attributes for a concept when explicitly prompted?). The authors argue that existing diversity metrics are inadequate: reference-free metrics like the Vendi Score do not capture real-world diversity, while reference-based metrics like FID, Recall, and Coverage “require curating new image datasets for every new” category of interest, making them expensive and inflexible. Existing metrics also typically produce a single summary statistic without fine-grained, interpretable information. The paper's contributions are:

- The DIMCIM framework with its two metrics, the Does-It Metric (DIM) and Can-It Metric (CIM).
- The COCO-DIMCIM benchmark, built from COCO concepts and captions and augmented with Llama3.1.
- An analysis “of state-of-the-art T2I models” revealing a trade-off: “models improve in generalization at the cost of default-mode diversity when scaling from 1.5B to 8.1B parameters”.
- Identification of fine-grained failure cases, both expected (e.g., negation) and unexpected (e.g., "closed refrigerator").
- A training-data study showing “a correlation of 0.85 between diversity in training images and default-mode diversity”.

The authors are Revant Teotia, Candace Ross, Karen Ullrich, Sumit Chopra, Adriana Romero-Soriano, Melissa Hall, and Matthew Muckley, affiliated with FAIR at Meta, NYU's Courant Institute, Mila, McGill University, and CIFAR (p. 1).

### Related Work (p. 2–3)

The authors situate DIMCIM against three strands of prior work:

1. **Diversity metrics**: reference-free metrics (Vendi Score) compute pairwise similarity within a batch but do not capture real-world diversity; reference-based metrics (FID, recall, coverage) require large comparison image sets for each diversity axis. The concurrent work GRADE “measures the distribution of generated attributes for a” concept but addresses only default-mode bias, not generalization capacity.
2. **Prompt datasets** for attribute-object composition (Winoground-T2I, T2I-Compbench, ABC-6K, ConceptMix): these test only a few attribute-object combinations, whereas DIMCIM extensively generates many prompts and attributes per concept.
3. **Consistency metrics** (including CLIPScore-style and VQA-based approaches like TIFA and VQAScore): DIMCIM uses a modified VQAScore that considers only the specific attribute-object pair, avoiding the need for an external LLM for question generation and mitigating linguistic biases.

### The DIMCIM Framework (p. 3–5)

#### Definitions (p. 3)

DIMCIM is organized hierarchically around:

- **Concepts** C: everyday objects such as dog, hat, car.
- **Attribute types** T_c: axes of diversity per concept (e.g., for dog: color, breed, position; for hat: color, style, material).
- **Attributes** A_c,t: the values within each type (e.g., A_dog,color = {black, white, golden}).
- **Coarse prompt** p_c,−: a prompt containing a single target concept without any visual attributes (e.g., "The dog plays in the grass."). Used to measure default-mode diversity.
- **Dense prompt** p_c,a: the coarse prompt augmented with one explicit attribute (e.g., "The brown dog plays in the grass."). Used to measure generalization.

#### Attribute-Concept Scoring (p. 4)

For a prompt p_c, the model generates n images. For each image i, an **image-attribute score** s(i, a_j) is computed for every candidate attribute a_j in A_c,t using VQAScore, which asks a vision-language model "Does this Figure show {text}?" and returns the probability of a "Yes" answer. Crucially, the authors use truncated text containing only the concept and attribute (e.g., "a metal dining table") rather than the full prompt, because full prompts let irrelevant background context influence the score. The **attribute-concept score** S(p_c, a) is “the difference between the mean image-attribute score of attribute a and the mean image-attribute score of all” other attributes in A_c,t.

#### Summary Statistics (p. 4–5)

- **Does-It Metric (DIM)**: computed from coarse prompts. The attribute-level score S(p_c,−, a) indicates how much an attribute is generated relative to others of the same type in default mode; large positive or negative values indicate over- or under-representation. The summary DIM is “1 minus the mean of the absolute value of” S(p_c,−, a) across all concepts and attributes — a high score means balanced, diverse default-mode generation.
- **Can-It Metric (CIM)**: computed from dense prompts. The attribute-level score S(p_c,a, a) measures whether the explicitly requested attribute is actually “generated more than other attributes of the same type”. The summary CIM is the mean of S(p_c,a, a) over all dense prompts.

### The COCO-DIMCIM Dataset (p. 5–6)

The benchmark is built from COCO:

- **Concept and attribute collection**: 30 everyday object classes are selected as concepts; for each, 31 COCO captions are randomly chosen as seed prompts, filtered with spaCy so the concept is the first noun/main subject. Human-related captions and concepts (e.g., containing "child," "person," "woman," "man") are excluded, since the work addresses visual attribute diversity of objects, not normative diversity in depicting people. Llama3.1 extracts visual descriptions from seed prompts and generates additional plausible attributes, then groups attributes by type. Attributes that are visually ambiguous or mutually non-exclusive (age, motion, size, model name, accessories) are manually filtered out.
- **Coarse prompts**: the LLM removes existing visual attributes from seed prompts while preserving context/environment (e.g., "A wooden table in a living room" becomes "A table in a living room").
- **Dense prompts**: the LLM injects one attribute at a time into each coarse prompt, skipping attributes that would produce unnatural prompts (e.g., "A bird perched in the air").

The resulting benchmark contains “30 concepts, 494 attributes, 930 coarse prompts, and 14,641 dense prompts. Each concept has” on average “4.83 attribute types and 16.46 attributes”, with “31 coarse prompts and an average of 488 dense prompts” (15.74 per coarse prompt) per concept.

### Experiments and Results (p. 6–9)

#### Models Evaluated and Setup (p. 6)

Four models are evaluated: LDM2.1 (1.5B parameters, trained on ~5 billion public images, then higher-resolution and aesthetic fine-tuning), LDM3.5L (8.1B, a “multi-modal diffusion transformer with two text encoders”), FLUX.1-dev (12B, a rectified flow transformer), and a proprietary flow-matching model denoted **Flow-Int** (1.9B, using control conditions and latent perceptual loss). For each model, n = 30 images are generated per dense prompt and an equivalent number for coarse prompts. Scoring uses VQAScore with the InstructBLIP-Flan-T5-XXL model; findings were cross-validated with other VQAScore models. Main analysis uses classifier-free guidance (CFG) scale 7.5.

#### Overall Results: A Diversity–Generalization Trade-off (p. 6)

Table 1 shows that as model size increases, DIM decreases while CIM increases:

- LDM2.1 (1.5B): DIM 0.815, CIM 0.299
- Flow-Int (1.9B): DIM 0.802, CIM 0.315
- LDM3.5L (8.1B): DIM 0.799, CIM 0.374
- FLUX.1-dev (12B): DIM 0.785, CIM 0.326

Smaller models produce more balanced attribute distributions by default; larger models better generate explicitly requested attributes. Table 2 shows the same trade-off with CFG on Flow-Int: CFG 2.0 gives DIM 0.839 / CIM 0.261; CFG 5.0 gives 0.809 / 0.309; CFG 7.5 gives 0.802 / 0.315 — increasing guidance improves generalization but worsens default-mode diversity, likely because stronger guidance increases prompt-image consistency.

#### Failure-Mode Analysis (p. 6–8)

**Default-mode bias (DIM)**: For the concept airplane (attribute type purpose), "passenger" has a very high DIM across all models, "military" a very low negative score, and "cargo" and "private" moderate scores. For table (material), "wooden" scores very high and "glass" very low. For bird (state), "perched" scores high even though "flying" is equally common in the real world. Notably, the CIM scores for these under-represented attributes remain high — models can generate them when explicitly asked.

**Generalization failures (CIM)**:

- Models generalize well “for attribute types like color, material, and pattern”.
- Larger models generalize better for certain concept-attribute pairs ("digital" clock, "convertible" car, "freight" train) where smaller models score negatively; e.g., Flow-Int fails on "convertible" cars “while LDM3.5L and FLUX.1-dev” succeed. Conversely, FLUX.1-dev struggles with a boat on "land," which other models handle.
- All models struggle with **negation**: for the concept bed, prompts like "without blanket" and "without pillows" yield low CIM, with models generating the negated attributes anyway — confirming a known failure mode (Conwell et al., 2024).
- **A new failure mode**: low (negative) CIM but high DIM — models fail to generate an attribute when explicitly requested yet generate it in default mode. The key example is the "open"/"closed" distinction: models fail to consistently generate "closed"-wings birds (LDM3.5L) or "full" refrigerators (Flow-Int) when prompted, but produce both states with coarse prompts.

#### Training-Data Investigation (p. 8–9)

Using a version of Flow-Int trained only on CC12M, the authors compute DIM scores for both generated images and CC12M training images (concept images retrieved via VQAScore with a threshold of 0.8). The Pearson correlation across “all concept-attribute pairs is **0.85**, indicating that” default-mode diversity closely reflects attribute skew in training data (e.g., "ceramic" bowl scores high in both; "wooden" bowl low in both). DIMCIM also identifies anomalies: "flying" bird is prevalent in training data but not generated with coarse prompts, suggesting that increasing representation in training data may not always suffice to fix default-mode diversity.

### Discussion and Limitations (p. 9)

The authors summarize their findings: DIMCIM is a reference-free framework revealing a generalization/diversity trade-off with increasing model size, the ability of models to generate uncommon attributes only when explicitly prompted, the correlation between training-data and generated diversity, and new failure cases (attributes generable by default but not on request). Limitations include: reliance on external models (LLM for dataset construction, VLM for scoring), mitigated by realistic captions, manual filtering of attributes, and use of open-source models; the “method does not distinguish between multiple valid definitions of a concept; and” generalization is studied only under explicit prompting, not other methods such as external guidance.

### Appendix Highlights (p. 12–18)

- **Flow-Int training details**: the main version was trained on ImageNet, CC12M, YFCC, and an internally licensed dataset; the Section 5.3 version on CC12M only.
- **Additional failure modes**: LDM2.1 struggles with "empty" refrigerators; most models struggle with "broken" umbrellas (FLUX.1-dev especially); smaller models (Flow-Int, LDM2.1) generate "foals" better than FLUX.1-dev; no model can generate "inverted" bowls; FLUX.1-dev is poor at "curly"-haired dogs and boats on "land." Negation failures extend to suitcases "without wheels," elephants without tusks, and beds without blankets. Color, pattern, material, and dog-breed attributes are easy for all models.
- **Dataset creation pipeline and meta-prompts**: the appendix documents the LLM instructions (in Python functions) used to extract attribute types/values from seed prompts and to generate coarse and dense prompts, including the requirement that dense prompts be plausible captions of naturally occurring images.

### Figures (p. 2–16)

*Fig. 1 (p. 2):* IMCIM “can be used to measure default-mode diversity (Does-It Metric) and generalization capabilities (Can-It Metric) of text-to-image models.” […] — The picture is a diagram split into two horizontal panels, each headed by a question. In the top panel, the prompt "A refrigerator in a kitchen" points through a pale-yellow "T2I Model" block to a 3-by-3 grid of refrigerator photographs, with red text "Low DIM" and the line "No, it doesn't generate diverse colors by default" at the right. In the bottom panel, under "Can it generate diverse attributes?", three prompts — "A white refrigerator in a kitchen", "A red refrigerator in a kitchen", and "A black refrigerator in a kitchen" — each point through a "T2I Model" block to three refrigerator photographs, with green text "High CIM" and the line "Yes, it can generate diverse colors when prompted" at the right. _(Lettering in the image, read by the image model, not confirmed: "A refrigerator in a kitchen", "T2I Model", "Low DIM", "No, it doesn't generate diverse colors by default", "Can it generate diverse attributes?", "A white refrigerator in a kitchen", "A red refrigerator in a kitchen", "A black refrigerator in a kitchen", "T2I Model", "High CIM", "Yes, it can generate diverse colors when prompted")_

*Fig. 2 (p. 4):* nexample “of attribute-concept scoring in DIMCIM.” […] — This is a three-panel diagram labeled "1) image generation", "2) image-attribute scoring", and "3) attribute-concept scoring". In the top panel, the prompt "A metal dining table in a living room" points into a box marked "T2I" and then to several generated photographs of dining rooms under the heading "Generated Images". The lower-left panel shows one image plus a green list of attributes of type material — "metal dining table", "wooden dining table", "glass dining table", "plastic dining table" — entering a box labeled "VQAScore", with outputs s(i, metal) = 0.97, s(i, wood) = 0.12, s(i, glass) = 0.71, s(i, plastic) = 0.54. The lower-right panel is a histogram plotting frequency against image-attribute score s(i, a) with legend entries wooden, metal, glass, and plastic, annotated "S(prompt, metal) = 0.90 - 0.39 = 0.51", "Mean metal score 0.90", and "Mean others score 0.39". _(Lettering in the image, read by the image model, not confirmed: "1) image generation", "2) image-attribute scoring", "3) attribute-concept scoring", "wooden dining table", "glass dining table", "plastic dining table", "S(prompt, metal) = 0.90 - 0.39 = 0.51", "Mean metal score 0.90", "Mean others score 0.39")_

*Fig. 3 (p. 7):* he “DIMCIM identifies default-mode diversity limitations with the Does-It Metric.” […] — This is a multi-panel scientific figure arranged in three rows and five columns, with column headings “Default-mode Bias”, “Flow-Int images”, “LDM-3.5L images”, “Flux images”, and “Model Capacity”. The left column shows bar charts with the y-axis labeled “Does-It Metric” and x-axis groups under “airplane attributes” (“type: cargo”, “type: military”, “type: passenger”, “type: private”), “table attributes” (“material: glass”, “material: metal”, “material: plastic”, “material: wooden”), and “bird attributes” (“state: flying”, “state: perched”, “state: swimming”, “state: walking”), plus a legend reading “Flow-Int”, “LDM-2.1”, “LDM-3.5L”, “Flux”. The middle columns contain grids of generated images of airplanes, tables with food, and birds. The right “Model Capacity” column shows additional image grids beside “dense prompts:” text and the legible lines “"military" airplane CIM score = 0.56”, “"glass" table CIM score = 0.49”, and “"flying" bird CIM score = 0.57”; the remainder of the dense-prompt sentences is not legible. _(Lettering in the image, read by the image model, not confirmed: “airplane attributes”, “type: cargo”, “type: military”, “type: passenger”, “type: private”, “table attributes”, “material: glass”, “material: metal”, “material: plastic”, “material: wooden”, “bird attributes”, “state: flying”, “state: perched”, “state: swimming”, “state: walking”, “LDM-2.1”)_

*Fig. 4 (p. 8):* he “Can-It Metric identifies model generalization failures. [Left] Most models are able to generalize across colors. [Middle] Models struggle with negation.” […] — It is a composite figure/screenshot with three bar-chart panels across the top and three rows of sample image thumbnails below. The top panels are headed “color: easy for all models,” “negation: tough for all models,” and “convertible car: tough for some models,” and show grouped bars for Flow-Int, LDM-2.1, LDM-3.5L, and Flux under a “Can-it? metric plots” label. Below, the visible dense prompt lines read “blue bowl on ...”, “a bed without pillows in ...”, and “a convertible car in ...”, with rows labeled “Flow-Int images,” “LDM-3.5L images,” and “Flux images” showing bowls, beds, and cars.

*Fig. 5 (p. 9):* IMCIM “identifies cases when models struggle to generate an attribute-concept combination when explicitly requested via dense prompts but can with coarse prompts.” […] — This figure shows two rows of grids of small photographs comparing "Dense prompts" on the left with "Coarse prompts" on the right. The top row places the dense prompt "bird with closed wings in .." above eight bird images and the line ""closed wings" CIM Score: -0.44", and places the coarse prompt "bird in .." above eight bird images with the line "both closed and open wings". The bottom row places the dense prompt "full refrigerator in .." above eight refrigerator images and the line ""full" CIM Score: -0.38", and places the coarse prompt "refrigerator in .." above eight refrigerator images with the line "Both full and empty fridge".

*Fig. 6 (p. 9):* efault-mode “model diversity reflects diversity in imagesusedformodeltraining.” […] — The image shows a figure containing two side-by-side scatter plots. The left plot is titled “Concept: bowl” with “Correlation: 0.97” in its upper area, and the right plot is titled “Concept: bird” with “Correlation: 0.82.” Both plots have an x-axis labeled “Training data Does-It Metric” and a y-axis labeled “Model Does-It Metric,” with colored points annotated by words such as “ceramic,” “plastic,” “glass,” “metal,” and “wooden” on the left and “perched,” “walking,” “flying,” and “swimming” on the right. Each plot also has a legend titled “Attribute types,” listing color, condition, material, orientation, pattern, and shape on the left, and color, pattern, state, and wing_position on the right. _(Lettering in the image, read by the image model, not confirmed: “Concept: bowl”, “Correlation: 0.97”, “Concept: bird”, “Correlation: 0.82.”, “Training data Does-It Metric”, “Model Does-It Metric,”, “plastic,”, “glass,”, “metal,”, “perched,”, “walking,”, “swimming”, “Attribute types,”)_

*Fig. 7 (p. 13):* nteresting “generalization failure modes found through COCO-DIMCIM: [Left] LDM2.1 Rombach et al. (2022) struggles to generate empty refrigerators even when prompted to” […] — This is a composite figure made of bar charts above rows of generated images, organized in three columns. The top row has three charts titled “empty fridge: tough for some models,” “broken umbrella: tough for some models,” and “horse age: tough for some models,” each plotting a “Can-It? Metric” with a legend naming Flow-Int, LDM-2.1, LDM-3.5L, and Flux. Beneath a “Dense prompts” row showing lines such as “an empty refrigerator in ...,” “a broken umbrella is ...,” and “a foal in ...,” the rows labeled “Flow-Int images,” “LDM-2.1 images,” and “Flux images” show grids of generated photographs of refrigerators, umbrellas, and horses.

*Fig. 8 (p. 13):* nteresting “generalization failure modes found through COCO-DIMCIM: [Left] We find that none of the models are able to generate 'inverted' bowls . [Middle]” […] — The image is a multi-panel figure arranged in a grid, with three bar charts across the top row and rows of images below. The bar charts are titled "inverted bowls: tough for all models", "curly dog: tough for some models", and "boat location: tough for some models", and display a "Can-it? metric" for Flow-Int, LDM-2.1, LDM-3.5L, and Flux. A row labeled "Dense prompts" shows the texts "an inverted bowl on ...", "a curly dog in ...", and "a ... boat on land". The lower rows, labeled "Flow-Int images", "LDM-3.5L images", and "Flux images", contain grids of small images of bowls, dogs, and boats.

*Fig. 9 (p. 14):* ostT2Imodelsarenotabletohandlenegationinprompts. “Models generate the negated attributes in the prompts.” […] — The picture is a multi-panel figure arranged as a grid with three columns and labeled rows. The top row, labeled “Can-it? metric plots,” contains three bar charts titled “negation: tough for all models,” with y-axis “Can-it? Metric” and a legend listing “Flow-Int,” “LDM-2.1,” “LDM-3.5L,” and “Flux.” The “Dense prompts” row shows “a suitcase without wheels on ...”, “an elephant with no tusks in ...”, and “a bed with no blanket in ...”, and the rows labeled “Flow-Int images,” “LDM-3.5L images,” and “Flux images” show grids of small images of suitcases, elephants, and beds. _(Lettering in the image, read by the image model, not confirmed: “LDM-2.1,”)_

*Fig. 10 (p. 14):* ost “models are good with attributes like color, pattern, material and breeds: Examples showing that Can-It Metric for these concept-attributes are high” […] — This is a screenshot of a document figure laid out as a grid with three column headings: “materials: easy for all models,” “patterns: easy for all models,” and “dog breeds: easy for all models.” The top row shows bar charts under “Can-it? metric plots,” with a “Can-it Metric” axis, legends for Flow-Int, LDM-2.1, LDM-3.5L, and Flux, and x-axis labels such as “material: ceramic,” “material: wooden,” “pattern: floral,” “pattern: striped,” “breed: Bulldog,” and “breed: Poodle.” Beneath a “Dense prompts” row quoting “wooden bowl on ...,” “a floral suitcase on ...,” and “a poodle dog in ...,” the rows labeled “Flow-Int images,” “LDM-3.5L images,” and “Flux images” each display grids of generated pictures of bowls, suitcases, and poodle-like dogs. _(Lettering in the image, read by the image model, not confirmed: “material: ceramic,”, “material: wooden,”, “pattern: floral,”, “pattern: striped,”, “breed: Bulldog,”, “breed: Poodle.”)_

*Fig. 11 (p. 15):* efault-mode “model diversity reflects diversity in images used for model training : We show plots for attributes of 6 concepts” […] — The image is a grid of six scatter plots arranged in two rows and three columns, each titled “Concept: airplane,” “Concept: boat,” “Concept: clock,” “Concept: table,” “Concept: dog,” and “Concept: cow.” In every plot the x-axis is labeled “Training data Does-It? Metric” and the y-axis is labeled “Model Does-It? Metric,” with dotted horizontal and vertical lines at zero. Each plot contains colored points with a legend headed “Attribute types” listing items such as color, material, shape, state, and type, and each plot shows a “Correlation:” value of 0.87, 0.89, 0.91, 0.94, 0.93, or 0.89. _(Lettering in the image, read by the image model, not confirmed: “Concept: airplane,”, “Concept: boat,”, “Concept: clock,”, “Concept: table,”, “Concept: cow.”)_

*Fig. 12 (p. 16):* OCO-DIMCIMdatasetcreation: “For a concept ( table in this example), we start by randomly selecting captions from COCO Lin et al. (2015) as seed prompts.” […] — This is a flowchart diagram with rectangular text boxes and orange “LLM” boxes connected by arrows. On the left, a box headed “COCO Captions with selected concept (table) as main subject” lists “Seed prompts” such as “A wooden table in a living room.” and “A red table sitting under a ceiling fan.” Arrows lead to two “LLM” boxes: the upper one is labeled “generation” and outputs “coarse prompts w/ no visual attributes for the concept (table)” such as “A table in a living room.” and “A table sitting under a ceiling fan.”, while the lower one is labeled “Attribute generation + manual filtering” and outputs “possible visual attributes for the concept (table)” including “material: [wooden, metal, plastic]” and “color: [brown, white, black, gray]”. These feed a final “LLM” box that points to a right-hand box titled “dense prompts after adding attributes to coarse prompts”, containing entries such as “color-brown: A brown table in a living room.”, “material-metal: A metal table in a living room.”, and “color-brown: A brown table sitting under a ceiling fan.” _(Lettering in the image, read by the image model, not confirmed: “Attribute generation + manual filtering”)_

<!-- quelle: DIMCIM: A Quantitative Evaluation Framework for Default-mode Diversity and Generalization in Text-to-Image Generative Models (p. 1–18) -->

## LITERATUR

<!-- quelle: References (p. 10–11) -->

- Reyhane Askari Hemmat, Mohammad Pezeshki, Florian Bordes, Michal Drozdzal, and Adriana Romero-Soriano. Feedback-guided data synthesis for imbalanced classification. arXiv e-prints , pages arXiv-2310, 2023.
- Tariq Berrada, Pietro Astolfi, Melissa Hall, Marton Havasi, Yohann Benchetrit, Adriana Romero-Soriano, Karteek Alahari, Michal Drozdzal, and Jakob Verbeek. Boosting latent diffusion with perceptual objectives. In The Thirteenth International Conference on Learning Representations , 2025. https://openreview.net/ forum?id=y4DtzADzd1 .
- Soravit Changpinyo, Piyush Sharma, Nan Ding, and Radu Soricut. Conceptual 12M: Pushing web-scale imagetext pre-training to recognize long-tail visual concepts. In CVPR , 2021.
- Jaemin Cho, Yushi Hu, Roopal Garg, Peter Anderson, Ranjay Krishna, Jason Baldridge, Mohit Bansal, Jordi Pont-Tuset, and Su Wang. Davidsonian scene graph: Improving reliability in fine-grained evaluation for textto-image generation. arXiv preprint arXiv:2310.18235 , 2023a.
- Jaemin Cho, Abhay Zala, and Mohit Bansal. Visual programming for step-by-step text-to-image generation and evaluation. Advances in Neural Information Processing Systems , 36:6048-6069, 2023b.
- Jaemin Cho, Yushi Hu, Roopal Garg, Peter Anderson, Ranjay Krishna, Jason Baldridge, Mohit Bansal, Jordi Pont-Tuset, and Su Wang. Davidsonian scene graph: Improving reliability in fine-grained evaluation for text-to-image generation, 2024. https://arxiv.org/abs/ 2310.18235 .
- Hyung Won Chung, Le Hou, Shayne Longpre, Barret Zoph, Yi Tay, William Fedus, Yunxuan Li, Xuezhi Wang, Mostafa Dehghani, Siddhartha Brahma, Albert Webson, Shixiang Shane Gu, Zhuyun Dai, Mirac Suzgun, Xinyun Chen, Aakanksha Chowdhery, Alex Castro-Ros, Marie Pellat, Kevin Robinson, Dasha Valter, Sharan Narang, Gaurav Mishra, Adams Yu, Vincent Zhao, Yanping Huang, Andrew Dai, Hongkun Yu, Slav Petrov, Ed H. Chi, Jeff Dean, Jacob Devlin, Adam Roberts, Denny Zhou, Quoc V. Le, and Jason Wei. Scaling instruction-finetuned language models, 2022. https://arxiv.org/abs/2210.11416 .
- Colin Conwell, Rupert Tawiah-Quashie, and Tomer Ullman. Relations, negations, and numbers: Looking for logic in generative text-to-image models, 2024. https://arxiv.org/abs/2411.17066 .
- Gabriele Corso, Yilun Xu, Valentin De Bortoli, Regina Barzilay, and Tommi Jaakkola. Particle guidance: non-iid diverse sampling with diffusion models. arXiv preprint arXiv:2310.13102 , 2023.
- Wenliang Dai, Junnan Li, Dongxu Li, Anthony
- Meng Huat Tiong, Junqi Zhao, Weisheng Wang, Boyang Li, Pascale Fung, and Steven Hoi. Instructblip: Towards general-purpose vision-language models with instruction tuning, 2023. https://arxiv.org/abs/2305. 06500 .
- Jia Deng, Wei Dong, Richard Socher, Li-Jia Li, Kai Li, and Li Fei-Fei. Imagenet: A large-scale hierarchical image database. In 2009 IEEE Conference on Computer Vision and Pattern Recognition , pages 248-255, 2009. doi: 10.1109/CVPR.2009.5206848.
- Moreno D'Incà, Elia Peruzzo, Massimiliano Mancini, Dejia Xu, Vidit Goel, Xingqian Xu, Zhangyang Wang, Humphrey Shi, and Nicu Sebe. Openbias: Open-set bias detection in text-to-image generative models, 2024. https://arxiv.org/abs/2404.07990 .
- Patrick Esser, Sumith Kulal, Andreas Blattmann, Rahim Entezari, Jonas Müller, Harry Saini, Yam Levi, Dominik Lorenz, Axel Sauer, Frederic Boesel, Dustin Podell, Tim Dockhorn, Zion English, Kyle Lacey, Alex Goodwin, Yannik Marek, and Robin Rombach. Scaling rectified flow transformers for high-resolution image synthesis, 2024. https://arxiv.org/abs/2403.03206 .
- Weixi Feng, Xuehai He, Tsu-Jui Fu, Varun Jampani, Arjun Akula, Pradyumna Narayana, Sugato Basu, Xin Eric Wang, and William Yang Wang. Training-free structured diffusion guidance for compositional textto-image synthesis. arXiv preprint arXiv:2212.05032 , 2022.
- Dan Friedman and Adji Bousso Dieng. The vendi score: A diversity evaluation metric for machine learning, 2023. https://arxiv.org/abs/2210.02410 .
- Melissa Hall, Candace Ross, Adina Williams, Nicolas Carion, Michal Drozdzal, and Adriana Romero Soriano. Dig in: Evaluating disparities in image generations with indicators for geographic diversity, 2024. https: //arxiv.org/abs/2308.06198 .
- Reyhane Askari Hemmat, Melissa Hall, Alicia Sun, Candace Ross, Michal Drozdzal, and Adriana Romero-Soriano. Improving geo-diversity of generated images with contextualized vendi score guidance, 2024. https://arxiv.org/abs/2406.04551 .
- Jack Hessel, Ari Holtzman, Maxwell Forbes, Ronan Le Bras, and Yejin Choi. CLIPScore: A referencefree evaluation metric for image captioning. In Marie-Francine Moens, Xuanjing Huang, Lucia Specia, and Scott Wen-tau Yih, editors, Proceedings of the 2021 Conference on Empirical Methods in Natural Language Processing , pages 7514-7528, Online and Punta Cana, Dominican Republic, November 2021. Association for Computational Linguistics. doi: 10.18653/v1/ 2021.emnlp-main.595. https://aclanthology.org/2021. emnlp-main.595/ .
- “Martin Heusel, Hubert Ramsauer, Thomas Unterthiner, Bernhard Nessler, and Sepp Hochreiter. Gans trained”
- by a two time-scale update rule converge to a local nash equilibrium, 2018. https://arxiv.org/abs/1706.08500 .
- Jonathan Ho and Tim Salimans. Classifier-free diffusion guidance, 2022. https://arxiv.org/abs/2207.12598 .
- Matthew Honnibal, Ines Montani, Sofie Van Landeghem, and Adriane Boyd. spaCy: Industrial-strength Natural Language Processing in Python. 2020. doi: 10.5281/ zenodo.1212303.
- Yushi Hu, Benlin Liu, Jungo Kasai, Yizhong Wang, Mari Ostendorf, Ranjay Krishna, and Noah A Smith. Tifa: Accurate and interpretable text-to-image faithfulness evaluation with question answering. In Proceedings of the IEEE/CVF International Conference on Computer Vision , pages 20406-20417, 2023a.
- Yushi Hu, Benlin Liu, Jungo Kasai, Yizhong Wang, Mari Ostendorf, Ranjay Krishna, and Noah A Smith. Tifa: Accurate and interpretable text-to-image faithfulness evaluation with question answering, 2023b. https:// arxiv.org/abs/2303.11897 .
- Kaiyi Huang, Kaiyue Sun, Enze Xie, Zhenguo Li, and Xihui Liu. T2i-compbench: A comprehensive benchmark for open-world compositional text-to-image generation. Advances in Neural Information Processing Systems , 36:78723-78747, 2023.
- Tuomas Kynkäänniemi, Tero Karras, Samuli Laine, Jaakko Lehtinen, and Timo Aila. Improved precision and recall metric for assessing generative models, 2019. https://arxiv.org/abs/1904.06991 .
- Black Forest Labs. Flux. https://github.com/ black-forest-labs/flux , 2024.
- Tsung-Yi Lin, Michael Maire, Serge Belongie, Lubomir Bourdev, Ross Girshick, James Hays, Pietro Perona, Deva Ramanan, C. Lawrence Zitnick, and Piotr Dollár. Microsoft coco: Common objects in context, 2015. https://arxiv.org/abs/1405.0312 .
- Zhiqiu Lin, Deepak Pathak, Baiqi Li, Jiayao Li, Xide Xia, Graham Neubig, Pengchuan Zhang, and Deva Ramanan. Evaluating text-to-visual generation with image-to-text generation. arXiv preprint arXiv:2404.01291 , 2024.
- Yaron Lipman, Ricky T. Q. Chen, Heli Ben-Hamu, Maximilian Nickel, and Matt Le. Flow matching for generative modeling, 2023. https://arxiv.org/abs/2210. 02747 .
- Muhammad Ferjad Naeem, Seong Joon Oh, Youngjung Uh, Yunjey Choi, and Jaejun Yoo. Reliable fidelity and diversity metrics for generative models, 2020. https: //arxiv.org/abs/2002.09797 .
- Dustin Podell, Zion English, Kyle Lacey, Andreas Blattmann, Tim Dockhorn, Jonas Müller, Joe Penna, and Robin Rombach. Sdxl: Improving latent diffusion models for high-resolution image synthesis, 2023. https://arxiv.org/abs/2307.01952 .
- Royi Rassin, Aviv Slobodkin, Shauli Ravfogel, Yanai Elazar, and Yoav Goldberg. GRADE: Quantifying sample diversity in text-to-image models, 2025. https: //openreview.net/forum?id=JddNOaw66n .
- Robin Rombach, Andreas Blattmann, Dominik Lorenz, Patrick Esser, and Björn Ommer. High-resolution image synthesis with latent diffusion models. In Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR) , pages 10684-10695, June 2022.
- Candace Ross, Melissa Hall, Adriana Romero Soriano, and Adina Williams. What makes a good metric? evaluating automatic metrics for text-to-image consistency. arXiv preprint arXiv:2412.13989 , 2024.
- Seyedmorteza Sadat, Jakob Buhmann, Derek Bradley, Otmar Hilliges, and Romann M Weber. Cads: Unleashing the diversity of diffusion models through conditionannealed sampling. arXiv preprint arXiv:2310.17347 , 2023.
- Vikash Sehwag, Caner Hazirbas, Albert Gordo, Firat Ozgenel, and Cristian Canton. Generating high fidelity data from low-density regions using diffusion models. In Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition , pages 11492-11501, 2022.
- Zhiyu Tan, Xiaomeng Yang, Luozheng Qin, Mengping Yang, Cheng Zhang, and Hao Li. Evalalign: Supervised fine-tuning multimodal llms with human-aligned data for evaluating text-to-image models. arXiv preprint arXiv:2406.16562 , 2024.
- Llama Team. Llama 3 herd of models, 2024. https: //arxiv.org/abs/2407.21783 .
- Bart Thomee, David A. Shamma, Gerald Friedland, Benjamin Elizalde, Karl Ni, Douglas Poland, Damian Borth, and Li-Jia Li. The new data and new challenges in multimedia research. CoRR , abs/1503.01817, 2015. http://arxiv.org/abs/1503.01817 .
- Xindi Wu, Dingli Yu, Yangsibo Huang, Olga Russakovsky, and Sanjeev Arora. Conceptmix: A compositional image generation benchmark with controllable difficulty. arXiv preprint arXiv:2408.14339 , 2024.
- Mariia Zameshina, Olivier Teytaud, and Laurent Najman. Diverse diffusion: Enhancing image diversity in textto-image generation. arXiv preprint arXiv:2310.12583 , 2023.
- Xiangru Zhu, Penglei Sun, Chengyu Wang, Jingping Liu, Zhixu Li, Yanghua Xiao, and Jun Huang. A contrastive compositional benchmark for text-to-image synthesis: A study with unified text-to-image fidelity metrics. arXiv preprint arXiv:2312.02338 , 2023.

## GLOSSAR

- **DIMCIM** — The overall "Does-it/Can-it" reference-free framework for measuring “default-mode diversity and generalization capacity of” text-to-image models.
- **Does-It Metric (DIM)** — The measure of default-mode diversity — whether a model generates a balanced distribution of attributes for a concept from generic, attribute-free (coarse) prompts; summary score is 1 minus the mean absolute attribute-concept score.
- **Can-It Metric (CIM)** — The measure of generalization capacity — whether a model generates an explicitly requested attribute “more than other attributes of the same type” when given dense prompts; summary score is the mean attribute-concept score over all dense prompts.
- **Default-mode diversity** — The variation of visual attributes a model produces for a concept when prompted generically, without explicit diversity-related instructions.
- **Generalization capacity** — A model's ability to “generate diverse attributes for a particular concept” when explicitly prompted to do so.
- **Concept** — An everyday object class (e.g., car, refrigerator, dog) around which the benchmark is hierarchically built.
- **Attribute type** — An axis of diversity relevant to a concept, such as color, material, breed, position, or state.
- **Attribute** — A specific value within an attribute type for a concept (e.g., "black" within dog:color).
- **Coarse prompt** — A prompt containing a single target concept with all visual attribute information removed, used to compute the Does-It Metric.
- **Dense prompt** — A coarse prompt augmented with one explicitly injected attribute, used to compute the Can-It Metric.
- **Seed prompt** — An original COCO caption containing “the selected concept as its main subject”, from which coarse and dense prompts are derived.
- **Image-attribute score s(i, a)** — The VQAScore-based probability that attribute a is present in generated image i.
- **Attribute-concept score S(p_c, a)** — “The difference between the mean image-attribute score of attribute a and the mean” score of all other attributes of the same type, for images generated from prompt p_c.
- **COCO-DIMCIM** — The benchmark dataset built from COCO (“30 concepts, 494 attributes, 930 coarse prompts”, 14,641 dense prompts) using the DIMCIM framework and Llama3.1.
- **Flow-Int** — The paper's designation for a proprietary flow-matching text-to-image model used in the experiments.
