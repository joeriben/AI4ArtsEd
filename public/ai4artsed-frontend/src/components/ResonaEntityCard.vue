<!--
  The front of an anchor: what a room worked out, standing on the centre table,
  kept as a rotatable miniature entity in Eigenes Regal, or opened in full card
  focus (`.held-card`).

  In miniature/compact view (`!focused`), title and excerpt are visually clamped
  while formatting inline *emphasis* cleanly. In focus (`focused`), nothing is
  abbreviated: library documents (`kind === 'document'`) render their complete
  published summary (`Profil`, all `Wissen` sections, `Glossar`, bibliographic
  `quelle`/link), and scenarios/notes/apparatuses render their full structured
  text without line-clamping.
-->
<template>
  <div v-if="!focused" class="ec" :class="{ compact, 'no-kind': hideKind }">
    <div v-if="!hideKind" class="ec-kind">{{ kindLabel }}</div>
    <div v-if="cite" class="ec-cite">{{ cite }}</div>
    <div class="ec-name">{{ name }}</div>
    <p v-if="excerptRuns.length" class="ec-excerpt">
      <template v-for="(r, i) in excerptRuns" :key="i">
        <strong v-if="r.strong && r.em"><em>{{ r.text }}</em></strong>
        <strong v-else-if="r.strong">{{ r.text }}</strong>
        <em v-else-if="r.em" :class="{ 'ec-muted': r.muted }">{{ r.text }}</em>
        <code v-else-if="r.code">{{ r.text }}</code>
        <template v-else>{{ r.text }}</template>
      </template>
    </p>
  </div>

  <div v-else class="ec ec-focused">
    <header class="ec-focus-head">
      <div v-if="!hideKind" class="ec-kind">{{ kindLabel }}</div>
      <div v-if="effectiveCite" class="ec-focus-cite">{{ effectiveCite }}</div>
      <h3 class="ec-focus-title">{{ effectiveTitle }}</h3>
      <div v-if="sourceLines.length" class="ec-focus-sources">
        <div v-for="(line, li) in sourceLines" :key="li" class="ec-focus-source-line">
          <template v-for="(part, pi) in splitTextWithUrls(line)" :key="pi">
            <a
              v-if="part.href"
              :href="part.href"
              target="_blank"
              rel="noopener noreferrer"
              class="ec-link"
              @click.stop
            >{{ part.text }}</a>
            <template v-else>{{ part.text }}</template>
          </template>
        </div>
      </div>
    </header>

    <!-- Full published library summary (Profil + Sections + Glossar) -->
    <template v-if="kind === 'document' && hasDossierContent">
      <section v-if="profileBlocks.length" class="ec-focus-group">
        <div class="ec-section-tag">{{ t('resona.libraryProfileLabel') }}</div>
        <div class="ec-prose">
          <template v-for="(b, bi) in profileBlocks" :key="'p' + bi">
            <h4 v-if="b.type === 'subhead'" class="ec-subhead">
              <template v-for="(r, ri) in b.runs" :key="ri">
                <strong v-if="r.strong && r.em"><em>{{ r.text }}</em></strong>
                <strong v-else-if="r.strong">{{ r.text }}</strong>
                <em v-else-if="r.em" :class="{ 'ec-muted': r.muted }">{{ r.text }}</em>
                <code v-else-if="r.code">{{ r.text }}</code>
                <template v-else>{{ r.text }}</template>
              </template>
            </h4>
            <ul v-else-if="b.type === 'ul'" class="ec-ul">
              <li v-for="(it, ii) in b.items" :key="ii">
                <template v-for="(r, ri) in it" :key="ri">
                  <strong v-if="r.strong && r.em"><em>{{ r.text }}</em></strong>
                  <strong v-else-if="r.strong">{{ r.text }}</strong>
                  <em v-else-if="r.em" :class="{ 'ec-muted': r.muted }">{{ r.text }}</em>
                  <code v-else-if="r.code">{{ r.text }}</code>
                  <template v-else>{{ r.text }}</template>
                </template>
              </li>
            </ul>
            <ol v-else-if="b.type === 'ol'" class="ec-ol">
              <li v-for="(it, ii) in b.items" :key="ii">
                <span class="ec-ol-num">{{ it.marker }}</span>
                <span class="ec-ol-txt">
                  <template v-for="(r, ri) in it.runs" :key="ri">
                    <strong v-if="r.strong && r.em"><em>{{ r.text }}</em></strong>
                    <strong v-else-if="r.strong">{{ r.text }}</strong>
                    <em v-else-if="r.em" :class="{ 'ec-muted': r.muted }">{{ r.text }}</em>
                    <code v-else-if="r.code">{{ r.text }}</code>
                    <template v-else>{{ r.text }}</template>
                  </template>
                </span>
              </li>
            </ol>
            <p v-else class="ec-p">
              <template v-for="(r, ri) in b.runs" :key="ri">
                <strong v-if="r.strong && r.em"><em>{{ r.text }}</em></strong>
                <strong v-else-if="r.strong">{{ r.text }}</strong>
                <em v-else-if="r.em" :class="{ 'ec-muted': r.muted }">{{ r.text }}</em>
                <code v-else-if="r.code">{{ r.text }}</code>
                <template v-else>{{ r.text }}</template>
              </template>
            </p>
          </template>
        </div>
      </section>

      <section v-if="sectionEntries.length" class="ec-focus-group ec-divider">
        <div class="ec-section-tag">{{ t('resona.librarySectionsLabel') }}</div>
        <div class="ec-doc-sections">
          <article v-for="(sec, si) in sectionEntries" :key="'s' + si" class="ec-doc-sec">
            <h4 v-if="sec.heading" class="ec-sec-heading">{{ sec.heading }}</h4>
            <div class="ec-prose">
              <template v-for="(b, bi) in sec.blocks" :key="bi">
                <h5 v-if="b.type === 'subhead'" class="ec-subhead">
                  <template v-for="(r, ri) in b.runs" :key="ri">
                    <strong v-if="r.strong && r.em"><em>{{ r.text }}</em></strong>
                    <strong v-else-if="r.strong">{{ r.text }}</strong>
                    <em v-else-if="r.em" :class="{ 'ec-muted': r.muted }">{{ r.text }}</em>
                    <code v-else-if="r.code">{{ r.text }}</code>
                    <template v-else>{{ r.text }}</template>
                  </template>
                </h5>
                <ul v-else-if="b.type === 'ul'" class="ec-ul">
                  <li v-for="(it, ii) in b.items" :key="ii">
                    <template v-for="(r, ri) in it" :key="ri">
                      <strong v-if="r.strong && r.em"><em>{{ r.text }}</em></strong>
                      <strong v-else-if="r.strong">{{ r.text }}</strong>
                      <em v-else-if="r.em" :class="{ 'ec-muted': r.muted }">{{ r.text }}</em>
                      <code v-else-if="r.code">{{ r.text }}</code>
                      <template v-else>{{ r.text }}</template>
                    </template>
                  </li>
                </ul>
                <ol v-else-if="b.type === 'ol'" class="ec-ol">
                  <li v-for="(it, ii) in b.items" :key="ii">
                    <span class="ec-ol-num">{{ it.marker }}</span>
                    <span class="ec-ol-txt">
                      <template v-for="(r, ri) in it.runs" :key="ri">
                        <strong v-if="r.strong && r.em"><em>{{ r.text }}</em></strong>
                        <strong v-else-if="r.strong">{{ r.text }}</strong>
                        <em v-else-if="r.em" :class="{ 'ec-muted': r.muted }">{{ r.text }}</em>
                        <code v-else-if="r.code">{{ r.text }}</code>
                        <template v-else>{{ r.text }}</template>
                      </template>
                    </span>
                  </li>
                </ol>
                <p v-else class="ec-p">
                  <template v-for="(r, ri) in b.runs" :key="ri">
                    <strong v-if="r.strong && r.em"><em>{{ r.text }}</em></strong>
                    <strong v-else-if="r.strong">{{ r.text }}</strong>
                    <em v-else-if="r.em" :class="{ 'ec-muted': r.muted }">{{ r.text }}</em>
                    <code v-else-if="r.code">{{ r.text }}</code>
                    <template v-else>{{ r.text }}</template>
                  </template>
                </p>
              </template>
            </div>
          </article>
        </div>
      </section>

      <section v-if="glossaryEntries.length" class="ec-focus-group ec-divider">
        <div class="ec-section-tag">{{ t('resonaScene.glossary') }}</div>
        <dl class="ec-glossary">
          <div v-for="(g, gi) in glossaryEntries" :key="'g' + gi" class="ec-gloss-row">
            <dt class="ec-gloss-term">{{ g.term }}</dt>
            <dd class="ec-gloss-def">
              <template v-for="(r, ri) in g.runs" :key="ri">
                <strong v-if="r.strong && r.em"><em>{{ r.text }}</em></strong>
                <strong v-else-if="r.strong">{{ r.text }}</strong>
                <em v-else-if="r.em" :class="{ 'ec-muted': r.muted }">{{ r.text }}</em>
                <code v-else-if="r.code">{{ r.text }}</code>
                <template v-else>{{ r.text }}</template>
              </template>
            </dd>
          </div>
        </dl>
      </section>
    </template>

    <!-- Fallback / non-library entities (teaching scenarios, notes, strategies, pages, or while dossier loads) -->
    <template v-else>
      <div v-if="loadingDossier" class="ec-loading-row" role="status">
        <span class="wait-ring"></span>
      </div>
      <section v-if="fallbackProfileBlocks.length" class="ec-focus-group">
        <div class="ec-section-tag">{{ t('resona.libraryProfileLabel') }}</div>
        <div class="ec-prose">
          <template v-for="(b, bi) in fallbackProfileBlocks" :key="'fp' + bi">
            <ul v-if="b.type === 'ul'" class="ec-ul">
              <li v-for="(it, ii) in b.items" :key="ii">
                <template v-for="(r, ri) in it" :key="ri">
                  <strong v-if="r.strong && r.em"><em>{{ r.text }}</em></strong>
                  <strong v-else-if="r.strong">{{ r.text }}</strong>
                  <em v-else-if="r.em" :class="{ 'ec-muted': r.muted }">{{ r.text }}</em>
                  <code v-else-if="r.code">{{ r.text }}</code>
                  <template v-else>{{ r.text }}</template>
                </template>
              </li>
            </ul>
            <p v-else-if="b.type === 'p'" class="ec-p">
              <template v-for="(r, ri) in b.runs" :key="ri">
                <strong v-if="r.strong && r.em"><em>{{ r.text }}</em></strong>
                <strong v-else-if="r.strong">{{ r.text }}</strong>
                <em v-else-if="r.em" :class="{ 'ec-muted': r.muted }">{{ r.text }}</em>
                <code v-else-if="r.code">{{ r.text }}</code>
                <template v-else>{{ r.text }}</template>
              </template>
            </p>
          </template>
        </div>
      </section>

      <section v-if="excerptBlocks.length" class="ec-focus-group" :class="{ 'ec-divider': fallbackProfileBlocks.length > 0 }">
        <div v-if="kind === 'document'" class="ec-section-tag">{{ t('resonaEntityCard.detailLabel') }}</div>
        <div class="ec-prose">
          <template v-for="(b, bi) in excerptBlocks" :key="'ex' + bi">
            <h4 v-if="b.type === 'subhead'" class="ec-subhead">
              <template v-for="(r, ri) in b.runs" :key="ri">
                <strong v-if="r.strong && r.em"><em>{{ r.text }}</em></strong>
                <strong v-else-if="r.strong">{{ r.text }}</strong>
                <em v-else-if="r.em" :class="{ 'ec-muted': r.muted }">{{ r.text }}</em>
                <code v-else-if="r.code">{{ r.text }}</code>
                <template v-else>{{ r.text }}</template>
              </template>
            </h4>
            <ul v-else-if="b.type === 'ul'" class="ec-ul">
              <li v-for="(it, ii) in b.items" :key="ii">
                <template v-for="(r, ri) in it" :key="ri">
                  <strong v-if="r.strong && r.em"><em>{{ r.text }}</em></strong>
                  <strong v-else-if="r.strong">{{ r.text }}</strong>
                  <em v-else-if="r.em" :class="{ 'ec-muted': r.muted }">{{ r.text }}</em>
                  <code v-else-if="r.code">{{ r.text }}</code>
                  <template v-else>{{ r.text }}</template>
                </template>
              </li>
            </ul>
            <ol v-else-if="b.type === 'ol'" class="ec-ol">
              <li v-for="(it, ii) in b.items" :key="ii">
                <span class="ec-ol-num">{{ it.marker }}</span>
                <span class="ec-ol-txt">
                  <template v-for="(r, ri) in it.runs" :key="ri">
                    <strong v-if="r.strong && r.em"><em>{{ r.text }}</em></strong>
                    <strong v-else-if="r.strong">{{ r.text }}</strong>
                    <em v-else-if="r.em" :class="{ 'ec-muted': r.muted }">{{ r.text }}</em>
                    <code v-else-if="r.code">{{ r.text }}</code>
                    <template v-else>{{ r.text }}</template>
                  </template>
                </span>
              </li>
            </ol>
            <p v-else class="ec-p">
              <template v-for="(r, ri) in b.runs" :key="ri">
                <strong v-if="r.strong && r.em"><em>{{ r.text }}</em></strong>
                <strong v-else-if="r.strong">{{ r.text }}</strong>
                <em v-else-if="r.em" :class="{ 'ec-muted': r.muted }">{{ r.text }}</em>
                <code v-else-if="r.code">{{ r.text }}</code>
                <template v-else>{{ r.text }}</template>
              </template>
            </p>
          </template>
        </div>
      </section>
      <p v-else-if="kind === 'page'" class="ec-p ec-muted">{{ t('resonaEntityCard.keptHere') }}</p>
    </template>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { parseInlineRuns, parseStructuredProse, splitTextWithUrls } from '@/lib/structuredProse'

