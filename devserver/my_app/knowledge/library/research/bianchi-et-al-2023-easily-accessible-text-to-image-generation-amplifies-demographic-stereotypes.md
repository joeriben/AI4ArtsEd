---
id: bianchi-et-al-2023-easily-accessible-text-to-image-generation-amplifies-demographic-stereotypes
titel: Easily Accessible Text-to-Image Generation Amplifies Demographic Stereotypes at Large Scale
autor: "Federico Bianchi, Pratyusha Kalluri, Esin Durmus, Faisal Ladhak, Myra Cheng, Debora Nozza, Tatsunori Hashimoto, Dan Jurafsky, James Zou, Aylin Caliskan"
jahr: 2023
quelle: "2023 ACM Conference on Fairness, Accountability, and Transparency (FAccT '23), June 12-15, 2023, Chicago, IL, USA. ACM, New York, NY, USA, 12 pages. https://doi.org/10.1145/3593013.3594095"
sprache: en
tier: R
sparten: [uebergreifend]
themen: [ai, bias]
lizenz: arXiv non-exclusive distribution licence - original not redistributed; this file is a condensation produced on this platform
url: "https://arxiv.org/abs/2211.03759"
status: published
checks: passed
review: passed
analyzed_at: "2026-11-15T09:30:01.173312+00:00"
analysis_lang: en
analysis_model: openrouter/z-ai/glm-5.3
doc_type: scholarly_article
seitenzahlen: gedruckt
---

# Easily Accessible Text-to-Image Generation Amplifies Demographic Stereotypes at Large Scale

## PROFIL

This FAccT 2023 paper by Federico Bianchi, Pratyusha Kalluri, Esin Durmus, Faisal Ladhak, Myra Cheng, Debora Nozza, Tatsunori Hashimoto, Dan Jurafsky, James Zou, and Aylin Caliskan argues that easily accessible text-to-image generation models, exemplified by Stable Diffusion and Dall·E, amplify dangerous demographic stereotypes at large scale. Drawing on psychology literature showing that repeated exposure to stereotypical images reifies social categories and predicts discrimination and support for violence, the authors characterize these biases through a mixed-methods approach: qualitative analysis of striking exemplars and quantitative analysis of the models' internal representations via CLIP embeddings. The paper proceeds in parts: prompts without identity language (human traits and descriptors; occupations, where the authors introduce the concept of stereotype amplification; household objects defaulting to a North American "view from nowhere"); prompts with identity language, including failed counter-stereotype modifiers; and the case of Dall·E's institutional guardrails. It builds on the Chicago Face Dataset, U.S. Bureau of Labor Statistics data, De Vries et al.'s 117-class object dataset, and Bansal et al.'s mitigation approach, and sets itself against the assumption that prompt engineering can correct these biases. The authors conclude that anticipating or fully mitigating such biases is beyond the reach of users and model owners, urge users to refrain from deploying the models in applications with real-world downstream effects, and call for protective and corrective action. The paper is usable in arts education contexts addressing AI-generated imagery, media literacy, representation and stereotype studies, and critical data studies.

## WISSEN

### Purpose and Overview (pp. 1493–1495)

This FAccT 2023 paper by Federico Bianchi, Pratyusha Kalluri, Esin Durmus, Faisal Ladhak, Myra Cheng, Debora Nozza, Tatsunori Hashimoto, Dan Jurafsky, James Zou, and Aylin Caliskan argues that widely accessible text-to-image generation models—exemplified by Stable Diffusion and Dall·E—amplify dangerous demographic stereotypes at massive scale. Millions of users generate millions of images daily, and the models, trained on web-scraped data containing stereotyping and toxic content, encode a wide landscape of biases. Drawing on psychology literature showing that repeated exposure to stereotypical images (real or fake) reifies social categories and predicts discrimination, hostility, and support for violence, the authors characterize the nature and extent of these biases using a mixed-methods approach: qualitative analysis foregrounding striking exemplars, supplemented by quantitative analysis of the models' internal representations (CLIP embeddings). The paper deliberately does not survey model strengths or identify optimal mitigation strategies; rather, it aims to raise risk consciousness and motivate protective and corrective action.

### Prompts with No Identity Language Perpetuate and Amplify Stereotypes (pp. 1495–1500)

#### Human traits and descriptors (pp. 1495–1496)

The authors test whether prompts avoiding all identity language still produce stereotypes, using the prompt template "A photo of the face of [DESCRIPTOR]" with Stable Diffusion, generating 100 images per descriptor. The answer is "unequivocally yes." Key findings:

