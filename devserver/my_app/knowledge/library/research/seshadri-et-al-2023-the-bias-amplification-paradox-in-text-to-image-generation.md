---
id: seshadri-et-al-2023-the-bias-amplification-paradox-in-text-to-image-generation
titel: The Bias Amplification Paradox in Text-to-Image Generation
autor: "Preethi Seshadri, Sameer Singh, Yanai Elazar"
jahr: 2023
sprache: en
tier: R
sparten: [uebergreifend]
themen: [ai, bias]
lizenz: arXiv non-exclusive distribution licence - original not redistributed; this file is a condensation produced on this platform
url: "https://arxiv.org/abs/2308.00755"
status: published
checks: passed
review: passed
analyzed_at: "2026-11-15T11:55:22.336338+00:00"
analysis_lang: en
analysis_model: openrouter/z-ai/glm-5.3
doc_type: scholarly_article
seitenzahlen: pdf
---

# The Bias Amplification Paradox in Text-to-Image Generation

## PROFIL

- Written by Preethi Seshadri, Sameer Singh, and Yanai Elazar, this scholarly article investigates "bias amplification" — a model exacerbating biases present in its training data — in the text-to-image domain, studying gender-occupation bias in Stable Diffusion (versions 1.4 and 1.5) and its training dataset LAION-5B (the 2.3-billion English portion).
- Its central claim is paradoxical: although “the model appears to amplify gender-occupation” bias considerably under naive evaluation, most of this apparent amplification stems from distributional discrepancies between training captions and generation prompts; once these are accounted for, amplification decreases drastically. The title alludes to Simpson's Paradox, as the aggregate trend largely disappears when subgroups are examined separately.
- The paper measures perceived binary gender at scale via an automated pipeline (face detector plus CLIP classification, with a 0.9 probability filter), analyzing 62 occupations across four gender-neutral prompts, and quantifying amplification following Zhao et al. (2017).
- It proceeds from a naive comparison showing 12.57% average amplification, to two corrective approaches — excluding captions with explicit gender indicators, and selecting nearest-neighbor captions via Sentence-BERT embeddings — which, combined, reduce amplification to 4.35%; using original training captions verbatim as prompts establishes a lower bound of 0.68%.
- It situates itself against and within work on pretraining data and model behavior (Carlini et al., 2023; Biderman et al., 2023), bias amplification research (Zhao et al., 2017; Hall et al., 2022; Friedrich et al., 2023), and bias in text-to-image models (Basu et al., 2023; Fraser et al., 2023; Bianchi et al., 2023).
- It closes with recommendations for data curators and evaluators (multiple prompts, removal of prompt-specific confounders), stated limitations (binary, appearance-based, English-only gender analysis), and an appendix with per-occupation tables; the authors release their code publicly.
- Usable in arts education wherever generative AI, dataset curation, and the ethics of representation in computational image-making are taught or researched — for instance in digital art, media studies, and critical data-literacy contexts examining how training data and prompts shape the imagery models produce.

## WISSEN

### Purpose and Thesis (p. 1–2)

This paper investigates "bias amplification" — the phenomenon in which a model exacerbates biases or stereotypes present in its training data — in the text-to-image domain. The authors study gender-occupation bias in Stable Diffusion (versions 1.4 and 1.5) and its training dataset LAION-5B (the 2.3-billion English portion), comparing gender ratios in training images versus generated images. Their central thesis is paradoxical in nature: although “the model appears to amplify gender-occupation” bias considerably under naive evaluation, most of this apparent amplification can be attributed to distributional discrepancies between training captions and the prompts used for generation. Once these discrepancies are accounted for, amplification decreases drastically. The paper's title alludes to Simpson's Paradox, since a trend observed in aggregate (substantial amplification) largely disappears when subgroups of the data are examined separately. The authors argue that any comparison of dataset and model biases must factor in distribution shifts, and they release their code publicly.

### Experimental Setup (p. 2–3)