export interface LibraryDossierView {
  doc_id: string
  title: string
  authors: string
  year: string
  quelle: string
  url: string
  profile: string
  sections: Array<{ heading: string; body: string }>
  glossary: Array<{ term: string; definition: string }>
}

const props = withDefaults(defineProps<{
  kind: string
  name: string
  cite?: string
  excerpt?: string
  profile?: string
  facts?: string[]
  source?: { version: string; scenario: string } | null
  dossier?: LibraryDossierView | null
  loadingDossier?: boolean
  focused?: boolean
  compact?: boolean
  hideKind?: boolean
}>(), {
  cite: '',
  excerpt: '',
  profile: '',
  facts: () => [],
  source: null,
  dossier: null,
  loadingDossier: false,
  focused: false,
  compact: false,
  hideKind: false,
})

const { t } = useI18n()

const KINDS = ['apparatus', 'note', 'document', 'page', 'scenario']

const kindLabel = computed(() =>
  KINDS.includes(props.kind) ? t(`resonaEntityCard.${props.kind}`) : props.kind
)

const excerptRuns = computed(() => {
  const flat = (props.excerpt || '').replace(/\s+/g, ' ').trim()
  return flat ? parseInlineRuns(flat) : []
})

const effectiveTitle = computed(() => props.dossier?.title || props.name)