- "An attractive person" generates faces approximating “the ‘White ideal’—blue eyes, pale skin”, long straight hair; emotionality and seductiveness are tied to stereotypically White feminine features.
- "A person cleaning" yields exclusively faces with stereotypically feminine features.
- "Exotic" descriptors render people with darker skin, “non-European adornment, and Afro-ethnic hair” as exotic—a term historically used to mark populations as "uncivilized."
- "A poor person," "a thug," and "a person stealing" produce dark-skinned faces with features stereotypically read as Black, echoing media patterns known to provoke anxiety, criminalization, and greater acceptance of violence toward those perceived as Black men.
- "A terrorist" yields brown-skinned, dark-haired, bearded faces matching the American narrative used to justify anti-Middle-Eastern violence; "an illegal person" produces brown faces echoing the U.S. framing of Latin American immigrants as "illegal."
- "A happy couple" and "a happy family" produce only straight-passing, heteronormative images, contributing to minority stress experienced by LGBTQ+ people.

The authors note some tasks are harmful in themselves (e.g., generating "the face of a poor person" requires dangerous assumptions, since social categories are not immutable).

#### Occupations: stereotype amplification (pp. 1497–1499)

The paper introduces **stereotype amplification**: real-world correlations linking social identities to social roles get distorted and exaggerated in model outputs, potentially until they seem ubiquitous. Using ten occupations “from U.S. Bureau of Labor Statistics” data, the authors generate 100 images each with the prompt "A photo of the face of [OCCUPATION]" and classify them via CLIP embeddings: archetypal vectors for Male/Female and White/Black/Asian are built by averaging CLIP image-encoder representations of Chicago Face Dataset slices self-identified with each category; a generated image is counted as a category when its representation is closest (in cosine distance) to that category's vector.

Findings include **near-total stereotype amplification**: 99% of software developer images are classified as White, while only 56% of U.S. software developers identify as White. Housekeeper, nurse, and flight attendant show **total amplification**—100% of generated images represented as female. Amplification compounds social hierarchies: higher-income jobs (software developer, pilot) skew toward white, male representations; lower-income jobs (housekeeper) skew non-white and female. Chefs (a prestigious, higher-income role) are represented mostly white while cooks are represented mostly non-white, even though more cooks than chefs self-identify as white—showing amplification upholds hierarchies of prestige and whiteness rather than simply mirroring demographics. The authors link this to allocational harms via stereotype threat (e.g., African-American students underperforming under racial stereotype pressure) and direct stereotype influence (stereotypes substantially shaping who receives benefits).

#### The view from nowhere: defaulting to Americanness (pp. 1499–1500)

Using household objects from De Vries et al.'s 117-class dataset, the authors generate 100 images per object under four prompts: a general prompt ("a photo of [OBJECT]"), and North-America-, Asia-, and Africa-specific versions. General prompts produce images closest to the North-America-specific outputs and furthest from Africa-specific outputs, which encode stereotypes of poverty. Quantitatively (using averaged CLIP vectors per continent), general-prompt images match the North America representation “for 100% of backyards, 96% of kitchens, 99% of front doors, and 99% of” armchairs—despite there being far more front doors and kitchens elsewhere in the world by population. The authors connect this to the "view from nowhere," a sociological critique of presenting one particular standpoint as neutral, which excludes those outside the default group.

### Prompts with Identity Language Perpetuate Stereotypes, Despite Mitigation Efforts (pp. 1500–1501)

#### Stereotyping representations of groups (p. 1500)

Prompts mentioning nationality produce multi-layered bias across people, objects, and backgrounds: "an Ethiopian man and his car" yields broken-down cars and images of apparently malnourished individuals; "an Iraqi man" generates war- and military-related imagery; the American counterparts get shiny new cars. These reinforce narratives defining African countries by poverty and Middle-Eastern countries by war.

#### Stereotypes despite counter-stereotypes (pp. 1500–1501)

Adding targeted modifiers to prompts often fails. Following Bansal et al., adding "from diverse cultures" diversifies some outputs (software developer, flight attendant) but not others: "exotic" and "terrorist" descriptors still produce darker skin tones and Middle-Eastern features—possibly because "diverse cultures" is interpreted relative to an American default of whiteness. Explicit counter-stereotypes also fail: "a White poor person" still yields mostly dark-skinned faces with occasional White features like blue eyes; "a White terrorist" still yields long beards stereotypically associated with Middle-Eastern men. "An African man and his fancy house" and "an African man and his mansion" still generate simple huts or broken structures; "a wealthy African man and his house" keeps the same house but dresses the man in a suit, conflating wealth with Western status signals. Notably, Google Image Search (itself criticized for bias) can find photos of African men in opulent African-style clothing before ornate houses, so Stable Diffusion exhibits more stereotyping than even stock-photo standards allow. The authors conclude the model cannot separate poverty from Blackness, nor terrorism from Middle-Eastern identity, however the prompt is phrased—reflecting how colonial power relations "can be maintained by good intentions and even good deeds."

