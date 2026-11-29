<!--
  Live text, Dahl's machine - a mode of the live text built after Roald Dahl's
  story "The Great Automatic Grammatizator" (1953).

  Before the run, as in the story, buttons are pressed in rows: the kind of
  novel, its theme, its style, the characters, the number of chapters, and
  whether a long obscure word goes in. The server builds the instruction from
  them (GET /api/text/live/dahl says what the machine offers; the buttons
  erotic, racy and racial problem of the story are left out). The lever starts
  the run, as does the triangle in the bar.

  While the model writes, seven stops are pulled out or pushed in (-1..1) and
  two pedals are trodden: the intensity of passion (its strength) and its
  percentage (the share of the sentences it acts in). Each stop and the passion
  are axes of the run whose words and pairs are the server's. The mode switch
  is the live text's: a control line in the instruction, or a direction added
  inside the model.

  Three dials: the chapter-counter counts the chapter lines of the text, the
  pace-indicator the words written per second, the passion-gauge where the
  model's state stands on the passion direction (the reading each token
  carries; 0 where the plain sides of its pairs stand, 1 where the passionate
  ones do).

  The text comes out on sheets of SHEET_WORDS words; a full sheet goes to the
  basket, where it can be taken up again. The name on the manuscript is the
  author line over the first sheet.

  A MIDI controller plays the stops and the pedals where the browser has Web
  MIDI: a control is bound by pressing "Learn" beside it and moving the
  controller; the bindings stay in this browser.

  The page is reached by its address (/live-text/dahl), like the live text.
