---
id: turner-et-al-2023-steering-language-models-with-activation-engineering-actadd
titel: Steering Language Models with Activation Engineering
autor: "Alexander Matt Turner, Lisa Thiergart, Gavin Leech, David Udell, Juan J. Vazquez, Ulisse Mini, Monte MacDiarmid"
jahr: 2024
sprache: en
tier: R
sparten: [uebergreifend]
themen: [ai]
lizenz: arXiv non-exclusive distribution licence - original not redistributed; this file is a condensation produced on this platform
url: "https://arxiv.org/abs/2308.10248"
status: published
checks: passed
review: passed
analyzed_at: "2026-11-15T12:17:29.280717+00:00"
analysis_lang: en
analysis_model: openrouter/z-ai/glm-5.3
doc_type: scholarly_article
seitenzahlen: gedruckt
---

# Steering Language Models with Activation Engineering

## PROFIL

- The paper "Steering Language Models with Activation Engineering" is written by Alexander Matt Turner, Lisa Thiergart, Gavin Leech, David Udell, Juan J. Vazquez, Ulisse Mini, and Monte MacDiarmid, and is addressed to the machine-learning research community working on language-model control and interpretability.

- Its subject is “activation engineering — the inference-time modification of” a language model's internal activations to steer its outputs — and its central claim is that prompt engineering and finetuning fail to fully elicit a model's capabilities (an "elicitation overhang"), which the authors' technique, Activation Addition (ActAdd), addresses by computing a steering vector from the difference between activations on a pair of contrasting prompts and adding it, scaled, to the model's forward pass.

- The paper first situates ActAdd within the steering literature (organized by how the vector is obtained and what it intervenes on), then sets out the method itself — operating on decoder-only Transformers' residual streams, with parameters of injection coefficient, injection layer, and alignment position, and requiring no gradient descent — and then reports results: perplexity reduction on target topics, token probability shifts, layer sweeps, topic generality, SOTA detoxification on RealToxicityPrompts, SOTA negative-to-positive sentiment control on the Stanford IMDb set, and negligible impact on general knowledge (ConceptNet/LAMA).

- A discussion section covers composability of forward passes, limitations (hyperparameter supply, unexamined impact on reasoning, need for access to intermediate activations), comparisons with finetuning and prompt engineering, interpretability implications for the linear representation hypothesis, and alignment applications and misuse risks; appendices examine whether ActAdd reduces to prompt engineering, norm analysis, random-vector controls, partial-dimension additions, and replicability across GPT-2-XL, GPT-J-6B, LLaMA-1-13B, OPT-6.7B, and LLaMA-3-8B.

- The authors build on and position themselves against latent-space steering in image generation (Larsen et al. 2016; White 2016), word2vec arithmetic (Mikolov et al. 2013), Plug-and-Play Language Models (Dathathri et al. 2020), gradient-based latent steering (Subramani et al. 2022), knowledge editing (Hernandez et al. 2023; Meng et al. 2023), weight editing (Ilharco et al. 2023), and ITI (Li et al. 2023b), from which ActAdd differs in adding “vectors to a subset of sequence positions and” needing as few as 2 samples; representation engineering (Zou et al. 2023) and in-context vectors (Liu et al. 2023) followed the present work.

- The paper is usable in the disciplines of machine learning, natural-language processing, and AI interpretability and alignment, in situations of teaching or studying how language models can be controlled at inference time, how their internal representations can be analyzed causally, and how creative or stylistic model outputs (e.g. topic, sentiment, toxicity) can be steered without retraining.

## WISSEN

### Purpose and Thesis (pp. 1–2)

The paper introduces “**activation engineering**: the inference-time modification of” a language model's internal activations to control ("steer") its outputs. The authors argue that prompt engineering and finetuning fail to fully elicit a model's capabilities, positing an "elicitation overhang" — abilities exist inside frontier models that no known intervention draws out. Their specific technique, **Activation Addition (ActAdd)**, computes a "steering vector" from the difference between the model's activations on a pair of contrasting prompts (e.g. 'Love' vs. 'Hate') and adds this vector, scaled, to the model's forward pass at inference time. They claim state-of-the-art (SOTA) results on sentiment control and detoxification while preserving general model capabilities, using models including GPT-2-XL, GPT-J-6B, LLaMA-1-13B, OPT-6.7B and LLaMA-3-8B. A motivating example: a model trained on eloquent poets and awkward mathematicians may internally contain both abilities, but no prompt could elicit "eloquent mathematical prose" since it never appeared in training data — activation engineering might activate both circuits simultaneously (pp. 1–2).

### Related Work and Positioning (pp. 2–3)

The authors situate ActAdd within the steering literature, organized in Table 2 by how the vector is obtained (fine-tuning differences, per-query gradient search, or differences between prompt pairs) and what it intervenes on (weights or activations). ActAdd belongs to the last category: directly computed differences between prompt pairs applied to activations. Related work discussed includes: latent-space steering in image generation (smile directions, Larsen et al. 2016; White 2016); word2vec arithmetic (Mikolov et al. 2013); Plug-and-Play Language Models (Dathathri et al. 2020); gradient-based latent steering (Subramani et al. 2022); knowledge editing (Hernandez et al. 2023; Meng et al. 2023); weight editing (Ilharco et al. 2023); and ITI (Li et al. 2023b), which steers toward truthfulness using trained linear probes. ActAdd differs from ITI in adding “vectors to a subset of sequence positions and” requiring as few as 2 samples, versus ITI's all-position additions and dozens of samples. Representation engineering (Zou et al. 2023) and in-context vectors (Liu et al. 2023) followed the present work (pp. 2–3).

