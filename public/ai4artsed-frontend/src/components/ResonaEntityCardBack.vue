<!--
  The back of an anchor: the unclipped passage/scenario the card worked with
  plus its bibliographic reference (`facts` / `source`), with optional courtesy
  translation toggle when opened in full focus (`.held-card`).

  Formatted via `structuredProse` (0 `v-html`) so emphasis (`*italic*`,
  `**bold**`), lists and paragraphs render cleanly without raw Markdown syntax,
  and embedded URLs/DOIs in `facts` remain clickable.
-->
<template>
  <div class="eb" :class="{ focused }">
    <template v-if="detailBlocks.length">
      <div class="eb-head-row">
        <div class="eb-label">{{ kind === 'scenario' ? t('resonaEntityCard.scenario') : t('resonaEntityCard.detailLabel') }}</div>
        <div v-if="showCourtesyControls" class="eb-courtesy-controls">
          <span v-if="courtesyTranslationActive" class="eb-courtesy-badge">
            {{ t('resona.courtesyTranslationBadge', { lang: courtesyLangLabel }) }}
          </span>
          <button
            type="button"
            class="eb-courtesy-btn"
            :class="{ active: courtesyTranslationActive }"
            :disabled="courtesyTranslating"
            @pointerdown.stop
            @click.stop="emit('toggle-courtesy-translation')"
          >
            <span v-if="courtesyTranslating" class="wait-ring eb-courtesy-ring"></span>
            <span>{{ courtesyButtonText }}</span>
          </button>
        </div>
      </div>
      <div v-if="courtesyTranslationError" class="eb-courtesy-err" role="alert">
        {{ courtesyTranslationError }}
      </div>
      <div class="eb-prose" :dir="activeProseDir">
        <template v-for="(b, bi) in detailBlocks" :key="bi">
          <h4 v-if="b.type === 'subhead'" class="eb-subhead">
            <template v-for="(r, ri) in b.runs" :key="ri">
              <strong v-if="r.strong && r.em"><em>{{ r.text }}</em></strong>
              <strong v-else-if="r.strong">{{ r.text }}</strong>
              <em v-else-if="r.em" :class="{ 'eb-muted': r.muted }">{{ r.text }}</em>
              <code v-else-if="r.code">{{ r.text }}</code>
              <template v-else>{{ r.text }}</template>
            </template>
          </h4>
          <ul v-else-if="b.type === 'ul'" class="eb-ul">
            <li v-for="(it, ii) in b.items" :key="ii">
              <template v-for="(r, ri) in it" :key="ri">
                <strong v-if="r.strong && r.em"><em>{{ r.text }}</em></strong>
                <strong v-else-if="r.strong">{{ r.text }}</strong>
                <em v-else-if="r.em" :class="{ 'eb-muted': r.muted }">{{ r.text }}</em>
                <code v-else-if="r.code">{{ r.text }}</code>
                <template v-else>{{ r.text }}</template>
              </template>
            </li>
          </ul>
          <ol v-else-if="b.type === 'ol'" class="eb-ol">
            <li v-for="(it, ii) in b.items" :key="ii">
              <span class="eb-ol-num">{{ it.marker }}</span>
              <span>
                <template v-for="(r, ri) in it.runs" :key="ri">
                  <strong v-if="r.strong && r.em"><em>{{ r.text }}</em></strong>
                  <strong v-else-if="r.strong">{{ r.text }}</strong>
                  <em v-else-if="r.em" :class="{ 'eb-muted': r.muted }">{{ r.text }}</em>
                  <code v-else-if="r.code">{{ r.text }}</code>
                  <template v-else>{{ r.text }}</template>
                </template>
              </span>
            </li>
          </ol>
          <p v-else class="eb-detail">
            <template v-for="(r, ri) in b.runs" :key="ri">
              <strong v-if="r.strong && r.em"><em>{{ r.text }}</em></strong>
              <strong v-else-if="r.strong">{{ r.text }}</strong>
              <em v-else-if="r.em" :class="{ 'eb-muted': r.muted }">{{ r.text }}</em>
              <code v-else-if="r.code">{{ r.text }}</code>
              <template v-else>{{ r.text }}</template>
            </template>
          </p>
        </template>
      </div>
    </template>
    <p v-else class="eb-detail eb-empty">{{ t('resonaEntityCard.keptHere') }}</p>

    <template v-if="facts.length || source">
      <div class="eb-label">{{ t('resonaEntityCard.factsLabel') }}</div>
      <ul class="eb-facts" dir="ltr">
        <li v-for="(f, i) in facts" :key="i">
          <template v-for="(part, pi) in splitTextWithUrls(f)" :key="pi">
            <a
              v-if="part.href"
              :href="part.href"
              target="_blank"
              rel="noopener noreferrer"
              class="eb-link"
              @click.stop
            >{{ part.text }}</a>
            <template v-else>{{ part.text }}</template>
          </template>
        </li>
        <li v-if="source">{{ t('resonaEntityCard.scenarioSource', { version: source.version, scenario: source.scenario }) }}</li>
      </ul>
    </template>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { parseStructuredProse, splitTextWithUrls } from '@/lib/structuredProse'