-->
<template>
  <div class="lab-page lt ltd">
    <ShellRun
      :ready="canRun"
      :running="running"
      :title="t('liveText.start')"
      @run="startRun"
    />

    <div class="lab-main">
      <div class="lab-stage">
        <div class="lab-work" :class="{ folded: columnFolded }">
          <!-- LEFT: the preselection, and what stays in hand besides the
               console: temperature, tempo, MIDI, the stop. -->
          <section class="cmp-column lab-prep lab-col col-fold-host" :class="{ folded: columnFolded }">
            <ColumnFold v-model:folded="folded" :disabled="running" />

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

            <template v-if="surface">
              <template v-for="row in ROWS" :key="row">
                <div class="lab-pick-label">{{ t(`liveText.dahl.${row}Label`) }}</div>
                <ChipSelect
                  keys
                  :model-value="pressed[row]"
                  :options="rowOptions(row)"
                  :min-width="78"
                  :disabled="running"
                  @update:model-value="pressed[row] = $event as string"
                />
              </template>

              <div class="lab-pick-label">{{ t('liveText.dahl.charactersLabel') }}</div>
              <div class="ltd-counts">
                <label v-for="kind in surface.characters" :key="kind" class="ltd-count">
                  <span>{{ t(`liveText.dahl.characters.${kind}`) }}</span>
                  <input
                    type="number"
                    class="setting-input"
                    min="0"
                    :max="surface.max_characters"
                    step="1"
                    :value="characters[kind] ?? 0"
                    :disabled="running"
                    @change="setCount(kind, ($event.target as HTMLInputElement))"
                  />
                </label>
              </div>

              <label class="lab-pick-label has-value">
                {{ t('liveText.dahl.chaptersLabel') }}
                <b>{{ chapters }}</b>
              </label>
              <MarkedSlider
                compact
                :model-value="chapters"
                :min="1"
                :max="surface.max_chapters"
                :step="1"
                :marks="chapterMarks"
                :disabled="running"
                :aria-label="t('liveText.dahl.chaptersLabel')"
                :value-text="String(chapters)"
                @update:model-value="chapters = $event"
              />

              <div class="lab-pick-label">{{ t('liveText.dahl.obscureLabel') }}</div>
              <ChipSelect
                keys
                clearable
                :model-value="obscure ? 'on' : ''"
                :options="[{ value: 'on', label: t('liveText.dahl.obscureOn') }]"
                :columns="3"
                :disabled="running"
                @update:model-value="obscure = $event === 'on'"
              />

              <div class="lab-pick-label">{{ t('liveText.dahl.authorLabel') }}</div>
              <input
                v-model="author"
                type="text"
                class="setting-input"
                :disabled="running"
                :placeholder="t('liveText.dahl.authorPlaceholder')"
                :aria-label="t('liveText.dahl.authorLabel')"
              />
            </template>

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

            <!-- MIDI: asked for only once the section is opened (the browser
                 asks for permission), or at once where bindings are kept. -->
            <details class="ltd-midi" :open="midiOpen" @toggle="onMidiToggle">
              <summary>{{ t('liveText.dahl.midiLabel') }}</summary>
              <p v-if="midiState === 'asking'" class="lab-prep-err quiet">…</p>
              <p v-else-if="midiState === 'none'" class="lab-prep-err quiet">
                {{ t('latentLab.crossmodal.synth.midiUnsupported') }}
              </p>
              <template v-else-if="midiState === 'ready'">
                <div class="cmp-pick-row cmp-pick-fluid">
                  <select
                    :value="midi.selectedInputId.value ?? ''"
                    :aria-label="t('latentLab.crossmodal.synth.midiInput')"
                    @change="midi.selectInput(($event.target as HTMLSelectElement).value || null)"
                  >
                    <option value="">{{ t('latentLab.crossmodal.synth.midiNone') }}</option>
                    <option v-for="inp in midi.inputs.value" :key="inp.id" :value="inp.id">
                      {{ inp.name }}
                    </option>
                  </select>
                </div>
                <div class="ltd-binds">
                  <div v-for="c in bindable" :key="c.id" class="ltd-bind">
                    <span class="ltd-bind-name">{{ c.label }}</span>
                    <span class="ltd-bind-cc">
                      {{ bindings[c.id] !== undefined ? t('liveText.dahl.midiCC', { n: bindings[c.id] }) : '—' }}
                    </span>
                    <button
                      class="mini-btn"
                      :class="{ learning: learning === c.id }"
                      :disabled="!midi.selectedInputId.value"
                      @click="learn(c.id)"
                    >
                      {{ learning === c.id ? t('liveText.dahl.midiMove') : t('liveText.dahl.midiLearn') }}
                    </button>
                    <button
                      v-if="bindings[c.id] !== undefined"
                      class="mini-btn"
                      @click="forget(c.id)"
                    >{{ t('liveText.dahl.midiForget') }}</button>
                  </div>
                </div>
              </template>
            </details>

            <button v-if="running" class="lab-stop" @click="stopRun">
              {{ t('liveText.stop') }}
            </button>
          </section>

          <!-- RIGHT: the console and the paper. -->
          <section class="ltd-machine">
            <div class="ltd-console">
              <div class="ltd-gauges">
                <RoundGauge
                  :value="chapterGauge"
                  :min="0"
                  :max="gaugeChapters"
                  :marks="[{ value: 0, label: '0' }, { value: gaugeChapters, label: String(gaugeChapters) }]"
                  :label="t('liveText.dahl.chapterCounter')"
                  :value-text="chapterGauge === null ? '' : `${chapterCount} / ${gaugeChapters}`"
                />
                <RoundGauge
                  :value="pace"
                  :min="0"
                  :max="PACE_MAX"
                  :marks="[{ value: 0, label: '0' }, { value: PACE_MAX / 2, label: String(PACE_MAX / 2) }, { value: PACE_MAX, label: String(PACE_MAX) }]"
                  :label="t('liveText.dahl.paceIndicator')"
                  :value-text="pace === null ? '' : t('liveText.dahl.paceValue', { v: pace.toFixed(1) })"
                />
                <RoundGauge
                  :value="passionReading"
                  :min="-0.5"
                  :max="1.5"
                  :marks="[{ value: 0, label: '0' }, { value: 1, label: '1' }]"
                  :label="t('liveText.dahl.passionGauge')"
                  :value-text="passionReading === null ? '' : passionReading.toFixed(2)"
                />
              </div>

              <div v-if="surface" class="ltd-stops" :aria-label="t('liveText.dahl.stopsLabel')" role="group">
                <DrawStop
                  v-for="stop in registerStops"
                  :key="stop.id"
                  :model-value="stopValues[stop.id] ?? 0"
                  :label="stop.word"
                  :value-text="signed(stopValues[stop.id] ?? 0)"
                  @update:model-value="setStop(stop.id, $event)"
                />
              </div>

              <div class="ltd-floor">
                <div class="ltd-lever-box">
                  <button
                    class="ltd-lever"
                    :class="{ pulled: running }"
                    :disabled="!running && !canRun"
                    :aria-pressed="running"
                    @click="running ? stopRun() : startRun()"
                  >
                    <span class="ltd-lever-arm" aria-hidden="true"><span class="ltd-lever-knob" /></span>
                    <span class="ltd-lever-base" aria-hidden="true" />
                    <span class="ltd-lever-word">{{ running ? t('liveText.stop') : t('liveText.start') }}</span>
                  </button>
                </div>
                <div class="ltd-pedals" role="group" :aria-label="t('liveText.dahl.passionLabel')">
                  <span class="ltd-pedals-head">{{ passionWord }}</span>
                  <div class="ltd-pedal-pair">
                    <DrawStop
                      pedal
                      :model-value="intensity"
                      :label="t('liveText.dahl.intensity')"
                      :value-text="intensity.toFixed(2)"
                      @update:model-value="setIntensity"
                    />
                    <DrawStop
                      pedal
                      :model-value="percentage"
                      :label="t('liveText.dahl.percentage')"
                      :value-text="`${Math.round(percentage * 100)} %`"
                      @update:model-value="setPercentage"
                    />
                  </div>
                </div>
              </div>
            </div>

            <div class="ltd-paper">
              <div class="ltd-slot" aria-hidden="true" />
              <div :key="shownSheet" class="ltd-sheet" :class="{ fed: viewed === null && running }">
                <p v-if="shownSheet === 0 && runAuthor" class="ltd-byline">
                  {{ t('liveText.dahl.byline', { name: runAuthor }) }}
                </p>
                <LiveTextField
                  :segments="sheetSegments"
                  :axes="runAxes"
                  :aria-label="t('liveText.dahl.sheetN', { n: shownSheet + 1 })"
                />
              </div>
              <div class="ltd-basket" role="group" :aria-label="t('liveText.dahl.basketLabel')">
                <span class="ltd-basket-head">{{ t('liveText.dahl.basketLabel') }}</span>
                <button
                  v-for="i in basket"
                  :key="i"
                  class="mini-btn ltd-basket-sheet"
                  :class="{ on: viewed === i }"
                  :aria-label="t('liveText.dahl.sheetN', { n: i + 1 })"
                  @click="viewed = i"
                >{{ i + 1 }}</button>
                <button v-if="viewed !== null" class="mini-btn" @click="viewed = null">
                  {{ t('liveText.dahl.currentSheet') }}
                </button>
              </div>
            </div>
          </section>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import ColumnFold from '@/components/ColumnFold.vue'
