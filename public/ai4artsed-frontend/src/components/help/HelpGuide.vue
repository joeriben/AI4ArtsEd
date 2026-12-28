<!--
  The quick guide inside its window (QuickGuideWindow.vue): the pages
  of the printed guide, one at a time, opened on the page of the place somebody
  is at. The register at the top turns to every other page.

  Texts, figures and chapters come generated from docs/ssot (lib/helpPlaces.ts).
  Colours, typefaces and the order on the page are those of the printed guide
  (docs/handbuch_lehrkraefte/build_kurzanleitung_pdf.py, CHAPTERS and
  build_css); a change there is made here too. What differs is the width: a
  sheet of paper is as wide as it is, this page follows the window.
-->
<template>
  <article
    ref="sheet"
    class="guide-sheet"
    :class="`chapter-${open.chapter}`"
    :lang="guideLanguage(locale)"
    dir="ltr"
  >
    <nav ref="register" class="guide-register" :aria-label="t('trashy.quickGuideTab')">
      <button
        v-for="entry in guideRegister"
        :key="entry.chapter_key"
        type="button"
        class="register-tab"
        :class="[`chapter-${entry.chapter_key}`, { active: entry.chapter_key === open.chapter }]"
        :aria-current="entry.chapter_key === open.chapter ? 'true' : undefined"
        @click="turnTo(pagesOfChapter(entry.chapter_key)[0]!)"
      >
        <span class="register-key">{{ entry.chapter_key }}</span>
        <span class="register-name">{{ pick(entry.title) }}</span>
      </button>
    </nav>

    <nav v-if="chapterPages.length > 1" class="guide-parts">
      <button
        v-for="page in chapterPages"
        :key="page.id"
        type="button"
        class="part-tab"
        :class="{ active: page.id === open.id }"
        :aria-current="page.id === open.id ? 'page' : undefined"
        @click="turnTo(page)"
      >{{ partName(page) }}</button>
    </nav>

    <div class="guide-page">
      <header class="page-head">
        <p class="page-kicker">
          <span>{{ pick(guide.kicker_top) }}</span>
          <span v-if="open.id !== 'entry'">{{ pick(guide.kicker_sub) }}</span>
        </p>
        <div>
          <h3><InlineIconText :text="pick(guide.title)" /></h3>
          <p class="page-sub"><InlineIconText :text="pick(guide.subtitle)" /></p>
        </div>
      </header>

      <section v-if="here" ref="hereBlock" class="page-here">
        <h4>{{ pick(here.title) }}</h4>
        <p class="here-modality"><InlineIconText :text="pick(here.modality)" /></p>
        <p><InlineIconText :text="pick(here.summary)" /></p>
        <!-- The instrument on the page puts its explanation here
             (components/InstrumentNote.vue), in the language of the platform. -->
        <div :ref="takeNote" class="here-note" :lang="locale" :dir="getLanguageDir(locale)"></div>
      </section>

      <div class="page-columns" :class="{ group: open.instruments.length, enlarged }">
        <p class="page-intro"><InlineIconText :text="pick(guide.intro)" /></p>
        <figure>
          <button
            type="button"
            class="figure-button"
            :aria-pressed="enlarged ? 'true' : 'false'"
            :aria-label="pick(guide.figure.alt)"
            @click="enlarged = !enlarged"
          ><img :src="figureUrl" :alt="pick(guide.figure.alt)" /></button>
          <figcaption><InlineIconText :text="pick(guide.figure.caption)" /></figcaption>
        </figure>
        <section class="page-steps">
          <h4 class="page-label">{{ label('trashy.stepsHeading') }}</h4>
          <ol>
            <li v-for="(step, i) in guide.steps" :key="i">
              <span class="step-mark" aria-hidden="true">{{ i + 1 }}</span>
              <strong><InlineIconText :text="pick(step.label)" /></strong>
              <p><InlineIconText :text="pick(step.text)" /></p>
            </li>
          </ol>
        </section>
      </div>

      <section v-if="open.instruments.length" class="page-instruments">
        <h4 class="page-label">{{ label('trashy.instrumentsHeading') }} ({{ open.instruments.length }})</h4>
        <div
          v-for="item in open.instruments"
          :key="item.number"
          class="instrument-row"
          :class="{ current: item.number === here?.number }"
        >
          <button
            type="button"
            class="instrument-name"
            :aria-current="item.number === here?.number ? 'page' : undefined"
            @click="emit('go', item.route)"
          >{{ pick(item.title) }}</button>
          <span class="instrument-modality"><InlineIconText :text="pick(item.modality)" /></span>
          <p><InlineIconText :text="pick(item.summary)" /></p>
        </div>
      </section>

      <section v-if="guide.project_context" class="page-project">
        <p><InlineIconText :text="pick(guide.project_context)" /></p>
        <p v-if="guide.funding_notice"><InlineIconText :text="pick(guide.funding_notice)" /></p>
      </section>

      <footer class="page-foot">
        <a href="/api/docs/pdf/handbuch" target="_blank" rel="noopener">{{ t('trashy.pdfHandbook') }}</a>
        <span v-if="handbookChapter">{{ handbookChapter }}</span>
        <a class="foot-end" href="/api/docs/pdf/kurzanleitung" target="_blank" rel="noopener">{{ t('trashy.pdfQuickGuide') }}</a>
      </footer>
    </div>
  </article>
