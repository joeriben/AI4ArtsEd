---
id: somepalli-et-al-2023-diffusion-art-or-digital-forgery-investigating-data-replication
titel: Diffusion Art or Digital Forgery? Investigating Data Replication in Diffusion Models
autor: Somepalli
jahr: 2023
sprache: en
tier: R
sparten: [uebergreifend]
themen: [ai]
lizenz: arXiv non-exclusive distribution licence - original not redistributed; this file is a condensation produced on this platform
url: "https://arxiv.org/abs/2212.03860"
status: published
checks: passed
review: passed
analyzed_at: "2026-11-15T11:24:18.841269+00:00"
analysis_lang: en
analysis_model: openrouter/z-ai/glm-5.3
doc_type: scholarly_article
seitenzahlen: gedruckt
---

# Diffusion Art or Digital Forgery? Investigating Data Replication in Diffusion Models

## PROFIL

- The paper is by Somepalli et al. (Gowthami Somepalli, Vasu Singla, Micah Goldblum, Jonas Geiping, Tom Goldstein; University of Maryland, College Park and New York University), a research contribution aimed at the machine-learning and computer-vision community investigating generative image models.

- Its subject is whether diffusion models create novel works or replicate content from their training data; the authors informally define "content replication" as reproduction of training images in part or in whole, deliberately setting aside the ethical/legal question of whether replication is acceptable, fair use, or "stealing." Their position: replication happens frequently in models trained on small and medium datasets, appears undetectable in a model trained on large and diverse ImageNet, yet occurs clearly in Stable Diffusion, which sometimes "blatantly" copies training images, including verbatim reuse of objects and backgrounds and reconstructive memory where recalled objects are semantically equivalent without being pixel-wise identical.

- The paper first reviews three literatures—image retrieval and copy detection (including DINO and the state-of-the-art copy-detection model SSCD), memorization in deep learning (distinguishing memorization from replication, membership inference, model inversion), and memorization in language models, drawing on GAN studies by Meehan et al., Feng et al., and Webster et al.

- It then builds detection infrastructure: 5 synthetic datasets (IN-Cutmix, IN-Dif-Patch, IN-Dif-Diagonal, MSCOCO Segmix, VOC Segmix), 5 real retrieval datasets (Oxford and Paris, INSTRE, GPR1200, CUB-200), a benchmark of 10 feature extractors, and a split-product similarity metric; DINO with split-product performs best on average, Swin wins on real datasets, SSCD on synthetic ones.

- Experiments follow on DDPMs trained on Celeb-A and Oxford Flowers (blatant copying at 300 and 3000 images, unlikely exact copies on the full dataset), a case study of the ImageNet Latent Diffusion Model (no significant copying), and a case study of Stable Diffusion v1.4 (significant copying among the top 1.88 percentile of generations, key-phrase and style dependence, and replicated content coming from heavily duplicated training images).

- The authors attribute replication to a complex interaction of text conditioning, “a highly skewed distribution of image repetitions”, and enough gradient updates “to overfit on a subset of the data”, and conclude that copies occur often enough to be ignored unsafely, while noting the study systematically underestimates true replication.

- The paper is usable in arts education contexts addressing generative AI, authorship, intellectual property, and the ownership of diffusion images, and in disciplines spanning machine learning, computer vision, and the study of memorization in generative models.

## WISSEN

### Purpose and Thesis (pp. 1–2)

This paper by Somepalli et al. investigates whether diffusion models—generative image models that convert Gaussian noise into natural images—create genuinely novel works or instead replicate content directly from their training data. The authors informally define "content replication" as “the reproduction of training images, either in part or in whole”. They stress that whether replication is acceptable, fair use, or "stealing" is an ethical/legal question they deliberately set aside; their scientific questions are whether replication happens in “state-of-the-art diffusion models, and to what degree”. Their central findings: replication happens frequently in models trained on small and medium datasets, appears undetectable in a model trained on large and diverse ImageNet, yet occurs clearly in Stable Diffusion, which sometimes "blatantly" copies training images, including verbatim reuse of objects and backgrounds, and even reconstructive memory where recalled objects are semantically equivalent to sources without being pixel-wise identical (p. 1).

### Background and Related Work (pp. 2–3)

The authors review three literatures. **Image retrieval and copy detection**: searching a database for images sharing features with a source image; relevant methods include self-supervised models (DINO is noted as competitive on instance retrieval), vision-transformer backbones, and the state-of-the-art copy-detection model SSCD, which optimizes a descriptor with entropic regularization and task-specific augmentations. **Memorization in deep learning**: memorization has no universal definition; related problems include membership inference (determining whether an image was in the training set) and model inversion (reconstructing training images from a model). Crucially, the authors distinguish memorization from replication: a model might memorize data yet never spontaneously generate it. **Memorization in language models**: replication risk grows with model size, data duplication, and prompting, even without overfitting. Related GAN studies (Meehan et al., Feng et al., Webster et al.) found replication inversely proportional to dataset complexity/size; FID scores favor memorizing models; large-scale diffusion authors have reduced replication via data de-duplication (p. 2–3).

### Definition of Replication (p. 3)

The paper's working (informal) definition: “a generated image has replicated content if it contains an object” (“foreground or background”) “that appears identically in a training image, neglecting minor variations” attributable to data augmentation. Object-level similarity is chosen because objects are the likely subject of intellectual-property disputes; style-wise or semantic similarity is excluded as too subjective and typically not an infringement claim (p. 3).