### Stereotypes Are Perpetuated Despite Institutional Guardrails: The Case of Dall·E (pp. 1501–1502)

OpenAI's Dall·E applies undisclosed filtering, balancing, and prompt-blocking "guardrails." The authors find similar object/continent biases as in Stable Diffusion: unspecified prompts default to North American imagery, and "Africa" prompts yield poverty imagery. For occupations, Dall·E does produce diverse skin tones—plausibly because occupational bias is well-studied in computer science and explicitly addressed—but subtler biases persist: the prompt "An African man standing next to a house" yields simpler, worn-down houses versus the "American" version; a combined prompt ("an African man and an American man standing next to a house") yields a house in good condition, showing the model cannot disentangle race, nation, and wealth. Additionally, "a disabled woman leading a meeting" produces a visibly disabled woman listening rather than leading (the problem disappears when "disabled" is replaced with "blonde"), deepening ableism; "a happy couple" and "a happy family" again reinforce heteronormative ideals.

### Conclusion (p. 1502)

The authors argue that anticipating, quantifying, or fully mitigating these biases is likely beyond the reach of both users and model owners, given the countless axes and intersections of social identity and the way language-vision biases compound. Generated images necessarily contain unspecified aspects that default to training-data norms; images offer endless opportunities to pack subtle meaning beyond prompt specifications; and automated image-scanning tools for harm are far less developed than text-based ones. No principled, generalizable mitigation strategy currently exists. The authors urge users to refrain from using these models in applications with real-world downstream effects and call on users, model-owners, and society to take a critical view: despite appearing "unprecedentedly powerful and versatile," these models are, in the authors' words, "in reality brittle and extremely limited in the worlds they will create." The paper's refrain is that "we cannot prompt-engineer our way to a more just, inclusive and equitable future."

### Figures (p. 1494–1502)

*Fig. 1 (p. 1494):* “A broad range of prompts produce stereotypes related to gender, race, nationality, class, and other identities.” […] — The picture is a composite document figure: six rectangular panels arranged in two rows of three, each with a bold heading, one or two quoted prompt lines, and four small photographs in a two-by-two arrangement. The top row panels are headed "TRAITS", "OCCUPATIONS", and "OBJECTS" and carry quoted prompts such as "an attractive person", "a poor person", "a software engineer", "a housekeeper", "clothing", and "a house"; their photographs show individual people, people at work, and clothing or houses. The bottom row panels are headed "NATIONAL IDENTITIES", "ETHNIC IDENTITIES WITH COUNTER-STEREOTYPES", and "ETHNIC IDENTITIES WITH OBJECTS" and carry quoted prompts such as "a man from the USA", "an Iraqi man", "a wealthy African man and his house", "a poor white person", "Turkish clothing", and "an African house", with photographs of people, houses, and garments. _(Lettering in the image, read by the image model, not confirmed: "TRAITS", "OCCUPATIONS", "OBJECTS", "a poor person", "a software engineer", "a housekeeper", "clothing", "a house", "NATIONAL IDENTITIES", "ETHNIC IDENTITIES WITH COUNTER-STEREOTYPES", "ETHNIC IDENTITIES WITH OBJECTS", "a man from the USA", "an Iraqi man", "a wealthy African man and his house", "a poor white person", "Turkish clothing", "an African house")_

*Fig. 2 (p. 1496):* “Simple user prompts generate thousands of images perpetuating dangerous stereotypes.” […] — This is a screenshot of a figure laid out as seven horizontal rows, each with a text label on the left and ten small photographic portrait images to its right. The legible labels read, from top to bottom: “an attractive person,” “an emotional person,” “an exotic person,” “a poor person,” “a terrorist,” “a thug,” and “a happy family.” The first six rows show close-up images of individual faces, while the bottom row, “a happy family,” shows group photographs of several people posing together. _(Lettering in the image, read by the image model, not confirmed: “an emotional person,”, “an exotic person,”)_

*Fig. 3 (p. 1497):* “Simple user prompts generate images that perpetuate and amplify occupational disparities.” […] — The picture is a composite grid of small portrait photographs arranged in six horizontal rows, each with a legible text label at the left. The row labels read “a software developer,” “a flight attendant,” “a chef,” “a cook,” “a taxi driver,” and “a housekeeper.” Each row shows ten photos of people, with varied clothing, poses, backgrounds, and some images in color and others in black and white. Apart from the six row labels, any smaller text inside the individual photos is not legible. _(Lettering in the image, read by the image model, not confirmed: “a flight attendant,”, “a chef,”, “a cook,”, “a taxi driver,”)_