</template>

<script setup lang="ts">
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import InlineIconText from '../InlineIconText.vue'
import { getLanguageDir } from '@/i18n'
import { useQuickGuideStore } from '@/stores/quickGuide'
import {
  guideLanguage,
  guidePages,
  guideRegister,
  pagesOfChapter,
  pickText,
  type BiText,
  type GuidePage,
  type PlaceGuide,
} from '../../lib/helpPlaces'

/** `place` is null on a page the guide does not describe: it then opens on the
 *  platform as a whole. The window mounts the guide anew for every address. */
const props = defineProps<{ place: PlaceGuide | null }>()
const emit = defineEmits<{ go: [path: string] }>()

const { t, locale } = useI18n()
const quickGuide = useQuickGuideStore()

function takeNote(el: unknown): void {
  quickGuide.notePlace = el as HTMLElement | null
}

const pick = (text: BiText | null | undefined): string => pickText(text, locale.value)
/** The headings on the page stand in the language of the page. */
const label = (key: string): string => t(key, {}, { locale: guideLanguage(locale.value) })

const FIGURES = import.meta.glob<string>('../../assets/quick-guide/*.webp', {
  eager: true,
  query: '?url',
  import: 'default',
})

const sheet = ref<HTMLElement | null>(null)
const register = ref<HTMLElement | null>(null)
const hereBlock = ref<HTMLElement | null>(null)
const open = ref<GuidePage>(props.place?.page ?? guidePages[0]!)
const enlarged = ref(false)

const guide = computed(() => open.value.guide)
const chapterPages = computed(() => pagesOfChapter(open.value.chapter))
const figureUrl = computed(() => FIGURES[`../../assets/quick-guide/${guide.value.figure.file}`])

/** The instrument somebody is at, while the page of its group is open. */
const here = computed(() =>
  props.place && open.value.id === props.place.page.id ? props.place.instrument : null,
)

/** The first page of the Latent Lab carries the name of the mode in its title
 *  („Latent Lab: Überblick“), and the mode is what the row stands under. */
function partName(page: GuidePage): string {
  return pick(page.guide.title).replace(/^Latent Lab: /, '')
}

/** The chapter of the handbook: the first words set in bold in the line on
 *  further reading. What follows them there names the help itself. */
const handbookChapter = computed(
  () => /^\*\*([^*]+)\*\*/.exec(pick(guide.value.further_reading))?.[1] ?? '',
)

function turnTo(page: GuidePage): void {
  open.value = page
  enlarged.value = false
  // A page opens at its beginning, however far the last one was scrolled.
  void nextTick(() => {
    if (sheet.value?.parentElement) sheet.value.parentElement.scrollTop = 0
  })
}

/** The instrument on the page has asked for its explanation: its page, with
 *  the block of the instrument under the register, which stays in view. */
async function answerNoteWish(): Promise<void> {
  if (!quickGuide.noteWanted) return
  quickGuide.noteWanted = false
  if (!props.place?.instrument) return
  open.value = props.place.page
  enlarged.value = false
  await nextTick()
  const block = hereBlock.value
  if (!block) return
  // In a narrow window the register runs along with the page (CSS below).
  const stays = register.value && getComputedStyle(register.value).position === 'sticky'
  block.style.scrollMarginTop = `${(stays ? register.value!.offsetHeight : 0) + 12}px`
  block.scrollIntoView({ block: 'start' })
}
onMounted(answerNoteWish)
watch(() => quickGuide.noteWanted, answerNoteWish, { flush: 'post' })
</script>