const props = withDefaults(defineProps<{
  detail: string
  facts: string[]
  /** The card's kind. A teaching scenario's back is the whole scenario, not an excerpt. */
  kind?: string
  /** A teaching scenario's origin: the use report's version and its number. */
  source?: { version: string; scenario: string } | null
  canCourtesyTranslate?: boolean
  courtesyLangLabel?: string
  courtesyTranslationActive?: boolean
  courtesyTranslating?: boolean
  courtesyTranslationError?: string
  translatedDetail?: string
  proseDir?: 'ltr' | 'rtl'
  focused?: boolean
}>(), {
  kind: '',
  source: null,
  canCourtesyTranslate: false,
  courtesyLangLabel: '',
  courtesyTranslationActive: false,
  courtesyTranslating: false,
  courtesyTranslationError: '',
  translatedDetail: '',
  proseDir: undefined,
  focused: false,
})

const emit = defineEmits<{
  (e: 'toggle-courtesy-translation'): void
}>()

const { t } = useI18n()

const showCourtesyControls = computed(() =>
  props.focused && (props.canCourtesyTranslate || props.courtesyTranslationActive || props.courtesyTranslating)
)

const courtesyButtonText = computed(() => {
  if (props.courtesyTranslating) {
    return t('resona.courtesyTranslating', { lang: props.courtesyLangLabel })
  }
  if (props.courtesyTranslationActive) {
    return t('resona.showOriginal')
  }
  return t('resona.courtesyTranslate', { lang: props.courtesyLangLabel })
})

const activeProseDir = computed<'ltr' | 'rtl' | undefined>(() => {
  if (props.courtesyTranslationActive) return props.proseDir
  if (props.kind === 'document' || props.kind === 'scenario') return 'ltr'
  return undefined
})

const detailBlocks = computed(() => {
  const src = props.courtesyTranslationActive && props.translatedDetail
    ? props.translatedDetail
    : (props.detail || '')
  return parseStructuredProse(src)
})
</script>