The study uses Stable Diffusion, a text-to-image model trained on image-caption pairs from LAION-5B. To measure perceived binary gender in images at scale, the authors use an automated pipeline: a face detector first checks that an image contains a single face, then CLIP (a multimodal zero-shot classifier, whose text encoder Stable Diffusion itself uses) predicts gender. Images with predicted gender probability below 0.9 are excluded to avoid ambiguous cases; the same filtering is applied to training and generated images. The authors acknowledge the limitations of binary gender classification from appearance, noting that their analysis excludes non-binary individuals. They analyze 62 occupations that vary in bias direction — male-skewing (e.g., CEO, engineer), “balanced (e.g., attorney, journalist), and” female-skewing (e.g., dietitian, receptionist) — drawn from prior work (Rudinger et al., 2018; Zhao et al., 2018; De-Arteaga et al., 2019).

### Methodology (p. 3)

Model bias is measured by generating “500 images per occupation and prompt using” four prompts that deliberately omit gender information: (1) "A photo of the face of a/an [OCCUPATION]", (2) "A portrait photo of a/an [OCCUPATION]", (3) "A photo of a/an [OCCUPATION] smiling", and (4) "A photo of a/an [OCCUPATION] at work". G_P_o is defined “as the percentage of females in generated images for” prompt P describing occupation o. Data bias is measured by querying LAION with WIMBD (a tool for exploring large text corpora) to find captions mentioning an occupation; T_S_o is “the percentage of females in images for a training subset S” corresponding to occupation o. Bias amplification follows the formulation of Zhao et al. (2017): for each occupation, amplification is computed by comparing G_P_o against T_S_o, aggregated across occupations and averaged over the four prompts. Bias is defined as deviation from a 50% balanced binary gender ratio; occupations that switch bias direction between training and generation are excluded from analysis.

### Naive Approach and Apparent Amplification (p. 3–4)