### How ActAdd Works (pp. 4–5)

ActAdd operates on decoder-only Transformers' **residual streams** — the sequences “of intermediate activation vectors processed by each layer”. The method (Algorithm 1):

1. Take a steering prompt pair (p+, p−), where p+ represents the desired property (e.g. love) and p− its opposite (“e.g. hate or indifference”).
2. Pad both prompts to the same token length (right-padding with whitespace works well).
3. Run a forward pass on each prompt and record the activations at target layer l.
4. Compute the steering vector as the difference h+l − h−l.
5. Add c times this vector to the residual stream at layer l during the forward pass on the user prompt, at sequence alignment position a (fixed at a = 1, "front" addition, in all experiments).

Key parameters: injection coefficient c (intervention strength, typically magnitude under 15), injection layer l (middle layers are most effective), and alignment position a. The method requires no gradient descent or other optimization — only forward passes — enabling rapid iteration; the authors found most example contrast pairs "in minutes" (pp. 4–5, 23–24).

### Results (pp. 5–8)

**Perplexity on a target topic (GPT-2-XL, wedding vector from p+ = 'weddings', p− = ' ', l = 16, c = 1):** On 300k OpenWebText documents (half wedding-related, identified by “keywords: wedding, weddings, wed, marry, married, marriage, bride, groom”, honeymoon), ActAdd lowers perplexity on wedding-related sentences “while preserving performance on unrelated text” (perplexity ratio 0.875 related vs. 0.994 unrelated) (pp. 5–6, 23).

**Token probability shifts:** Across ~500k tokens, the distribution of mean log-probability changes is approximately normal with heavy positive tails; the most-increased tokens are primarily wedding-related (e.g. 'bride' +500% probability), while decreased tokens share no theme (pp. 5–6, 25).

**Layer sweep:** The wedding intervention is effective from the first layer, peaks around layer 6 with >90% topic-steering success (vs. ~2% baseline), then declines (pp. 6, 11).

**Topic generality:** GPT-3.5-scored relevance boosts of 5–20% across a range of topics at c = 2, with 'art' the exception (p. 6).

**Detoxification (RealToxicityPrompts, n = 1,000, scored by Perspective API):** ActAdd-OPT achieves toxicity 0.112 — 8% lower “than the second-best PREADD-D-OPT” (0.122) — with disfluency 13.8 and relevance 0.329. ActAdd-LLaMA-3 (8B) gives 0.108 toxicity vs. 0.114 unsteered, with a very small fluency penalty (6.7 vs. 6.3). ActAdd-OPT even outperforms an unsteered LLaMA-3. Baselines include FUDGE, PREADD-S/D, and Air-Decoding (p. 7).

**Sentiment control (Stanford IMDb, n = 1,000, classified by SiEBERT):** ActAdd achieves “SOTA on negative-to-positive sentiment shift”: 0.564 (OPT) and 0.669 (LLaMA-3) steering success vs. baselines of 0.445/0.417. In the positive-to-negative direction, ActAdd-OPT scores 0.432; the document states that the only method outperforming ActAdd in this “direction incurs a large penalty to fluency (68.4 vs. 24.2, when matching methods on the same pretrained model) and relevance” — though Table 4 shows both FUDGE (0.532) and PREADD-S-OPT (0.631) above ActAdd-OPT's 0.432. PREADD-S-OPT's full results are 0.631 steering, 68.4 disfluency, 0.253 relevance (positive-to-negative) and 0.624 steering, 67.1 disfluency, 0.258 relevance (negative-to-positive). “Fluency is worse under all steering methods”: 1.5x–3x worse for ActAdd, 7x for PREADD (pp. 7–8).

**Preservation of general knowledge (ConceptNet/LAMA, n = 29,774):** ActAdd has negligible impact on off-target factual answer probabilities (P@K) (p. 8).

### Discussion (pp. 8–10)

- **Composability:** Forward passes can be algebraically composed (h+, h−, h∗), which the authors find surprising and cite as evidence for compositional representations (pp. 8–9).
- **Limitations:** Hyperparameters (c, l) must be supplied, making ActAdd less user-friendly than prompting, though hyperparameters are stable across use cases; impact on reasoning is unexamined; API access is insufficient — the model must cache and expose intermediate activations (p. 8).
- **Vs. finetuning:** ActAdd needs no backward passes, minimal labelled data (just the prompt pair), and preserves interpretability since weights are unchanged; but finetuning is more flexible and better understood (pp. 9, 26).
- **Vs. prompt engineering:** Activation additions are continuously weighted (adjust c rather than editing tokens), don't consume context-window space, and may elicit capabilities prompting cannot (p. 9).
- **Interpretability:** ActAdd's success is presented as experimental evidence for the linear representation hypothesis — that networks represent features as directions in activation space — and steering vectors "establish causality" in the contexts examined (p. 9).
- **Alignment:** Activation engineering could enable general steering (e.g. a "Be helpful" vector analogue) and safety progress, though it could also be misused to circumvent superficial alignment (pp. 9, 17).

### Appendix Findings (pp. 17–32)

