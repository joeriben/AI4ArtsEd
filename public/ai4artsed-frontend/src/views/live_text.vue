<!--
  Live text - a language model writes a text while its temperature, its axes and
  its pace are played.

  One switch decides where an axis value goes: into the model's instruction,
  written anew at the next word when a value moves (`injection`), or as a
  direction added inside the model at every token (`vector`). An axis is a
  word. The page opens with the two preset axes, Spannung and Emotion, whose
  directions the server reads from its own pairs and keeps per model; any
  other word is read by the server from the word itself. Nobody writes a
  sentence pair here. The surface only sends the controls; what a mode does
  with them is the server's.

  The text is released word by word and stands as tokens
  (components/LiveTextField.vue); each token holds the controls it was drawn
  under. While a run goes the model, the mode, the prompt and the words are
  locked; temperature, axis values and tempo stay movable and every movement
  is sent, at most every 100 ms, the last value winning.

  The page has no place on the platform yet: it is reached by its address
  (/live-text) and stands in no menu and no catalogue. The run triangle starts
  a run; the stop is its own button in the column, which stays open while a run
  goes (the triangle in the bar knows no way to break a run off,
  views/TrainingView.vue).
-->
<template>
  <div class="lab-page lt">
    <ShellRun
      :ready="canRun"
      :running="running"
      :title="t('liveText.start')"
      @run="startRun"
    />

    <div class="lab-main">
      <div class="lab-stage">
        <div class="lab-work" :class="{ folded: columnFolded }">
          <!-- LEFT: everything that prepares a run, and the three controls
               that stay in hand while it goes. -->
          <section class="cmp-column lab-prep lab-col col-fold-host" :class="{ folded: columnFolded }">
            <!-- The column holds what a running text is played with, and the
                 stop: it stays open while a run goes. -->
            <ColumnFold v-model:folded="folded" :disabled="running" />

            <!-- Why the run ended, or why a control did not reach it: at the
                 head, and always standing (`at-head`), so that a line that
                 comes while a hand is on a slider below moves nothing. -->
            <p ref="errLine" class="lab-prep-err at-head">{{ prepErr }}</p>

            <div class="lab-pick-label">{{ t('latentLab.textLab.modelPanel.presetLabel') }}</div>
            <div v-if="modelChoices.length > 0" class="cmp-pick-row cmp-pick-fluid">
              <select
                :value="selectedPreset"
                :disabled="running"
                :aria-label="t('latentLab.textLab.modelPanel.presetLabel')"
                @change="selectedPreset = ($event.target as HTMLSelectElement).value"
              >
                <option
                  v-for="o in modelChoices"
                  :key="o.value"
                  :value="o.value"
                  :title="o.title"
                >{{ o.label }}</option>
              </select>
            </div>
            <p v-else-if="presetsError" class="lab-prep-err quiet">{{ presetsError }}</p>

            <div class="lab-pick-label">{{ t('liveText.modeLabel') }}</div>
            <ChipSelect
              :model-value="mode"
              :options="modeOptions"
              :columns="2"
              :disabled="running"
              @update:model-value="mode = $event as LiveMode"
            />

            <MediaInputBox
              chrome="bare"
              :placeholder="t('liveText.promptPlaceholder')"
              :value="prompt"
              :rows="3"
              :isEmpty="!prompt"
              :isFilled="!!prompt"
              :disabled="running"
              @update:value="prompt = $event"
              @copy="copyToClipboard(prompt)"
              @paste="prompt = pasteFromClipboard()"
              @clear="prompt = ''"
            />

            <div class="lab-pick-label">{{ t('liveText.axesLabel') }}</div>
            <div class="lt-axes">
              <div v-for="axis in axes" :key="axis.id" class="lt-axis">
                <RemoveBadge
                  v-if="!running"
                  :title="t('liveText.removeAxis')"
                  @remove="removeAxis(axis.id)"
                />
                <input
                  v-model="axis.word"
                  type="text"
                  class="setting-input lt-word"
                  :disabled="running"
                  :placeholder="t('liveText.wordPlaceholder')"
                  :aria-label="t('liveText.wordLabel')"
                />
                <MarkedSlider
                  compact
                  :model-value="axis.value"
                  :min="0"
                  :max="1"
                  :step="0.01"
                  :marks="AXIS_MARKS"
                  :aria-label="axis.word.trim() || t('liveText.wordLabel')"
                  :value-text="String(axis.value)"
                  @update:model-value="setAxisValue(axis, $event)"
                />
              </div>
              <button
                v-if="axes.length < MAX_AXES"
                class="mini-btn lt-add"
                :disabled="running || !axesLoaded"
                @click="addAxis"
              >
                + {{ t('liveText.addAxis') }}
              </button>
            </div>

            <RandomnessAxis :model-value="temperature" @update:model-value="setTemperature" />

            <label class="lab-pick-label has-value">
              {{ t('liveText.tempoLabel') }}
              <b>{{ tempoText }}</b>
            </label>
            <MarkedSlider
              compact
              :model-value="tempo"
              :min="0"
              :max="TEMPO_MAX"
              :step="1"
              :marks="tempoMarks"
              :aria-label="t('liveText.tempoLabel')"
              :value-text="tempoText"
              @update:model-value="setTempo"
            />

            <!-- The one control that breaks a run off. It appears at the foot,
                 where its coming and going moves nothing above it. -->
            <button v-if="running" class="lab-stop" @click="stopRun">
              {{ t('liveText.stop') }}
            </button>
          </section>

          <!-- RIGHT: the text. -->
          <section class="lt-out">
            <LiveTextField
              :segments="segments"
              :axes="runAxes"
              :aria-label="t('liveText.textLabel')"
            />
          </section>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import ColumnFold from '@/components/ColumnFold.vue'