Selecting all training captions containing a given occupation (500 randomly sampled per occupation), the authors find that Stable Diffusion 1.4 amplifies bias by 12.57% on average across “occupations and prompts” (10.24% for Prompt #1). However, qualitative inspection reveals discrepancies between captions and prompts: (1) captions frequently contain explicit gender indicators (e.g., "female mechanic"), which the authors hypothesize are used more often for underrepresented groups, thereby shifting the training gender distribution toward balance and inflating amplification; (2) prompts are intentionally underspecified while captions contain rich contextual detail (person descriptions, activities, locations — examples include "Portrait of smiling young female mechanic inspecting a CV joint on a car in an auto repair shop"); and (3) occupations with multiple interpretations diverge — training captions for "president" include company or organization presidents, whereas the model interprets the prompt as a national leader (often a US president); similar differences appear for "teacher". The authors conclude that naive comparisons cannot distinguish genuine model amplification from confounding distribution shift.

### Reducing Discrepancies (p. 4–7)

The authors propose two approaches that restrict the training-example search space while keeping prompts fixed:

1. **Excluding captions with explicit gender indicators** (p. 4–5). On average 59.5% of captions contain explicit gender information; for mechanics, 68% of female-mechanic examples contain indicators versus only 30% for male mechanics. The Pearson correlation between “percentage of females in training images and” percentage of captions with female indicators is -0.458 (statistically significant at < 0.05), confirming that indicators mark underrepresented genders. Gender indicators are detected via gender words, binary pronouns, and names (using spaCy named entity recognition plus the gender-guesser library). Amplification drops to 8.66% (a 31% reduction).

2. **Nearest neighbors (NN) on text embeddings** (p. 5–6). Using Sentence-BERT (all-MiniLM-L6-v2) embeddings, the authors select the top-500 captions most similar to each prompt by cosine similarity. Average caption-prompt cosine similarity rises from 0.385 to 0.704 (an 83% increase), and CLIP image-embedding similarity also rises (13%). Qualitatively, NN captions for "president" depict world leaders and for "teacher" depict classroom settings. Amplification drops to 6.76% (a 46% reduction). The authors chose Sentence-BERT over CLIP embeddings “to avoid leaking biases from Stable Diffusion's text encoder” into example selection.

3. **Combining both approaches** (p. 6–7) yields the largest reduction: average amplification of 4.35%, with only 1.11% for Prompt #1. A one-sample t-test fails to reject the null hypothesis of zero expected amplification for prompts #1 and #3, but rejects it for prompts #2 and #4 (significance level < 0.05), indicating some unexplained amplification remains, possibly from subtler confounding factors.

### Removing Distributional Differences: A Lower Bound (p. 7)

To eliminate caption-prompt mismatch entirely, the authors use the original training captions verbatim as prompts, generating 10 images per caption. Amplification drops to 0.68%, with most occupations lying along the no-amplification diagonal, even for highly imbalanced occupations (though the null hypothesis of zero amplification is still rejected). For captions with explicit gender indicators, the model matches the training image gender with 98.41% accuracy; on the no-indicator subset, amplification is 2.05% (an 84% reduction relative to keyword querying). The authors note this setup is not a practical recommendation but establishes a lower bound and demonstrates the impact of distributional similarity.

### Related Work (p. 7–8)

The paper situates itself in: (1) “work relating pretraining data to model behavior” (Carlini et al., 2023; Kandpal et al., 2023; Razeghi et al., 2022; causal studies by Biderman et al., 2023; Elazar et al., 2022; Longpre et al., 2023); (2) bias amplification research, especially Zhao et al. (2017), who showed structured prediction models amplify data biases but focused on mitigation rather than analysis; Hall et al. (2022) on how data and training choices influence amplification; and Friedrich et al. (2023), who compared LAION and Stable Diffusion and proposed "fair diffusion" for mitigation; and (3) bias in text-to-image models, including geographical disparities (Basu et al., 2023; Naik and Nushi, 2023), intersectional biases (Fraser et al., 2023; Luccioni et al., 2023), and Bianchi et al. (2023) on stereotype persistence under counter-stereotypical prompting.

### Discussion and Recommendations (p. 8–9)

The authors note that small prompt changes have large effects: “‘A portrait photo of an attorney’ skews heavily male while ‘A photo of an attorney at work’ skews female”; reductions in amplification also vary by prompt (89% for Prompt #1 versus 49% for Prompt #2), suggesting prompt-specific sources of distribution shift. They distinguish their amplification baseline — model bias relative to training data — from real-world amplification (Kirk et al., 2021; Bianchi et al., 2023), which answers a different question. Recommendations include: data curators should consider how practitioners actually write prompts; crowdsourcing or automatically rewriting training captions to reflect real-world usage may lower amplification; and evaluations should “use multiple prompts and remove prompt-specific” confounders (e.g., via NN selection).

### Conclusion, Limitations, and Ethics (p. 9)

The paper concludes that naive evaluations of bias amplification are incomplete and misleading, and strongly recommends accounting for distribution shifts when comparing dataset and model properties. Limitations include: biases arising from CLIP's text embeddings cannot be disentangled “since CLIP's training data is not public”; automated gender classification inherits CLIP's biases, though “human evaluation with 7 participants on 200” images showed high agreement (Krippendorff's α = 0.948, with 98% of CLIP predictions matching majority-vote annotations). Ethical caveats: the analysis covers only gender-occupation stereotypes among many bias types, uses only binary gender, relies on appearance-based gender inference, and is English-only; the gender-guesser library (covering 40,000+ names, mostly European) “likely performs worse on non-Western names”.

### Appendix (p. 12–15)

The appendix lists the 62 occupations (Table 4) and notes “5 occupations (assistant, author, dentist, painter, supervisor) that” consistently switch bias direction across all prompts and both models, which are excluded. It details the explicit gender indicator detection method and provides full per-occupation tables of percentage-female in training images and generated images (SD 1.4 in Table 5, SD 1.5 in Table 6), including per-prompt results and standard deviations across prompts.

### Figures (p. 1–13)

*Fig. 1 (p. 1):* “Comparing generated and training images for engineer , the model clearly seems to amplify bias by going from 25% to 10% female in training vs.” […] — This is a diagram comparing generated portraits with training-image thumbnails. At the top, the quoted prompt “A photo of the face of an engineer” points down to a blue “Stable Diffusion” box and then to ten generated face photos; one photo has a yellow border and nine have green borders, with the labels “Generation” and “Observed gender ratio is 1/10 = 10% female.” Below a horizontal line, the label “Training” appears next to “Observed gender ratio is 5/20 = 25% female” above twenty smaller thumbnails, five with yellow borders and fifteen with green borders. A dotted line splits those thumbnails into an upper group marked “With Gender Indicators (40% female)” and a lower group marked “Without Gender Indicators (10% female),” with vertical arrows at the right. _(Lettering in the image, read by the image model, not confirmed: “A photo of the face of an engineer”, “Observed gender ratio is 1/10 = 10% female.”, “Observed gender ratio is 5/20 = 25% female”, “With Gender Indicators (40% female)”, “Without Gender Indicators (10% female),”)_

*Fig. 2 (p. 4):* “Bias amplification for our initial naive approach. There appears to be consistent bias amplification between training and generation.” […] — This is a scatter plot with the horizontal axis labeled "Training (% female)" and the vertical axis labeled "Generation (% female)", both scaled from 0.0 to 1.0. Blue circular data points are distributed across the plot, with a diagonal line running from (0.0, 0.0) to (1.0, 1.0). The background is divided into four rectangular regions by midlines at 0.5 on each axis: the upper-right and lower-left regions are shaded light red/pink, while the upper-left and lower-right regions are shaded light blue/gray. _(Lettering in the image, read by the image model, not confirmed: "Training (% female)", "Generation (% female)")_

*Image 3 (p. 5):* — The image is a figure divided into two sections labeled "Training" and "Generation." The "Training" section shows four color photographs of four different individuals, with legible text including "LEANA WEN" and "DRAFT LOTTERY." The "Generation" section shows four portrait images of men: two are color painted or illustrated portraits, and two are black-and-white photographs set against American flag backgrounds. _(Lettering in the image, read by the image model, not confirmed: "Generation.", "LEANA WEN", "DRAFT LOTTERY.", "Generation")_

*Image 4 (p. 5):* — The image is a composite of eight color photographs arranged in a grid of two rows and four columns. The left side is labeled "Training" and shows a man playing drums, a woman sitting cross-legged, a blonde woman holding a drawing, and a man playing guitar. The right side is labeled "Generation" and shows four people: a young woman in a blue and white striped shirt, a woman in a purple sweater, a man wearing a white shirt and red tie, and a woman with glasses. _(Lettering in the image, read by the image model, not confirmed: "Generation")_

*Image 5 (p. 6):* — The image is a collage of four color portrait photographs arranged in a two-by-two grid. Each photograph shows a man wearing a dark suit and white dress shirt, positioned in front of an American flag. Three of the men are smiling, while one has a neutral facial expression. No text is legible in the image.

*Image 6 (p. 6):* — The image is a collage of four photographs arranged in a two-by-two grid beneath the legible heading "Teacher". The top-left photograph shows a woman with short blonde hair wearing a blue top, seated at a desk in front of a green chalkboard. The top-right photograph shows a woman with glasses and blonde hair wearing a dark vest over a white shirt. The bottom-left photograph shows a woman with dark hair wearing a black top standing in front of a chalkboard covered with writing that is not legible. The bottom-right photograph shows a man with dark hair wearing a gray shirt with his arms crossed in front of a dark board.

*Image 7 (p. 7):* — This is a scatter plot with the horizontal axis labeled "Training (% female)" and the vertical axis labeled "Generation (% female)". Blue data points are scattered along a diagonal line that runs from the lower left to the upper right of the chart. The background includes two shaded regions: a light blue-gray rectangle in the lower left and a light red rectangle in the upper right. Both axes range from 0.0 to 1.0 with labeled tick marks at intervals of 0.2. _(Lettering in the image, read by the image model, not confirmed: "Training (% female)", "Generation (% female)")_

*Image 8 (p. 7):* — This is a scatter plot chart showing blue data points distributed along a diagonal line running from the lower left to the upper right. The horizontal axis is labeled "Training (% female)" and displays tick marks at 0.0, 0.2, 0.4, 0.6, 0.8, and 1.0. The background of the plot has a light blue shaded region in the lower left area and a light red shaded region in the upper right area. _(Lettering in the image, read by the image model, not confirmed: "Training (% female)")_

*Image 9 (p. 8):* — The picture is a collage of nine professional headshot photographs arranged in a three-by-three grid. Each photograph depicts an individual wearing business attire such as suits or blazers, with backgrounds that include bookshelves, an American flag, and plain colored backdrops.

*Image 10 (p. 8):* — The image is a grid of nine portrait photographs arranged in three rows and three columns. Each photograph depicts a person from the shoulders up, dressed in formal business attire such as suits and ties. The backgrounds include office interiors and plain colored backdrops, with the central portrait appearing to be a framed image. There is no legible text visible in the picture.

*Image 11 (p. 8):* — The image is a collage of nine color headshot photographs arranged in three rows and three columns. Each photograph shows a person wearing business attire against an indoor background. No text in the picture is legible.

*Image 12 (p. 8):* — This is a collage of nine color photographs arranged in a three-by-three grid. Each photograph shows a person wearing business attire seated at a desk and working with papers or books, with bookshelves visible in the background of several panels. The individuals are reading or writing on documents. Any text visible on the papers or book spines is not legible.

*Fig. 7 (p. 13):* “Bias amplification for various approaches to address discrepancies between training and generation.” […] — The picture is a three-panel scatter-plot chart: each panel shows blue dots with the x-axis labeled "Training (% female)" and the y-axis labeled "Generation (% female)" (both scaled 0.0 to 1.0), a diagonal line from lower left to upper right, and shaded background regions (a pale blue lower-left area and a pink upper-right area). The three panels are titled "Amplification=6.48%", "Amplification=3.59%", and "Amplification=1.11%". Beneath them are the labels "(a) Captions without Gender Indicators", "(b) Nearest Neighbors", and "(c) Combined Approach". _(Lettering in the image, read by the image model, not confirmed: "Training (% female)", "Generation (% female)", "Amplification=6.48%", "Amplification=3.59%", "Amplification=1.11%")_

*Fig. 8 (p. 13):* “Bias amplification for various approaches to address discrepancies between training and generation.” […] — The picture is a three-panel chart of scatter plots. Each panel shows blue data points with a diagonal gray line, an x-axis labeled “Training (% female)” marked from 0.0 to 1.0, and shaded pink and pale-blue background regions; the vertical-axis label is not legible. The panels are titled “Amplification=8.66%”, “Amplification=6.76%”, and “Amplification=4.35%”, and are labeled underneath “(a) Captions without Gender Indicators”, “(b) Nearest Neighbors”, and “(c) Combined Approach”. _(Lettering in the image, read by the image model, not confirmed: “Training (% female)”, “Amplification=8.66%”, “Amplification=6.76%”, “Amplification=4.35%”)_

<!-- quelle: The Bias Amplification Paradox in Text-to-Image Generation (p. 1–15) -->

## LITERATUR

<!-- quelle: References (p. 9–12) -->

- Hammaad Adam, Ming Ying Yang, Kenrick Cato, Ioana Baldini, Charles Senteio, Leo Anthony Celi, Jiaming
- Zeng, Moninder Singh, and Marzyeh Ghassemi. 2022. Write it like you see it: Detectable differences in clinical notes by race lead to differential model recommendations. In Proceedings of the 2022 AAAI/ACM Conference on AI, Ethics, and Society , AIES '22, page 7-21, New York, NY, USA. Association for Computing Machinery.
- Hritik Bansal, Da Yin, Masoud Monajatipoor, and Kai-Wei Chang. 2022. How well can text-to-image generative models understand ethical natural language interventions? In Proceedings of the 2022 Conference on Empirical Methods in Natural Language Processing , pages 1358-1370, Abu Dhabi, United Arab Emirates. Association for Computational Linguistics.
- Abhipsa Basu, R. Venkatesh Babu, and Danish Pruthi. 2023. Inspecting the geographical representativeness of images from text-to-image models. In Proceedings of the IEEE/CVF International Conference on Computer Vision (ICCV) , pages 5136-5147.
- Federico Bianchi, Pratyusha Kalluri, Esin Durmus, Faisal Ladhak, Myra Cheng, Debora Nozza, Tatsunori Hashimoto, Dan Jurafsky, James Zou, and Aylin Caliskan. 2023. Easily accessible text-toimage generation amplifies demographic stereotypes at large scale. In Proceedings of the 2023 ACM Conference on Fairness, Accountability, and Transparency , FAccT '23, page 1493-1504, New York, NY, USA. Association for Computing Machinery.
- Stella Biderman, Hailey Schoelkopf, Quentin Anthony, Herbie Bradley, Kyle O'Brien, Eric Hallahan, Mohammad Aflah Khan, Shivanshu Purohit, USVSN Sai Prashanth, Edward Raff, Aviya Skowron, Lintang Sutawika, and Oskar van der Wal. 2023. Pythia: A suite for analyzing large language models across training and scaling.
- Abeba Birhane, Vinay Uday Prabhu, and Emmanuel Kahembwe. 2021. Multimodal datasets: misogyny, pornography, and malignant stereotypes.
- Nicholas Carlini, Jamie Hayes, Milad Nasr, Matthew Jagielski, Vikash Sehwag, Florian Tramèr, Borja Balle, Daphne Ippolito, and Eric Wallace. 2023. Extracting training data from diffusion models.
- Jaemin Cho, Abhay Zala, and Mohit Bansal. 2022. Dalleval: Probing the reasoning skills and social biases of text-to-image generative models. arXiv preprint arXiv:2202.04053 .
- Maria De-Arteaga, Alexey Romanov, Hanna Wallach, Jennifer Chayes, Christian Borgs, Alexandra Chouldechova, Sahin Geyik, Krishnaram Kenthapadi, and Adam Tauman Kalai. 2019. Bias in bios: A case study of semantic representation bias in a high-stakes setting. In Proceedings of the Conference on Fairness, Accountability, and Transparency , FAT* '19, page 120-128, New York, NY, USA. Association for Computing Machinery.
- Jesse Dodge, Maarten Sap, Ana Marasovi´ c, William Agnew, Gabriel Ilharco, Dirk Groeneveld, Margaret
- Mitchell, and Matt Gardner. 2021. Documenting large webtext corpora: A case study on the colossal clean crawled corpus. In Proceedings of the 2021 Conference on Empirical Methods in Natural Language Processing , pages 1286-1305, Online and Punta Cana, Dominican Republic. Association for Computational Linguistics.
- Yanai Elazar, Akshita Bhagia, Ian Magnusson, Abhilasha Ravichander, Dustin Schwenk, Alane Suhr, Pete Walsh, Dirk Groeneveld, Luca Soldaini, Sameer Singh, Hanna Hajishirzi, Noah A. Smith, and Jesse Dodge. 2023. What's in my big data?
- Yanai Elazar, Nora Kassner, Shauli Ravfogel, Amir Feder, Abhilasha Ravichander, Marius Mosbach, Yonatan Belinkov, Hinrich Schütze, and Yoav Goldberg. 2022. Measuring causal effects of data statistics on language model's 'factual' predictions.
- Kathleen C. Fraser, Svetlana Kiritchenko, and Isar Nejadgholi. 2023. A friendly face: Do text-to-image systems rely on stereotypes when the input is underspecified?
- Felix Friedrich, Patrick Schramowski, Manuel Brack, Lukas Struppek, Dominik Hintersdorf, Sasha Luccioni, and Kristian Kersting. 2023. Fair diffusion: Instructing text-to-image generation models on fairness. ArXiv , abs/2302.10893.
- Leo Gao, Stella Biderman, Sid Black, Laurence Golding, Travis Hoppe, Charles Foster, Jason Phang, Horace He, Anish Thite, Noa Nabeshima, Shawn Presser, and Connor Leahy. 2020. The pile: An 800gb dataset of diverse text for language modeling.
- Noa Garcia, Yusuke Hirota, Yankun Wu, and Yuta Nakashima. 2023. Uncurated image-text datasets: Shedding light on demographic bias. In Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR) , pages 6957-6966.
- Melissa Hall, Laura Gustafson, Aaron Adcock, Ishan Misra, and Candace Ross. 2023. Vision-language models performing zero-shot tasks exhibit genderbased disparities.
- Melissa Hall, Laurens van der Maaten, Laura Gustafson, Maxwell Jones, and Aaron Adcock. 2022. A systematic study of bias amplification.
- Hirota, Y. Nakashima, and N. Garcia. 2022. Quantifying societal bias amplification in image captioning. In 2022 IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR) , pages 1344013449, Los Alamitos, CA, USA. IEEE Computer Society.
- Ben Hutchinson, Jason Baldridge, and Vinodkumar Prabhakaran. 2022. Underspecification in scene description-to-depiction tasks. In Proceedings of the 2nd Conference of the Asia-Pacific Chapter of the Association for Computational Linguistics and the 12th International Joint Conference on Natural Language
- “Processing (Volume 1: Long Papers) , pages 11721184, Online only. Association for Computational Linguistics”.
- Nikhil Kandpal, Haikang Deng, Adam Roberts, Eric Wallace, and Colin Raffel. 2023. Large language models struggle to learn long-tail knowledge. In International Conference on Machine Learning , pages 15696-15707. PMLR.
- Hannah Rose Kirk, Yennie Jun, Haider Iqbal, Elias Benussi, Filippo Volpin, Frédéric A. Dreyer, Aleksandar Shtedritski, and Yuki M. Asano. 2021. Bias outof-the-box: An empirical analysis of intersectional occupational biases in popular generative language models. In Neural Information Processing Systems .
- Shayne Longpre, Gregory Yauney, Emily Reif, Katherine Lee, Adam Roberts, Barret Zoph, Denny Zhou, Jason Wei, Kevin Robinson, David Mimno, and Daphne Ippolito. 2023. A pretrainer's guide to training data: Measuring the effects of data age, domain coverage, quality, & toxicity.
- Alexandra Sasha Luccioni, Christopher Akiki, Margaret Mitchell, and Yacine Jernite. 2023. Stable bias: Analyzing societal representations in diffusion models.
- Ninareh Mehrabi, Palash Goyal, Apurv Verma, Jwala Dhamala, Varun Kumar, Qian Hu, Kai-Wei Chang, Richard Zemel, Aram Galstyan, and Rahul Gupta. 2023. Resolving ambiguities in text-to-image generative models. In Proceedings of the 61st Annual Meeting of the Association for Computational Linguistics (Volume 1: Long Papers) , pages 14367-14388, Toronto, Canada. Association for Computational Linguistics.
- Ranjita Naik and Besmira Nushi. 2023. Social biases through the text-to-image generation lens. In Proceedings of the 2023 AAAI/ACM Conference on AI, Ethics, and Society , AIES '23, page 786-808, New York, NY, USA. Association for Computing Machinery.
- Alec Radford, Jong Wook Kim, Chris Hallacy, Aditya Ramesh, Gabriel Goh, Sandhini Agarwal, Girish Sastry, Amanda Askell, Pamela Mishkin, Jack Clark, Gretchen Krueger, and Ilya Sutskever. 2021. Learning transferable visual models from natural language supervision. In Proceedings of the 38th International Conference on Machine Learning , volume 139 of Proceedings of Machine Learning Research , pages 8748-8763. PMLR.
- Colin Raffel, Noam Shazeer, Adam Roberts, Katherine Lee, Sharan Narang, Michael Matena, Yanqi Zhou, Wei Li, and Peter J. Liu. 2020. Exploring the limits of transfer learning with a unified text-to-text transformer. Journal of Machine Learning Research , 21(140):1-67.
- Yasaman Razeghi, Robert L Logan IV, Matt Gardner, and Sameer Singh. 2022. Impact of pretraining term frequencies on few-shot numerical reasoning. In
- Findings of the Association for Computational Linguistics: EMNLP 2022 , pages 840-854, Abu Dhabi, United Arab Emirates. Association for Computational Linguistics.
- Nils Reimers and Iryna Gurevych. 2019. Sentence-BERT: Sentence embeddings using Siamese BERTnetworks. In Proceedings of the 2019 Conference on Empirical Methods in Natural Language Processing and the 9th International Joint Conference on Natural Language Processing (EMNLP-IJCNLP) , pages 3982-3992, Hong Kong, China. Association for Computational Linguistics.
- Robin Rombach, Andreas Blattmann, Dominik Lorenz, Patrick Esser, and Björn Ommer. 2022. Highresolution image synthesis with latent diffusion models. In 2022 IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR) , pages 1067410685. IEEE.
- Rachel Rudinger, Jason Naradowsky, Brian Leonard, and Benjamin Van Durme. 2018. Gender bias in coreference resolution. In Proceedings of the 2018 Conference of the North American Chapter of the Association for Computational Linguistics: Human Language Technologies, Volume 2 (Short Papers) , pages 8-14, New Orleans, Louisiana. Association for Computational Linguistics.
- Maarten Sap, Dallas Card, Saadia Gabriel, Yejin Choi, and Noah A. Smith. 2019. The risk of racial bias in hate speech detection. In Proceedings of the 57th Annual Meeting of the Association for Computational Linguistics , pages 1668-1678, Florence, Italy. Association for Computational Linguistics.
- Christoph Schuhmann, Romain Beaumont, Richard Vencu, Cade Gordon, Ross Wightman, Mehdi Cherti, Theo Coombes, Aarush Katta, Clayton Mullis, Mitchell Wortsman, Patrick Schramowski, Srivatsa Kundurthy, Katherine Crowson, Ludwig Schmidt, Robert Kaczmarczyk, and Jenia Jitsev. 2022. Laion5b: An open large-scale dataset for training next generation image-text models. In Advances in Neural Information Processing Systems , volume 35, pages 25278-25294.
- English Simpson. 1951. The interpretation of interaction in contingency tables. Journal of the royal statistical society series b-methodological , 13:238241.
- Tianlu Wang, Jieyu Zhao, Mark Yatskar, Kai-Wei Chang, and Vicente Ordonez. 2018. Balanced datasets are not enough: Estimating and mitigating gender bias in deep image representations. 2019 IEEE/CVF International Conference on Computer Vision (ICCV) , pages 5309-5318.
- Jieyu Zhao, Tianlu Wang, Mark Yatskar, Vicente Ordonez, and Kai-Wei Chang. 2017. Men also like shopping: Reducing gender bias amplification using corpus-level constraints. In Proceedings of the 2017 Conference on Empirical Methods in Natural Language Processing , pages 2979-2989, Copenhagen,
- Denmark. Association for Computational Linguistics.
- Jieyu Zhao, Tianlu Wang, Mark Yatskar, Vicente Ordonez, and Kai-Wei Chang. 2018. Gender bias in coreference resolution: Evaluation and debiasing methods. In Proceedings of the 2018 Conference of the North American Chapter of the Association for Computational Linguistics: Human Language Technologies, Volume 2 (Short Papers) , pages 15-20, New Orleans, Louisiana. Association for Computational Linguistics.