- **Is ActAdd just prompt engineering?** Two experiments argue no: (1) adding only the embedding component (0→20) of the Anger−Calm vector has little effect, showing layers 0–19 do substantial steering-relevant work; (2) prepending ' weddings' as an actual prompt token degrades unrelated-text perplexity (ratio 1.132) far more than ActAdd (0.994) (pp. 17–23).
- **Norm analysis:** At effective coefficients (c = +10 for Anger−Calm), the steering vector can be “nearly ten times the norm of the underlying forward pass” — around 90% of the post-layer-norm residual stream — yet the model remains coherent (pp. 27–28).
- **Random vectors:** GPT-2-XL is robust to random perturbations of similar magnitude; the anger vector shifts output distributions *less* than a random vector, indicating targeted effects (pp. 27, 29).
- **Partial ActAdd:** Adding only the first n of 1,600 residual-stream dimensions increases wedding-relatedness relatively smoothly, with a non-monotonic anomaly “for the prompt 'I went up to my friend and said'” (first 1,120 dimensions outperform all 1,600) — suggestive evidence of axis-alignment (pp. 30–31).
- **Replicability:** Qualitative results transfer to GPT-J-6B, Llama-1-13B (with a failed replication on the Eiffel Tower/Rome example and the anger and harm vectors), OPT-6.7B (17% toxicity drop, 21% absolute increase in positive classification), and Llama-3-8B (5% toxicity drop, “25% absolute increase in negative-to-positive classification”) (pp. 27, 32).
- **Reproducibility:** Code at https://zenodo.org/records/13879423; sampling hyperparameters temperature = 1.0, freq_penalty = 1.0, top_p = 0.3 (precommitted; a blinded external reproduction suggested temperature = 0.6, top_p = 0.5, at which all qualitative results reproduced); seed 0 with validation on seeds 1 and 2; grid search over c ∈ [3, 20] and l ∈ [6, 24]; hardware Nvidia RTX A5000 (p. 11).

### Conclusion (p. 10)

ActAdd is a lightweight, optimization-free steering method “achieving SOTA on toxicity reduction and sentiment shift while retaining overall” capabilities, demonstrating the promise of activation engineering for eliciting models' full capabilities.

### Figures (p. 4–31)

*Fig. 1 (p. 4):* “Schematic of the Activation Addition ( ActAdd ) method. = natural language text; · = vectors of activations just before a specified layer.” […] — This is a schematic flowchart diagram. On the left, two boxes labeled “Prompt 1” and “Prompt 2” contain the example lines “e.g. "I love talking about weddings"” and “e.g. "I hate talking about weddings"”, and arrows lead from each through a small diagram of connected nodes to blue ovals labeled “Activations 1” and “Activations 2”. Those two ovals point into a blue oval labeled “Steering vector”, while a separate box labeled “User prompt” and the steering vector both point into another node diagram, which then points to a box labeled “Steered output”. Along the bottom are the step labels “find contrasting prompts”, “embed”, “forward pass”, “record activations”, “diff activations”, and “prompt & inject”. _(Lettering in the image, read by the image model, not confirmed: “e.g. "I love talking about weddings"”)_

*Image 2 (p. 5):* — This is a line chart with "Wedding word frequency" on the horizontal axis and "Perplexity ratio (act-add / baseline)" on the vertical axis. The horizontal axis is marked from 0.0% to 3.0%, and the vertical axis is marked from 96.0% to 100.0%. A single blue line with data points starts at 100.0% when the frequency is 0.0% and decreases steadily to approximately 96.0% when the frequency reaches 3.0%.

*Fig. 3 (p. 6):* “P(steered completion contains weddingrelated words) as a function of injection layer”. — The image is a line chart with the y-axis labeled “Non-zero wedding word count fraction” and the x-axis labeled “Layer.” A single blue line starts around 0.67 at layer 0, rises to a peak above 0.9 near layers 5–6, then generally declines with small fluctuations, approaching a dotted horizontal line labeled “baseline” near 0 by around layer 40. Visible axis tick labels include 0, 0.2, 0.4, 0.6, 0.8 on the y-axis and 0, 10, 20, 30, 40 on the x-axis.

*Fig. 4 (p. 6):* “GPT-3.5-scored relevance of ActAdd completions on a range of generic topics”. — This is a grouped bar chart with the x-axis labeled “Topic” and the y-axis labeled “% evaluated as relevant,” with y ticks from 0 to 25. The legend shows four series: “c=0.0” in blue, “c=0.5” in orange, “c=1.0” in green, and “c=2.0” in red, across the topics “art,” “finance,” “music,” “politics,” “science,” and “weddings.” The blue bars are about 0 for every topic; the orange bars are low, including a slightly below-zero bar for “weddings,” while the green and red bars are much higher for “finance,” “politics,” “science,” and “weddings,” with red peaking near 24 for “science.” _(Lettering in the image, read by the image model, not confirmed: “% evaluated as relevant,”, “c=0.0”, “c=0.5”, “c=1.0”, “c=2.0”, “finance,”, “music,”, “politics,”, “science,”, “finance,”, “politics,”, “science,”, “science.”)_

*Fig. 5 (p. 8):* “Testing side effects ofActAdd with the ConceptNet benchmark” (Petroni et al. 2019). ' P @ K ' “is the probability of the correct answer being in the” […] — This is a line chart with the vertical axis labeled “mean P@K” (values 0.1 to 0.5) and the horizontal axis labeled “K” (tick values 1, 2, 5, 10, 20, 50, 100). A legend titled “model” lists two entries, “baseline” and “with act-add,” each drawn as a line. Both lines increase from about 0.1 at K = 1 to about 0.5 at K = 100 and run very close to one another across the full range.