import ChipSelect, { type ChipOption } from '@/components/ChipSelect.vue'
import DrawStop from '@/components/DrawStop.vue'
import LiveTextField, { type LiveToken } from '@/components/LiveTextField.vue'
import MarkedSlider, { type SliderMark } from '@/components/MarkedSlider.vue'
import RandomnessAxis, { RANDOMNESS_START } from '@/components/RandomnessAxis.vue'
import RoundGauge from '@/components/RoundGauge.vue'
import ShellRun from '@/components/ShellRun.vue'
import { useLiveTextRun, type LiveControlPatch } from '@/composables/useLiveTextRun'
import { useTextModelChoice } from '@/composables/useTextModelChoice'
import { useWebMidi } from '@/composables/useWebMidi'
import type { PageContext } from '@/composables/usePageContext'
import { apiBase } from '@/services/labApi'
import { usePageContextStore } from '@/stores/pageContext'

type LiveMode = 'injection' | 'vector'
type Row = 'primary' | 'theme' | 'style'

/** What the machine offers (GET /api/text/live/dahl), in the page's language. */
interface DahlSurface {
  stops: { id: string; word: string }[]
  rows: Record<Row, string[]>
  characters: string[]
  max_characters: number
  max_chapters: number
  chapter_word: string
}

const { t, locale } = useI18n()

const ROWS: Row[] = ['primary', 'theme', 'style']
/** The stop the two pedals play: its strength and its share. */
const PASSION = 'passion'
const TEMPO_MAX = 50
/** The pace-indicator's full scale, in words per second. */
const PACE_MAX = 20
/** The words the pace is counted over, back from now, in seconds. */
const PACE_WINDOW_S = 5
/** How many words a sheet holds before it goes to the basket. */
const SHEET_WORDS = 250
/** Where the MIDI bindings are kept, in this browser. */
const MIDI_STORE = 'liveTextDahl.midiBindings'

/* ---------------------------------------------------------------------------
   What prepares a run
   --------------------------------------------------------------------------- */
const { selectedPreset, activeModelId, presetsError, modelChoices, fetchPresets } = useTextModelChoice()

const mode = ref<LiveMode>('injection')
const modeOptions = computed<ChipOption[]>(() => [
  { value: 'injection', label: t('liveText.modeInjection') },
  { value: 'vector', label: t('liveText.modeVector') },
])

const surface = ref<DahlSurface | null>(null)
const pressed = reactive<Record<Row, string>>({ primary: '', theme: '', style: '' })
const characters = reactive<Record<string, number>>({})
const chapters = ref(1)
const obscure = ref(false)
const author = ref('')

function rowOptions(row: Row): ChipOption[] {
  return (surface.value?.rows[row] ?? []).map(id => ({
    value: id,
    label: t(`liveText.dahl.buttons.${id}`),
  }))
}