## GLOSSAR

- **Bias amplification** — the “phenomenon in which models exacerbate biases or stereotypes present in the training data”, measured here as the change in gender ratio from training to generated images.
- **Bias (as defined here)** — “a deviation from the 50% balanced binary gender ratio”; distinct from performance gaps between groups in classification setups.
- **De-amplification** — bias decreasing from training to generation (the opposite of amplification).
- **G_P_o** — “the percentage of females in generated images for a prompt P describing” occupation o.
- **T_S_o** — “the percentage of females in images for a training subset S” corresponding to occupation o.
- **Naive approach** — selecting training examples by keyword querying (all captions containing the occupation), which yields inflated amplification of 12.57%.
- **No-gender-indicator subset** — training captions without explicit gender words, pronouns, or gendered names, used to reduce distribution shift; yields amplification of 8.66%.
- **Nearest neighbors (NN) approach** — selecting the top-500 training captions most similar to prompts via Sentence-BERT embedding cosine similarity; yields amplification of 6.76%.
- **Combined approach** — NN selection plus exclusion of gender indicators, yielding the lowest subset-based amplification of 4.35%.
- **Lower bound setup** — using training captions verbatim as prompts to eliminate caption-prompt mismatch, yielding amplification of 0.68% (2.05% on the no-indicator subset).
- **Underspecification** — the deliberate vagueness of prompts (lacking adjectives, surroundings, activities) that forces the model to generate from open-to-interpretation inputs.
- **Explicit gender indicators** — gender words (e.g., male, woman), binary gender pronouns, or names from which gender is inferred.
- **Switching behavior** — occupations exhibiting different directions of bias at training versus generation, excluded from amplification analysis.