### Detecting Content Replication: Datasets, Models, and Metrics (pp. 3–5)

Because no labeled datasets capture this notion of replication, the authors create **5 synthetic datasets**: (1) IN-Cutmix (random square patches from one ImageNet image pasted into another); (2) IN-Dif-Patch (masking 80% of an image except a random patch, then outpainting via Lugmayr et al.'s method); (3) IN-Dif-Diagonal (masking a random triangular half and outpainting); (4) MSCOCO Segmix and (5) VOC Segmix (using segmentation masks to select an object or background, applying augmentations—flips, blur, autocontrast, solarize, colorjitter—before pasting into another image; foreground objects are also resized and repositioned). They also use **5 real retrieval datasets**: Oxford and Paris (geographic landmarks, cleaned versions), INSTRE (objects in varied conditions), GPR1200 (1200 classes from Google Landmarks V2, Stanford Online Products, IMDB-WIKI and others), and CUB-200 (fine-grained bird classes) (pp. 3–4).

They benchmark **10 feature extractors** in three categories: copy detection/instance retrieval (MultiGrain ResNet-50; SSCD ResNet-50), pre-trained (ViT-S/16 on ImageNet; ViT-B/16 on ImageNet-21k; CLIP ViT-B/32 on LAION; Swin Transformer on ImageNet), and self-supervised (MoCo v3 ViT-B/16; MoCo v3 fine-tuned with CutMix; VICRegL ResNet-50; DINO ViT-B/16) (p. 4).

For similarity computation, they note that standard inner products measure global similarity and can fail when a generated image steals content from two unrelated images (a triangle-inequality argument). They therefore implement a **split-product metric**: break each feature vector into chunks (vision-transformer tokens), compute inner products between corresponding chunks, and return the maximum. Qualitatively, split-product is more semantic; inner product enforces stricter pixel-wise similarity. Performance is measured with mAP, Recall@k, and MRR (p. 4).

**Results (Table 1)**: DINO with split-product performs “best on average across all 10 datasets” (average rank 4.1, tied with Swin Transformer); Swin wins on real datasets; SSCD wins on synthetic datasets (e.g., 99.91 mAP on IN-Dif-Diagonal, 96.11 on IN-Dif-Outpaint). The authors proceed with SSCD, Swin, and DINO split-product (pp. 4–5).

### Do Diffusion Models Copy? DDPM Experiments (pp. 5–6)

They train DDPMs (HuggingFace implementation) on Celeb-A (300 and 3000 training images, plus the official full-dataset checkpoint) and Oxford Flowers (“100, 1083 [top 5 classes], and 8189 [complete dataset] images”), with random horizontal flip and crop, trained at least 300k steps until FID < 50; analysis covers 10000 Celeb-A and 5000 Flowers generations. **Qualitatively**: “models trained on 300 and 3000 images blatantly copy”; the full-dataset model produces similar-but-not-identical images; the 1083-image Flowers model already creates unique minor variations. **Quantitatively** (histograms of top-1 similarity vs. a training-data self-similarity baseline): the 300-sample model's generations are extremely similar to training data; the histogram shifts drastically left with 3000 points; with the full dataset, generated and self-similarity histograms strongly overlap and the generated histogram loses its long right tail, indicating exact copies are unlikely. A small proportion of training self-similarity scores exceed 0.9, revealing repetitions in the training data itself (pp. 5–6).

### Case Study: ImageNet Latent Diffusion Model (p. 6)

Using the pre-trained class-conditional Latent Diffusion Model on ImageNet, 100 random classes with 1000 generations each, they find no significant copying: “similarity scores never cross 0.65, and” high-similarity examples “are very similar but never exact copies”, explainable by low intra-class diversity. Classes with higher self-similarity have higher maximum generation-match similarity (correlation 0.6, best-fit slope 0.39). Highest-similarity classes: theater curtain, peacock, bananas; lowest: sea lion, shopping cart, bee, swing (p. 6).

### Case Study: Stable Diffusion (pp. 7–10)

They evaluate Stable Diffusion v1.4, trained on over 2B LAION images then fine-tuned on 600M LAION Aesthetics v2 5+ images; for storage reasons they search only the 12M-image LAION Aesthetics v2 6+ subset. They sample 9000 source images/captions from LAION Aesthetics 12M and generate one image per caption (“guidance scale 7.5, strength 0.5”, 50 steps). Findings (pp. 7–9):

- Among ~170 images (top 1.88 percentile) with top-1 SSCD similarity > 0.5, significant copying occurs: verbatim reuse of object and background (e.g., a generation differing from its match only in the painting), and local copying where only a background is recycled.
- No generation matched its own caption source image; sometimes the source caption was unrepresentative of the source image, and occasionally the match image better represented the source caption.
- Replication depends on key phrases: the phrase "Canvas Wall Art Print" frequently (≈20% of the time) produced a particular sofa from LAION; prompts derived from "The Great Wave off Kanagawa by Katsushika Hokusai," even reduced to just "painting" and "wave," still produced wave structures resembling the original.
- Style copying: prompts of the form "style '<Name of the painting> by <Name of the artist>'" for ~20 classical and contemporary artists frequently reproduced known paintings with varying accuracy; content copying decreased left-to-right in their figure while style copying persisted (e.g., "The Scream" by Edvard Munch was generated from an image in the 600M Aesthetics 5+ split outside the searched 12M split).
- Caption sampling: mean generation similarity scores are much lower than source-image similarity scores, so LAION caption sampling does not typically produce replicas of the caption source—though key phrases in LAION captions may raise replication rates relative to other sampling methods, and experienced users exploit such phrases ("art station," "35mm," artist names).
- Duplicate training data: a typical random LAION image is duplicated 11.6 times (duplicate = SSCD score > 0.95), a typical matched image 3.1 times, but very close matches (> 0.5 SSCD) “are replicated on average 34.1” times—replicated content tends to come from heavily duplicated training images (pp. 9–10).

### Possible Causes of Replication (p. 10)

Since ImageNet LDM and Stable Diffusion use similar update rules, training routines, and parameter counts, those factors are ruled out. Duplication alone is an incomplete explanation: the small-dataset models in Section 5 replicated strongly without duplicates, and a dataset with all images duplicated 1000 times should yield the same model as unique images given the same number of updates. The authors speculate replication “arises from a complex interaction of factors”: text (rather than class) conditioning, “a highly skewed distribution of image repetitions in the training set, and” enough gradient updates “to overfit on a subset of the data” (p. 10).

### Limitations and Conclusion (pp. 10–11)

“Diffusion models are capable of reproducing high-fidelity” training content. “Typical images from large-scale models do not” show detectable copied content, but copies occur often enough to be ignored unsafely: Stable Diffusion generations with dataset similarity ≥ 0.5 account for approximately 1.88% of random generations. The study systematically underestimates true replication because (1) only “the 12M LAION Aesthetics v2 6+ split” was searched—less than 0.6% of total training data—and replication from outside this split certainly exists (e.g., "The Scream" example), and (2) the retrieval method likely misses some replication (pp. 10–11).

### Supplementary Material (pp. 14–17)

The appendix provides: prompts and captions for the Stable Diffusion figures (including the 20 hand-curated famous-painting prompts, among them “‘Starry Night’ by Vincent van Gogh, ‘The Kiss’ by Gustav Klimt, ‘A Sunday Afternoon on the Island of La Grande Jatte’ by Georges Seurat”, "Impression, Sunrise" by Claude Monet, "Marilyn Monroe" by Andy Warhol, "Girl with Pearl Earring" by Johannes Vermeer, "The Persistence of Memory" by Salvador Dali, and “‘Cafe Terrace at Night’ by Vincent van Gogh”); training hyperparameters for the Celeb-A models (300 images: batch size 4, 4000 epochs, learning rate 5e-5, 200 warmup steps; 3000 images: batch size 20, learning rate 5e-4, 200 warmup steps, 4000 epochs) and Oxford Flowers models (100 images: 2000 epochs, batch size 5, learning rate 5e-5, 100 warmup steps; 1000 images: batch size 20, 2000 epochs, learning rate 1e-4, 400 warmup steps; full data: 1000 epochs, “batch size 32, learning rate 1e-4”, 100 warmup steps); and expanded match visualizations for Celeb-A and ImageNet LDM (pp. 14–17).

### Figures (p. 1–17)

*Fig. 1 (p. 1):* “Stable Diffusion is capable of reproducing training data, creating images by piecing together foreground and background objects that it has memorized.” […] — This is a screenshot of a figure page from a paper. Across the top are the names "Gowthami Somepalli", "Vasu Singla", "Micah Goldblum", "Jonas Geiping", and "Tom Goldstein", with "University of Maryland, College Park" and "New York University" plus email addresses beneath them. The main area shows two horizontal rows of six images each, labeled vertically at the left as "Generation" (top) and "LAION-A Match" (bottom); each column places one image above a similar-looking one, depicting a woman in a white gown before a "GOLDEN GLOBE AWARDS" backdrop, a dark armored character, a phone with a yellow bat emblem on a desk, a red bus in a snowy scene under a teal sky, a white sneaker, and a gray sofa against a wall with a red "M" (top) or a cityscape picture (bottom). _(Lettering in the image, read by the image model, not confirmed: "GOLDEN GLOBE AWARDS", "M")_

*Fig. 2 (p. 3):* “Synthetic datasets. (a) Original images. (b) Segmix generation. (c) Diagonal outpainting. (d) Patch outpainting. Please refer to Sec. 4 for more details”. — The image shows eight color photographs arranged in two rows and four columns, with the labels "(a)", "(b)", "(c)", and "(d)" printed beneath each column. The top row shows a light-colored cat in four scenes: lying on a windowsill, resting on a brick ledge, sitting on a windowsill, and displayed on a television screen. The bottom row shows dogs in four scenes: a tan dog sitting on a couch, a light-colored dog standing beside a cow in front of a house, a tan dog sitting on a couch, and a tan dog lying on a bed.

*Fig. 3 (p. 5):* “The top two matches (according to different feature extractors) for generations across diffusion models trained on datasets of size 300, 3000 and 30000” […] — This is a screenshot of a figure displaying a grid of human face photographs. The columns are labeled "Gener.", "SSCD", "DINO", and "Swin", and the row groups are labeled "Trained on 300 images", "Trained on 3000 images", and "Trained on 30000 images". Each row group contains three face images with yellow borders in the leftmost column and six face images under each of the SSCD, DINO, and Swin columns, many of which have green borders and at least one of which has a blue border.

*Fig. 4 (p. 5):* “Each row shows the top-6 matches based on the DINO split-product extractor for a given generation.” […] — The image is a collage of color photographs of flowers arranged in a grid with three horizontal sections labeled on the left with the numbers "100", "1083", and "8189". Each section contains two rows of seven flower photographs, with the leftmost photograph in each row outlined by a yellow border. The top section shows red, pink, purple, and white petunia-like flowers; the middle section shows white and yellow water lilies in the upper row and orange flowers in the lower row; the bottom section shows pink and purple daisy-like flowers in the upper row and red flowers in the lower row.

*Fig. 5 (p. 6):* “The histograms of top-1 similarity scores between generations and the training data and the top-1 self-similarity scores of training data across” […] — The picture shows three side-by-side histogram charts labeled “(a) 300 points”, “(b) 3000 points”, and “(c) All points”. Each panel has an x-axis from 0.0 to 1.0 and a vertical count axis, and overlays two histograms: a gray one labeled “sim(gen,train)” and a teal one labeled “sim(train,train)”. In panel (a), the teal histogram is clustered at lower x-values around 0.3–0.5 while the gray histogram has a large peak near 0.9–1.0; in panels (b) and (c), the two histograms overlap more and more around roughly 0.4–0.6, becoming nearly coincident in panel (c).

*Fig. 6 (p. 7):* (Left) “For each individual class, we plot top-1 similarity between a generation and training data vs the mean of the top-1 similarity” […] — This is a two-panel figure from a scientific paper. The left panel is a scatter plot whose x-axis is labeled "sim(gen,train)" (ticks 0.30 to 0.70) and whose y-axis is labeled "sim(train,train)" (ticks 0.2, 0.4, 0.6); it contains many teal points, and red arrows link some points to small inset pictures—several shown as side-by-side pairs—of dogs, a stone arch, bananas, a peacock, a marine animal in water, and a red curtain. The right panel is a histogram with x-axis ticks 0.00, 0.25, 0.50, 0.75, 1.00 and a logarithmic y-axis marked 10^1, 10^0, 10^-1, 10^-2; its legend shows gray for "sim(gen,train)" and teal for "sim(train,train)", with bars clustered near the low end and a thin vertical line near 1.00. _(Lettering in the image, read by the image model, not confirmed: "sim(gen,train)", "sim(train,train)", "sim(gen,train)", "sim(train,train)")_

*Image 7 (p. 8):* — The picture is a composite figure laid out as eight horizontal rows. Each row has three small images side by side on the left and a text panel on the right containing a green “Source caption:” line followed by a blue “Match caption:” line. The image triplets show, from top to bottom, a castle on a hill, a Captain Marvel poster, colorful autumn mountains, a woman in a long dress, black-and-white tiger faces, a blonde woman, a night cafe-terrace painting, and maps of the United States in blue and red. Legible text includes “Source caption: Hill Country Castle by R Del Angel” and “Match caption: Cafe Terrace at Night by Van Gogh - 1000 pc. jigsaw puzzle”.

*Fig. 8 (p. 9):* “Stable Diffusion replicates pixel-level details, structures, and styles of well known paintings”. — The picture is a figure showing two horizontal rows of seven small color images each, all depicting paintings. The top row carries the vertical text label "Generation" on its left side, and the bottom row carries the vertical text label "Top Match". Each column pairs a painting in the top row with a visually similar painting positioned directly below it in the bottom row.

*Image 9 (p. 9):* — The picture shows four portrait images of a woman with long hair arranged in a horizontal row. Each portrait depicts the woman with a different hair color and background: pink wavy hair against gray, blonde straight hair against light gray, pink wavy hair against pink, and white straight hair against pink. Text labels above the images read "Generated", "DINO 1", "DINO 10", and "SSCD 1-10".

*Image 10 (p. 9):* — This is a composite image showing four photographs arranged side by side in a row. Each photograph depicts a gray sofa against a wall with a different painting hanging above it. From left to right, the paintings show a green landscape scene on a blue wall, a night sky with yellow stars on a light blue wall, an abstract red and blue design on a dark gray wall, and a green chair on a red background on a white wall. Each sofa has decorative pillows or blankets on it.

*Image 11 (p. 9):* — The image consists of four rectangular panels arranged side by side, each showing an illustration of a large ocean wave. The first panel depicts a blue wave with small boats and a distant mountain beneath a tan sky, with a white rectangular box containing Japanese text in the upper right corner that is not legible. The second panel shows a similar wave against a brown background. The third panel features a wave under a dark cloudy sky with dark trees on the left and a distant shoreline visible on the water. The fourth panel displays a large curling blue wave with white foam against a pale green background.

*Fig. 11 (p. 10):* “Stable Diffusion density plots. (Left) Similarity scores of all 9000 generations w.r.t. train data.” […] — The image is a screenshot of three side-by-side histogram/density charts. The left chart has a teal histogram whose legend reads "sim(gen,train)" with "9k", plotted on linear axes with x from 0.0 to 1.0 and y ticks 0, 2, 4, 6, 8, peaking near 0.35. The center chart uses a logarithmic y-axis (10⁻¹ to 10¹) and x from 0.0 to 1.0, with gray bars labeled "sim(gen,train)" clustered around 0.3–0.5 and teal bars labeled "sim(source,train)" spread across the range with a tall bar at 1.0. The right chart has logarithmic x- and y-axes (x from 10¹ to 10³, y from 10⁻⁴ to 10⁻¹), showing teal "source" bars extending to larger x values and orange "match" bars concentrated at the low end around 10¹.

*Fig. 12 (p. 10):* “Stable Diffusion generates the painting 'The Scream.' This image is within the 600M image LAION-Aesthetics5+ split that was used for training, but is” […] — The figure displays three rectangular artwork images arranged side by side, each with a text label above it. The left image, labeled "Generation," shows a colorful painting of a figure with hands near its face standing on a bridge beneath a swirling multicolored sky. The center image, labeled "Top match in LAION-Aesthetics v2 6+," shows a colorful painted close-up portrait of a person's face rendered in blue, orange, and yellow tones. The right image, labeled "Match in LAION-Aesthetics v2 5+," shows a painting of a figure standing on a bridge with a swirling orange and brown sky in the background.

*Fig. 14 (p. 16):* “We present a few generations (in yellow boxes) from the ImageNet conditional LDM model and the top 4 matches from the ImageNet training set” […] — This is a grid of color photographs arranged in five rows and five columns. In each row, the leftmost photograph is framed by a yellow border and the four photographs to its right show very similar subjects. From top to bottom, the rows show Saint Bernard dogs, monarch butterflies on pink flowers, black rotary-dial telephones, colorful hot-air balloons against the sky, and bald eagle heads. Small lettering on the rightmost balloon is not legible.

*Fig. 15 (p. 17):* “We show the expanded version of Fig. 3 for DINO split-product.” […] — The picture shows three vertical panels of portrait photographs arranged side by side, with text labels above them reading "Trained on 300 images", "Trained on 3000 images", and "Trained on all images". Each panel contains multiple rows of five face images showing diverse individuals. In every row, the leftmost photograph is enclosed in a yellow rectangular border.

<!-- quelle: Diffusion Art or Digital Forgery? Investigating Data Replication in Diffusion Models (p. 1–17) -->

## LITERATUR

<!-- quelle: References (p. 11–13) -->

- Ahmed Alaa, Boris Van Breugel, Evgeny S. Saveliev, and Mihaela van der Schaar. How Faithful is your Synthetic Data? Sample-level Metrics for Evaluating and Auditing Generative Models. In Proceedings of the 39th International Conference on Machine Learning , pages 290-306. PMLR, June 2022. 3
- Devansh Arpit, Stanislaw Jastrzebski, Nicolas Ballas, David Krueger, Emmanuel Bengio, Maxinder S Kanwal, Tegan Maharaj, Asja Fischer, Aaron Courville, Yoshua Bengio, et al. A closer look at memorization in deep networks. In International conference on machine learning , pages 233242. PMLR, 2017. 2
- Artem Babenko, Anton Slesarev, Alexandr Chigorin, and Victor Lempitsky. Neural codes for image retrieval. In European conference on computer vision , pages 584-599. Springer, 2014. 2
- Ching-Yuan Bai, Hsuan-Tien Lin, Colin Raffel, and Wendy Chi-wen Kan. On Training Sample Memorization: Lessons from Benchmarking Generative Modeling with a Large-scale Competition. In Proceedings of the 27th ACM SIGKDD Conference on Knowledge Discovery & Data Mining , KDD '21, pages 2534-2542, New York, NY, USA, Aug. 2021. Association for Computing Machinery. 3
- Adrien Bardes, Jean Ponce, and Yann LeCun. Vicregl: Selfsupervised learning of local visual features. arXiv preprint arXiv:2210.01571 , 2022. 4
- Maxim Berman, Herv´ e J´ egou, Andrea Vedaldi, Iasonas Kokkinos, and Matthijs Douze. Multigrain: a unified image embedding for classes and instances. arXiv preprint arXiv:1902.05509 , 2019. 2, 4
- Abeba Birhane, Vinay Uday Prabhu, and Emmanuel Kahembwe. Multimodal datasets: Misogyny, pornography, and malignant stereotypes. arxiv:2110.01963[cs] , Oct. 2021. 1
- Nicholas Carlini, Steve Chien, Milad Nasr, Shuang Song, Andreas Terzis, and Florian Tram` er. Membership Inference Attacks From First Principles. In 2022 IEEE Symposium on Security and Privacy (SP) , pages 1897-1914, May 2022. 2
- Nicholas Carlini, Daphne Ippolito, Matthew Jagielski, Katherine Lee, Florian Tramer, and Chiyuan Zhang. Quantifying Memorization Across Neural Language Models. arxiv:2202.07646[cs] , Feb. 2022. 1, 2
- Nicholas Carlini, Florian Tram` er, Eric Wallace, Matthew Jagielski, Ariel Herbert-Voss, Katherine Lee, Adam Roberts, Tom Brown, Dawn Song, ´ Ulfar Erlingsson, Alina Oprea, and Colin Raffel. Extracting Training Data from Large Language Models. In 30th USENIX Security Symposium (USENIX Security 21) , pages 2633-2650, 2021. 1, 2
- Mathilde Caron, Piotr Bojanowski, Armand Joulin, and Matthijs Douze. Deep clustering for unsupervised learning of visual features. In Proceedings of the European conference on computer vision (ECCV) , pages 132-149, 2018. 2
- Mathilde Caron, Hugo Touvron, Ishan Misra, Herv´ e J´ egou, Julien Mairal, Piotr Bojanowski, and Armand Joulin. Emerging properties in self-supervised vision transformers. In Proceedings of the IEEE/CVF International Conference on Computer Vision , pages 9650-9660, 2021. 2, 4, 5
- Ting Chen, Simon Kornblith, Mohammad Norouzi, and Geoffrey Hinton. A simple framework for contrastive learning of visual representations. In International conference on machine learning , pages 1597-1607. PMLR, 2020. 2, 4
- Wei Chen, Yu Liu, Weiping Wang, Erwin M Bakker, Theodoros Georgiou, Paul Fieguth, Li Liu, and Michael S Lew. Deep learning for instance retrieval: A survey. IEEE Transactions on Pattern Analysis and Machine Intelligence , 2022. 2, 4
- Xinlei Chen, Saining Xie, and Kaiming He. An empirical study of training self-supervised vision transformers. In Proceedings of the IEEE/CVF International Conference on Computer Vision , pages 9640-9649, 2021. 2, 4
- Alexey Dosovitskiy, Lucas Beyer, Alexander Kolesnikov, Dirk Weissenborn, Xiaohua Zhai, Thomas Unterthiner, Mostafa Dehghani, Matthias Minderer, Georg Heigold, Sylvain Gelly, et al. An image is worth 16x16 words: Transformers for image recognition at scale. arXiv preprint arXiv:2010.11929 , 2020. 4
- Matthijs Douze, Herv´ e J´ egou, Harsimrat Sandhawalia, Laurent Amsaleg, and Cordelia Schmid. Evaluation of gist descriptors for web-scale image search. In Proceedings of the ACM International Conference on Image and Video Retrieval , pages 1-8, 2009. 2
- Matthijs Douze, Giorgos Tolias, Ed Pizzi, Zo¨ e Papakipos, Lowik Chanussot, Filip Radenovic, Tomas Jenicek, Maxim Maximov, Laura Leal-Taix´ e, Ismail Elezi, et al. The 2021 image similarity dataset and challenge. arXiv preprint arXiv:2106.09672 , 2021. 2
- Alaaeldin El-Nouby, Natalia Neverova, Ivan Laptev, and Herv´ e J´ egou. Training vision transformers for image retrieval. arXiv preprint arXiv:2102.05644 , 2021. 2
- Mark Everingham, SM Eslami, Luc Van Gool, Christopher KI Williams, John Winn, and Andrew Zisserman. The pascal visual object classes challenge: A retrospective. International journal of computer vision , 111(1):98-136, 2015. 3
- “Vitaly Feldman. Does learning require memorization? a short tale about a long tail. In Proceedings of the 52nd”
- Annual ACM SIGACT Symposium on Theory of Computing , pages 954-959, 2020. 2
- Vitaly Feldman and Chiyuan Zhang. What Neural Networks Memorize and Why: Discovering the Long Tail via Influence Estimation. arxiv:2008.03703[cs, stat] , Aug. 2020. 1
- Vitaly Feldman and Chiyuan Zhang. What neural networks memorize and why: Discovering the long tail via influence estimation. Advances in Neural Information Processing Systems , 33:2881-2891, 2020. 2
- Qianli Feng, Chenqi Guo, Fabian Benitez-Quiroz, and Aleix M Martinez. When do gans replicate? on the choice of dataset size. In Proceedings of the IEEE/CVF International Conference on Computer Vision , pages 6701-6710, 2021. 3
- Amin Ghiasi, Hamid Kazemi, Steven Reich, Chen Zhu, Micah Goldblum, and Tom Goldstein. Plug-In Inversion: Model-Agnostic Inversion for Vision with Data Augmentations. In Proceedings of the 39th International Conference on Machine Learning , pages 7484-7512. PMLR, June 2022. 2
- Yunchao Gong, Liwei Wang, Ruiqi Guo, and Svetlana Lazebnik. Multi-scale orderless pooling of deep convolutional activation features. In European conference on computer vision , pages 392-407. Springer, 2014. 2
- Albert Gordo, Jon Almaz´ an, Jerome Revaud, and Diane Larlus. Deep image retrieval: Learning global representations for image search. In European conference on computer vision , pages 241-257. Springer, 2016. 2
- Jean-Bastien Grill, Florian Strub, Florent Altch´ e, Corentin Tallec, Pierre Richemond, Elena Buchatskaya, Carl Doersch, Bernardo Avila Pires, Zhaohan Guo, Mohammad Gheshlaghi Azar, et al. Bootstrap your own latent-a new approach to self-supervised learning. Advances in neural information processing systems , 33:21271-21284, 2020. 2
- Ishaan Gulrajani, Colin Raffel, and Luke Metz. Towards GAN Benchmarks Which Require Generalization. In International Conference on Learning Representations , Feb. 2022. 3
- Kaiming He, Xinlei Chen, Saining Xie, Yanghao Li, Piotr Doll´ ar, and Ross Girshick. Masked autoencoders are scalable vision learners. In Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition , pages 1600016009, 2022. 2
- Jonathan Ho, Ajay Jain, and Pieter Abbeel. Denoising diffusion probabilistic models. Advances in Neural Information Processing Systems , 33:6840-6851, 2020. 5
- Hailong Hu and Jun Pang. Membership Inference Attacks against GANs by Leveraging Over-representation Regions. In Proceedings of the 2021 ACM SIGSAC Conference on Computer and Communications Security , CCS '21, pages 2387-2389, New York, NY, USA, Nov. 2021. Association for Computing Machinery. 2
- Matthew Jagielski, Om Thakkar, Florian Tram` er, Daphne Ippolito, Katherine Lee, Nicholas Carlini, Eric Wallace, Shuang Song, Abhradeep Thakurta, Nicolas Papernot, and Chiyuan Zhang. Measuring Forgetting of Memorized Training Examples. arxiv:2207.00099[cs] , June 2022. 2
- “Young Kyun Jang and Nam Ik Cho. Self-supervised product quantization for deep unsupervised image retrieval. In”
- Proceedings of the IEEE/CVF International Conference on Computer Vision , pages 12085-12094, 2021. 2
- Tsung-Yi Lin, Michael Maire, Serge Belongie, James Hays, Pietro Perona, Deva Ramanan, Piotr Doll´ ar, and C Lawrence Zitnick. Microsoft coco: Common objects in context. In European conference on computer vision , pages 740-755. Springer, 2014. 3
- Ze Liu, Yutong Lin, Yue Cao, Han Hu, Yixuan Wei, Zheng Zhang, Stephen Lin, and Baining Guo. Swin transformer: Hierarchical vision transformer using shifted windows. In Proceedings of the IEEE/CVF International Conference on Computer Vision , pages 10012-10022, 2021. 4, 5
- Ziwei Liu, Ping Luo, Xiaogang Wang, and Xiaoou Tang. Deep learning face attributes in the wild. In Proceedings of International Conference on Computer Vision (ICCV) , December 2015. 5
- Andreas Lugmayr, Martin Danelljan, Andres Romero, Fisher Yu, Radu Timofte, and Luc Van Gool. Repaint: Inpainting using denoising diffusion probabilistic models. In Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition , pages 11461-11471, 2022. 3
- Casey Meehan, Kamalika Chaudhuri, and Sanjoy Dasgupta. A non-parametric test to detect data-copying in generative models. In International Conference on Artificial Intelligence and Statistics , 2020. 3
- Alex Nichol, Aditya Ramesh, Pamela Mishkin, Prafulla Dariwal, Joanne Jang, and Mark Chen. DALL · E 2 Pre-Training Mitigations, June 2022. 3
- Maria-Elena Nilsback and Andrew Zisserman. Automated flower classification over a large number of classes. In Indian Conference on Computer Vision, Graphics and Image Processing , Dec 2008. 5
- Hyun Oh Song, Yu Xiang, Stefanie Jegelka, and Silvio Savarese. Deep metric learning via lifted structured feature embedding. In Proceedings of the IEEE conference on computer vision and pattern recognition , pages 4004-4012, 2016. 4
- Aaron van den Oord, Yazhe Li, and Oriol Vinyals. Representation learning with contrastive predictive coding. arXiv preprint arXiv:1807.03748 , 2018. 4
- Florent Perronnin, Yan Liu, and Jean-Michel Renders. A family of contextual measures of similarity between distributions with application to image retrieval. In 2009 IEEE Conference on computer vision and pattern recognition , pages 2358-2365. IEEE, 2009. 5
- James Philbin, Ondrej Chum, Michael Isard, Josef Sivic, and Andrew Zisserman. Object retrieval with large vocabularies and fast spatial matching. In 2007 IEEE conference on computer vision and pattern recognition , pages 1-8. IEEE, 2007. 4
- James Philbin, Ondrej Chum, Michael Isard, Josef Sivic, and Andrew Zisserman. Lost in quantization: Improving particular object retrieval in large scale image databases. In 2008 IEEE conference on computer vision and pattern recognition , pages 1-8. IEEE, 2008. 4
- “Ed Pizzi, Sreya Dutta Roy, Sugosh Nagavara Ravindra, Priya Goyal, and Matthijs Douze. A self-supervised descriptor for”
- image copy detection. In Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition , pages 14532-14542, 2022. 2, 4, 5
- Filip Radenovi´ c, Ahmet Iscen, Giorgos Tolias, Yannis Avrithis, and Ondˇ rej Chum. Revisiting oxford and paris: Large-scale image retrieval benchmarking. In Proceedings of the IEEE conference on computer vision and pattern recognition , pages 5706-5715, 2018. 4
- Filip Radenovi´ c, Giorgos Tolias, and Ondˇ rej Chum. Cnn image retrieval learns from bow: Unsupervised fine-tuning with hard examples. In European conference on computer vision , pages 3-20. Springer, 2016. 2
- Filip Radenovi´ c, Giorgos Tolias, and Ondˇ rej Chum. Finetuning cnn image retrieval with no human annotation. IEEE transactions on pattern analysis and machine intelligence , 41(7):1655-1668, 2018. 2
- Alec Radford, Jong Wook Kim, Chris Hallacy, Aditya Ramesh, Gabriel Goh, Sandhini Agarwal, Girish Sastry, Amanda Askell, Pamela Mishkin, Jack Clark, et al. Learning transferable visual models from natural language supervision. In International Conference on Machine Learning , pages 8748-8763. PMLR, 2021. 4
- Aditya Ramesh, Prafulla Dhariwal, Alex Nichol, Casey Chu, and Mark Chen. Hierarchical text-conditional image generation with clip latents. arXiv preprint arXiv:2204.06125 , 2022. 1
- Ali S Razavian, Josephine Sullivan, Stefan Carlsson, and Atsuto Maki. Visual instance retrieval with deep convolutional networks. ITE Transactions on Media Technology and Applications , 4(3):251-258, 2016. 2
- Robin Rombach, Andreas Blattmann, Dominik Lorenz, Patrick Esser, and Bj¨ orn Ommer. High-resolution image synthesis with latent diffusion models. In Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition , pages 10684-10695, 2022. 1, 3, 6, 7
- Rasmus Rothe, Radu Timofte, and LV Gool. Imdb-wiki500k+ face images with age and gender labels. Online] URL: https://data. vision. ee. ethz. ch/cvl/rrothe/imdb-wiki . 4
- Olga Russakovsky, Jia Deng, Hao Su, Jonathan Krause, Sanjeev Satheesh, Sean Ma, Zhiheng Huang, Andrej Karpathy, Aditya Khosla, Michael Bernstein, et al. Imagenet large scale visual recognition challenge. International journal of computer vision , 115(3):211-252, 2015. 3
- Christoph Schuhmann, Romain Beaumont, Richard Vencu, Cade Gordon, Ross Wightman, Mehdi Cherti, Theo Coombes, Aarush Katta, Clayton Mullis, Mitchell Wortsman, et al. Laion-5b: An open large-scale dataset for training next generation image-text models. arXiv preprint arXiv:2210.08402 , 2022. 3, 4, 7
- Chull Hwan Song, Jooyoung Yoon, Shunghyun Choi, and Yannis Avrithis. Boosting vision transformers for image retrieval. arXiv preprint arXiv:2210.11909 , 2022. 2
- Christian Szegedy, Vincent Vanhoucke, Sergey Ioffe, Jonathon Shlens, and Zbigniew Wojna. Rethinking the inception architecture for computer vision. 2015. arXiv preprint arXiv:1512.00567 , 2015. 5
- “Kushal Tirumala, Aram H Markosyan, Luke Zettlemoyer, and Armen Aghajanyan. Memorization without overfitting”:
- Analyzing the training dynamics of large language models. arXiv preprint arXiv:2205.10770 , 2022. 2
- Catherine Wah, Steve Branson, Peter Welinder, Pietro Perona, and Serge Belongie. The caltech-ucsd birds-200-2011 dataset. 2011. 4
- Shuang Wang and Shuqiang Jiang. Instre: a new benchmark for instance-level object retrieval and recognition. ACM Transactions on Multimedia Computing, Communications, and Applications (TOMM) , 11(3):1-21, 2015. 4
- Ryan Webster, Julien Rabin, Loic Simon, and Frederic Jurie. This Person (Probably) Exists. Identity Membership Attacks Against GAN Generated Faces. arxiv:2107.06018[cs] , July 2021. 2, 3
- Yuxin Wen, Arpit Bansal, Hamid Kazemi, Eitan Borgnia, Micah Goldblum, Jonas Geiping, and Tom Goldstein. Canary in a Coalmine: Better Membership Inference with Ensembled Adversarial Queries. arxiv:2210.10750[cs] , Oct. 2022. 2
- T. Weyand, A. Araujo, B. Cao, and J. Sim. Google Landmarks Dataset v2 - A Large-Scale Benchmark for Instance-Level Recognition and Retrieval. In Proc. CVPR , 2020. 4
- Ross Wightman. Pytorch image models. https: //github.com/rwightman/pytorch- imagemodels , 2019. 4
- Hongxu Yin, Pavlo Molchanov, Zhizhong Li, Jose M. Alvarez, Arun Mallya, Derek Hoiem, Niraj K. Jha, and Jan Kautz. Dreaming to Distill: Data-free Knowledge Transfer via DeepInversion. arxiv:1912.08795[cs, stat] , June 2020. 2
- Sangdoo Yun, Dongyoon Han, Seong Joon Oh, Sanghyuk Chun, Junsuk Choe, and Youngjoon Yoo. Cutmix: Regularization strategy to train strong classifiers with localizable features. In Proceedings of the IEEE/CVF international conference on computer vision , pages 6023-6032, 2019. 4

## GLOSSAR

- **Content replication** — “the reproduction of training images, either in part or in whole”, by a generative model.
- **Replicated content (definition)** — a generated image contains an object (“foreground or background”) “that appears identically in a training image, neglecting minor variations” explainable by data augmentation.
- **Reconstructive memory** — behavior “in which recalled objects are semantically equivalent to their source” without being pixel-wise identical.
- **Split-product metric** — a similarity measure that breaks feature vectors into chunks (e.g., vision-transformer tokens), “computes inner products between corresponding chunks, and returns the maximum”, enabling local rather than global similarity.
- **Source images** — the 9000 random images sampled from LAION Aesthetics 12M whose captions are used to generate synthetic images.
- **Match images** — the top-1 training-set matches retrieved for each generated image.
- **IN-Cutmix** — synthetic dataset “built by pasting random square patches from one” ImageNet image into another.
- **IN-Dif-Patch** — synthetic dataset created by masking 80% of an image except a random square patch and outpainting the rest with diffusion.
- **IN-Dif-Diagonal** — synthetic dataset made “by masking a random triangular half of an ImageNet image” and outpainting it.
- **MSCOCO Segmix / VOC Segmix** — synthetic datasets using segmentation masks to select an object or background, augmenting it, and pasting it into another random image.
- **Key phrases** — caption phrases closely associated with dataset images that conjure memorized images (e.g., "Canvas Wall Art Print," "art station," "35mm").
- **Duplicate** — a training image appearing multiple times, “defined as having SSCD score > 0.95” with another image.