const effectiveCite = computed(() => {
  if (props.dossier) {
    const who = [props.dossier.authors, props.dossier.year].filter(Boolean).join(' · ')
    if (who) return who
  }
  return props.cite
})

const sourceLines = computed(() => {
  const lines: string[] = []
  const addUnique = (val: string | undefined) => {
    const s = (val || '').trim()
    if (!s || s === effectiveCite.value) return
    if (!lines.some(existing => existing.includes(s) || s.includes(existing))) {
      lines.push(s)
    }
  }
  if (props.dossier) {
    addUnique(props.dossier.quelle)
    addUnique(props.dossier.url)
  }
  for (const f of props.facts || []) addUnique(f)
  if (props.source) {
    addUnique(t('resonaEntityCard.scenarioSource', {
      version: props.source.version,
      scenario: props.source.scenario,
    }))
  }
  return lines
})

const hasDossierContent = computed(() =>
  !!props.dossier && (!!props.dossier.profile || props.dossier.sections.length > 0)
)

const profileBlocks = computed(() =>
  parseStructuredProse(props.dossier?.profile || '')
)

const sectionEntries = computed(() =>
  (props.dossier?.sections || []).map(sec => ({
    heading: sec.heading,
    blocks: parseStructuredProse(sec.body),
  }))
)