import ChipSelect, { type ChipOption } from '@/components/ChipSelect.vue'
import LiveTextField from '@/components/LiveTextField.vue'
import MarkedSlider, { type SliderMark } from '@/components/MarkedSlider.vue'
import MediaInputBox from '@/components/MediaInputBox.vue'
import RandomnessAxis, { RANDOMNESS_START } from '@/components/RandomnessAxis.vue'
import RemoveBadge from '@/components/RemoveBadge.vue'
import ShellRun from '@/components/ShellRun.vue'
import { useAppClipboard } from '@/composables/useAppClipboard'
import { useLiveTextRun, type LiveControlPatch } from '@/composables/useLiveTextRun'
import { useTextModelChoice } from '@/composables/useTextModelChoice'
import type { PageContext } from '@/composables/usePageContext'
import { apiBase } from '@/services/labApi'
import { usePageContextStore } from '@/stores/pageContext'

type LiveMode = 'injection' | 'vector'

interface AxisRow {
  /** "a1", "a2", ...: stable for the row, never reused after the row is gone. */
  id: string
  word: string
  value: number
  /** The preset the row was opened with, and its word then: the row is that
      preset while its word is still that word. */
  preset?: string
  presetWord?: string
}

const { t, locale } = useI18n()

const MAX_AXES = 12
const TEMPO_MAX = 50

/* ---------------------------------------------------------------------------
   What prepares a run
   --------------------------------------------------------------------------- */
const { selectedPreset, activeModelId, presetsError, modelChoices, fetchPresets } = useTextModelChoice()

const mode = ref<LiveMode>('injection')
const modeOptions = computed<ChipOption[]>(() => [
  { value: 'injection', label: t('liveText.modeInjection') },
  { value: 'vector', label: t('liveText.modeVector') },
])

const prompt = ref('')
const { copy: copyToClipboard, paste: pasteFromClipboard } = useAppClipboard()

let axisCount = 0
function newAxis(preset?: { id: string; word: string }): AxisRow {
  axisCount += 1
  const row: AxisRow = { id: `a${axisCount}`, word: '', value: 0 }
  if (preset) {
    row.preset = preset.id
    row.presetWord = preset.word
    row.word = preset.word
  }
  return row
}
const axes = ref<AxisRow[]>([])
/** The answer about the preset axes is in (or failed). Until then no row can
    be added and no run started: a row typed before it would be replaced, and
    a run started before it would get rows mid-run that it does not carry. */
const axesLoaded = ref(false)

/** The axes the page opens with, as the server names them in the page's
    language (GET /api/text/live/axes): their words are what reaches the
    model, so they are the server's, not labels of the page. */
async function fetchPresetAxes() {
  try {
    const resp = await fetch(
      `${apiBase()}/api/text/live/axes?language=${encodeURIComponent(locale.value)}`,
      { credentials: 'include' },
    )
    if (!resp.ok) throw new Error(`HTTP ${resp.status}`)
    const data = await resp.json() as { axes?: { id: string; word: string }[] }
    axes.value = (data.axes ?? []).map(p => newAxis(p))
  } catch (e) {
    axes.value = [newAxis()]
    prepErr.value = e instanceof Error ? e.message : String(e)
  } finally {
    axesLoaded.value = true
  }
}