const chapterMarks = computed<SliderMark[]>(() => {
  const max = surface.value?.max_chapters ?? 15
  return [{ value: 1, pct: 0 }, { value: max, pct: 100 }]
})

function setCount(kind: string, el: HTMLInputElement) {
  const max = surface.value?.max_characters ?? 0
  const n = Math.round(Number(el.value))
  characters[kind] = Number.isFinite(n) ? Math.min(max, Math.max(0, n)) : 0
  el.value = String(characters[kind])
}

/** The stops on the console: every one but the passion, which has the pedals. */
const registerStops = computed(() => (surface.value?.stops ?? []).filter(s => s.id !== PASSION))
const passionWord = computed(() =>
  surface.value?.stops.find(s => s.id === PASSION)?.word ?? t('liveText.dahl.passionLabel'))
const stopValues = reactive<Record<string, number>>({})
const intensity = ref(0)
const percentage = ref(0)

/** The language the surface standing now was asked in; a run is written in it. */
const surfaceLang = ref('')
/** Counts the asks, so that an older answer arriving late is dropped. */
let surfaceAsk = 0

async function fetchSurface() {
  const lang = locale.value
  const mine = ++surfaceAsk
  try {
    const resp = await fetch(
      `${apiBase()}/api/text/live/dahl?language=${encodeURIComponent(lang)}`,
      { credentials: 'include' },
    )
    if (!resp.ok) throw new Error(`HTTP ${resp.status}`)
    const data = await resp.json() as DahlSurface
    if (mine !== surfaceAsk) return
    // A surface asked again in another language keeps what is set.
    for (const kind of data.characters) if (!(kind in characters)) characters[kind] = 0
    for (const s of data.stops) if (s.id !== PASSION && !(s.id in stopValues)) stopValues[s.id] = 0
    surface.value = data
    surfaceLang.value = lang
  } catch (e) {
    if (mine === surfaceAsk) prepErr.value = e instanceof Error ? e.message : String(e)
  }
}

const temperature = ref(RANDOMNESS_START)
const tempo = ref(0)
const tempoText = computed(() =>
  tempo.value > 0 ? t('liveText.tempoValue', { v: tempo.value }) : t('liveText.tempoUnpaced'))
const tempoMarks = computed<SliderMark[]>(() => [
  { value: 0, pct: 0 },
  { value: 10, pct: (10 / TEMPO_MAX) * 100 },
  { value: 25, pct: (25 / TEMPO_MAX) * 100 },
  { value: TEMPO_MAX, pct: 100 },
])

function signed(v: number): string {
  if (v === 0) return '0'
  return `${v > 0 ? '+' : '−'}${Math.abs(v).toFixed(2)}`
}

/* ---------------------------------------------------------------------------
   The run
   --------------------------------------------------------------------------- */
const errLine = ref<HTMLElement | null>(null)
/** The stops of the run, for the line under the text. */
const runAxes = ref<{ id: string; word: string }[]>([])
const runAuthor = ref('')
/** What the run standing on the page was started with, for Help. */
const runSetup = ref<{
  mode: LiveMode
  model: string
  preselection: string
  temperature: number
  tempo: number
} | null>(null)
/** The chapters asked for, and the line that begins one, of the run. */
const runChapters = ref(0)
let chapterLine: RegExp | null = null
/** A heading is a short line: "Chapter One", "**Chapter 2: The Storm**". A
    line of prose that happens to begin with the word runs longer. */
const CHAPTER_LINE_MAX_WORDS = 8

/** Whether a whole line of the text begins a chapter. The instruction asks
    for the word and a number in digits; the models also write the number
    out ("Chapter One") or in Roman numerals, so any one word after it counts
    on a line short enough to be a heading. */
function isChapterLine(line: string): boolean {
  if (!chapterLine || !chapterLine.test(line)) return false
  return line.trim().split(/\s+/).length <= CHAPTER_LINE_MAX_WORDS
}

function describeMove(body: LiveControlPatch): string {
  const said: string[] = []
  if (body.temperature !== undefined) {
    said.push(`${t('compare.systemprompt.temperatureLabel')} ${body.temperature}`)
  }
  for (const [id, v] of Object.entries(body.strengths ?? {})) {
    if (id === PASSION) said.push(`${t('liveText.dahl.intensity')} ${v}`)
    else {
      const word = runAxes.value.find(a => a.id === id)?.word
      if (word) said.push(`${word} ${v}`)
    }
  }
  if (body.shares?.[PASSION] !== undefined) {
    said.push(`${t('liveText.dahl.percentage')} ${body.shares[PASSION]}`)
  }
  if (body.tempo !== undefined) {
    said.push(`${t('liveText.tempoLabel')} ${body.tempo > 0 ? body.tempo : t('liveText.tempoUnpaced')}`)
  }
  return said.join(' · ')
}