<style scoped>
.eb {
  display: flex;
  flex-direction: column;
  gap: 0.36rem;
  padding: 0.6rem 0.7rem;
  color: rgba(230, 230, 230, 0.95);
}
.eb.focused {
  padding: 1.05rem 1.4rem 1.35rem;
  gap: 0.55rem;
}
.eb-head-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 0.4rem 0.75rem;
}
.eb-head-row > .eb-label {
  margin-top: 0;
}
.eb-courtesy-controls {
  display: inline-flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.42rem;
  margin-inline-start: auto;
}
.eb-courtesy-badge {
  font-size: 0.68rem;
  font-weight: 600;
  letter-spacing: 0.03em;
  color: #c7d2fe;
  background: rgba(165, 180, 252, 0.12);
  border: 1px solid rgba(165, 180, 252, 0.28);
  border-radius: 999px;
  padding: 0.14rem 0.54rem;
  white-space: nowrap;
}
.eb-courtesy-btn {
  display: inline-flex;
  align-items: center;
  gap: 0.36rem;
  padding: 0.16rem 0.6rem;
  background: rgba(255, 255, 255, 0.03);
  border: 1px solid rgba(255, 255, 255, 0.2);
  border-radius: 999px;
  color: rgba(238, 236, 250, 0.88);
  font-size: 0.71rem;
  line-height: 1.35;
  cursor: pointer;
  white-space: nowrap;
  transition: border-color 0.15s ease, background-color 0.15s ease, color 0.15s ease;
}
.eb-courtesy-btn:hover:not(:disabled) {
  border-color: rgba(196, 181, 253, 0.56);
  background: rgba(165, 180, 252, 0.1);
  color: #ffffff;
}
.eb-courtesy-btn.active {
  border-color: rgba(165, 180, 252, 0.45);
  color: #e0e7ff;
}
.eb-courtesy-btn:disabled {
  opacity: 0.78;
  cursor: default;
}
.eb-courtesy-ring {
  width: 11px;
  height: 11px;
  flex-shrink: 0;
}
.eb-courtesy-err {
  font-size: 0.76rem;
  line-height: 1.4;
  color: #fca5a5;
}
.eb-label {
  margin-top: 0.5rem;
  font-size: 0.66rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: #a5b4fc;
}
.eb-label:first-child { margin-top: 0; }
.eb-prose {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}
.eb-subhead {
  margin: 0.18rem 0 0;
  font-size: 0.88rem;
  font-weight: 650;
  color: #f1eeff;
}
.eb-detail {
  margin: 0;
  font-size: 0.8rem;
  line-height: 1.5;
  white-space: pre-line;
}
.eb.focused .eb-detail {
  font-size: 0.89rem;
  line-height: 1.56;
}
.eb-ul {
  margin: 0;
  padding-left: 1.2rem;
  display: flex;
  flex-direction: column;
  gap: 0.38rem;
  font-size: 0.8rem;
  line-height: 1.5;
}
.eb.focused .eb-ul {
  font-size: 0.89rem;
  line-height: 1.56;
}
.eb-ol {
  margin: 0;
  padding-left: 0;
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
  font-size: 0.8rem;
  line-height: 1.5;
}
.eb.focused .eb-ol {
  font-size: 0.89rem;
  line-height: 1.56;
}
.eb-ol li {
  display: grid;
  grid-template-columns: 1.9rem minmax(0, 1fr);
  column-gap: 0.4rem;
  align-items: baseline;
}
.eb-ol-num {
  font-weight: 650;
  color: #c4b5fd;
  font-variant-numeric: tabular-nums;
}
.eb-empty { color: rgba(230, 230, 230, 0.55); }
.eb-muted { color: rgba(214, 210, 234, 0.72); }
.eb-facts {
  margin: 0;
  padding: 0;
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: 0.24rem;
}
.eb-facts li {
  font-size: 0.74rem;
  line-height: 1.44;
  color: rgba(230, 230, 230, 0.74);
  word-break: break-word;
}
.eb.focused .eb-facts li {
  font-size: 0.81rem;
}
.eb-link {
  color: #b8c4ff;
  text-decoration: underline;
  text-underline-offset: 2px;
}
.eb-link:hover {
  color: #e0e7ff;
}
code {
  font-family: 'SF Mono', 'Fira Code', ui-monospace, monospace;
  font-size: 0.88em;
  background: rgba(255, 255, 255, 0.07);
  padding: 0.05rem 0.28rem;
  border-radius: 4px;
}
</style>