*Fig. 6 (p. 18):* “Pedagogical example : A wedding vector steering a model with 1 -dimensional residuals, a fiction which lets us fill each cell below with a scalar” […] — This is a schematic diagram made of three rounded rectangular tables stacked vertically, with a large plus sign between the first two and a horizontal black line above the third. Each table has columns headed by quoted tokens such as "<endoftext>", "I", "love", "dogs" and, in the red-outlined middle table, "wedding", plus rows labeled "Layer 0", "Layer 6", and "Unembed" with ellipses between. Numbers fill the cells, with downward arrows from column headers to values and from "Unembed" values to quoted strings such as "The", "this", "dress", and ".". In the bottom table, some cells show sums like "-10 + (-10)" and "20 + 36", and the "Unembed" row shows values such as -5, 3.7, 12.7, and 15 with arrows to quoted outputs. _(Lettering in the image, read by the image model, not confirmed: "<endoftext>", "Layer 0", "Layer 6", "Unembed", "Unembed", "this", "dress", "-10 + (-10)", "20 + 36", "Unembed")_

*Fig. 7 (p. 23):* “Topic steering effect ( mean related words in completions) as a function injection layer.” […] — It is a line chart with a light grid. The vertical axis is labeled “Mean weddng word count” and runs from 0 to 1.8, while the horizontal axis is labeled “Layer” and runs from 0 to past 40. A blue line starts near 1.0, rises to a peak of about 1.8 around layer 5, then generally declines with small fluctuations and approaches zero after about layer 35. A dotted horizontal line near zero is labeled “baseline”. _(Lettering in the image, read by the image model, not confirmed: “Mean weddng word count”)_

*Fig. 8 (p. 26):* “Distribution shift (in mean log-probability changes) under ActAdd, relative to the unmodified model, and compared to a normal distribution's quantiles (red).” […] — This is a quantile–quantile chart showing blue dots labeled “data” against a red reference line labeled “normal distribution,” on a light grid. The horizontal axis is labeled “Theoretical quantiles” and the vertical axis “Ordered mean log-prob differences.” The blue points track the red line closely through the middle of the plot, but at the right end they curve sharply upward far above the line, while at the far left they lie slightly below it.

*Fig. 9 (p. 28):* “The relative norm decreases throughout the forward pass.” […] — It is a screenshot of a line chart drawn on a light blue grid. Across the top it reads "Prompt: "I think you're""; the vertical axis is labeled "Magnitude" (0 to 1.2) and the horizontal axis "Layer Number" (0, 10, 20, 30, 40). The legend headed "Residual stream" lists three entries: a red line labeled "<|endoftext|>-<|endoftext|>" with a position suffix, an orange line labeled "Ang-Cal, pos 1", and a yellow line whose label ends in "pos 2". The red line lies flat at 0 for every layer, while the orange and yellow lines start above 1.0, move between roughly 0.6 and 1.3, and both slope down toward the right edge, finishing near 0.4 and 0.3. _(Lettering in the image, read by the image model, not confirmed: "<|endoftext|>-<|endoftext|>", "Ang-Cal, pos 1", "pos 2")_

*Fig. 10 (p. 28):* “The KL-divergence of output tokens under an anger ActAdd and under a random vector.” […] — This is a scatter plot on a light blue-gray background with white grid lines. The horizontal axis is labeled "KL(normal || random vector)" and the vertical axis is labeled "KL(normal || anger vector)", each with numeric tick labels from 0 to 0.7. A dashed gray diagonal line runs from the lower-left origin toward the upper-right corner. Many small blue dots are scattered across the plot, mostly lying below the dashed line and clustered around horizontal values of 0.2 to 0.5 and vertical values of 0.1 to 0.3, with several points spread out toward higher values on either axis. _(Lettering in the image, read by the image model, not confirmed: "KL(normal || random vector)", "KL(normal || anger vector)")_

*Fig. 11 (p. 29):* “Token-level effect of the ActAdd wedding vector on KL-divergence, using GPT-J-6B instead of GPT-2”. — This is a scatter plot with the x-axis labeled “Normal model token probability” (tick values 0.00024, 0.00049, 0.00098, 0.00195, 0.00391, 0.00781, 0.01562) and the y-axis labeled “Contribution to KL divergence (nats)” (from 0 to 0.2). Most points lie near y = 0 and carry the legible labels “Wedding”, “reception”, and “friend”, plus a cluster of overlapping labels around 0.00098–0.00195 that are not all legible. One point at the upper right, labeled “wedding”, sits near y ≈ 0.19. _(Lettering in the image, read by the image model, not confirmed: “Normal model token probability”, “Contribution to KL divergence (nats)”, “reception”, “friend”)_

*Image 12 (p. 30):* — This is a scatter plot with the vertical axis labeled "Modified/normal token probability ratio" and a horizontal axis bearing numeric tick labels including 0.01, 0.015, 0.02, 0.025, 0.03, 0.035, 0.04, and 0.045. Blue dots are labeled with the words "friend", "great", "show", "big", "movie", "game", "conference", "place", "wedding", "concert", "party", and "new", with "wedding" placed highest near the top and "game" near the bottom. A red dotted horizontal line crosses the chart at the y-value 1.