function addAxis() {
  if (axes.value.length < MAX_AXES) axes.value.push(newAxis())
}
function removeAxis(id: string) {
  axes.value = axes.value.filter(a => a.id !== id)
}

const AXIS_MARKS: SliderMark[] = [
  { value: '0', pct: 0 },
  { value: '1', pct: 100 },
]

const temperature = ref(RANDOMNESS_START)

const tempo = ref(0)
const tempoText = computed(() =>
  tempo.value > 0 ? t('liveText.tempoValue', { v: tempo.value }) : t('liveText.tempoUnpaced'))
// The 0 carries no word: the label above says "Unpaced" while the handle
// stands there, and a word under the outermost notch breaks in a column.
const tempoMarks = computed<SliderMark[]>(() => [
  { value: 0, pct: 0 },
  { value: 10, pct: (10 / TEMPO_MAX) * 100 },
  { value: 25, pct: (25 / TEMPO_MAX) * 100 },
  { value: TEMPO_MAX, pct: 100 },
])

/** A row counts as an axis once it has a word; an empty row is not sent. */
function isAxis(a: AxisRow): boolean {
  return a.word.trim() !== ''
}
/** The preset a row still is: its word not changed since it was opened. */
function presetOf(a: AxisRow): string | undefined {
  return a.preset && a.word.trim() === a.presetWord ? a.preset : undefined
}

/* ---------------------------------------------------------------------------
   The run
   --------------------------------------------------------------------------- */
const errLine = ref<HTMLElement | null>(null)
/** The axes the run was started with: their words stay locked, the rows may not. */
const runAxes = ref<{ id: string; word: string }[]>([])
/** What the run standing on the page was started with: Help is told about THAT
    run, not about the form as it has been changed since. */
const runSetup = ref<{
  mode: LiveMode
  model: string
  prompt: string
  temperature: number
  tempo: number
  axes: { word: string; value: number }[]
} | null>(null)

/** A send that went through, as Help reads it. */
function describeMove(body: LiveControlPatch): string {
  const said: string[] = []
  if (body.temperature !== undefined) {
    said.push(`${t('compare.systemprompt.temperatureLabel')} ${body.temperature}`)
  }
  for (const [id, v] of Object.entries(body.strengths ?? {})) {
    const word = runAxes.value.find(a => a.id === id)?.word
    if (word) said.push(`${word} ${v}`)
  }
  if (body.tempo !== undefined) {
    said.push(`${t('liveText.tempoLabel')} ${body.tempo > 0 ? body.tempo : t('liveText.tempoUnpaced')}`)
  }
  return said.join(' · ')
}

const { prepErr, running, segments, runSeed, moves, start, stop: stopRun, queue } =
  useLiveTextRun(errLine, describeMove)

const canRun = computed(() =>
  !running.value
  && axesLoaded.value
  && !!activeModelId.value
  && !!prompt.value.trim()
)

async function startRun() {
  if (!canRun.value) return
  const sent = axes.value.filter(isAxis)
  const body = {
    model_id: activeModelId.value,
    mode: mode.value,
    prompt: prompt.value.trim(),
    axes: sent.map(a => {
      const preset = presetOf(a)
      return { id: a.id, word: a.word.trim(), ...(preset ? { preset } : {}) }
    }),
    controls: {
      temperature: temperature.value,
      strengths: Object.fromEntries(sent.map(a => [a.id, a.value])),
      tempo: tempo.value,
    },
    seed: -1,
    language: locale.value,
  }

  runAxes.value = sent.map(a => ({ id: a.id, word: a.word.trim() }))
  runSetup.value = {
    mode: mode.value,
    model: body.model_id,
    prompt: body.prompt,
    temperature: temperature.value,
    tempo: tempo.value,
    axes: sent.map(a => ({ word: a.word.trim(), value: a.value })),
  }
  await start(body)
}

function setTemperature(v: number) {
  temperature.value = v
  queue({ temperature: v })
}
function setTempo(v: number) {
  tempo.value = v
  queue({ tempo: v })
}
function setAxisValue(axis: AxisRow, v: number) {
  axis.value = v
  // An empty row is no axis of the run: nothing to move there.
  if (runAxes.value.some(a => a.id === axis.id)) queue({ strengths: { [axis.id]: v } })
}