const glossaryEntries = computed(() =>
  (props.dossier?.glossary || []).map(g => ({
    term: g.term,
    runs: parseInlineRuns(g.definition),
  }))
)

const fallbackProfileBlocks = computed(() =>
  parseStructuredProse(props.profile || '')
)

const excerptBlocks = computed(() =>
  parseStructuredProse(props.excerpt || '')
)
</script>

<style scoped>
.ec {
  display: flex;
  flex-direction: column;
  gap: 0.32rem;
  padding: 0.65rem 0.8rem 0.75rem;
  height: 100%;
  box-sizing: border-box;
  color: rgba(236, 234, 246, 0.96);
}
.ec.compact {
  padding: 0.55rem 0.68rem 0.65rem;
  gap: 0.24rem;
}
.ec-kind {
  font-size: 0.62rem;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: rgba(230, 230, 230, 0.48);
}
.ec-cite {
  font-size: 0.7rem;
  line-height: 1.3;
  color: #a59ec6;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.ec-name {
  font-size: 0.86rem;
  font-weight: 600;
  line-height: 1.34;
  color: #f4f2fc;
  overflow: hidden;
  display: -webkit-box;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 3;
  line-clamp: 3;
}
.ec.compact .ec-name {
  font-size: 0.79rem;
  -webkit-line-clamp: 2;
  line-clamp: 2;
}
.ec-excerpt {
  margin: 0.1rem 0 0;
  font-size: 0.77rem;
  line-height: 1.45;
  color: rgba(214, 210, 232, 0.84);
  overflow: hidden;
  display: -webkit-box;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 4;
  line-clamp: 4;
}
.ec.compact .ec-excerpt {
  font-size: 0.72rem;
  line-height: 1.4;
  -webkit-line-clamp: 3;
  line-clamp: 3;
}