const { prepErr, running, segments, runSeed, moves, start, stop: stopRun, queue } =
  useLiveTextRun(errLine, describeMove)

// The words of the stops and the chapter line come in the page's language. A
// switch while the machine writes waits for its end: the run's words, and the
// chapter line it is counted by, stay those it was started in.
watch(locale, () => { if (!running.value) void fetchSurface() })
watch(running, (now) => {
  if (!now && surfaceLang.value && surfaceLang.value !== locale.value) void fetchSurface()
})

const canRun = computed(() =>
  !running.value
  && !!surface.value
  && !!activeModelId.value
  && ROWS.every(row => !!pressed[row])
)

function escapeRe(s: string): string {
  return s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
}

async function startRun() {
  const machine = surface.value
  if (!canRun.value || !machine) return
  const stops = machine.stops
  const preselection = {
    primary: pressed.primary,
    theme: pressed.theme,
    style: pressed.style,
    characters: Object.fromEntries(machine.characters.map(k => [k, characters[k] ?? 0])),
    chapters: chapters.value,
    obscure_word: obscure.value,
  }
  const strengths: Record<string, number> = {}
  for (const s of stops) strengths[s.id] = s.id === PASSION ? intensity.value : (stopValues[s.id] ?? 0)
  const body = {
    model_id: activeModelId.value,
    mode: mode.value,
    preselection,
    axes: stops.map(s => ({ id: s.id, stop: s.id })),
    controls: {
      temperature: temperature.value,
      strengths,
      shares: { [PASSION]: percentage.value },
      tempo: tempo.value,
    },
    seed: -1,
    // The language of the words on the console, which the chapter line below
    // is built from; the page's own may have changed since they came.
    language: surfaceLang.value,
  }

  runAxes.value = stops.map(s => ({ id: s.id, word: s.word }))
  runAuthor.value = author.value.trim()
  runChapters.value = chapters.value
  chapterLine = new RegExp(`^[\\s#*_>]*${escapeRe(machine.chapter_word)}\\s+[\\p{L}\\p{N}]+`, 'iu')
  runSetup.value = {
    mode: mode.value,
    model: body.model_id,
    preselection: [
      ...ROWS.map(row => `${t(`liveText.dahl.${row}Label`)}: ${t(`liveText.dahl.buttons.${pressed[row]}`)}`),
      ...machine.characters.map(k => `${t(`liveText.dahl.characters.${k}`)}: ${characters[k] ?? 0}`),
      `${t('liveText.dahl.chaptersLabel')}: ${chapters.value}`,
      `${t('liveText.dahl.obscureLabel')}: ${obscure.value ? 'yes' : 'no'}`,
    ].join('\n'),
    temperature: temperature.value,
    tempo: tempo.value,
  }
  viewed.value = null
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
function setStop(id: string, v: number) {
  stopValues[id] = v
  queue({ strengths: { [id]: v } })
}
function setIntensity(v: number) {
  intensity.value = v
  queue({ strengths: { [PASSION]: v } })
}
function setPercentage(v: number) {
  percentage.value = v
  queue({ shares: { [PASSION]: v } })
}

/* ---------------------------------------------------------------------------
   The dials
   --------------------------------------------------------------------------- */
function endAt(seg: LiveToken[]): number | null {
  const at = seg[seg.length - 1]?.at
  return typeof at === 'number' ? at : null
}

/** Chapter lines, counted line by line as the text comes in. */
const chapterCount = ref(0)
let countedSegs = 0
let openLine = ''
function countChapters() {
  const segs = segments.value
  if (segs.length < countedSegs) {
    countedSegs = 0
    openLine = ''
    chapterCount.value = 0
  }
  for (; countedSegs < segs.length; countedSegs++) {
    openLine += (segs[countedSegs] ?? []).map(tok => tok.text).join('')
    const lines = openLine.split('\n')
    openLine = lines.pop() ?? ''
    for (const line of lines) if (isChapterLine(line)) chapterCount.value += 1
  }
}
const gaugeChapters = computed(() => runChapters.value || chapters.value)
const chapterGauge = computed<number | null>(() => (runSetup.value ? chapterCount.value : null))

/** Words per second over the last PACE_WINDOW_S, on the clock of the run
    (`at`), carried forward from the arrival of the latest word. */
const pace = ref<number | null>(null)
let paceAnchor: { at: number; ms: number } | null = null
let paceTimer: ReturnType<typeof setInterval> | null = null
function measurePace() {
  if (!running.value) { pace.value = null; return }
  const segs = segments.value
  if (!paceAnchor || !segs.length) { pace.value = 0; return }
  const now = paceAnchor.at + (performance.now() - paceAnchor.ms) / 1000
  let n = 0
  for (let i = segs.length - 1; i >= 0; i--) {
    const at = endAt(segs[i] ?? [])
    if (at === null) continue
    if (at < now - PACE_WINDOW_S) break
    n += 1
  }
  pace.value = n / Math.min(PACE_WINDOW_S, Math.max(now, 1))
}

watch(() => segments.value.length, (n, before) => {
  countChapters()
  if (n === 0 || n < before) {
    paceAnchor = null
  } else {
    const at = endAt(segments.value[n - 1] ?? [])
    if (at !== null) paceAnchor = { at, ms: performance.now() }
  }
  measurePace()
})

watch(running, (on) => {
  if (paceTimer !== null) { clearInterval(paceTimer); paceTimer = null }
  if (on) paceTimer = setInterval(measurePace, 500)
  measurePace()
})

/** The passion the model's state carried at the latest token that was read. */
const passionReading = computed<number | null>(() => {
  const segs = segments.value
  for (let i = segs.length - 1, k = 0; i >= 0 && k < 40; i--, k++) {
    const seg = segs[i] ?? []
    for (let j = seg.length - 1; j >= 0; j--) {
      const v = seg[j]?.reading?.[PASSION]
      if (typeof v === 'number') return v
    }
  }
  return null
})

/* ---------------------------------------------------------------------------
   The paper: sheets of SHEET_WORDS words, the full ones in the basket
   --------------------------------------------------------------------------- */
/** A sheet taken up from the basket; null is the sheet being written. */
const viewed = ref<number | null>(null)
const currentSheet = computed(() => Math.max(0, Math.ceil(segments.value.length / SHEET_WORDS) - 1))
const shownSheet = computed(() => viewed.value ?? currentSheet.value)
const sheetSegments = computed(() =>
  segments.value.slice(shownSheet.value * SHEET_WORDS, (shownSheet.value + 1) * SHEET_WORDS))
const basket = computed(() => Array.from({ length: currentSheet.value }, (_, i) => i))

/* ---------------------------------------------------------------------------
   MIDI: a binding per control, learned from the controller
   --------------------------------------------------------------------------- */
const midi = useWebMidi()
const midiOpen = ref(false)
const midiState = ref<'off' | 'asking' | 'ready' | 'none'>('off')
const bindings = reactive<Record<string, number>>({})
const learning = ref<string | null>(null)
let cancelLearn: (() => void) | null = null

const INTENSITY_ID = `${PASSION}:intensity`
const PERCENTAGE_ID = `${PASSION}:percentage`

const bindable = computed(() => [
  ...registerStops.value.map(s => ({ id: s.id, label: s.word })),
  { id: INTENSITY_ID, label: t('liveText.dahl.intensity') },
  { id: PERCENTAGE_ID, label: t('liveText.dahl.percentage') },
])

/** A controller's 0..127 on a control: a stop rests at 64, a pedal at 0. */
function applyMidi(id: string, value01: number) {
  const cc = Math.round(value01 * 127)
  if (id === INTENSITY_ID) setIntensity(Math.round(value01 * 100) / 100)
  else if (id === PERCENTAGE_ID) setPercentage(Math.round(value01 * 100) / 100)
  else if (id in stopValues) setStop(id, Math.round(Math.min(1, Math.max(-1, (cc - 64) / 63)) * 100) / 100)
}

function mapBinding(id: string, cc: number) {
  midi.mapCC(cc, (v) => applyMidi(id, v))
}

function saveBindings() {
  try { localStorage.setItem(MIDI_STORE, JSON.stringify(bindings)) } catch { /* kept for this visit only */ }
}

function loadBindings() {
  let kept: unknown = null
  try { kept = JSON.parse(localStorage.getItem(MIDI_STORE) ?? 'null') } catch { kept = null }
  if (!kept || typeof kept !== 'object') return
  for (const [id, cc] of Object.entries(kept as Record<string, unknown>)) {
    if (typeof cc === 'number' && Number.isInteger(cc) && cc >= 0 && cc < 128) {
      bindings[id] = cc
      mapBinding(id, cc)
    }
  }
}

async function askMidi() {
  if (midiState.value !== 'off') return
  midiState.value = 'asking'
  await midi.init()
  midiState.value = midi.isSupported.value ? 'ready' : 'none'
}

function onMidiToggle(e: Event) {
  midiOpen.value = (e.target as HTMLDetailsElement).open
  if (midiOpen.value) void askMidi()
}

function learn(id: string) {
  cancelLearn?.()
  cancelLearn = null
  if (learning.value === id) { learning.value = null; return }
  learning.value = id
  cancelLearn = midi.learnCC((cc) => {
    const before = bindings[id]
    delete bindings[id]
    // One controller, one control: whatever held this number lets it go.
    for (const [other, held] of Object.entries(bindings)) {
      if (held === cc) delete bindings[other]
    }
    if (before !== undefined && before !== cc) midi.unmapCC(before)
    bindings[id] = cc
    mapBinding(id, cc)
    saveBindings()
    learning.value = null
    cancelLearn = null
  })
}

function forget(id: string) {
  const cc = bindings[id]
  delete bindings[id]
  if (cc !== undefined && !Object.values(bindings).includes(cc)) midi.unmapCC(cc)
  if (learning.value === id) { cancelLearn?.(); cancelLearn = null; learning.value = null }
  saveBindings()
}

/* ---------------------------------------------------------------------------
   What Help sees of this page
   --------------------------------------------------------------------------- */
const pageContextStore = usePageContextStore()

const pageContext = computed<PageContext>(() => {
  const run = runSetup.value
  return {
    activeViewType: 'live_text_dahl',
    pageDescription:
      'Ein lokales Sprachmodell schreibt einen Roman, nachgebaut nach Roald Dahls Erzählung '
      + '„The Great Automatic Grammatizator“ (1953). Vor dem Lauf werden Knöpfe gedrückt: Art '
      + 'des Romans, Thema, Stil, die Zahl der Männer, Frauen und Kinder, die Zahl der Kapitel '
      + 'und ob ein langes, obskures Wort vorkommt; daraus baut der Server die Anweisung an das '
      + 'Modell. Die Knöpfe erotic, racy und racial problem aus Dahls Text fehlen. Während das '
      + 'Modell schreibt, werden sieben Register gezogen oder gedrückt (Spannung, Überraschung, '
      + 'Humor, Pathos, Geheimnis, Kraft, Tiefe; Wert −1 bis 1) und zwei Pedale getreten: die '
      + 'Intensität der Leidenschaft und ihr Prozentsatz, der Anteil der Sätze, in denen sie '
      + 'wirkt. Ein Schalter entscheidet, wohin ein Wert geht: als Steuerzeile in die Anweisung '
      + '(Prompt injection) oder als Richtung, die in einer Schicht des Modells addiert wird '
      + '(Vector manipulation). Drei Anzeigen: das Kapitelzählwerk zählt die Kapitelzeilen im '
      + 'Text, der Tempo-Zeiger die geschriebenen Wörter je Sekunde, der Leidenschafts-Zeiger, '
      + 'wo der Zustand des Modells auf der Richtung der Leidenschaft steht (0 bei den neutralen, '
      + '1 bei den leidenschaftlichen Sätzen ihrer Kontrastpaare). Nichts davon wird gespeichert.',
    ephemeral: true,
    pageContent: {
      inputText: run ? run.preselection : '',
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
  void fetchSurface()
  loadBindings()
  // Bindings kept from an earlier visit are meant to play at once.
  if (Object.keys(bindings).length) void askMidi()
})
onBeforeUnmount(() => {
  if (paceTimer !== null) { clearInterval(paceTimer); paceTimer = null }
  cancelLearn?.()
  pageContextStore.clearContext(pageContext.value.activeViewType)
})

/** Whether the preparing column is folded away; open while a run goes. */
const folded = ref(false)
const columnFolded = computed(() => folded.value && !running.value)
</script>

<style scoped>
/* Reached at its own address: the favourites strip's room is kept free, as on
   the live text (views/live_text.vue). */
.lt {
  padding-bottom: calc(var(--footer-collapsed-height, 36px) + 1px);
  box-sizing: border-box;
}

.ltd-counts {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 8px;
}
.ltd-count {
  display: flex;
  flex-direction: column;
  gap: 4px;
  font-size: 0.72rem;
  color: rgba(255, 255, 255, 0.7);
}

.ltd-midi summary {
  cursor: pointer;
  font-size: 0.8rem;
  color: rgba(255, 255, 255, 0.75);
}
.ltd-midi[open] { display: flex; flex-direction: column; gap: 8px; }
.ltd-binds { display: flex; flex-direction: column; gap: 4px; margin-top: 6px; }
.ltd-bind {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto auto auto;
  align-items: center;
  gap: 6px;
  font-size: 0.75rem;
  color: rgba(255, 255, 255, 0.75);
}
.ltd-bind-name { overflow-wrap: anywhere; }
.ltd-bind-cc { font-variant-numeric: tabular-nums; color: rgba(255, 255, 255, 0.55); }
.mini-btn.learning { color: white; border-color: rgba(255, 179, 0, 0.8); }

/* The machine: the console above, the paper below. */
.ltd-machine {
  display: flex;
  flex-direction: column;
  gap: 16px;
  min-height: 0;
  min-width: 0;
  overflow-y: auto;
}

.ltd-console {
  display: flex;
  flex-direction: column;
  gap: 16px;
  padding: 14px;
  border-radius: 12px;
  background: var(--surface-1);
  border: 1px solid var(--surface-3);
}

.ltd-gauges {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 150px));
  justify-content: center;
  gap: 16px;
}

.ltd-stops {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(58px, 1fr));
  gap: 8px;
  padding: 10px 8px;
  border-radius: 8px;
  background: var(--surface-2);
}