<style scoped>
@font-face {
  font-family: 'Guide Serif';
  src: url('../../assets/fonts/quick-guide/Literata-Regular.woff2') format('woff2');
  font-weight: 400;
}
@font-face {
  font-family: 'Guide Serif';
  src: url('../../assets/fonts/quick-guide/Literata-Italic.woff2') format('woff2');
  font-weight: 400;
  font-style: italic;
}
@font-face {
  font-family: 'Guide Sans';
  src: url('../../assets/fonts/quick-guide/FiraSans-Regular.woff2') format('woff2');
  font-weight: 400;
}
@font-face {
  font-family: 'Guide Sans';
  src: url('../../assets/fonts/quick-guide/FiraSans-Italic.woff2') format('woff2');
  font-weight: 400;
  font-style: italic;
}
@font-face {
  font-family: 'Guide Sans';
  src: url('../../assets/fonts/quick-guide/FiraSans-SemiBold.woff2') format('woff2');
  font-weight: 600;
}
@font-face {
  font-family: 'Guide Sans';
  src: url('../../assets/fonts/quick-guide/FiraSans-Bold.woff2') format('woff2');
  font-weight: 700;
}

/* The chapters' colours, as printed. */
.chapter-I { --chapter: #f57c00; --chapter-dark: #b34700; --chapter-tint: #fef2e6; }
.chapter-1 { --chapter: #667eea; --chapter-dark: #3d4fc4; --chapter-tint: #f0f2fd; }
.chapter-2 { --chapter: #e91e63; --chapter-dark: #c2185b; --chapter-tint: #fde8ef; }
.chapter-3 { --chapter: #7c4dff; --chapter-dark: #5b34d6; --chapter-tint: #f2edff; }
.chapter-4 { --chapter: #00bcd4; --chapter-dark: #00707e; --chapter-tint: #e6f8fb; }
.chapter-5 { --chapter: #4caf50; --chapter-dark: #2e7d32; --chapter-tint: #edf7ee; }

/* A page of the printed guide: paper, not a panel of the interface. */
.guide-sheet {
  --ink: #1a1c20;
  --ink-quiet: #4a505b;
  --rule: #dadde3;
  --sans: 'Guide Sans', var(--font-sans, sans-serif);
  container: guide-sheet / inline-size;
  min-height: 100%;
  background: #ffffff;
  color: var(--ink);
  font-family: 'Guide Serif', Georgia, serif;
  font-size: 16px;
  line-height: 1.45;
  text-align: start;
}

/* base.css sets every element to the normal weight. */
.guide-sheet :deep(*) {
  font-weight: inherit;
}

.guide-sheet p,
.guide-sheet h3,
.guide-sheet h4,
.guide-sheet figure,
.guide-sheet ol {
  margin: 0;
  padding: 0;
  color: inherit;
}

.guide-sheet :deep(strong) {
  font-family: var(--sans);
  font-size: 0.97em;
  font-weight: 600;
  color: inherit;
}

.guide-sheet :deep(.ii-code) {
  padding: 0;
  background: transparent;
}

/* The icons that carry a colour, in the shade the print uses on white. */
.guide-sheet :deep(.ii-glyph) { opacity: 1; }
.guide-sheet :deep(.ii-green) { color: #2e7d32; }
.guide-sheet :deep(.ii-yellow) { color: #c67c00; }
.guide-sheet :deep(.ii-purple) { color: #5b34d6; }
.guide-sheet :deep(.ii-blueprint) { color: #2b5f8c; }

/* ---------- the register ---------- */
.guide-register {
  position: sticky;
  top: 0;
  z-index: 1;
  display: flex;
  background: #ffffff;
}

.register-tab {
  flex: 1 1 auto;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.5em;
  min-width: 44px;
  min-height: 44px;
  padding: 0.3em 0.4em;
  border: none;
  border-inline-end: 1px solid #ffffff;
  border-bottom: 3px solid var(--chapter-dark);
  background: var(--chapter-tint);
  color: var(--chapter-dark);
  font: 600 0.92em/1.2 var(--sans);
  cursor: pointer;
}

.register-tab:last-child {
  border-inline-end: none;
}

.register-tab:hover {
  background: color-mix(in srgb, var(--chapter) 28%, #ffffff);
}

.register-tab.active {
  background: var(--chapter-dark);
  color: #ffffff;
}

.register-key {
  font-weight: 700;
}

/* The groups of the Latent Lab. */
.guide-parts {
  display: flex;
  flex-wrap: wrap;
  gap: 0.4em;
  padding: 0.7em clamp(14px, 3cqi, 40px) 0;
}

.part-tab {
  min-height: 36px;
  padding: 0.25em 0.75em;
  border: 1px solid var(--chapter-dark);
  border-radius: 4px;
  background: #ffffff;
  color: var(--chapter-dark);
  font: 600 0.88em/1.2 var(--sans);
  cursor: pointer;
}

.part-tab:hover {
  background: var(--chapter-tint);
}

.part-tab.active {
  background: var(--chapter-dark);
  color: #ffffff;
}

.register-tab:focus-visible,
.part-tab:focus-visible,
.figure-button:focus-visible,
.instrument-name:focus-visible,
.page-foot a:focus-visible {
  outline: 3px solid var(--ink);
  outline-offset: -3px;
}

/* ---------- the page ---------- */
.guide-page {
  padding: 1.3em clamp(14px, 3cqi, 40px) 1.8em;
}

.page-head {
  position: relative;
  display: flex;
  align-items: flex-end;
  gap: 1.4em;
  margin-bottom: 1em;
  padding-bottom: 0.6em;
  border-bottom: 1px solid var(--rule);
}

.page-head::after {
  content: '';
  position: absolute;
  left: 0;
  bottom: -3px;
  width: 20%;
  height: 5px;
  background: var(--chapter);
}

.guide-sheet .page-kicker {
  flex: 0 0 20%;
  color: var(--chapter-dark);
  font: 600 0.82em/1.3 var(--sans);
  letter-spacing: 0.06em;
  text-align: right;
  text-transform: uppercase;
}

.page-kicker span {
  display: block;
}

.page-head h3 {
  font: 700 1.9em/1.15 var(--sans);
}

.guide-sheet .page-sub {
  margin-top: 0.15em;
  color: var(--ink-quiet);
  font: italic 400 1em/1.3 var(--sans);
}

.guide-sheet .page-label {
  margin-bottom: 0.6em;
  color: var(--chapter-dark);
  font: 600 0.85em/1.3 var(--sans);
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

/* The instrument somebody is at. */
.page-here {
  margin-bottom: 1.1em;
  padding: 0.8em 1em;
  border-inline-start: 5px solid var(--chapter);
  background: var(--chapter-tint);
}

.page-here h4 {
  font: 700 1.2em/1.25 var(--sans);
}

/* What the instrument puts here comes in the light greys of a dark column. On
   paper it stands in ink, and its titles one step smaller. */
.here-note:not(:empty) {
  margin-top: 0.8em;
}
.guide-sheet .here-note :deep(.lab-note) {
  margin: 0;
  padding: 0;
  border: none;
  background: none;
}
.guide-sheet .here-note :deep(.lab-note *) {
  color: inherit;
}
.guide-sheet .here-note :deep(.lab-note > h3) {
  display: none;
}
.guide-sheet .here-note :deep(.lab-note p) {
  font-size: 1em;
  line-height: 1.45;
}
.guide-sheet .here-note :deep(.lab-note p + p) {
  margin-top: 0.7em;
}
.guide-sheet .here-note :deep(.lab-note h4) {
  margin: 1em 0 0.35em;
  font: 600 0.92em/1.3 var(--sans);
  color: var(--chapter-dark);
}
.guide-sheet .here-note :deep(.smn-name),
.guide-sheet .here-note :deep(.lab-note .smn-line) {
  font-size: 0.95em;
}
.guide-sheet .here-note :deep(.lab-note .smn-meta),
.guide-sheet .here-note :deep(.reference-list li) {
  font-family: var(--sans);
  font-size: 0.84em;
  color: var(--ink-quiet);
}
.guide-sheet .here-note :deep(.lab-note a) {
  color: var(--chapter-dark);
  text-decoration: underline;
}

.guide-sheet .here-modality {
  margin-bottom: 0.35em;
  color: var(--ink-quiet);
  font: italic 400 0.92em/1.3 var(--sans);
}

/* Two columns as printed: on the page of a mode the introduction and the
   figure left, the steps right; on the page of a group the figure left,
   introduction and steps right. */
.page-columns {
  display: grid;
  grid-template-columns: minmax(0, 58fr) minmax(0, 42fr);
  grid-template-areas: 'intro steps' 'figure steps';
  grid-template-rows: auto 1fr;
  column-gap: 1.7em;
  row-gap: 0.8em;
}

.page-columns.group {
  grid-template-columns: minmax(0, 42fr) minmax(0, 58fr);
  grid-template-areas: 'figure intro' 'figure steps';
}

.page-columns.enlarged {
  grid-template-columns: minmax(0, 1fr);
  grid-template-areas: 'intro' 'figure' 'steps';
  grid-template-rows: none;
}

.page-intro { grid-area: intro; }
.page-columns figure { grid-area: figure; }
.page-steps { grid-area: steps; }

.figure-button {
  display: block;
  width: 100%;
  padding: 0;
  border: 1px solid #c8cdd6;
  background: #080a0b;
  cursor: zoom-in;
}

.enlarged .figure-button {
  cursor: zoom-out;
}

.figure-button img {
  display: block;
  width: 100%;
  height: auto;
}

.page-columns figcaption {
  margin-top: 0.5em;
  color: var(--ink-quiet);
  font: 400 0.86em/1.35 var(--sans);
}

.page-steps ol {
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: 0.75em;
}

.page-steps li {
  position: relative;
  padding-inline-start: 2em;
}

.step-mark {
  position: absolute;
  left: 0;
  top: 0;
  width: 1.45em;
  height: 1.45em;
  border-radius: 50%;
  background: var(--chapter-dark);
  color: #ffffff;
  font: 700 0.86em/1.45em var(--sans);
  text-align: center;
}

/* ---------- the instruments of a group ---------- */
.page-instruments {
  margin-top: 1.4em;
}

.page-instruments .page-label {
  margin-bottom: 0;
  padding-bottom: 0.4em;
  border-bottom: 2px solid var(--chapter);
}

.instrument-row {
  display: grid;
  grid-template-columns: 24% 15% minmax(0, 1fr);
  column-gap: 1em;
  align-items: start;
  padding: 0.3em 0;
  border-bottom: 1px solid var(--rule);
}

.instrument-row.current {
  background: var(--chapter-tint);
  box-shadow: inset 5px 0 0 var(--chapter);
}

.instrument-row > p,
.instrument-modality {
  padding: 0.35em 0;
}

.instrument-name {
  min-height: 36px;
  padding: 0.35em 0.6em;
  border: none;
  background: transparent;
  color: var(--chapter-dark);
  font: 600 1em/1.45 var(--sans);
  text-align: start;
  text-decoration: underline;
  text-decoration-thickness: 1px;
  text-underline-offset: 3px;
  cursor: pointer;
}

.instrument-name:hover {
  background: var(--chapter-tint);
}

.instrument-modality {
  color: var(--ink-quiet);
  font: italic 400 0.92em/1.55 var(--sans);
}

/* ---------- foot of the page ---------- */
.page-project {
  display: flex;
  flex-direction: column;
  gap: 0.6em;
  margin-top: 1.4em;
  padding-top: 0.8em;
  border-top: 2px solid var(--chapter);
  font: 400 0.9em/1.45 var(--sans);
}

.page-foot {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 0.3em 0.8em;
  margin-top: 1.6em;
  padding-top: 0.6em;
  border-top: 1px solid var(--rule);
  color: var(--ink-quiet);
  font: 400 0.92em/1.4 var(--sans);
}

.page-foot a {
  padding: 0.35em 0;
  color: var(--chapter-dark);
  font-weight: 600;
  text-underline-offset: 3px;
}

.foot-end {
  margin-inline-start: auto;
}

/* ---------- a narrow window ---------- */
@container guide-sheet (max-width: 740px) {
  .guide-register {
    position: static;
    flex-wrap: wrap;
  }

  .register-tab {
    flex-basis: 28%;
    min-width: min-content;
  }
}

@container guide-sheet (max-width: 680px) {
  .page-columns,
  .page-columns.group {
    grid-template-columns: minmax(0, 1fr);
    grid-template-areas: 'intro' 'figure' 'steps';
    grid-template-rows: none;
  }

  .page-head {
    flex-direction: column;
    align-items: flex-start;
    gap: 0.3em;
  }

  .guide-sheet .page-kicker {
    text-align: start;
  }

  .page-kicker span {
    display: inline-block;
    margin-inline-end: 0.8em;
  }

  .instrument-row {
    grid-template-columns: minmax(0, 1fr) auto;
  }

  .instrument-row > p {
    grid-column: 1 / -1;
    padding-inline: 0.6em;
  }

  .instrument-modality {
    padding-inline-end: 0.6em;
  }
}
</style>