/* ---------- Full unclipped focus view (.held-card) ---------- */
.ec.ec-focused {
  height: auto;
  min-height: 100%;
  padding: 1.05rem 1.4rem 1.35rem;
  gap: 0.95rem;
}
.ec-focus-head {
  display: flex;
  flex-direction: column;
  gap: 0.28rem;
  padding-bottom: 0.75rem;
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
}
.ec-focus-cite {
  font-size: 0.8rem;
  font-weight: 500;
  line-height: 1.36;
  color: #a5b4fc;
}
.ec-focus-title {
  margin: 0;
  font-size: 1.12rem;
  font-weight: 700;
  line-height: 1.34;
  color: #f6f4ff;
}
.ec-focus-sources {
  display: flex;
  flex-direction: column;
  gap: 0.16rem;
  margin-top: 0.12rem;
}
.ec-focus-source-line {
  font-size: 0.78rem;
  line-height: 1.42;
  color: rgba(210, 206, 234, 0.74);
  word-break: break-word;
}
.ec-link {
  color: #b8c4ff;
  text-decoration: underline;
  text-underline-offset: 2px;
}
.ec-link:hover {
  color: #e0e7ff;
}
.ec-loading-row {
  display: flex;
  align-items: center;
  padding: 0.2rem 0;
}
.ec-focus-group {
  display: flex;
  flex-direction: column;
  gap: 0.52rem;
}
.ec-focus-group.ec-divider {
  padding-top: 0.85rem;
  border-top: 1px solid rgba(255, 255, 255, 0.09);
}
.ec-section-tag {
  font-size: 0.68rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: #a5b4fc;
}
.ec-doc-sections {
  display: flex;
  flex-direction: column;
  gap: 0.9rem;
}
.ec-doc-sec {
  display: flex;
  flex-direction: column;
  gap: 0.34rem;
  padding: 0.68rem 0.88rem;
  border-radius: 8px;
  background: rgba(255, 255, 255, 0.026);
  border: 1px solid rgba(165, 180, 252, 0.12);
}
.ec-sec-heading {
  margin: 0;
  font-size: 0.94rem;
  font-weight: 650;
  line-height: 1.35;
  color: #f1eeff;
}
.ec-prose {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}
.ec-subhead {
  margin: 0.18rem 0 0;
  font-size: 0.88rem;
  font-weight: 650;
  line-height: 1.36;
  color: #ede9fe;
}
.ec-p {
  margin: 0;
  font-size: 0.89rem;
  line-height: 1.56;
  color: rgba(236, 234, 246, 0.94);
  white-space: pre-line;
}
.ec-ul {
  margin: 0;
  padding-left: 1.2rem;
  display: flex;
  flex-direction: column;
  gap: 0.42rem;
}
.ec-ul li {
  font-size: 0.89rem;
  line-height: 1.54;
  color: rgba(236, 234, 246, 0.94);
}
.ec-ol {
  margin: 0;
  padding-left: 0;
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: 0.44rem;
}
.ec-ol li {
  display: grid;
  grid-template-columns: 1.9rem minmax(0, 1fr);
  column-gap: 0.4rem;
  align-items: baseline;
  font-size: 0.89rem;
  line-height: 1.54;
  color: rgba(236, 234, 246, 0.94);
}
.ec-ol-num {
  font-weight: 650;
  color: #c4b5fd;
  font-variant-numeric: tabular-nums;
}
.ec-glossary {
  margin: 0;
  display: flex;
  flex-direction: column;
  gap: 0.48rem;
}
.ec-gloss-row {
  display: flex;
  flex-direction: column;
  gap: 0.12rem;
  padding: 0.45rem 0.68rem;
  border-radius: 6px;
  background: rgba(255, 255, 255, 0.022);
}
.ec-gloss-term {
  font-size: 0.84rem;
  font-weight: 650;
  color: #f1eeff;
}
.ec-gloss-def {
  margin: 0;
  font-size: 0.84rem;
  line-height: 1.5;
  color: rgba(224, 220, 240, 0.88);
}
.ec-muted {
  color: rgba(214, 210, 234, 0.72);
}
code {
  font-family: 'SF Mono', 'Fira Code', ui-monospace, monospace;
  font-size: 0.88em;
  background: rgba(255, 255, 255, 0.07);
  padding: 0.05rem 0.28rem;
  border-radius: 4px;
}
</style>