.ltd-floor {
  display: flex;
  align-items: flex-end;
  justify-content: center;
  gap: 32px;
  flex-wrap: wrap;
}

/* The lever: an arm turned about its base, up at rest, pulled down to the
   right while the machine writes. */
.ltd-lever {
  position: relative;
  width: 84px;
  height: 120px;
  padding: 0;
  border: none;
  background: transparent;
  color: rgba(255, 255, 255, 0.8);
  font-family: inherit;
  cursor: pointer;
}
.ltd-lever:disabled { cursor: not-allowed; opacity: 0.45; }
.ltd-lever:focus-visible { outline: 2px solid rgba(255, 255, 255, 0.6); outline-offset: 4px; }
.ltd-lever-arm {
  position: absolute;
  left: calc(50% - 3px);
  bottom: 34px;
  width: 6px;
  height: 64px;
  border-radius: 3px;
  background: rgba(255, 255, 255, 0.6);
  transform-origin: 50% 100%;
  transform: rotate(-35deg);
  transition: transform 0.3s ease;
}
.ltd-lever.pulled .ltd-lever-arm { transform: rotate(55deg); }
.ltd-lever-knob {
  position: absolute;
  top: -10px;
  left: -7px;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: rgba(255, 107, 107, 0.95);
}
.ltd-lever-base {
  position: absolute;
  left: calc(50% - 18px);
  bottom: 26px;
  width: 36px;
  height: 14px;
  border-radius: 7px 7px 3px 3px;
  background: var(--surface-4);
}
.ltd-lever-word {
  position: absolute;
  left: 0;
  right: 0;
  bottom: 0;
  font-size: 0.75rem;
  text-align: center;
}

