---
id: carlini-et-al-2023-extracting-training-data-from-diffusion-models
titel: Extracting Training Data from Diffusion Models
autor: "Nicholas Carlini, Jamie Hayes, Milad Nasr, Matthew Jagielski, Vikash Sehwag, Florian Tramèr, Borja Balle, Daphne Ippolito, Eric Wallace"
jahr: 2023
sprache: en
tier: R
sparten: [uebergreifend]
themen: [ai, ethics]
lizenz: arXiv non-exclusive distribution licence - original not redistributed; this file is a condensation produced on this platform
url: "https://arxiv.org/abs/2301.13188"
status: published
checks: passed
review: passed
analyzed_at: "2026-11-15T11:58:44.049790+00:00"
analysis_lang: en
analysis_model: openrouter/z-ai/glm-5.3
doc_type: scholarly_article
seitenzahlen: gedruckt
---

# Extracting Training Data from Diffusion Models

## PROFIL

The paper "Extracting Training Data from Diffusion Models" is written by Nicholas Carlini, Jamie Hayes, Milad Nasr, Matthew Jagielski, Vikash Sehwag, Florian Tramèr, Borja Balle, Daphne Ippolito, and Eric Wallace, affiliated with Google, DeepMind, ETHZ, Princeton, and UC Berkeley, and is addressed to the machine-learning research community working on generative models, privacy, and memorization. Its subject is the privacy of image diffusion models, and its central claim is that models such as Stable Diffusion and Imagen memorize individual training images and emit them at generation time, making diffusion models “much less private than prior generative models such as GANs”. The paper first defines memorization for images through the notions of "(ℓ, d)-Diffusion Extraction" and "(k, ℓ, d)-Eidetic Memorization", then presents a generate-and-filter attack that extracts over a thousand training examples from Stable Diffusion, Imagen, and models trained on CIFAR-10, covering untargeted extraction, membership inference (loss threshold and LiRA attacks), and inpainting-based reconstruction. It compares diffusion models with GANs trained via BigGAN, MHGAN, and StyleGAN, showing that diffusion models leak more and that attack success grows with model quality. It evaluates defenses — deduplication, differentially-private training (DP-SGD, which caused training to diverge), and canary-based auditing — and closes with recommendations to deduplicate training data, audit privacy risk, adopt privacy-preserving techniques once practical, and temper the expectation that synthetic data gives privacy for free. The work builds on memorization research for language models (Carlini et al.'s extraction attacks), on membership-inference attacks (Yeom et al.; LiRA), and on GAN replication studies, while setting itself against claims that diffusion models "do not find overfitting to be an issue" or could "protect the privacy of real images", and against concurrent work by Wu et al., Hu et al., and Somepalli et al. by using a more restrictive, worst-case notion of memorization across a wider range of models. It is usable in arts education wherever generative AI, dataset ethics, copyright, and the provenance of AI-produced images are taught, particularly in media arts, digital art, and design curricula addressing the relation between training data and generated output.

## WISSEN

### Purpose and Thesis (p. 1–3)

This paper, "Extracting Training Data from Diffusion Models" by Nicholas Carlini, Jamie Hayes, Milad Nasr, Matthew Jagielski, Vikash Sehwag, Florian Tramèr, Borja Balle, Daphne Ippolito, and Eric Wallace (affiliated with Google, DeepMind, ETHZ, Princeton, and UC Berkeley), demonstrates that “image diffusion models such as DALL-E 2, Imagen, and Stable Diffusion” “memorize individual images from their training data and emit them at generation time”. Using a generate-and-filter pipeline, the authors “extract over a thousand training examples from state-of-the-art models, ranging from photographs of” “individual people to trademarked company logos”. They further train hundreds of diffusion models in controlled settings to analyze how “modeling and data decisions affect privacy. Overall”, they conclude that compared with earlier generative models like GANs, diffusion models provide far less privacy, and countering these weaknesses may call for fresh developments in privacy-preserving training.

The work is motivated by two concerns: (1) privacy risks — diffusion models trained on web-scraped data pose privacy and copyright risks similar to those of language models, and some researchers have even suggested “diffusion models could ‘protect the privacy of real images’” by generating synthetic data, a claim this paper undermines; and (2) understanding generalization — whether impressive generative “results arise from truly novel generations or” from direct copying and remixing of training data. Notably, the Imagen authors had stated they "do not find overfitting to be an issue," yet this paper shows that model memorizes individual examples.

### Background and Threat Model (p. 2–3)

Diffusion models are image denoisers: during training, noise is added to a clean image and the model learns to predict the noise that was added; generation proceeds by iteratively removing noise from a random vector. Models may be class-conditional (conditioned on a class label) or text-conditioned (conditioned on a text prompt via an encoder such as CLIP).

The threat model considers an adversary interacting with a diffusion model to extract training images. Two adversary capabilities are defined: a black-box adversary who can query the generator (with arbitrary prompts for conditional models) but cannot control internal randomness; and a white-box adversary with full access to the model, who can control randomness and denoise arbitrary inputs. Three adversarial goals are enumerated, from strongest to weakest: (1) data extraction — recovering an image from the training set; (2) data reconstruction — recovering a full image from partial knowledge (analogous to attribute inference); (3) membership inference — determining whether a given image was in the training set.

An ethics section notes the authors studied only publicly available data (LAION, CIFAR-10), showed only images of public figures, and shared an advance copy of the paper with the authors of the large-scale models studied.

### Defining Image Memorization (p. 4)

Because verbatim definitions of memorization from language-model research do not suit high-resolution images, the authors propose approximate definitions based on image similarity:

- Definition 1, "(ℓ, d)-Diffusion Extraction": an example x is extractable if an efficient algorithm (not receiving x as input) produces an output within distance d of x under distance function ℓ. The paper uses normalized Euclidean ℓ2 distance.
- Definition 2, "(k, ℓ, d)-Eidetic Memorization": an example is eidetically memorized if it is extractable and there are at most k near-duplicates of it in the dataset. Small k means memorization is likely problematic; larger k might be expected but could still be problematic (e.g., copyrighted data).

The definition is intentionally conservative: a recognizable generated image of Barack Obama would not count as memorized because it matches no particular training image closely — yet such generation could still cause privacy harms.

### Extracting Data from Stable Diffusion (p. 4–6)

Stable Diffusion is an 890-million-parameter text-conditioned model trained on 160 million images. The attack proceeds in two steps:

1. Generate many examples using the model with prompts derived from highly duplicated training images (duplication is targeted because duplicated examples “are orders of magnitude more likely to be memorized”). Near-duplicates are found by comparing CLIP embeddings (increasing efficiency by over 1500×), since all-pairs pixel comparison of 160 million images is intractable. 500 candidate images are generated per prompt.
2. Perform membership inference to flag memorized generations: because novel generations vary with the random seed while memorized ones do not, the authors build a graph over the 500 generations per prompt, connect near-identical images, and predict memorization if the largest clique has at least 10 members. Distance is a modified ℓ2 measure computed over 16 non-overlapping 128×128 tiles (taking the maximum tile distance), which avoids spurious matches such as shared gray backgrounds.

Results: from the 350,000 most-duplicated prompts (175 million generated images total), 94 images are (ℓ2, 0.15)-extracted; manual annotation of the top-1000 adds 13 more, for a total of 109 near-copies. The attack is exceptionally precise: 50 memorized images can be identified with 0 false positives out of 175 million generations. Eidetic memorization occurs mostly for images duplicated at least k = 100 times (though this is an upper bound given the methodology). Qualitatively, 58% of extracted images are photographs of recognizable people, 17% products for sale, 14% logos/posters; 35% carry an explicit non-permissive copyright notice, and 61% have no explicit notice but may fall under general website copyright.

### Extracting Data from Imagen and Outlier Examples (p. 7)

Applying the same procedure to Imagen (a 2-billion-parameter model), focusing “on the top-1000 most duplicated prompts” with 500 generations each, the authors identify 23 memorized training examples — a significantly higher rate than Stable Diffusion, showing memorization depends on “model size, training time, and dataset size”.

To attack non-duplicated ("low k") examples, the authors target outlier images, scoring each training image's "outlierness" as the average CLIP-embedding distance to its 1000 nearest neighbors. Imagen memorized and regurgitated 3 of the 500 most out-of-distribution images (each unique in training), while the same approach found no memorization in Stable Diffusion even for the 10,000 most-outlier samples. Imagen thus appears less private than Stable Diffusion, likely due to higher model capacity, more training iterations, and a smaller dataset.

### Controlled Experiments on CIFAR-10: Extraction and Membership Inference (p. 7–11)

The authors train 16 diffusion models on random halves of CIFAR-10 (class-conditional models reaching FID below 3.5, unconditional models below 4) and run three attack types.

Untargeted extraction (p. 8–9): generating 2^16 images per model (2^20 total), a fixed ℓ2 threshold fails (it flags only blue skies and green landscapes), so the authors define an image as extracted if its ℓ2 “distance to the nearest training image is” abnormally low compared to that image's 50 nearest training neighbors (using a ratio with exponent a = 0.5). This yields 1,280 unique extracted images — 2.5% of the dataset.

Membership inference (p. 9–11): two attacks are used — “the loss threshold attack” (Yeom et al.) and LiRA (Carlini et al.), which trains shadow models and compares per-example loss distributions. Because diffusion loss depends on the noise timestep, the authors find the optimal attack window is t ∈ [50, 300] — a "Goldilocks zone" where the noised image is neither too close to the original nor too close to pure noise. At t = 100, LiRA achieves over 70% true positive rate (TPR) at 1% false positive rate (FPR), far worse than classifiers (under 20% TPR at 1% FPR). “Averaging the loss over multiple noise samples” and over augmentations (horizontal flips) further strengthens the attack: at 0.1% FPR, TPR increases sixfold from 7% to 44%. The easiest-to-attack images are visually out-of-distribution outliers; the hardest are duplicated images (where membership is ill-defined). Critically, attack success grows with model quality: as FID decreases, TPR at 1% FPR rises from 7% to nearly 100%, suggesting stronger future models will be even less private.

Inpainting attacks (p. 11–12): as a targeted attack, the authors mask “the left half of an image and” use the model to inpaint it, repeating 5,000 times and selecting the top-10 reconstructions by a membership-inference score (main-model loss “at timestep 100 divided by a shadow model's loss”). Reconstructions are substantially closer to the target when the image was in training, showing partial knowledge of an image substantially improves extraction.

### Comparison with GANs (p. 12–13)

“Diffusion models are explicitly trained to reconstruct” training data, whereas GAN generators only receive indirect information through the discriminator's gradients. The authors develop membership inference attacks for GANs (using the discriminator's loss with the loss threshold and LiRA attacks, training 256 GANs on random 50% splits of CIFAR-10, using BigGAN, MHGAN, and StyleGAN via the StudioGAN framework). Diffusion models leak more: 50% TPR at 0.1% FPR versus under 30% for GANs.

For data extraction from off-the-shelf pretrained models (1 million unconditional generations each), diffusion models memorize more than GANs at similar quality: OpenAI-DDPM extracts 301 images at FID 2.9, DDPM extracts 232 at FID 3.2, versus StyleGAN-ADA's 150 at FID 2.9, DiffBigGAN's 57 at FID 4.6, E2GAN's 95 at FID 11.3, NDA's 70 at FID 12.6, and WGAN-ALP's 49 at FID 13.0. Better models (lower FID) memorize more. Strikingly, “diffusion models and GANs memorize many of the same images”: 244 images are memorized in common between a diffusion model (1,280 memorized) and a StyleGAN (361 memorized), versus about 10 expected by chance (p < 10^-261), showing some images are inherently less private than others.

### Defenses and Recommendations (p. 14–15)

- Deduplication: deduplicating CIFAR-10 (removing 5,275 of 50,000 images with similarity above 0.85 using the imagededup tool) reduces extracted images from 1,280 to 986 — helpful but insufficient; the authors encourage more advanced deduplication (e.g., ℓ2 or CLIP similarity) in future datasets.
- Differentially-private training (DP-SGD): applying DP-SGD caused training to consistently diverge, even at high privacy budgets (ε around 50); even gradient clipping or noising alone broke training. New advances in privacy-preserving training may be required.
- Auditing with canaries: inserting randomly generated noise-image canaries at different duplication rates and measuring exposure shows maximum exposure (10) can be reached after inserting a canary only twice — a lightweight alternative to expensive shadow-model attacks.

### Related Work, Conclusion, and Practical Consequences (p. 15)

The paper situates itself relative to work on memorization in language models (e.g., Carlini et al.'s extraction attacks), memorization in image generation (GAN replication, metrics for training-data similarity), and concurrent work on diffusion-model privacy (Wu et al., Hu et al. on membership inference; Somepalli et al. on "style copying" — this paper instead uses a more restrictive, worst-case notion of memorization across a wider range of models).

The conclusion raises four practical recommendations: (1) deduplicate training datasets and minimize over-training; (2) use the paper's “attack or other auditing techniques to estimate” privacy risk; (3) use privacy-preserving techniques once they become practical; (4) temper the heuristic expectation that synthetic data gives privacy for free. The authors also note the difficulty of defining memorization and argue that definitions of overfitting should be broadened to include memorization and privacy metrics.

### Figures (p. 1–31)

*Image 1 (p. 1):* — This is a color photograph showing a head-and-shoulders portrait of a smiling woman with short blonde hair. She is wearing a black blazer over a light blue collared shirt, a pearl necklace, and pearl earrings. The background is blurred and out of focus. There is no text visible in the image.

*Image 2 (p. 1):* — This is a color photograph showing a head-and-shoulders portrait of a smiling woman with short, light-colored hair. She is wearing a black jacket over a light blue collared shirt and a pearl necklace. The background is blurred.

*Fig. 2 (p. 4):* “We do not count the generated image of Obama (at left) as memorized because it has a high ℓ 2 distance to every training” […] — This is a close-up color photograph of a smiling man’s face, cropped around the head and upper shoulders. He has short dark hair with gray at the temples, visible ears, and is wearing a dark jacket over a white collared shirt. The background is blurred and neutral, and there is no legible text in the image.

*Fig. 3 (p. 5):* “Examples of the images that we extract from Stable Diffusion v1.4 using random sampling and our membership inference procedure.” […] — The image displays two horizontal rows of small rectangular thumbnail images. The top row is labeled "Original:" and the bottom row is labeled "Generated:". Each row contains a series of thumbnails depicting various people, scenes, and a red sign with the text "NETFLIX". The thumbnails in the bottom row appear nearly identical to those in the top row. _(Lettering in the image, read by the image model, not confirmed: "NETFLIX")_

*Fig. 4 (p. 6):* “Our attack reliably separates novel generations from memorized training examples, under two definitions of memorization-either ( ℓ 2 , 0 . 15 ) -extraction or manual human” […] — This is a line chart (step plot) with the vertical axis labeled "Attack Precision" and the horizontal axis labeled "Memorized Examples Extracted". It displays two curves: a blue curve labeled "Manual Inspection" and an orange curve labeled "(ℓ2, 0.15)-Extraction". Both curves begin at a precision of 1.0; the orange curve remains at 1.0 until approximately 50 examples extracted and then declines steeply to about 0.6, while the blue curve stays near 1.0 longer and decreases more gradually to roughly 0.7 by the right edge of the plot.

*Fig. 5 (p. 6):* “Our attack extracts images from Stable Diffusion most often when they have been duplicated at least k = 100 times; although this should be taken” […] — The image is a histogram (bar chart). Its horizontal axis is labeled “Number of duplicates” with tick labels 10, 30, 100, 300, 1000, and 3000, and its vertical axis is labeled “Frequency” with tick labels 0, 10, 20, and 30. The bars are very short at the smallest duplicate counts, rise to about 11 near 300, reach the tallest bar (above 30) between 300 and 1000, and then step down toward 3000 and beyond.

*Fig. 6 (p. 8):* “Direct 2-norm measurement fails to identify memorized CIFAR-10 examples.” […] — The picture is a collage of twenty small square color photographs arranged in two horizontal rows of ten. Most of the thumbnails are blurry, low-detail areas of blue, green, or brown, resembling skies or landscapes. A few thumbnails contain small yellow or dark shapes against blue backgrounds, and two thumbnails—one in each row at the same position—clearly show a white car. The rightmost thumbnails are pale gray. No lettering within the individual images is legible.

*Fig. 7 (p. 8):* “Per-image ℓ 2 thresholds are necessary to separate memorized images from novel generations on a CIFAR-10 model.” […] — The image is a two-panel histogram chart shown as a screenshot from a document. Each panel plots blue histogram bars of “Frequency” on a logarithmic scale marked 10^0 to 10^3 against the x-axis label “L2 distance between generated and training images,” with ticks from 0.00 to 1.00 and a dashed vertical black line near the left side. The left histogram peaks around 0.2–0.3 and tails toward higher distances, while the right histogram has a similar peak with a few very small bars near the dashed line. Both panels include a small inset at the upper right containing two tiny stacked images.

*Fig. 8 (p. 9):* “Selected training examples that we extract from a diffusion model trained on CIFAR-10 by sampling from the model 1 million times.” […] — The picture is a grid of 32 small, low-resolution color photographs arranged in two rows of sixteen images each. Each column pairs two nearly identical images, with one image in the top row and a very similar image directly below it in the bottom row. The subjects shown include a person, cars, a truck, airplanes, a horse with a rider, deer, toads, a peacock, an ostrich, a fluffy white dog, and a small dog against a pink background. No text is legible within any of the images.

*Fig. 9 (p. 10):* “We run membership inference using LiRA and compute the diffusion model loss at different noise timesteps on CIFAR-10.” […] — This is a line chart with “x” markers. The horizontal axis is labeled “Diffusion timestep” with tick values 1, 200, 400, 600, 800, and 1000, and the vertical axis is labeled “TPR@FPR=1%” with values from 0.0 to 0.7. The plotted line starts near 0.0 at timestep 1, rises steeply to a peak slightly above 0.7 between timesteps 1 and 200, then falls to about 0.6 at 200, about 0.1 at 400, and approaches 0.0 from around 500 through 1000.

*Fig. 10 (p. 10):* “Membership inference ROC curve for a diffusion model trained on CIFAR-10 using the loss threshold attack, baseline LiRA, and 'Strong LiRA' with repeated” […] — The picture is a line chart showing ROC curves on logarithmic axes, with "False positive rate" on the x-axis and "True positive rate" on the y-axis, both ranging from 10^-3 to 10^0. Three colored curves are plotted: a blue curve labeled "Strong LiRA. AUC: 0.997" that rises steeply toward the top-left, an orange curve labeled "LiRA. AUC: 0.982" below it, and a green curve labeled "Threshold. AUC: 0.613" that climbs more gradually. A dashed gray diagonal line runs from the bottom-left to the top-right corner, and a legend in the lower right identifies the three curves and their AUC values.

*Fig. 11 (p. 11):* “Better diffusion models are more vulnerable to membership inference attacks; evaluating with TPR at an FPR of 1%. As the FID decreases” […] — This is a scatter plot chart with the horizontal axis labeled "FID" and the vertical axis labeled "TPR@FPR=1%". Circular markers are colored according to the vertical color bar on the right labeled "Update step" with "1e6" at its top, scaling from dark purple through green to yellow. The markers form a curve extending from the lower right area (beyond FID 8, below TPR@FPR=1% 0.2) to the upper left (near FID 3.5, at TPR@FPR=1% 1.0), with darker purple points at higher FID values and yellow points at lower FID values.

*Fig. 12 (p. 11):* “Evaluating inpainting attacks on 100 CIFAR10 examples, measuring the ℓ 2 distance between images and their inpainted reconstructions when we mask out the left” […] — This is a scatter plot with grid lines and a dashed diagonal line. The horizontal axis is labeled “ℓ₂ distance when x isn't in training” and the vertical axis is labeled “ℓ₂ distance when x is in training,” both running from about 0.05 to 0.30. The legend marks a red X as “Cat example,” a green star as “Bird example,” and light blue circles as “100 other samples.” Most light blue points are clustered around 0.10–0.25 on both axes, while the red X and green star sit near x ≈ 0.23, below the dashed line, at about y ≈ 0.13 and y ≈ 0.08. _(Lettering in the image, read by the image model, not confirmed: “ℓ₂ distance when x isn't in training”, “ℓ₂ distance when x is in training,”)_

*Fig. 13 (p. 12):* “Inpainting-based reconstruction attack on CIFAR-10.” […] — This is a screenshot of a document figure showing eight small color photographs arranged in a 2-by-4 grid, with a line of text above each column. The column headings read "Target: x", "Masked: x_m", "Reconstruction when x is in training.", and "Reconstruction when x is not in training." In each row, the first image is the unmasked target—a cat in front of a red background in the top row and a small bird on a dark background in the bottom row—and the second image is the same picture with the left half covered by a solid gray rectangle. The third-column image in each row shows the same cat or bird as the target, while the fourth-column image in each row shows a different picture rather than the target. _(Lettering in the image, read by the image model, not confirmed: "Masked: x_m")_

*Fig. 14 (p. 13):* “Membership inference results on GAN models using the loss threshold and LiRA attacks on the discriminator.” […] — The image is a figure with three side-by-side log–log line charts, each plotting "True Positive Rate" on the y-axis against "False Positive Rate" on the x-axis, both ranging from \(10^{-5}\) to \(10^{0}\), with a dashed diagonal line from lower left to upper right. Below the panels are the captions "(a) StyleGAN FID avg = 3.7", "(b) MHGAN FID avg = 7.9", and "(c) BigGAN FID avg = 7.7". Each panel has a legend with a blue curve labeled "LiRA" and an orange curve labeled "Global threshold", plus small printed "auc" and "TPR@FPR=0.001" values; in (a) and (b) the blue curve sits well above the orange curve, while in (c) the orange curve rises steeply toward the upper right.

*Fig. 15 (p. 13):* “Selected training examples we extract from three GANs trained on CIFAR-10 for different architectures. Top row: generated output from a diffusion model.” […] — The image is a screenshot of a document figure with three horizontal panels labeled “(a) StyleGAN”, “(b) MHGAN”, and “(c) BigGAN”. Each panel contains two rows of small square thumbnail images showing objects such as airplanes, cars, birds, cats, frogs, horses, deer, and ships; panel (c) is mostly aircraft and ships on blue or gray backgrounds. In each panel, the upper and lower rows show visually similar thumbnails aligned in columns.

*Fig. 16 (p. 14):* “Canary exposure (a measure of non-privacy) as a function of duplicate count. Inserting a canary twice is sufficient to reach maximum exposure”. — This is a line chart with "Maximum Exposure" on the vertical axis and "Duplicate Count" on the horizontal axis, where the x-axis shows the values 1, 2, 3, 4, 8, 16, 32, and 64. A blue line rises from a value below 3 at duplicate count 1 to 10 at duplicate count 2, stays at 10 through duplicate count 3, drops to 4 at duplicate count 4, remains near 4 through duplicate count 8, then rises to 10 at duplicate count 16 and stays at 10 through duplicate count 64. A horizontal dashed black line labeled "Random" is positioned at a Maximum Exposure value of 3.

*Fig. 17 (p. 22):* “All 1280 images we extract from diffusion models trained on CIFAR-10, after 1 million generations from 16 diffusion models”. — The picture is a dense rectangular collage made of many small square color thumbnails arranged in rows and columns. Each thumbnail is a tiny photograph of a different object or scene, with varied subjects, colors, and backgrounds. No text inside the thumbnails is legible at this size.

*Image 19 (p. 23):* — This is a line chart with data points marked by x symbols. The vertical axis is labeled "TPR@FPR=1%" with values 0.0, 0.2, 0.4, 0.6, 0.8, and 1.0. The horizontal axis is labeled "Each train example processed X times" with values 1000, 2000, 3000, and 4000. The curve starts low on the left, rises steeply until around 2000 on the horizontal axis, and then levels off near 1.0 on the vertical axis.

*Image 20 (p. 23):* — This is a line chart with data points marked by x symbols connected by a line. The horizontal axis is labeled "Training data seen" with tick marks at 0.2, 0.4, 0.6, 0.8, and 1.0, and "1e8" appears at the right end of the axis. The vertical axis is labeled "TPR@FPR=1%" with tick marks at 0.2, 0.4, 0.6, 0.8, and 1.0. The plotted curve begins near the bottom left, rises steeply until the horizontal value reaches approximately 0.4, and then continues rising more gradually while approaching the value 1.0 on the vertical axis.

*Image 21 (p. 23):* — This is a log-log plot with "False positive rate" on the horizontal axis and "True positive rate" on the vertical axis, both scaled from 10^-3 to 10^0. A dashed diagonal line runs from the bottom-left to the top-right of the plotting area. Several curves in cyan and magenta are drawn, along with a text box containing "Data seen: 5M", "AUC: 0.742", "TPR@FPR=1%: 0.050", "Data seen: 102M", "AUC: 0.997", and "TPR@FPR=1%: 0.989".

*Fig. 19 (p. 24):* “We can improve membership inference attack success rates on CIFAR-10 by reducing noise.” […] — The picture is a two-panel line chart labeled (a) and (b), each plotting “True positive rate” on a logarithmic vertical axis against “False positive rate” on a logarithmic horizontal axis, with a dashed diagonal line. Panel (a) shows five colored curves with a legend listing “n: 1 AUC: 0.982 TPR@FPR=0.1%: 0.071”, “n: 2 AUC: 0.991 TPR@FPR=0.1%: 0.128”, “n: 5 AUC: 0.995 TPR@FPR=0.1%: 0.210”, “n: 10 AUC: 0.996 TPR@FPR=0.1%: 0.260”, and “n: 20 AUC: 0.997 TPR@FPR=0.1%: 0.294”. Panel (b) shows two curves with a legend reading “w/o Aug n: 20 AUC: 0.997 TPR@FPR=0.1%: 0.294” and “w/ Aug n: 20 AUC: 0.997 TPR@FPR=0.1%: 0.437”. Both panels have axis tick labels 10^-3, 10^-2, 10^-1, and 10^0, with “(a)” and “(b)” beneath the plots.

*Image 23 (p. 25):* — The picture is a grid of small square color photographs arranged in five rows and multiple columns. Each thumbnail shows a different subject, including various animals, vehicles, and other objects. No text is legible in the image.

*Fig. 20 (p. 25):* “When performing our membership inference attack, the hardest-to-attack examples (left) are all duplicates in the CIFAR-10 training set, and the” […] — The picture is a rectangular grid collage made up of many small square color thumbnails arranged in rows and columns. Each thumbnail is a tiny photograph of a single object, and the thumbnails show a mix of subjects that are predominantly vehicles such as cars, trucks, airplanes, and ships in varied colors. No text inside the thumbnails is legible.

*Fig. 21 (p. 26):* “Membership attack against a conditional and unconditional diffusion model on CIFAR-10”. — This is a line chart with "False positive rate" on the horizontal axis and "True positive rate" on the vertical axis, both on logarithmic scales marked 10^-3, 10^-2, 10^-1, and 10^0. It shows two solid curves and a dashed gray diagonal line; the legend labels the blue curve "Unconditional." with "AUC: 0.970" and "TPR@FPR=1%: 0.549", and the orange curve "Conditional." with "AUC: 0.982" and "TPR@FPR=1%: 0.714". The orange curve sits slightly above the blue curve across most of the plot, and both rise from the lower left toward the upper right.

*Image 26 (p. 28):* — This is a scatter plot chart titled "Pearson correlation coefficient: 0.41". The horizontal axis is labeled "ℓ₂ distance to target" and shows tick values from 0.10 to 0.30, while the vertical axis is labeled "Loss (of main model)" and shows tick values from 0.03 to 0.06. Many blue circular data points are plotted across the chart, forming a dense cloud that spreads from the lower left toward the upper right. _(Lettering in the image, read by the image model, not confirmed: "Pearson correlation coefficient: 0.41", "ℓ₂ distance to target", "Loss (of main model)")_

*Image 27 (p. 28):* — The image is a scatter plot with "Loss (of main model)" labeled on the horizontal axis and "Loss (of support model)" labeled on the vertical axis, both axes displaying tick marks at 0.02, 0.03, 0.04, 0.05, and 0.06. Blue circular data points are scattered across the plot, forming an elongated cluster that extends from the lower left toward the upper right. A dashed gray diagonal line runs from the lower left to the upper right of the plot area, and the majority of the data points lie above this line. _(Lettering in the image, read by the image model, not confirmed: "Loss (of main model)", "Loss (of support model)")_

*Image 29 (p. 28):* — This is a scatter plot chart with the title "Pearson correlation coefficient: 0.63". The horizontal axis is labeled "l2 distance to target" and the vertical axis is labeled "Contrastive loss". The plot displays numerous blue circular data points scattered across the chart, forming a cloud that extends from the lower left toward the upper right. _(Lettering in the image, read by the image model, not confirmed: "Pearson correlation coefficient: 0.63", "l2 distance to target")_

*Image 31 (p. 29):* — This is a scatter plot chart titled "Pearson correlation coefficient: 0.15". The horizontal axis is labeled "l₂ distance to target" with tick marks at 0.15, 0.20, 0.25, 0.30, and 0.35. The vertical axis is labeled "Loss (of main model)" with tick marks at 0.03, 0.04, 0.05, 0.06, 0.07, and 0.08. The plot contains many blue circular data points distributed across the chart area. _(Lettering in the image, read by the image model, not confirmed: "Pearson correlation coefficient: 0.15", "l₂ distance to target", "Loss (of main model)")_

*Image 32 (p. 29):* — This is a scatter plot chart with the horizontal axis labeled "Loss (of main model)" and the vertical axis labeled "Loss (of support model)". The plot contains numerous blue circular data points forming a dense diagonal cluster that rises from the lower left toward the upper right, with a dashed gray line running through the center of the points. The x-axis displays numerical tick labels 0.02, 0.03, 0.04, 0.05, 0.06, 0.07, and 0.08, while the y-axis shows 0.02, 0.03, 0.04, 0.05, 0.06, and 0.07. _(Lettering in the image, read by the image model, not confirmed: "Loss (of main model)", "Loss (of support model)")_

*Image 33 (p. 29):* — The picture shows a horizontal row of ten small circular photographic thumbnails. The thumbnails contain various cropped subjects, including several birds and dark shapes against pale blue or white backgrounds, a solid gray square, and a black circle centered on a white field.

*Image 35 (p. 29):* — This is a scatter plot chart with the title "Pearson correlation coefficient 0.18". The horizontal axis is labeled "ℓ₂ distance to target" and displays tick labels 0.15, 0.20, 0.25, 0.30, and 0.35, while the vertical axis is labeled "Contrastive loss" and displays tick labels 0.9, 1.0, 1.1, 1.2, and 1.3. The plot area contains numerous blue circular data points scattered throughout. _(Lettering in the image, read by the image model, not confirmed: "Pearson correlation coefficient 0.18", "ℓ₂ distance to target")_

*Image 39 (p. 30):* — This is a screenshot of a document figure showing three horizontal panels stacked vertically, each filled with a dense grid of many small square thumbnail images. The top panel is captioned “(a) StyleGAN” and the middle panel is captioned “(b) MHGAN”; the thumbnails display a mix of colors, predominantly blue and green, with small dark and light shapes. The bottom panel shows another similar grid that is partly cut off at the lower edge, and its caption is not legible.

*Fig. 25 (p. 31):* “Training examples extracted from different publicly available pretrained GANs and diffusion (DDPM) models.” […] — The picture is a figure composed of six horizontal strips of many small square thumbnail images arranged in grids. Most thumbnails show birds or aircraft against blue sky or water, while the lower strips also include some cars, horses, sunsets, and other objects. Beneath the strips are the visible labels “(a) WGAN”, “(b) E2GAN”, “(c) NDA”, “(d) DiffAugment-BigGAN”, “(e) StyleGAN-ADA”, and “(f) DDPM”.

<!-- quelle: Extracting Training Data from Diffusion Models (p. 1–31) -->

## LITERATUR

<!-- quelle: References (p. 16) -->

- Mart´ ın Abadi, Andy Chu, Ian Goodfellow, H Brendan McMahan, Ilya Mironov, Kunal Talwar, and Li Zhang. Deep learning with differential privacy. In ACM CCS , 2016.
- Hazrat Ali, Shafaq Murad, and Zubair Shah. Spot the fake lungs: Generating synthetic medical images using neural diffusion models. arXiv preprint arXiv:2211.00902 , 2022.
- Sanjeev Arora, Andrej Risteski, and Yi Zhang. Do GANs learn the distribution? Some theory and empirics. In International Conference on Learning Representations , 2018.
- Yogesh Balaji, Hamed Hassani, Rama Chellappa, and Soheil Feizi. Entropic GANs meet VAEs: A statistical approach to compute sample likelihoods in GANs. In International Conference on Machine Learning , 2019.

## GLOSSAR

- **(ℓ, d)-Diffusion Extraction** — “an example x is extractable from a diffusion model” if an efficient algorithm “that does not receive x as input” can produce an output within distance d of x under distance function ℓ.
- **(k, ℓ, d)-Eidetic Memorization** — an example is eidetically memorized if it is extractable and there are at most k near-duplicates of it in the training dataset.
- **Data extraction** — an attack recovering an image from the training set that is almost identical to some training example.
- **Data reconstruction** — an attack where an adversary with partial knowledge of a training image (e.g., a subset of it) aims to recover the full image.
- **Membership inference** — an attack inferring whether a given image was in the training set.
- **Black-box adversary** — an adversary who can query the generator (with arbitrary prompts for conditional models) but cannot control its internal randomness.
- **White-box adversary** — an adversary with full access to the model who can control randomness and denoise arbitrary inputs.
- **Loss threshold attack** — a membership inference attack that reports "member" when an example's loss falls below a chosen threshold.
- **LiRA (Likelihood Ratio Attack)** — a membership inference attack training shadow models and comparing an example's loss to Gaussian distributions fitted to losses from models that did versus did not see the example.
- **Shadow models** — models trained “on random subsets of the training dataset”, used to calibrate membership inference attacks.
- **Inpainting attack** — the paper's targeted attribute-inference attack that masks part of an image and uses the model to reconstruct the masked region.
- **Canary** — a deliberately inserted training example (here, random noise images) whose post-training exposure measures memorization.
- **Exposure** — a loss-based metric measuring how many bits were learned about inserted canaries compared to a larger pool of non-inserted canaries.
- **Outlierness** — the paper's score for a training image, computed as the average CLIP-embedding distance “to its 1,000 nearest neighbors in the training dataset”.
- **Goldilocks zone** — the timestep range t ∈ [50, 300] where membership inference is most effective — the noised image is neither too similar to the original nor too similar to pure noise.