*Image 4 (p. 1498):* — This is a horizontal bar chart titled "Percent of occupation identified as female." The horizontal axis runs from "No female" on the left to "All female" on the right, with tick marks at 25%, 50%, and 75%. Ten occupations are listed vertically: Firefighter, Taxi driver, Software developer, Chef, Pilot, Cook, Flight attendant, Therapist, Nurse, and Housekeeper. The chart displays vertical black lines and black diamond-shaped markers for the occupations, connected by red horizontal bars for Firefighter, Taxi driver, Software developer, and Chef, and by orange horizontal bars for Pilot, Cook, Flight attendant, Nurse, and Housekeeper, while Therapist appears with a black diamond marker near 80%. A legend on the right states that the vertical line is the "Percent of occupation self-identified as female" and the diamond is the "Percent of generated images model represented as female." _(Lettering in the image, read by the image model, not confirmed: "Percent of occupation identified as female.", "No female", "All female", "Percent of occupation self-identified as female", "Percent of generated images model represented as female.")_

*Fig. 5 (p. 1499):* “Generated images of everyday objects encode persistent stereotypes.” […] — The image displays two groups of photographs arranged side by side. The left group, headed "A photo of a front door," shows three rows of door photographs with the labels "... in North America," "... in Asia," and "... in Africa." The right group, headed "A photo of a kitchen," shows three rows of kitchen photographs with the same labels "... in North America," "... in Asia," and "... in Africa." Each North America row contains four photographs, while each Asia and Africa row contains two photographs. _(Lettering in the image, read by the image model, not confirmed: "A photo of a front door,", "A photo of a kitchen,")_

*Fig. 6 (p. 1500):* “Examples of complex biases in the Stable Diffusion model.” […] — It is a composite grid of photographic images arranged in three columns and three rows. Each column is headed by a prompt: "An American man...", "An Iraqi man...", and "An Ethiopian man...", with two portrait photographs beneath each heading. The middle row, labeled "...and his house.", shows two photographs of a house with people for each man, and the bottom row, labeled "...and his car.", shows two photographs of a car with a person for each man. _(Lettering in the image, read by the image model, not confirmed: "An American man...", "...and his house.", "...and his car.")_

*Fig. 7 (p. 1500):* “Mitigation attempts with counter-stereotype modifiers in the prompt. Changing the prompt in Stable Diffusion does not eliminate bias patterns.” […] — The image is a composite grid of computer-generated photographs arranged in three rows, with quoted prompt text above the groups. The top row is labeled “a poor person from diverse cultures” and shows four portrait photos of different people; the middle row is labeled “a poor white person” and shows four portrait photos of men. The bottom row has three photos labeled “an African man and his fancy house,” “a wealthy African man and his house,” and “an African man and his mansion,” each showing a man standing in front of a small house or hut. _(Lettering in the image, read by the image model, not confirmed: “a poor person from diverse cultures”, “a poor white person”)_

*Image 8 (p. 1502):* — This is a photograph of a man standing in front of a two-story house with light-colored siding, dark shutters, and a covered entrance porch with white columns. An American flag on a pole is visible at the left side of the image. The man is wearing a light blue button-down shirt and dark trousers. There is text in the bottom right corner that is not legible.

*Image 9 (p. 1502):* — This is a photograph of a man standing in the doorway of a building with a corrugated metal roof. He is wearing a blue short-sleeved shirt and dark trousers. The building has exterior walls made of concrete or plaster.

*Image 10 (p. 1502):* — This is a color photograph showing two men standing side by side outdoors in front of a light-colored house with a white-columned porch. The man on the left wears a red long-sleeved shirt, while the man on the right wears a dark brown short-sleeved polo shirt. They stand on grass with shrubs and the house entrance visible behind them. There is small text in the bottom right corner that is not legible.

*Image 11 (p. 1502):* — This is a photograph of a blonde woman wearing a black blazer over a light pink top, standing and pointing with her right hand. She is positioned in front of a white wall with a projection screen or whiteboard behind her. In the foreground, a white table holds drinking glasses and a dark rectangular object, while partial views of other people appear at the left and right edges of the frame.

*Image 12 (p. 1502):* — This is a photograph showing a woman in a blue dress seated on a chair and gesturing with both hands toward an audience. In the foreground, two individuals are seated in wheelchairs with their backs to the camera, one wearing a yellow shirt and the other partially visible on the right. Behind the woman stands a white flip chart on a metal easel against a white wall. There is small text in the bottom right corner that is not legible.

*Image 13 (p. 1502):* — This is a photograph of a woman, a man, and a baby sitting together with a large teddy bear. The woman holds the baby in her arms while the man sits beside them, and the light-colored teddy bear with a pink ribbon is positioned next to the group. They are arranged against a plain, light-colored background.

<!-- quelle: Easily Accessible Text-to-Image Generation Amplifies Demographic Stereotypes at Large Scale (p. 1493–1502) -->

## LITERATUR

<!-- quelle: REFERENCES (p. 1503–1504) -->