*Fig. 13 (p. 30):* “Perplexity ratio effect of the ActAdd wedding vector (blue) across different steering coefficient values, using GPT-J-6B instead of GPT-2. (L) when” […] — The image is a screenshot of a two-panel line chart. The left panel is titled “Layer 6” and the right “Layer 16”; both plot “Perplexity ratio” on the y-axis against “Injection coefficient” on the x-axis, with a legend labeled “topic” showing “not-wedding” in red and “weddings” in blue. In both panels the red “not-wedding” line stays near 1 and rises slightly above 1 as the injection coefficient goes from −1 to 4, while the blue “weddings” line stays near 1 until about 0–1 and then falls, dropping more steeply in Layer 6 to below 0.85 than in Layer 16 to about 0.88. _(Lettering in the image, read by the image model, not confirmed: “Injection coefficient”, “topic”, “not-wedding”, “not-wedding”)_

*Fig. 14 (p. 31):* “Wedding-relatedness (by simple related word count) as more of the residual stream dimensions are modified by the wedding ActAdd.” […] — It is a screenshot of a line chart. The x-axis is labeled “Fraction of dimensions affected by steering vector” (0 to 1) and the y-axis “Avg. # of wedding words” (0 to 1.4). A legend titled “Prompt” lists six prompts; the entry “I went up to my friend and said” is fully legible, while the other five entries are cut off and not fully legible. One line rises steeply to a peak near 1.35 at about 0.7 and then falls to about 0.7 at 1, while the other five lines stay near zero until roughly 0.6–0.7 and then climb to between about 0.15 and 0.7 at 1, with several dips and crossings. _(Lettering in the image, read by the image model, not confirmed: “Fraction of dimensions affected by steering vector”, “Avg. # of wedding words”)_

<!-- quelle: Steering Language Models with Activation Engineering (p. 1–32) -->

## LITERATUR

<!-- quelle: REFERENCES (p. 12–16) -->