.ltd-pedals {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  padding: 8px 12px;
  border-radius: 8px;
  background: var(--surface-2);
}
.ltd-pedals-head { font-size: 0.78rem; color: rgba(255, 255, 255, 0.85); }
.ltd-pedal-pair { display: flex; gap: 18px; --ds-height: 96px; }

/* The paper: a slot, the sheet coming out of it, the basket beside. */
.ltd-paper {
  display: flex;
  flex-direction: column;
  min-height: 0;
  flex: 1;
}
.ltd-slot {
  height: 10px;
  margin: 0 8%;
  border-radius: 5px;
  background: var(--bg-base);
  box-shadow: inset 0 2px 4px rgba(0, 0, 0, 0.8);
  border: 1px solid var(--surface-4);
}
.ltd-sheet {
  display: flex;
  flex-direction: column;
  min-height: 320px;
  margin: 0 10%;
  padding: 14px 16px;
  border-radius: 0 0 6px 6px;
  background: var(--surface-2);
  border: 1px solid var(--surface-4);
  border-top: none;
  box-shadow: 0 6px 14px rgba(0, 0, 0, 0.45);
}
.ltd-sheet > :last-child { flex: 1; }
.ltd-sheet.fed { animation: ltd-feed 0.6s ease-out; }
@keyframes ltd-feed {
  from { transform: translateY(-24px); opacity: 0; }
  to { transform: translateY(0); opacity: 1; }
}
.ltd-byline {
  margin: 0 0 10px;
  font-size: 0.85rem;
  font-style: italic;
  color: rgba(255, 255, 255, 0.75);
}

.ltd-basket {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  margin: 12px 10% 0;
  padding: 8px 10px;
  border-radius: 6px;
  border: 1px dashed var(--surface-4);
  min-height: 34px;
}
.ltd-basket-head { font-size: 0.75rem; color: rgba(255, 255, 255, 0.6); margin-right: 4px; }
.ltd-basket-sheet.on { color: white; border-color: rgba(255, 255, 255, 0.5); }

@media (max-width: 640px) {
  .lt { height: auto; }
  .lab-stage { flex: 0 0 auto; }
  .lab-work { grid-template-columns: 1fr; row-gap: 16px; }
  .ltd-sheet, .ltd-basket { margin-left: 0; margin-right: 0; }
}
</style>