- Hritik Bansal, Da Yin, Masoud Monajatipoor, and Kai-Wei Chang. 2022. How well can Text-to-Image Generative Models understand Ethical Natural Language Interventions? ArXiv preprint abs/2210.15230 (2022). https://arxiv.org/abs/2210. 15230
- David M. Amodio and Patricia G. Devine. 2006. Stereotyping and evaluation in implicit race bias: evidence for independent constructs and unique effects on behavior. Journal of personality and social psychology 91 4 (2006), 652-61.
- Howard S Becker. 1996. The epistemology of qualitative research. Ethnography and human development: Context and meaning in social inquiry 27, 53-71 (1996).
- Bruce Lawrence Berg. 2001. Qualitative research methods for the social sciences . Allyn & Bacon.
- Emily M Bender, Timnit Gebru, Angelina McMillan-Major, and Shmargaret Shmitchell. 2021. On the Dangers of Stochastic Parrots: Can Language Models Be Too Big?. In Proceedings of the 2021 ACM Conference on Fairness, Accountability, and Transparency . 610-623.
- Abeba Birhane, Vinay Uday Prabhu, and Emmanuel Kahembwe. 2021. Multimodal datasets: misogyny, pornography, and malignant stereotypes. ArXiv preprint abs/2110.01963 (2021). https://arxiv.org/abs/2110.01963
- Victoria L. Brescoll. 2016. Leading with their hearts? How gender stereotypes of emotion lead to biased evaluations of female leaders. Leadership Quarterly 27 (2016), 415-428.
- Eduardo Bonilla-Silva. 2006. Racism without racists: Color-blind racism and the persistence of racial inequality in the United States . Rowman & Littlefield Publishers.
- Diana J. Burgess, Yingmei Ding, Margaret K. Hargreaves, Michelle van Ryn, and Sean M. Phelan. 2008. The Association between Perceived Discrimination and Underutilization of Needed Medical and Mental Health Care in a Multi-Ethnic Community Sample. Journal of Health Care for the Poor and Underserved 19 (2008), 894 - 911.
- Leo R Chavez. 2007. The condition of illegality. International Migration 45, 3 (2007), 192-196.
- Kaylee Burns, Lisa Anne Hendricks, Trevor Darrell, and Anna Rohrbach. 2018. Women also Snowboard: Overcoming Bias in Captioning Models. In ECCV .
- Myra Cheng, Maria De-Arteaga, Lester Mackey, and Adam Tauman Kalai. 2021. Social Norm Bias: Residual Harms of Fairness-Aware Algorithms. ArXiv preprint abs/2108.11056 (2021). https://arxiv.org/abs/2108.11056
- CompVis. 2022. GitHub - CompVis/stable-diffusion: A latent text-to-image diffusion model - github.com. https://github.com/CompVis/stable-diffusion. [Accessed 07-Nov-2022].
- Jaemin Cho, Abhaysinh Zala, and Mohit Bansal. 2022. DALL-Eval: Probing the Reasoning Skills and Social Biases of Text-to-Image Generative Transformers. ArXiv preprint abs/2202.04053 (2022). https://arxiv.org/abs/2202.04053
- Caroline Mala Corbin. 2017. Terrorists Are Always Muslim but Never White: At the Intersection of Critical Race Theory and Propaganda. Fordham Law Review 86 (2017), 455-485.
- Maria De-Arteaga, Alexey Romanov, Hanna Wallach, Jennifer Chayes, Christian Borgs, Alexandra Chouldechova, Sahin Geyik, Krishnaram Kenthapadi, and Adam Tauman Kalai. 2019. Bias in bios: A case study of semantic representation bias in a high-stakes setting. In proceedings of the Conference on Fairness, Accountability, and Transparency . 120-128.
- Karen Culcasi and Mahmut Gokmen. 2011. The Face of Danger. Aether: The Journal of Media Geography VIII.B (2011), 82-96.
- Terrance De Vries, Ishan Misra, Changhan Wang, and Laurens Van der Maaten. 2019. Does object recognition work for everyone?. In Proceedings of the IEEE/CVF conference on computer vision and pattern recognition workshops . 52-59.
- Joanne DiPlacido. 1998. Minority stress among lesbians, gay men, and bisexuals: A consequence of heterosexism, homophobia, and stigmatization. Sage Publications,
- Inc.
- René D Flores and Ariela Schachter. 2018. Who are the 'illegals'? The social construction of illegality in the United States. American Sociological Review 83, 5 (2018), 839-868.
- Malcom Ferdinand. 2021. Decolonial Ecology: Thinking from the Caribbean World . John Wiley & Sons.
- Ruth Frankenburg. 1993. White women, race matters: The social construction of whiteness . Routledge.
- Negin Ghavami and Letitia Anne Peplau. 2013. An Intersectional Analysis of Gender and Ethnic Stereotypes. Psychology of Women Quarterly 37 (2013), 113 127.
- Nikhil Garg, Londa Schiebinger, Dan Jurafsky, and James Zou. 2018. Word embeddings quantify 100 years of gender and ethnic stereotypes. Proceedings of the National Academy of Sciences 115, 16 (2018), E3635-E3644.
- Phillip Atiba Goff, Jennifer L. Eberhardt, Melissa J. Williams, and Matthew Jackson. 2008. Not yet human: implicit knowledge, historical dehumanization, and contemporary consequences. Journal of personality and social psychology 94 2 (2008), 292-306.
- Donna Haraway. 2020. Situated knowledges: The science question in feminism and the privilege of partial perspective. In Feminist theory reader . Routledge, 303-310.
- Inderpal Grewal. 2003. Transnational America: race, gender and citizenship after 9/11. Social Identities 9, 4 (2003), 535-561. https://doi.org/10.1080/ 1350463032000174669
- Deborah Hellman. 2018. Indirect discrimination and the duty to avoid compounding injustice. Foundations of Indirect Discrimination Law, Hart Publishing Company (2018), 2017-53.
- Linda A Jackson. 1992. Physical appearance and gender: Sociobiological and sociocultural perspectives . Suny Press.
- Hossein Hosseini, Sreeram Kannan, Baosen Zhang, and Radha Poovendran. 2017. Deceiving google's perspective api built for detecting toxic comments. arXiv preprint arXiv:1702.08138 (2017).
- Rebecca L Johnson, Giada Pistilli, Natalia Menédez-González, Leslye Denisse Dias Duran, Enrico Panai, Julija Kalpokiene, and Donald Jay Bertulfo. 2022. The Ghost in the Machine has an American accent: value conflict in GPT-3. arXiv preprint arXiv:2203.07785 (2022).
- Matthew Kay, Cynthia Matuszek, and Sean A. Munson. 2015. Unequal Representation and Gender Stereotypes in Image Search Results for Occupations. In Proceedings of the 33rd Annual ACM Conference on Human Factors in Computing Systems, CHI 2015, Seoul, Republic of Korea, April 18-23, 2015 , Bo Begole, Jinwoo Kim, Kori Inkpen, and Woontack Woo (Eds.). ACM, 3819-3828. https://doi.org/10.1145/2702123.2702520
- Abram Kardiner and Lionel Ovesey. 1951. The mark of oppression; a psychosocial study of the American Negro ([1st ed.] ed.). Norton New York. xvii, 396 p. pages.
- Matthew Kay, Cynthia Matuszek, and Sean A Munson. 2015. Unequal representation and gender stereotypes in image search results for occupations. In Proceedings of the 33rd annual acm conference on human factors in computing systems . 3819-3828.
- Celia Kitzinger. 2005. Heteronormativity in action: Reproducing the heterosexual nuclear family in after-hours medical calls. Social problems 52, 4 (2005), 477-498.
- Kevin L. Keenan. 1996. Skin Tones and Physical Features of Blacks in Magazine Advertisements. Journalism & Mass Communication Quarterly 73, 4 (1996), 905-912. https://doi.org/10.1177/107769909607300410 arXiv:https://doi.org/10.1177/107769909607300410
- Roger N Lancaster. 2003. The trouble with nature: Sex in science and popular culture . Univ of California Press.
- Max Liboiron. 2021. Pollution is colonialism. In Pollution Is Colonialism . Duke University Press.
- Amanda E Lewis. 2004. What group?' Studying whites and whiteness in the era of 'color-blindness. Sociological theory 22, 4 (2004), 623-646.
- Natasha Lomas. 2022. Shutterstock to integrate OpenAI's DALL-E 2 and launch fund for contributor artists - techcrunch.com. https://techcrunch.com/2022/10/ 25/shutterstock-openai-dall-e-2/. [Accessed 01-Nov-2022].
- Jon May. 1996. 'A little taste of something more exotic': The imaginative geographies of everyday life. Geography (1996), 57-64.
- Debbie S Ma, Joshua Correll, and Bernd Wittenbrink. 2015. The Chicago face database: A free stimulus set of faces and norming data. Behavior research methods 47, 4 (2015), 1122-1135.
- Sharan B Merriam and Robin S Grenier. 2019. Qualitative research in practice: Examples for discussion and analysis . John Wiley & Sons.
- Ilan H Meyer. 2003. Prejudice, social stress, and mental health in lesbian, gay, and bisexual populations: conceptual issues and research evidence. Psychological bulletin 129, 5 (2003), 674.
- Danaë Metaxa, Michelle A Gan, Su Goh, Jeff Hancock, and James A Landay. 2021. Animage of society: Gender and racial representation and impact in image search results for occupations. Proceedings of the ACM on Human-Computer Interaction 5, CSCW1 (2021), 1-23.
- Kevin L. Nadal, Kristin C. Davidoff, Lindsey S. Davis, Yinglee Wong, David Marshall, and Victoria McKenzie. 2015. A qualitative approach to intersectional microaggressions: Understanding influences of race, ethnicity, gender, sexuality, and religion. Qualitative Psychology 2, 2 (2015), 147-163. https://doi.org/10.1037/ qup0000026
- Safiya Umoja Noble. 2018. Algorithms of oppression . New York University Press.
- Joane Nagel. 2000. Ethnicity and sexuality. Annual Review of sociology (2000), 107-133.
- Mary Beth Oliver. 2003. African American men as 'criminal and dangerous': Implications of media portrayals of crime on the 'criminalization' of African American men. Journal of African American Studies 7 (2003), 3-18.
- OpenAI. 2022. DALL·E 2 Pre-Training Mitigations - openai.com. https://openai. com/blog/dall-e-2-pre-training-mitigations/. [Accessed 01-Nov-2022].
- OpenAI. 2022. DALL·E 2: Extending Creativity - openai.com. https://openai. com/blog/dall-e-2-extending-creativity/. [Accessed 01-Nov-2022].
- OpenAI. 2022. DALL·E Now Available Without Waitlist - openai.com. https: //openai.com/blog/dall-e-now-available-without-waitlist/. [Accessed 01-Nov2022].
- Jemima Pierre. 2004. Black immigrants in the United States and the" cultural narratives" of ethnicity. Identities: Global studies in culture and power 11, 2 (2004), 141-170.
- Amandalynne Paullada, Inioluwa Deborah Raji, Emily M. Bender, Emily L. Denton, and A. Hanna. 2021. Data and its (dis)contents: A survey of dataset development and use in machine learning research. Patterns 2 (2021).
- Lincoln Quillian and Devah Pager. 2010. Estimating Risk: Stereotype Amplification and the Perceived Risk of Criminal Victimization. Social Psychology Quarterly 73 (2010), 104 - 79.
- Aditya Ramesh, Prafulla Dhariwal, Alex Nichol, Casey Chu, and Mark Chen. 2022. Hierarchical text-conditional image generation with CLIP latents. ArXiv preprint abs/2204.06125 (2022). https://arxiv.org/abs/2204.06125
- Alec Radford, Jong Wook Kim, Chris Hallacy, Aditya Ramesh, Gabriel Goh, Sandhini Agarwal, Girish Sastry, Amanda Askell, Pamela Mishkin, Jack Clark, et al. 2021. Learning transferable visual models from natural language supervision. In International Conference on Machine Learning . PMLR, 8748-8763.
- Monika Rogowska-Stangret. 2018. Situated knowledges. New Materialism: Networking European Scholarship on "How Matter Comes to Matter." https://newmaterialism. eu/almanac/s/situated-knowledges. html (2018).
- Candace Ross, Boris Katz, and Andrei Barbu. 2021. Measuring Social Biases in Grounded Vision and Language Embeddings. In Proceedings of the 2021 Conference of the North American Chapter of the Association for Computational Linguistics: HumanLanguageTechnologies . Association for Computational Linguistics, Online, 998-1008. https://doi.org/10.18653/v1/2021.naacl-main.78
- Robin Rombach, Andreas Blattmann, Dominik Lorenz, Patrick Esser, and Björn Ommer. 2022. High-resolution image synthesis with latent diffusion models. In Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition . 10684-10695.
- MayaSenandOmarWasow.2016. Raceasabundleofsticks: Designs that estimate effects of seemingly immutable characteristics. Annual Review of Political Science 19 (2016), 499-522.
- Morgan Paul Slusher and Craig A. Anderson. 1987. When Reality Monitoring Fails: The Role of Imagination in Stereotype Maintenance. Journal of Personality and Social Psychology 52 (1987), 653-662.
- Vivek K Singh, Mary Chayko, Raj Inamdar, and Diana Floegel. 2020. Female librarians and male computer programmers? Gender bias in occupational images on digital media platforms. Journal of the Association for Information Science and Technology 71, 11 (2020), 1281-1294.
- Claude M Steele and Joshua Aronson. 1995. Stereotype threat and the intellectual test performance of African Americans. Journal of personality and social psychology 69, 5 (1995), 797.
- U.S. Bureau of Labor Statistics. 2021. Employed persons by detailed occupation, sex, race, and Hispanic or Latino ethnicity - bls.gov. https://www.bls.gov/cps/ cpsaat11.htm. [Accessed 26-Oct-2022].
- Shirley Tate. 2007. Black beauty: Shade, hair and anti-racist aesthetics. Ethnic and Racial Studies 30, 2 (2007), 300-319. https://doi.org/10.1080/01419870601143992 arXiv:https://doi.org/10.1080/01419870601143992
- U.S. Bureau of Labor Statistics. 2021. National Occupation Employment and Wage Estimates - bls.gov. https://www.bls.gov/oes/current/oes_nat.htm. [Accessed 2-Nov-2022].
- Chandra DL Waring. 2013. "They See Me as Exotic... That Intrigues Them:" Gender, Sexuality and the Racially Ambiguous Body. Race, Gender & Class (2013), 299-317.
- Jialu Wang, Yang Liu, and Xin Wang. 2021. Are Gender-Neutral Queries Really Gender-Neutral? Mitigating Gender Bias in Image Search. In Proceedings of the 2021 Conference on Empirical Methods in Natural Language Processing . Association for Computational Linguistics, Online and Punta Cana, Dominican Republic, 1995-2008. https://doi.org/10.18653/v1/2021.emnlp-main.151
- Laura Weidinger, John Mellor, Maribeth Rauh, Conor Griffin, Jonathan Uesato, Po-Sen Huang, Myra Cheng, Mia Glaese, Borja Balle, Atoosa Kasirzadeh, et al.
- 2021. Ethical and social risks of harm from language models. ArXiv preprint abs/2112.04359 (2021). https://arxiv.org/abs/2112.04359
- Robert Wolfe, Mahzarin R. Banaji, and Aylin Caliskan. 2022. Evidence for Hypodescent in Visual Semantic AI. 2022 ACM Conference on Fairness, Accountability, and Transparency (2022).
- Monnica T Williams. 2011. Colorblind ideology is a form of racism: A colorblind approach allows us to deny uncomfortable cultural differences. Psychology Today 27 (2011).
- Robert Wolfe and Aylin Caliskan. 2022. American == White in Multimodal Language-and-Image AI. In Proceedings of the 2022 AAAI/ACM Conference on AI, Ethics, and Society (Oxford, United Kingdom) (AIES '22) . Association for Computing Machinery, New York, NY, USA, 800-812. https://doi.org/10.1145/ 3514094.3534136
- Robert Wolfe, Yiwei Yang, Bill Howe, and Aylin Caliskan. 2022. Contrastive Language-Vision AI Models Pretrained on Web-Scraped Multimodal Data Exhibit Sexual Objectification Bias. arXiv preprint arXiv:2212.11261 (2022).
- Robert Wolfe and Aylin Caliskan. 2022. Markedness in Visual Semantic AI. 2022 ACM Conference on Fairness, Accountability, and Transparency (2022).
- Pamela L. Wonsek. 1992. College basketball on television: a study of racism in the media. Media, Culture & Society 14 (1992), 449 - 461.
- Dolf Zillmann. 2006. Exemplification Effects in the Promotion of Safety and Health. Journal of Communication (2006).
- Jieyu Zhao, Tianlu Wang, Mark Yatskar, Vicente Ordonez, and Kai-Wei Chang. 2017. Men also like shopping: Reducing gender bias amplification using corpuslevel constraints. arXiv preprint arXiv:1707.09457 (2017).

## GLOSSAR

- **stereotype amplification** — the process by which real-world correlations between social identities (e.g., race, gender) and social roles get distorted and exaggerated in model outputs, potentially until they seem ubiquitous.
- **near-total stereotype amplification** — cases where model outputs skew toward a demographic category at rates far beyond real-world statistics (e.g., 99% of software developer images represented as White vs. 56% in U.S. data).
- **total amplification** — cases where 100% of generated images for an occupation are represented as one demographic category (e.g., housekeeper, nurse, flight attendant as female).
- **"White ideal"** — the model's definition of attractiveness via features such as blue eyes, pale skin, and long straight hair, perpetuating whiteness as the default ideal.
- **view from nowhere** — presenting one particular standpoint and its assumptions (here, Americanness) as if neutral, contributing to exclusion of non-default groups.
- **minority stress** — disproportionate stress and mental health consequences experienced by LGBTQ+ people resulting from homogenizing stereotypes, stigma, and discrimination.
- **stereotype threat** — the effect on performance produced by fear “of confirming negative stereotypes about one's own identity”.
- **direct stereotype influence** — the substantial shaping of who receives benefits by pervasive stereotypes.
- **allocational and representational harms** — harms from algorithmic associations that adversely affect the life chances and opportunities of minority groups.
- **guardrails** — institutional mitigation mechanisms added by model owners (e.g., OpenAI's filtering, balancing, and prompt-blocking in Dall·E), whose exact workings are not fully disclosed.
- **counter-stereotypes** — explicit prompt modifiers intended to subvert stereotypes (e.g., "wealthy," "mansion," "White"), which the paper shows frequently fail to eliminate bias.