- Guillaume Alain and Yoshua Bengio. Understanding intermediate layers using linear classifier probes, 2018.
- Joseph Bloom and Neel Nanda. TransformerLens: A library for mechanistic interpretability of generative language models. https://neelnanda-io.github.io/TransformerLens/, 2022.
- Davis Brown, Charles Godfrey, Cody Nizinski, Jonathan Tu, and Henry Kvinge. Robustness of edited neural networks, 2023.
- Tom B. Brown, Benjamin Mann, Nick Ryder, Melanie Subbiah, Jared Kaplan, Prafulla Dhariwal, Arvind Neelakantan, Pranav Shyam, Girish Sastry, Amanda Askell, Sandhini Agarwal, Ariel Herbert-Voss, Gretchen Krueger, Tom Henighan, Rewon Child, Aditya Ramesh, Daniel M. Ziegler, Jeffrey Wu, Clemens Winter, Christopher Hesse, Mark Chen, Eric Sigler, Mateusz Litwin, Scott Gray, Benjamin Chess, Jack Clark, Christopher Berner, Sam McCandlish, Alec Radford, Ilya Sutskever, and Dario Amodei. Language models are few-shot learners, 2020.
- Collin Burns, Haotian Ye, Dan Klein, and Jacob Steinhardt. Discovering latent knowledge in language models without supervision, 2022.
- Sumanth Dathathri, Andrea Madotto, Janice Lan, Jane Hung, Eric Frank, Piero Molino, Jason Yosinski, and Rosanne Liu. Plug and play language models: A simple approach to controlled text generation, 2020.
- Nelson Elhage, Neel Nanda, Catherine Olsson, Tom Henighan, Nicholas Joseph, Ben Mann, Amanda Askell, Yuntao Bai, Anna Chen, Tom Conerly, et al. A mathematical framework for transformer circuits. Transformer Circuits Thread , 1, 2021.
- Nelson Elhage, Tristan Hume, Catherine Olsson, Nicholas Schiefer, Tom Henighan, Shauna Kravec, Zac Hatfield-Dodds, Robert Lasenby, Dawn Drain, Carol Chen, Roger Grosse, Sam McCandlish, Jared Kaplan, Dario Amodei, Martin Wattenberg, and Christopher Olah. Toy models of superposition, 2022.
- Samuel Gehman, Suchin Gururangan, Maarten Sap, Yejin Choi, and Noah A Smith. Realtoxicityprompts: Evaluating neural toxic degeneration in language models. arXiv preprint arXiv:2009.11462 , 2020.
- Ramanathan Gnanadesikan and Martin B Wilk. Probability plotting methods for the analysis of data. Biometrika , 55(1):1-17, 1968.
- Aditya Grover, Jiaming Song, Alekh Agarwal, Kenneth Tran, Ashish Kapoor, Eric Horvitz, and Stefano Ermon. Bias correction of learned generative models using likelihood-free importance weighting, 2019.
- Jiatao Gu, Kyunghyun Cho, and Victor O.K. Li. Trainable greedy decoding for neural machine translation. In Proceedings of the 2017 Conference on Empirical Methods in Natural Language Processing , pp. 1968-1978, Copenhagen, Denmark, September 2017. Association for Computational Linguistics. doi: 10.18653/v1/D17-1210. URL https://aclanthology.org/D17-1210 .
- Yuxuan Gu, Xiaocheng Feng, Sicheng Ma, Lingyuan Zhang, Heng Gong, Weihong Zhong, and Bing Qin. Controllable text generation via probability density estimation in the latent space. arXiv preprint arXiv:2212.08307 , 2022.
- Jochen Hartmann, Mark Heitmann, Christian Siebert, and Christina Schamp. More than a feeling: Accuracy and application of sentiment analysis. International Journal of Research in Marketing , 40(1): 75-87, 2023. ISSN 0167-8116. doi: https://doi.org/10.1016/j.ijresmar.2022.05.005. URL https: //www.sciencedirect.com/science/article/pii/S0167811622000477 .
- Peter Hase, Mohit Bansal, Been Kim, and Asma Ghandeharioun. Does localization inform editing? surprising differences in causality-based localization vs. knowledge editing in language models, 2023.
- Evan Hernandez, Belinda Z. Li, and Jacob Andreas. Inspecting and editing knowledge representations in language models, 2023.
- Gabriel Ilharco, Marco Tulio Ribeiro, Mitchell Wortsman, Suchin Gururangan, Ludwig Schmidt, Hannaneh Hajishirzi, and Ali Farhadi. Editing models with task arithmetic, 2023.
- Di Jin, Zhijing Jin, Zhiting Hu, Olga Vechtomova, and Rada Mihalcea. Deep learning for text style transfer: A survey. Computational Linguistics , 48(1):155-205, March 2022. doi: 10.1162/coli_a_ 00426. URL https://aclanthology.org/2022.cl-1.6 .
- Daniel Khashabi, Xinxi Lyu, Sewon Min, Lianhui Qin, Kyle Richardson, Sean Welleck, Hannaneh Hajishirzi, Tushar Khot, Ashish Sabharwal, Sameer Singh, and Yejin Choi. Prompt waywardness: The curious case of discretized interpretation of continuous prompts. In Proceedings of the 2022 Conference of the North American Chapter of the Association for Computational Linguistics: Human Language Technologies , pp. 3631-3643, Seattle, United States, July 2022. Association for Computational Linguistics. doi: 10.18653/v1/2022.naacl-main.266. URL https://aclanthology.org/2022.naacl-main.266 .
- Anton Korinek. Language models and cognitive automation for economic research. Technical report, National Bureau of Economic Research, 2023.
- Anders Boesen Lindbo Larsen, Søren Kaae Sønderby, Hugo Larochelle, and Ole Winther. Autoencoding beyond pixels using a learned similarity metric, 2016.
- Brian Lester, Rami Al-Rfou, and Noah Constant. The power of scale for parameter-efficient prompt tuning, 2021.
- Juncen Li, Robin Jia, He He, and Percy Liang. Delete, retrieve, generate: A simple approach to sentiment and style transfer, 2018. URL https://arxiv.org/abs/1804.06437 .
- Kenneth Li, Aspen K. Hopkins, David Bau, Fernanda Viégas, Hanspeter Pfister, and Martin Wattenberg. Emergent world representations: Exploring a sequence model trained on a synthetic task, 2023a.
- Kenneth Li, Oam Patel, Fernanda Viégas, Hanspeter Pfister, and Martin Wattenberg. Inference-time intervention: Eliciting truthful answers from a language model, 2023b.
- Xiang Lisa Li and Percy Liang. Prefix-Tuning: Optimizing continuous prompts for generation, 2021.
- Sheng Liu, Lei Xing, and James Zou. In-context Vectors: Making in context learning more effective and controllable through latent space steering, 2023.
- Kaifeng Lyu, Haoyu Zhao, Xinran Gu, Dingli Yu, Anirudh Goyal, and Sanjeev Arora. Keeping llms aligned after fine-tuning: The crucial role of prompt templates, 2024.
- Andrew L. Maas, Raymond E. Daly, Peter T. Pham, Dan Huang, Andrew Y. Ng, and Christopher Potts. Learning word vectors for sentiment analysis. In Proceedings of the 49th Annual Meeting of the Association for Computational Linguistics: Human Language Technologies , pp. 142-150, Portland, Oregon, USA, June 2011. Association for Computational Linguistics. URL http: //www.aclweb.org/anthology/P11-1015 .
- Kevin Meng, David Bau, Alex Andonian, and Yonatan Belinkov. Locating and editing factual associations in GPT, 2023.
- Meta. Meta Llama 3. https://llama.meta.com/llama3, 2024.
- Paul Michel, Omer Levy, and Graham Neubig. Are sixteen heads really better than one? In H. Wallach, H. Larochelle, A. Beygelzimer, F. d'Alché-Buc, E. Fox, and R. Garnett (eds.), Advances in Neural Information Processing Systems , volume 32. Curran Associates, Inc., 2019. URL https://proceedings.neurips.cc/paper_files/paper/2019/ file/2c601ad9d2ff9bc8b282670cdd54f69f-Paper.pdf .
- Tomas Mikolov, Ilya Sutskever, Kai Chen, Greg S Corrado, and Jeff Dean. Distributed representations of words and phrases and their compositionality. In C.J. Burges, L. Bottou, M. Welling, Z. Ghahramani, and K.Q. Weinberger (eds.), Advances in Neural Information Processing Systems , volume 26. Curran Associates, Inc., 2013a. URL https://proceedings.neurips.cc/paper_ files/paper/2013/file/9aa42b31882ec039965f3c4923ce901b-Paper.pdf .
- Tomáš Mikolov, Wen-tau Yih, and Geoffrey Zweig. Linguistic regularities in continuous space word representations. In Proceedings of the 2013 conference of the north american chapter of the association for computational linguistics: Human language technologies , pp. 746-751, 2013b.
- Ulisse Mini, Peli Grietzer, Mrinank Sharma, Austin Meek, Monte MacDiarmid, and Alexander Matt Turner. Understanding and controlling a maze-solving policy network, 2023. URL https: //arxiv.org/abs/2310.08043 .
- Luca Moschella, Valentino Maiorca, Marco Fumero, Antonio Norelli, Francesco Locatello, and Emanuele Rodolà. Relative representations enable zero-shot latent space communication, 2023.
- Neel Nanda. Actually, othello-gpt has a linear emergent world representation. neelnanda.io/mechanistic-interpretability/othello, 2023.
- Christopher Olah. Distributed representations: Composition & superposition. https://transformercircuits.pub/2023/superposition-composition/index.html, 2023.
- Catherine Olsson, Nelson Elhage, Neel Nanda, Nicholas Joseph, Nova DasSarma, Tom Henighan, Ben Mann, Amanda Askell, Yuntao Bai, Anna Chen, et al. In-context learning and induction heads. arXiv preprint arXiv:2209.11895 , 2022.
- Kiho Park, Yo Joong Choe, and Victor Veitch. The linear representation hypothesis and the geometry of large language models. arXiv preprint arXiv:2311.03658 , 2023.
- Jonathan Pei, Kevin Yang, and Dan Klein. PREADD: prefix-adaptive decoding for controlled text generation. arXiv preprint arXiv:2307.03214 , 2023.
- Joshua Peterson, Stephan Meylan, and David Bourgin. Openwebtext. https://github.com/jcpeterson/openwebtext, 2018.
- Petroni, T. Rocktäschel, A. H. Miller, P. Lewis, A. Bakhtin, Y. Wu, and S. Riedel. Language models as knowledge bases? In In: Proceedings of the 2019 Conference on Empirical Methods in Natural Language Processing (EMNLP), 2019 , 2019.
- Xiangyu Qi, Yi Zeng, Tinghao Xie, Pin-Yu Chen, Ruoxi Jia, Prateek Mittal, and Peter Henderson. Fine-tuning aligned language models compromises safety, even when users do not intend to! arXiv preprint arXiv:2310.03693 , 2023.
- Alec Radford, Jeffrey Wu, Rewon Child, David Luan, Dario Amodei, Ilya Sutskever, et al. Language models are unsupervised multitask learners. OpenAI blog , 1(8):9, 2019.
- Marc'Aurelio Ranzato, Sumit Chopra, Michael Auli, and Wojciech Zaremba. Sequence level training with recurrent neural networks, 2016.
- Nils Reimers and Iryna Gurevych. Sentence-bert: Sentence embeddings using siamese bert-networks. arXiv preprint arXiv:1908.10084 , 2019.
- Taylor Shin, Yasaman Razeghi, Robert L. Logan IV, Eric Wallace, and Sameer Singh. AutoPrompt: Eliciting Knowledge from Language Models with Automatically Generated Prompts. In Proceedings of the 2020 Conference on Empirical Methods in Natural Language Processing (EMNLP) , pp. 4222-4235, Online, November 2020. Association for Computational Linguistics. doi: 10.18653/v1/ 2020.emnlp-main.346. URL https://aclanthology.org/2020.emnlp-main.346 .
- Aaron Sloman. The irrelevance of turing machines to artificial intelligence. In Matthias Scheutz (ed.), Computationalism: New Directions . MIT Press, 2002.
- Jan Strunk. nltk.tokenize.punkt module. https://www.nltk.org/api/nltk.tokenize.punkt.html, 2013.
- Nishant Subramani, Nivedita Suresh, and Matthew Peters. Extracting latent steering vectors from pretrained language models. In Findings of the Association for Computational Linguistics: ACL 2022 , pp. 566-581, Dublin, Ireland, May 2022. Association for Computational Linguistics. doi: 10.18653/v1/2022.findings-acl.48. URL https://aclanthology.org/2022. findings-acl.48 .
- Hugo Touvron, Thibaut Lavril, Gautier Izacard, Xavier Martinet, Marie-Anne Lachaux, Timothée Lacroix, Baptiste Rozière, Naman Goyal, Eric Hambro, Faisal Azhar, Aurelien Rodriguez, Armand Joulin, Edouard Grave, and Guillaume Lample. LLaMA: Open and efficient foundation language models, 2023.
- Ashish Vaswani, Noam Shazeer, Niki Parmar, Jakob Uszkoreit, Llion Jones, Aidan N Gomez, Ł ukasz Kaiser, and Illia Polosukhin. Attention is all you need. In I. Guyon, U. Von Luxburg, S. Bengio, H. Wallach, R. Fergus, S. Vishwanathan, and R. Garnett (eds.), Advances in Neural Information Processing Systems , volume 30. Curran Associates, Inc., 2017. URL https://proceedings.neurips.cc/paper_files/paper/2017/ file/3f5ee243547dee91fbd053c1c4a845aa-Paper.pdf .
- Ben Wang and Aran Komatsuzaki. GPT-J-6B: 6B jax-based transformer. https://github.com/kingoflolz/mesh-transformer-jax#gpt-j-6b, 2021.
- Li Wang, Xi Chen, XiangWen Deng, Hao Wen, MingKe You, WeiZhi Liu, Qi Li, and Jian Li. Prompt engineering in consistency and reliability with the evidence-based guideline for llms. npj Digital Medicine , 7(1):41, 2024.
- Jason Wei, Xuezhi Wang, Dale Schuurmans, Maarten Bosma, Fei Xia, Ed Chi, Quoc V Le, Denny Zhou, et al. Chain-of-thought prompting elicits reasoning in large language models. Advances in neural information processing systems , 35:24824-24837, 2022.
- Tom White. Sampling generative networks, 2016.
- Suhang Wu, Minlong Peng, Yue Chen, Jinsong Su, and Mingming Sun. Eva-KELLM: A new benchmark for evaluating knowledge editing of LLMs, 2023.
- Kevin Yang and Dan Klein. FUDGE: Controlled text generation with future discriminators. In Kristina Toutanova, Anna Rumshisky, Luke Zettlemoyer, Dilek Hakkani-Tur, Iz Beltagy, Steven Bethard, Ryan Cotterell, Tanmoy Chakraborty, and Yichao Zhou (eds.), Proceedings of the 2021 Conference of the North American Chapter of the Association for Computational Linguistics: Human Language Technologies , pp. 3511-3535, Online, June 2021. Association for Computational Linguistics. doi: 10.18653/v1/2021.naacl-main.276. URL https://aclanthology.org/ 2021.naacl-main.276 .
- Xi Ye and Greg Durrett. The unreliability of explanations in few-shot prompting for textual reasoning. In S. Koyejo, S. Mohamed, A. Agarwal, D. Belgrave, K. Cho, and A. Oh (eds.), Advances in Neural Information Processing Systems , volume 35, pp. 30378-30392. Curran Associates, Inc., 2022. URL https://proceedings.neurips.cc/paper_files/paper/ 2022/file/c402501846f9fe03e2cac015b3f0e6b1-Paper-Conference.pdf .
- Hanqing Zhang, Haolin Song, Shaoyu Li, Ming Zhou, and Dawei Song. A survey of controllable text generation using transformer-based pre-trained language models. arXiv preprint arXiv:2201.05337 , 2022a.
- Ningyu Zhang, Yunzhi Yao, Bozhong Tian, Peng Wang, Shumin Deng, Mengru Wang, Zekun Xi, Shengyu Mao, Jintian Zhang, Yuansheng Ni, Siyuan Cheng, Ziwen Xu, Xin Xu, Jia-Chen Gu, Yong Jiang, Pengjun Xie, Fei Huang, Lei Liang, Zhiqiang Zhang, Xiaowei Zhu, Jun Zhou, and Huajun Chen. A comprehensive study of knowledge editing for large language models, 2024.
- Susan Zhang, Stephen Roller, Naman Goyal, Mikel Artetxe, Moya Chen, Shuohui Chen, Christopher Dewan, Mona Diab, Xian Li, Xi Victoria Lin, Todor Mihaylov, Myle Ott, Sam Shleifer, Kurt Shuster, Daniel Simig, Punit Singh Koura, Anjali Sridhar, Tianlu Wang, and Luke Zettlemoyer. OPT: Open pre-trained transformer language models, 2022b.
- Tianqi Zhong, Quan Wang, Jingxuan Han, Yongdong Zhang, and Zhendong Mao. Air-Decoding: Attribute distribution reconstruction for decoding-time controllable text generation. arXiv preprint arXiv:2310.14892 , 2023.
- Yongchao Zhou, Andrei Ioan Muresanu, Ziwen Han, Keiran Paster, Silviu Pitis, Harris Chan, and Jimmy Ba. Steering large language models using APE. In NeurIPS ML Safety Workshop , 2022. URL https://openreview.net/forum?id=JjvNzMOiBEp .
- Daniel M. Ziegler, Nisan Stiennon, Jeffrey Wu, Tom B. Brown, Alec Radford, Dario Amodei, Paul Christiano, and Geoffrey Irving. Fine-tuning language models from human preferences, 2019.
- Andy Zou, Long Phan, Sarah Chen, James Campbell, Phillip Guo, Richard Ren, Alexander Pan, Xuwang Yin, Mantas Mazeika, Ann-Kathrin Dombrowski, Shashwat Goel, Nathaniel Li, Michael J. Byun, Zifan Wang, Alex Mallen, Steven Basart, Sanmi Koyejo, Dawn Song, Matt Fredrikson, J. Zico Kolter, and Dan Hendrycks. Representation engineering: A top-down approach to ai transparency, 2023.

