# Third-Party Licenses

## Audio Assets

### EMT-140 Plate Reverb Impulse Responses
- **Files:** `public/ai4artsed-frontend/src/audio/ir/emt_140_plate_bright.wav`, `emt_140_plate_medium.wav`, `emt_140_plate_dark.wav`
- **Author:** Greg Hopkins / Hopkins Media Services
- **Source:** https://github.com/oramics/sampled/tree/master/IR/EMT140-Plate
- **License:** Creative Commons Attribution (CC-BY)

## Font Assets

### Literata, Fira Sans, JetBrains Mono (handbook Neusatz)
- **Files:** `docs/handbuch_lehrkraefte/fonts/Literata/`, `docs/handbuch_lehrkraefte/fonts/FiraSans/`, `docs/handbuch_lehrkraefte/fonts/JetBrainsMono/` (each with its `OFL.txt`)
- **Authors:** The Literata Project Authors; The Mozilla Foundation and Telefonica S.A.; The JetBrains Mono Project Authors
- **Source:** https://github.com/google/fonts (`ofl/literata`, `ofl/firasans`, `ofl/jetbrainsmono`), commit `4662aa00aa3cbe69de11428b65ead922c2ab9683`, files unmodified
- **Use here:** typefaces of `ATELIER_Handbuch_fuer_Lehrkraefte_Neusatz.pdf`; `build_handbuch_neusatz.py` instances the variable files into fixed faces in its work directory and embeds subsets in the PDF
- **License:** SIL Open Font License, Version 1.1; none of the three declares a Reserved Font Name

## Image Assets

### Wikipedia mark
- **Files:** `public/ai4artsed-frontend/src/assets/wikipedia-logo-64px.png`
- **Rights holder:** Wikimedia Foundation, Inc.
- **Use here:** shown on the source cards of the flow surface (`/x2x-flow`) and in
  their enlarged view, to identify Wikipedia as the origin of a looked-up article.
  The mark is rendered unaltered and is not used as a platform logo, nor in any
  way that suggests endorsement by or affiliation with the Wikimedia Foundation.
- **License:** the Wikipedia globe is a registered trademark of the Wikimedia
  Foundation and is not covered by the free licenses that apply to Wikipedia's
  text. The file entered this repository in `cbf4a25c` without a license record;
  the applicable terms are the Wikimedia Foundation's trademark policy, which
  has not been checked against this use. **Open — to be confirmed before any
  public release.**
