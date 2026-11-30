# Third-Party Credits

This file documents third-party assets and code used in the AI4ArtsEd frontend.

## JavaScript Libraries (served by this server)

Both libraries are served from `public/vendor/` (built into `dist/vendor/`),
unmodified copies of the cdnjs builds named below (UCD-591 F1.9, 2026-11-30).
The sandboxed sketch frames load them from there.

### p5.js

- **Source**: p5.js Foundation
- **Website**: https://p5js.org/
- **File**: `public/vendor/p5-1.7.0.min.js` (sha256 `bb7f8f14b9ce2e2344ff5cd6c06f2e105eb99541ecbfec77139e2886d9c0b9ba`)
- **Copied from**: https://cdnjs.cloudflare.com/ajax/libs/p5.js/1.7.0/p5.min.js
- **License**: LGPL-2.1 (GNU Lesser General Public License v2.1)
- **License URL**: https://github.com/processing/p5.js/blob/main/license.txt
- **License text**: `THIRD_PARTY_LICENSES/p5js_LGPL-2.1.txt` (from the tag `v1.7.0` of the p5.js repository)
- **Used in**: `src/lib/sketchFrame.ts` (`p5jsFrame`: the frame of `src/components/CodeSandbox.vue` and the hidden capture frame of `src/views/x2x_flow.vue`)
- **Description**: A JavaScript library for creative coding, making coding accessible for artists, designers, educators, and beginners.

### Tone.js

- **Source**: Tone.js by Yotam Mann
- **Website**: https://tonejs.github.io/
- **File**: `public/vendor/Tone-14.8.49.js` (sha256 `1261cdd3331d826237e7b0b954b5ed7d2381c8df4331d2018acea8c7a64a9a7b`)
- **Copied from**: https://cdnjs.cloudflare.com/ajax/libs/tone/14.8.49/Tone.js
- **License**: MIT
- **License URL**: https://github.com/Tonejs/Tone.js/blob/dev/LICENSE.md
- **License text**: `THIRD_PARTY_LICENSES/tonejs_MIT.txt` (from the npm package `tone@14.8.49`)
- **Used in**: `src/components/CodeSandbox.vue` (the Tone.js frame)
- **Description**: A Web Audio framework for creating interactive music in the browser.

## Animations

### Flying Bird Animation (ForestMiniGame.vue)

- **Source**: CodePen by Kome
- **Original**: https://codepen.io/hoangdacviet/pen/GRWvWmg
- **Tutorial**: https://dev.to/hoangdacviet/code-flying-bird-animation-with-css-on-web-app-3oca
- **Asset URL**: https://s3-us-west-2.amazonaws.com/s.cdpn.io/174479/bird-cells.svg
- **License**: MIT (CodePen default)
- **Used in**: `src/components/edutainment/ForestMiniGame.vue`
- **Modifications**:
  - Scaled down to 40%
  - Applied white color filter
  - Flipped direction (scaleX(-1)) for right-to-left movement

## Icons

### Material Symbols

- **Source**: Google
- **Website**: https://fonts.google.com/icons
- **Repository**: https://github.com/google/material-design-icons
- **License**: Apache License 2.0
- **License URL**: https://github.com/google/material-design-icons/blob/master/LICENSE
- **License text**: `THIRD_PARTY_LICENSES/material-symbols_Apache-2.0.txt` (from the material-design-icons repository)
- **Used in**: the icon files in `src/assets/icons/` and inline SVG icons in components, among them the header (`src/App.vue`)
- **Modifications**:
  - Some marks are composed from parts of Material Symbols icons, e.g. `src/assets/icons/media-mark-audio.svg` (the frame of `font_download` with the note of `music_video`); `src/assets/icons/media-mark-voice.svg` puts a drawn mouth into the same frame
