<!--
  The back of an anchor: the unclipped passage/scenario the card worked with
  plus its bibliographic reference (`facts` / `source`).

  Formatted via `structuredProse` (0 `v-html`) so emphasis (`*italic*`,
  `**bold**`), lists and paragraphs render cleanly without raw Markdown syntax,
  and embedded URLs/DOIs in `facts` remain clickable.
-->
<template>
  <div class="eb" :class="{ focused }">
    <template v-if="detailBlocks.length">
      <div class="eb-label">{{ kind === 'scenario' ? t('resonaEntityCard.scenario') : t('resonaEntityCard.detailLabel') }}</div>
      <div class="eb-prose">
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
      <ul class="eb-facts">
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
  focused?: boolean
}>(), {
  kind: '',
  source: null,
  focused: false,
})

const { t } = useI18n()

const detailBlocks = computed(() => parseStructuredProse(props.detail || ''))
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