/* ---------------------------------------------------------------------------
   What Help sees of this page
   --------------------------------------------------------------------------- */
const pageContextStore = usePageContextStore()

const pageContext = computed<PageContext>(() => {
  const run = runSetup.value
  return {
    activeViewType: 'live_text',
    pageDescription:
      'Ein lokales Sprachmodell schreibt einen Text weiter, und während es schreibt, werden '
      + 'seine Temperatur, das Tempo (Tokens je Sekunde) und eine oder mehrere Achsen (je ein '
      + 'Wort, Wert 0 bis 1) gespielt; voreingestellt sind Spannung und Emotion. Ein Schalter '
      + 'entscheidet, wohin der Wert einer Achse geht: als Steuerzeile in die Anweisung an das '
      + 'Modell, die beim nächsten Wort neu geschrieben wird, sobald sich ein Wert bewegt '
      + '(Prompt injection), oder als Richtung, die in einer Schicht des Modells bei jedem Token '
      + 'addiert wird (Vector manipulation); die Richtung liest der Server aus eigenen '
      + 'Kontrastpaaren, für ein frei getipptes Wort aus dem Wort selbst. Der Text erscheint '
      + 'Wort für Wort; jedes Token trägt die Werte, unter denen es geschrieben wurde. Nichts '
      + 'davon wird gespeichert.',
    // Nothing on this page is kept: no run id may carry a conversation about it
    // into the exports of some earlier page's run.
    ephemeral: true,
    pageContent: {
      inputText: run ? run.prompt : prompt.value,
      selectedConfig: run ? run.model : activeModelId.value,
      instrumentRuns: run && segments.value.length
        ? [
            {
              label: `${run.mode} · seed ${runSeed.value ?? '—'}`,
              text: segments.value.map(s => s.map(tok => tok.text).join('')).join(''),
            },
            {
              label: 'start values',
              text: [
                `temperature ${run.temperature}`,
                ...run.axes.map(a => `${a.word} ${a.value}`),
                `tempo ${run.tempo > 0 ? `${run.tempo} tokens/s` : 'unpaced'}`,
              ].join('\n'),
            },
            ...(moves.value.length
              ? [{
                  label: 'control moves',
                  text: moves.value.map(m => `+${(m.at / 1000).toFixed(1)}s ${m.text}`).join('\n'),
                }]
              : []),
          ]
        : [],
    },
  }
})

watch(pageContext, (ctx) => { pageContextStore.setPageContext(ctx) }, { immediate: true, deep: true })

onMounted(() => {
  void fetchPresets()
  void fetchPresetAxes()
})
onBeforeUnmount(() => {
  // The run's connection goes with the page (useLiveTextRun), and the server
  // ends the run with it.
  pageContextStore.clearContext(pageContext.value.activeViewType)
})

/** Whether the preparing column is folded away. Only the handle moves this;
    while a run goes the column stands open, and folds back when it ends. */
const folded = ref(false)
const columnFolded = computed(() => folded.value && !running.value)
</script>

<style scoped>
/* The page is reached at its own address, so it keeps the favourites strip's
   room free itself, as the instruments with an address of their own do
   (views/surrealizer.vue): 36 px toggle bar plus its 1 px border. */
.lt {
  padding-bottom: calc(var(--footer-collapsed-height, 36px) + 1px);
  box-sizing: border-box;
}
.lt-out { min-height: 0; }
/* The text takes the whole side, empty or not: it is where the run will be. */
.lt-out > * { flex: 1; }

.lt-axes { display: flex; flex-direction: column; gap: 10px; }
/* One axis: its word and its value; the mark that removes it sits in the
   corner (RemoveBadge, which places itself). */
.lt-axis {
  position: relative;
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 8px 10px;
  border-radius: 8px;
  background: var(--surface-1);
  border: 1px solid rgba(255, 255, 255, 0.08);
}
.lt-word { width: calc(100% - 28px); box-sizing: border-box; }
.lt-add { align-self: flex-start; }

@media (max-width: 640px) {
  .lt { height: auto; }
  .lab-stage { flex: 0 0 auto; }
  .lab-work { grid-template-columns: 1fr; row-gap: 16px; }
  /* No height to fill once the page scrolls; the text keeps a page's worth. */
  .lt-out { min-height: 60vh; }
}
</style>