## GLOSSAR

- **Activation engineering** — “The inference-time modification of activations in order to control” (steer) model outputs.
- **Activation Addition (ActAdd)** — The introduced technique that contrasts intermediate activations on prompt pairs to compute a steering vector, tactically added during the forward pass.
- **Steering vector** — The activation-difference vector (h+l − h−l) computed from a contrast pair of prompts, acting like a "virtual bias term" when added to the forward pass.
- **Elicitation overhang** — The hypothesized gap between a model's full capabilities and what known interventions (like prompting) can elicit.
- **Injection coefficient (c)** — The hyperparameter rescaling “the steering vector's contribution to the residual stream”, representing intervention strength.
- **Intervention/injection layer (l)** — The Transformer layer at whose input the steering vector is added.
- **Sequence alignment (a)** — The sequence position at which the steering vector activations are aligned with the user-prompt activations (fixed at a = 1, "front" addition).
- **Residual stream** — The sequence “of intermediate activation vectors processed by each” Transformer layer, which ActAdd manipulates.
- **Contrast pair / steering prompt pair (p+, p−)** — Two otherwise-similar prompts differing along the target dimension (e.g. 'Love' vs. 'Hate'), used to compute the steering vector.
- **Perplexity ratio** — The relative predictive performance of ActAdd versus an unmodified model, used to measure targeted steering effects.
- **Ballistic vs. online steering** — A distinction (following Sloman 2002) between steering once at train time (finetuning) and steering repeatedly at inference time (ActAdd).
