<!--
  Scene3dEditor - the 3D window of the flow (2026-12-16).

  What lies in the circle as a 3D card stands here on a floor, a picture and a
  video on a sheet (2026-12-20), and whoever opened the window goes on working
  on it: at the left the scene, worked on by
  hand with the tools of a 3D program; at the right the dialogue, in which a
  message changes one thing at a time. New objects come from a library in
  folders (components/Scene3dLibrary.vue); the history names author and licence
  of each. What it does not hold, the language model of the dialogue builds out
  of named parts (services/scene3d_parts.py, lib/scene3dSolids.ts).

  The favourites stand in the window as long as it is open (2026-12-17). A
  plate let go over the scene stands where it was let go; let go over the
  library it stays there for every scene of the table, for the hand and for the
  dialogue. A 3D object comes as it is, a picture or a film on a sheet
  (lib/scene3dFavorites.ts, lib/scene3dSheets.ts).

  A prompt can open it as well (2026-12-18): split into the single objects it
  names, which stand here as a list, are changed there, and are then brought in,
  from the library, newly built or generated one by one, each as soon as it is
  there (components/Scene3dWanted.vue, composables/useScene3dMaking.ts,
  services/scene3d_list.py).

  Blender on the server renders the scene as it is seen here, with the light set
  here, and writes it as a Blender file (2026-12-19, services/scene3dFiles.ts,
  devserver/my_app/services/scene3d_blender.py).

  It works a scene out of single things, step by step, and makes no picture of
  it: the platform's other ways to a result go through a model that generates
  the whole. The research leader's motive for it (2026-12-15) is to get past the
  fixation on that principle.

  One line holds what was said and what was changed, by a message (green) or by
  hand (amber), and every change in it can be taken back and done again
  (composables/useScene3dHistory.ts). What a change did is measured here and
  named by this window, never taken from what the model says it did.

  The scene is kept by itself (2026-12-18): on closing, the window hands it over
  as one 3D model, in which every thing has its place, its name, its parts and
  its origin, and the table holds it as a 3D card like any other, which opens it
  again. Blender, on the server, renders it as it is seen here with the light of
  a real sky, and gives it out as a file of its own (2026-12-19). What was said is not in it. Dialogues of learners are recorded with
  their consent alone, and there is none to ask here: the line lasts as long as
  the window is open. A view goes to the table as a picture card. The star keeps
  what is selected by itself, in the same way, among the favourites.
-->
<template>
  <OverlayFrame :model-value="true" size="full" @update:model-value="leave">
    <div ref="rootEl" class="s3d" @pointerdown.capture="endNudge">
      <div
        ref="stageEl"
        class="s3d-stage"
        :class="{ receiving: over === 'scene' }"
        @dragover="onDragOver"
        @dragleave="onDragLeave"
        @drop="onDrop"
      >
        <canvas ref="canvasEl" class="s3d-canvas"></canvas>
        <div v-show="selected.length" ref="tagEl" class="s3d-tag">{{ selectedName }}<b v-if="live">{{ live }}</b></div>

        <div class="s3d-over">
          <div class="s3d-tools" role="toolbar" :aria-label="t('x2xFlow.scene3d.tools')">
            <template v-for="(group, g) in toolbar" :key="g">
              <span v-if="g" class="s3d-rule" aria-hidden="true"></span>
              <Scene3dTool
                v-for="one in group"
                :key="one.name"
                :tool="one"
                :card="card"
                :off="opening"
                @dragover="one.name === 'add' && onLibraryButton($event)"
              />
            </template>
          </div>

          <section v-if="panel" ref="panelEl" class="s3d-panel" :class="{ receiving: over === 'library' }" :aria-label="t(`x2xFlow.scene3d.${panel}`)">
            <h2>{{ t(`x2xFlow.scene3d.${panel}`) }}</h2>
            <Scene3dWanted
              v-if="panel === 'wanted'"
              :entries="wanted.entries.value"
              :is-open="isOpen"
              :makers="makers"
              :own="ownShelf"
              :things="brought"
              :making="making"
              :stopping="halting"
              :busy="opening"
              @make="fulfil"
              @cancel="stopMaking"
              @strike="wanted.strike"
              @add="wanted.addOne"
              @pick="pickMade"
            />
            <Scene3dList v-else-if="panel === 'objects'" :things="inScene" :selected="selectedIds" @pick="pick" @hide="hide" />
            <template v-else-if="panel === 'measures'">
              <Scene3dMeasures v-if="pose && selected[0]" :key="selected[0].id" :name="selected[0].title" :pose="pose" @rename="rename" @set="setPose" />
              <label class="s3d-check">
                <input type="checkbox" :checked="steps" @change="switchSteps" />
                {{ t('x2xFlow.scene3d.steps') }}
              </label>
              <label class="s3d-check">
                <input type="checkbox" :checked="ownAxes" @change="switchAxes" />
                {{ t('x2xFlow.scene3d.ownAxes') }}
              </label>
            </template>
            <Scene3dLibrary
              v-else-if="panel === 'library'"
              v-model:open="openFolders"
              :own="ownShelf"
              :things="brought"
              :fetching="fetching"
              @take="takeIn($event)"
              @unshelve="(id) => shelve(library.filter((own) => own.id !== id))"
            />
            <div v-else-if="panel === 'light'" class="s3d-light">
              <label>
                {{ t('x2xFlow.scene3d.lightDirection') }}
                <input v-model.number="light.direction" type="range" min="-180" max="180" @input="onLight" @change="onLightSet" />
              </label>
              <label>
                {{ t('x2xFlow.scene3d.lightHeight') }}
                <input v-model.number="light.height" type="range" min="0" max="90" @input="onLight" @change="onLightSet" />
              </label>
              <label>
                {{ t('x2xFlow.scene3d.lightCloud') }}
                <input v-model.number="light.cloud" type="range" min="0" max="100" @input="onLight" @change="onLightSet" />
              </label>
            </div>
            <Scene3dCamera
              v-else-if="panel === 'camera'"
              :lens="lens"
              :travel="travel"
              :busy="sending ? 'send' : filming === null ? (playing ? 'play' : null) : 'film'"
              :written="filming ?? 0"
              @lens="onLens"
              @add="addStop"
              @go="goToStop"
              @remove="removeStop"
              @seconds="onSeconds"
              @seconds-set="onSecondsSet"
              @play="play"
              @film="filmTravel"
              @stop="stopTravel"
            />
            <dl v-else class="s3d-keys">
              <template v-for="one in KEYS" :key="one.label">
                <dt>{{ t(one.label) }}</dt>
                <dd>{{ one.how ? t(one.how) : '' }}<kbd v-for="key in one.keys" :key="key">{{ key }}</kbd></dd>
              </template>
            </dl>
          </section>
        </div>

        <div v-if="opening || dropping || keeping || starring || filing" class="s3d-opening wait-ring" role="status" :aria-label="t('mediaInput.loading')"></div>

        <div class="s3d-cards" :class="{ beside: panel }">
          <button
            v-for="card in cards"
            :key="card.id"
            type="button"
            class="s3d-card"
            :class="{ busy: card.busy }"
            :disabled="card.busy"
            :title="t('mediaOutput.fullscreen')"
            :aria-label="t('mediaOutput.fullscreen')"
            @click="large = card.src"
          >
            <i></i>
            <img :src="card.src" alt="" />
            <AiSign v-if="!card.busy" :src="card.src" />
            <span v-if="card.busy" class="s3d-waits wait-ring" role="status" :aria-label="t('mediaInput.loading')"></span>
          </button>
        </div>
        <MediaFullscreen :src="large" @close="large = null" />

        <div class="s3d-tools s3d-view" role="toolbar" :aria-label="t('x2xFlow.scene3d.view')">
          <div v-if="viewsOpen" class="s3d-views">
            <button v-for="side in SIDES" :key="side.from" type="button" :title="side.key ? `${t(side.label)} (${side.key})` : t(side.label)" @click="lookFrom(side.from)">{{ t(side.label) }}</button>
          </div>
          <Scene3dTool v-for="one in viewbar" :key="one.name" :tool="one" :card="card" :off="opening" />
        </div>
        <InfoCard :open="!!card.shown.value" :x="cardAt" :y="card.y.value" :above="card.above.value" :width="CARD">
          <div v-if="card.shown.value" class="s3d-hint">
            <b>{{ t(card.shown.value.label) }}</b><kbd v-if="card.shown.value.key">{{ card.shown.value.key }}</kbd>
            <p v-if="aboutOf(card.shown.value)">{{ aboutOf(card.shown.value) }}</p>
          </div>
        </InfoCard>
      </div>

      <div ref="barEl" class="s3d-bar"></div>

      <aside class="s3d-side">
        <ChatColumn class="s3d-talk" plain :messages="shownLines" :loading="!!pending">
          <template #entry="{ message, index }">
            <div class="s3d-change" :class="{ hand: changeAt(index)?.by === 'hand', faded: message.faded }">
              <p><b>{{ changeAt(index)?.what }}</b> {{ message.content }}</p>
              <button
                type="button"
                :title="t(message.faded ? 'x2xFlow.scene3d.redo' : 'x2xFlow.scene3d.undo')"
                :aria-label="t(message.faded ? 'x2xFlow.scene3d.redo' : 'x2xFlow.scene3d.undo')"
                @click="turnTo(index)"
              ><svg viewBox="0 -960 960 960" aria-hidden="true"><path :d="message.faded ? DRAWING.redo : DRAWING.undo" /></svg></button>
            </div>
          </template>
        </ChatColumn>

        <p v-if="failure" class="s3d-failure" role="alert">{{ failure }}</p>

        <div class="s3d-field">
          <div v-if="selected.length" class="s3d-about">
            <span :title="origins">{{ selectedName }}</span>
            <button type="button" :title="t('x2xFlow.scene3d.deselect')" :aria-label="t('x2xFlow.scene3d.deselect')" @click="deselect">×</button>
          </div>
          <!-- Enter sends, Shift and Enter begin a new line, as in the other
               dialogues of the platform. -->
          <div class="s3d-line" @keydown.enter.exact.capture="onEnter">
            <MediaInputBox
              class="s3d-input"
              chrome="bare"
              :rows="2"
              :value="draft"
              :placeholder="t('x2xFlow.scene3d.messagePlaceholder')"
              :show-actions="false"
              @update:value="draft = $event"
            />
            <FlowRunButton
              :ready="canSend"
              :running="!!pending"
              cancellable
              :stopping="stopping"
              :title="t('x2xFlow.scene3d.send')"
              @click="send"
              @cancel="cancel"
            />
          </div>
        </div>
        <p class="s3d-model">
          <template v-if="model">
            <span><ModelName v-if="modelId" :model-key="modelId" :label="model.name" /><template v-else>{{ model.name }}</template><template v-if="model.place"> · {{ model.place }}</template></span>
          </template>
          <template v-else-if="registerIn">{{ t('x2xFlow.scene3d.noModel', { role: t('settings.models.coding') }) }}</template>
        </p>
      </aside>
    </div>
  </OverlayFrame>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, shallowRef, watch } from 'vue'

import { useI18n } from 'vue-i18n'
import { useFavoritesStore } from '@/stores/favorites'
import ChatColumn, { type ChatLine } from '@/components/ChatColumn.vue'
import FlowRunButton from '@/components/FlowRunButton.vue'
import InfoCard from '@/components/InfoCard.vue'
import MediaFullscreen from '@/components/MediaFullscreen.vue'
import MediaInputBox from '@/components/MediaInputBox.vue'
import ModelName from '@/components/ModelName.vue'
import OverlayFrame from '@/components/OverlayFrame.vue'
import Scene3dCamera from '@/components/Scene3dCamera.vue'
import Scene3dLibrary, { THING_DT, type ShelfThing } from '@/components/Scene3dLibrary.vue'
import Scene3dList from '@/components/Scene3dList.vue'
import Scene3dMeasures from '@/components/Scene3dMeasures.vue'
import Scene3dTool, { type Tool3d } from '@/components/Scene3dTool.vue'
import Scene3dWanted from '@/components/Scene3dWanted.vue'
import { apiPost, generationErrorFor, refusalKeyOf, reportRefusal } from '@/composables/useLabRun'
import { useInfoCard } from '@/composables/useInfoCard'
import { FAVORITE_DT } from '@/composables/useMaterialIntake'
import { configuredModel, registerLoaded, useModelRegister } from '@/composables/useModelRegister'
import { useRunCancel } from '@/composables/useRunCancel'
import { useScene3dHistory, type ChangeLine } from '@/composables/useScene3dHistory'
import {
  createScene3dStage, PieceGone,
  type Act, type KeptStage, type KeptThing, type Light, type NewThing, type PartPlan, type Piece, type Pose,
  type SceneAbout, type Scene3dStage, type Spot, type StageState, type Tool,
} from '@/composables/useScene3dStage'
import { LENS, type From } from '@/composables/useScene3dView'
import { NoFilm } from '@/lib/scene3dFilm'
import { SECONDS, type Travel } from '@/lib/scene3dPath'
import { useScene3dMaking } from '@/composables/useScene3dMaking'
import { BUILT, GENERATED, useScene3dWanted, type Entry as Wanted, type KeptEntry, type ListedObject } from '@/composables/useScene3dWanted'
import AiSign from '@/components/AiSign.vue'
import { markBlob } from '@/composables/useMediaMarking'
import { downloadBlob, unmarkedName } from '@/lib/downloadMedia'
import { llmPlace } from '@/lib/modelPlace'
import { DRAWING, type DrawingName } from '@/lib/scene3dDrawings'
import { ownKindOf, ownThing, type OwnThing } from '@/lib/scene3dFavorites'
import type { Flat } from '@/lib/scene3dSheets'
import type { Side } from '@/lib/scene3dSpace'
import { isAbortError, RunAbortedError, serverSentence } from '@/services/directRun'
import { apiBase } from '@/services/labApi'
import { blendFile, type KeptFile, type SceneFilm, type SeenScene } from '@/services/scene3dFiles'

/** A card of the table: a 3D model, or a picture or a video (`flat`). */
export interface TableThing {
  src: string
  flat?: Flat
  /** The words it was made from. */
  prompt: string
  /** What made it, as the card names it. */
  madeBy: string
}

/** A scene as the table kept it until 2026-12-18. `from` names what was taken
 *  into it, the addresses of 3D cards and the ids of other scenes. Such a scene
 *  opens once more and leaves as a model, as every scene does now. */
export interface KeptScene extends KeptStage {
  id: string
  from: string[]
}

/** The scene as the window leaves it. `replaces` names the card it was opened
 *  from, by its address or, for a scene kept before, by its id. */
export interface KeptModel extends KeptFile {
  replaces: { src?: string; scene?: string }
}

const props = defineProps<{
  things: TableThing[]
  /** Scenes kept before 2026-12-18. The first is worked on, what another
   *  holds comes into it. */
  scenes: KeptScene[]
  /** The objects a prompt was split into, which are to be put together here. */
  wanted?: { objects: ListedObject[]; text: string }
  /** A list none of whose objects had come into a scene when the window closed.
   *  The table keeps it, and gets it back here (`update:list`). */
  list: KeptEntry[]
  /** The model that generates a single 3D object out of words, by its name, and
   *  the way to it: the address of the object. Null where it is not there. */
  generator: { model: string; make: (words: string, signal: AbortSignal) => Promise<string> } | null
  /** What was drawn into the library out of the favourites. The table keeps it. */
  ownThings: OwnThing[]
  /** What the surface calls a config. */
  nameOfConfig: (id: string) => string
  /** Lays the view on the table. False where it was not taken in. */
  takePicture: (file: File) => Promise<boolean>
  /** Has the scene rendered and lays that picture on the table: its address, or
   *  an empty one where it was refused. Throws where none came about, and an
   *  `AbortError` where `signal` stopped it. */
  renderPicture: (scene: SeenScene, signal: AbortSignal) => Promise<string>
  /** Lays the scene on the table as a 3D card. Throws where it did not arrive. */
  keepModel: (kept: KeptModel) => Promise<void>
  /** Puts single things into the favourites. Throws where they did not arrive. */
  keepObject: (kept: KeptFile) => Promise<void>
  /** Lays the camera travelling through the scene on the table as a video
   *  card. Throws where it did not arrive, a refusal as the window reads one,
   *  and an `AbortError` where `signal` stopped it. */
  takeFilm: (film: SceneFilm, signal: AbortSignal) => Promise<void>
}>()
const emit = defineEmits<{
  close: []
  shelve: [things: OwnThing[]]
  'update:list': [list: KeptEntry[]]
}>()

const { t, te, locale } = useI18n()
useModelRegister()

// ── The stage ───────────────────────────────────────────────────────────────

const rootEl = ref<HTMLElement | null>(null)
const stageEl = ref<HTMLElement | null>(null)
const canvasEl = ref<HTMLCanvasElement | null>(null)
const tagEl = ref<HTMLElement | null>(null)
let stage: Scene3dStage | null = null
let gone = false

const selected = shallowRef<Piece[]>([])
const tool = ref<Tool>('translate')
const opening = ref(true)
const failure = ref('')
/** Counts up with every change of the scene: what is read from the stage is
 *  read again. */
const seen = ref(0)

const nameOf = (p: Piece) => (p.thing ? `${p.thing.title} › ${p.title}` : p.title)
const namesOf = (some: Piece[]) => some.length > 2
  ? t('x2xFlow.scene3d.count', { n: some.length })
  : some.map(nameOf).join(', ')

const inScene = computed(() => { void seen.value; return stage?.list() ?? [] })
const selectedIds = computed(() => selected.value.map((p) => p.id))
const selectedName = computed(() => { void seen.value; return namesOf(selected.value) })
/** Where the selected pieces come from: the object and what was built onto it. */
const origins = computed(() => {
  void seen.value
  const all = selected.value.flatMap((p) => [p.origin, ...p.parts.filter((part) => part.object.visible).map((part) => part.origin)])
  return [...new Set(all)].filter(Boolean).join('\n')
})

function pickTool(next: Tool) {
  tool.value = next
  stage?.setTool(next)
  if (shifting.value) switchShifting()
}

/** Whether a drag shifts the view. */
const shifting = ref(false)
function switchShifting() {
  shifting.value = !shifting.value
  stage?.setShifting(shifting.value)
}

function deselect() {
  stage?.select([])
}

/** The titles in use are told apart by a number. */
function titled(wanted: string): string {
  const used = new Set(allTitles)
  let title = wanted
  for (let n = 2; used.has(title); n++) title = `${wanted} ${n}`
  allTitles.push(title)
  return title
}
const allTitles: string[] = []
function named(some: Piece[]): Piece[] {
  some.forEach((piece) => { piece.title = titled(piece.title) })
  return some
}

/** A card is called by the words it was made from, its first ones. Counted in
 *  characters: cut by `slice`, an emoji can be left in half, and half of one is
 *  no text the server can read. */
function shortOf(prompt: string, unnamed = t('x2xFlow.scene3d.unnamed')): string {
  const words = [...prompt.replace(/\s+/g, ' ').trim()]
  if (!words.length) return unnamed
  if (words.length <= 36) return words.join('')
  return `${words.slice(0, 36).join('').replace(/\s+\S*$/, '')} …`
}

/** The same for a picture or a video, which without words is called by its kind. */
const cardName = (prompt: string, flat?: Flat) => shortOf(prompt, flat && t(`x2xFlow.scene3d.flat.${flat}`))

const causeOf = (e: unknown) => serverSentence(e) || (e instanceof Error && e.message) || String(e)

interface LibraryThing {
  id: string
  folder: string
  url: string
  thumb: string
  source: string
  license: string
  /** Empty where the platform drew it, or where its source names nobody. */
  authors: string[]
  /** What its author calls it, where that has to be said. */
  title: string | null
  /** Where it is found at its source. */
  page: string
  /** It was made lighter for the browser. */
  reduced: boolean
  /** The nodes that are parts, each with the word it is called by. */
  parts: [node: string, word: string][]
  long: number | null
  turn: number | null
  /** Set where it is no object and covers the floor. The smooth floor has a
   *  colour and no pictures. */
  ground: { tile?: number; loose?: boolean; colour: string } | null
}
const shelf = shallowRef<LibraryThing[]>([])
/** Whether Blender is on the server. */
const blender = ref(false)

async function loadLibrary() {
  const answer = await fetch(`${apiBase()}/api/flow/scene3d/library`, { credentials: 'include' })
  if (!answer.ok) throw new Error(`HTTP ${answer.status}`)
  const library = (await answer.json()) as { blender: boolean; things: LibraryThing[] }
  shelf.value = library.things
  blender.value = library.blender
}

/** A file let go over the window stays outside it: the browser would open it in
 *  place of the page, and the message field would check a picture nobody here
 *  takes. The page's own guard does not reach a window that hangs in `body`. */
function keepFilesOut(e: DragEvent) {
  if (!e.dataTransfer?.types.includes('Files')) return
  e.preventDefault()
  e.stopPropagation()
  e.dataTransfer.dropEffect = 'none'
}
/** The share of the picture under the open panel, from the side it stands on
 *  (below zero: the right one). Where it lies over most of it, there is no
 *  room beside it to show anything in. */
function covered(): number {
  const under = panelEl.value?.getBoundingClientRect()
  const all = stageEl.value?.getBoundingClientRect()
  if (!under || !all?.width) return 0
  const atLeft = under.left + under.right < all.left + all.right
  const share = (atLeft ? under.right - all.left : all.right - under.left) / all.width
  return share > 0.5 ? 0 : atLeft ? share : -share
}

const FILE_EVENTS = ['dragenter', 'dragover', 'drop'] as const

onMounted(async () => {
  FILE_EVENTS.forEach((name) => window.addEventListener(name, keepFilesOut, true))
  try {
    stage = createScene3dStage(stageEl.value!, canvasEl.value!, tagEl.value!, {
      selected: (pieces) => { selected.value = pieces },
      handling: (pieces, before) => { live.value = didOf(pieces[0]!, before); seen.value++ },
      handled: onHandled,
      changed: () => { seen.value++ },
      covered,
    })
  } catch (e) {
    // No WebGL on this device: the window has nothing to stand on.
    console.error('[SCENE3D] no stage:', e)
    opening.value = false
    failure.value = t('x2xFlow.scene3d.noStage')
    return
  }
  light.value = stage.light()
  lens.value = stage.lens()
  travel.value = stage.travel()
  favorites.galleryHost = { el: barEl.value!, takes: (kind) => !!ownKindOf(kind) }
  // Asked for again by the first change that needs it, which then says why not.
  loadLibrary().catch((e) => console.error('[SCENE3D] no library:', e))
  const [own, ...others] = props.scenes
  if (own) {
    await bringBack(own.things)
    if (gone) return
    stage.setLight(own.light)
    light.value = stage.light()
    stage.goBack(own.view)
  }
  /** What came in beside the scene worked on, card by card. */
  const joined: Piece[][] = []
  for (const other of others) {
    if (from.has(other.id)) continue
    joined.push(await bringBack(other.things))
    if (gone) return
    for (const what of [other.id, ...other.from]) from.add(what)
  }
  const inside = new Set(from)
  const fresh = props.things.filter(({ src }) => !inside.has(src))
  const opened = await Promise.allSettled(fresh.map((thing) => stage!.openCard({
    url: thing.src, ...(thing.flat ? { flat: thing.flat } : {}), title: cardName(thing.prompt, thing.flat), measureless: true,
    origin: [thing.madeBy, thing.prompt].filter(Boolean).join(' · '),
  })))
  if (gone) return
  // A scene the window left comes in first: the cards it was made of lie beside
  // it, and they are in it already.
  const sceneIn = (about?: SceneAbout) => !!about && !about.excerpt
  const isScene = (one: (typeof opened)[number]) => one.status === 'fulfilled' && sceneIn(one.value.about)
  const cards = fresh.map((thing, i) => ({ thing, one: opened[i]! }))
    .sort((a, b) => Number(isScene(b.one)) - Number(isScene(a.one)))
  for (const { thing, one } of cards) {
    if (one.status === 'rejected') {
      console.error('[SCENE3D] a card did not open:', one.reason)
      failure.value = t('x2xFlow.scene3d.cardFailed', { name: cardName(thing.prompt, thing.flat), cause: causeOf(one.reason) })
      continue
    }
    if (from.has(thing.src)) continue
    const { about, place } = one.value
    // The first is the one worked on: its things stand where they stood.
    const first = sceneIn(about) && !own && !worked
    if (first) await leftWith(about!)
    if (gone) return
    const pieces = named(place(first ? 'there' : null))
    if (first && about!.list) wanted.bring(about!.list, pieces.map((p) => p.id))
    from.add(thing.src)
    for (const what of about?.from ?? []) from.add(what)
    if (first) worked = thing.src
    else joined.push(pieces)
  }
  if (own) stage.show(joined.flat())
  else if (worked) stage.look()
  else stage.lineUp(joined)
  ours = !wanted.entries.value.length
  if (ours && !props.wanted) wanted.bring(props.list, [])
  listWas = JSON.stringify(listNow())
  if (props.wanted) wanted.add(props.wanted.objects, props.wanted.text)
  if (props.wanted && !props.wanted.objects.length) failure.value ||= t('x2xFlow.scene3d.namesNone')
  if (wanted.entries.value.some(isOpen)) panel.value = 'wanted'
  opening.value = false
  window.addEventListener('keydown', onKey, true)
})

onBeforeUnmount(() => {
  gone = true
  if (favorites.galleryHost?.el === barEl.value) favorites.galleryHost = null
  FILE_EVENTS.forEach((name) => window.removeEventListener(name, keepFilesOut, true))
  window.removeEventListener('keydown', onKey, true)
  clearTimeout(nudgeEnds)
  endTravel()
  stage?.dispose()
  stage = null
})

// ── The scene as it is kept ─────────────────────────────────────────────────

const from = new Set<string>(props.scenes[0]?.from)
/** The address of the scene the window left before and is working on again. */
let worked = ''
/** What did not open of a scene kept before. Its card is then not replaced: it
 *  is all that is left of it. */
const unopened: KeptThing[] = []
/** The card that leaving replaces: the scene that was worked on, where all of
 *  it opened. */
const replaces = (): KeptModel['replaces'] =>
  props.scenes[0] ? (unopened.length ? {} : { scene: props.scenes[0].id }) : worked ? { src: worked } : {}

/** The floor and the light a scene was left with. */
async function leftWith({ ground, light: was, camera }: SceneAbout) {
  if (was) {
    stage!.setLight(was)
    light.value = stage!.light()
  }
  if (camera) {
    stage!.setLens(camera.lens)
    lens.value = stage!.lens()
    if (camera.travel) stage!.setTravel(camera.travel)
    travel.value = stage!.travel()
  }
  if (!ground || ground === stage!.ground()) return
  try {
    const lay = await openGround(stage!, ground)
    if (!gone) lay()
  } catch (e) {
    if (!gone) failure.value = failureOf(e)
  }
}

async function bringBack(things: KeptThing[]): Promise<Piece[]> {
  const opened = await Promise.allSettled(things.map((thing) => stage!.bring(thing)))
  if (gone) return []
  const failed: { name: string; cause: unknown }[] = []
  const back = opened.flatMap((one, i) => {
    const thing = things[i]!
    try {
      if (one.status === 'rejected') throw one.reason
      const piece = one.value()
      piece.title = titled(piece.title)
      return [piece]
    } catch (cause) {
      console.error('[SCENE3D] a kept thing did not open:', cause)
      failed.push({ name: thing.title, cause })
      // A file that was deleted does not come back, and is named this once.
      const { status } = (cause as { response?: Response }).response ?? {}
      if (status !== 404 && status !== 410) unopened.push(thing)
      return []
    }
  })
  if (failed.length) {
    failure.value = t('x2xFlow.scene3d.cardFailed', {
      name: failed.map(({ name }) => name).join(', '), cause: causeOf(failed[0]!.cause),
    })
  }
  return back
}


// ── What was said and changed ───────────────────────────────────────────────

const history = useScene3dHistory<StageState>()
const { lines, at } = history
const changeAt = (index: number) => {
  const line = lines.value[index]
  return line?.role === 'entry' ? (line as ChangeLine<StageState>) : null
}

const pending = ref<{ text: string; about: string } | null>(null)
const shownLines = computed<ChatLine[]>(() => {
  const shown: ChatLine[] = lines.value.map((line, i) => ({
    id: line.id,
    role: line.role,
    content: line.role === 'entry' ? line.did : line.content,
    about: line.role === 'entry' ? undefined : line.about,
    faded: i >= at.value,
  }))
  if (pending.value) {
    shown.push({ id: 0, role: 'user', content: pending.value.text, about: pending.value.about || undefined })
  }
  return shown
})

function turnTo(index: number) {
  endHandwork()
  const state = history.turnTo(index)
  if (!state || !stage) return
  stage.restore(state)
  light.value = stage.light()
  travel.value = stage.travel()
}

/** The place in the line of the change that comes next, back or forth; -1 where
 *  there is none. */
const lastDone = computed(() => lines.value.slice(0, at.value).reduce((last, line, i) => (line.role === 'entry' ? i : last), -1))
const nextUndone = computed(() => lines.value.findIndex((line, i) => i >= at.value && line.role === 'entry'))
function step(back: boolean) {
  // What a hand is in the middle of counts as its last change.
  endHandwork()
  const index = back ? lastDone.value : nextUndone.value
  if (index >= 0) turnTo(index)
}

/* What a change did, in words, from what was measured. */

const number = (n: number, digits = 0) =>
  new Intl.NumberFormat(locale.value, { maximumFractionDigits: digits }).format(n)
const length = (metres: number) => metres < 1
  ? t('x2xFlow.scene3d.cm', { n: number(Math.max(metres * 100, 0.1), metres < 0.1 ? 1 : 0) })
  : t('x2xFlow.scene3d.m', { n: number(metres, 2) })
const percent = (share: number) => number(share * 100)

/** Empty where nothing happened that could be seen. */
function didOf(piece: Piece, before: StageState): string {
  if (!stage) return ''
  const { moved, turned, grown } = stage.measure(piece, before)
  const [w, h, d] = grown
  if (grown.some((g) => Math.abs(g - 1) > 0.005)) {
    if (Math.abs(w - h) < 0.005 && Math.abs(h - d) < 0.005) return t('x2xFlow.scene3d.did.sized', { n: percent(w) })
    return t('x2xFlow.scene3d.did.sizedEach', { w: percent(w), h: percent(h), d: percent(d) })
  }
  if (Math.abs(turned) > 0.5) return t('x2xFlow.scene3d.did.turned', { n: number(turned) })
  if (moved > 0.001) return t('x2xFlow.scene3d.did.moved', { far: length(moved) })
  return ''
}

const lightSaid = (l: Light) =>
  t('x2xFlow.scene3d.did.lit', { direction: number(l.direction), height: number(l.height), cloud: number(l.cloud ?? 0) })

/** A change made by hand, in the line. `did` empty: nothing happened. */
function byHand(what: string, did: string, before: StageState) {
  if (!did || !stage) return
  history.add({
    role: 'entry', by: 'hand', what, did: t('x2xFlow.scene3d.did.byHand', { did }), before, after: stage.capture(),
  })
}

/** What the hand is doing, at the piece it holds. */
const live = ref('')
function onHandled(pieces: Piece[], before: StageState) {
  live.value = ''
  byHand(namesOf(pieces), didOf(pieces[0]!, before), before)
}

// ── The tools ───────────────────────────────────────────────────────────────

type Panel = 'wanted' | 'objects' | 'measures' | 'library' | 'light' | 'camera' | 'controls'

const MAC = /Mac|iPhone|iPad/.test(navigator.platform)
const MOD = MAC ? '⌘' : 'Ctrl '
const SHIFT = MAC ? '⇧' : 'Shift '
const x = (name: string) => `x2xFlow.scene3d.${name}`

/** The card beside a button: what it is called, its key, and what it is for
 *  where the name alone does not say so. */
const card = useInfoCard<Tool3d>()
const CARD = 270
/** All of it stays in the window. */
const cardAt = computed(() =>
  Math.max(CARD / 2 + 12, Math.min(card.x.value, window.innerWidth - CARD / 2 - 12)))
function aboutOf({ label }: Tool3d): string {
  const key = x(`about.${label.split('.').at(-1)}`)
  return te(key) ? t(key) : ''
}

const panel = ref<Panel | null>(null)
const opens = (name: DrawingName, which: Panel, key?: string): Tool3d => ({
  name, label: x(which), key, on: () => panel.value === which,
  press: () => { panel.value = panel.value === which ? null : which },
})
const chooses = (next: Tool, label: string, key: string): Tool3d => ({
  name: next, label: x(label), key, on: () => tool.value === next, press: () => pickTool(next),
})
const nothing = () => !selected.value.length
const several = ref(false)
const viewsOpen = ref(false)
/** Whether things are kept out of one another. */
const solid = ref(true)
function switchSolid() {
  solid.value = !solid.value
  stage?.setSolid(solid.value)
}

const TOOLBAR: Tool3d[][] = [
  [opens('wanted', 'wanted'), opens('list', 'objects'), opens('add', 'library'), opens('measures', 'measures', 'N')],
  [
    chooses('translate', 'move', 'G'), chooses('rotate', 'turn', 'R'), chooses('scale', 'size', 'S'),
    { name: 'several', label: x('several'), key: `${SHIFT}+`, on: () => several.value, press: () => { several.value = !several.value; stage?.setSeveral(several.value) } },
    { name: 'solid', label: x('solid'), key: 'C', on: () => solid.value, press: switchSolid },
  ],
  [
    { name: 'undo', label: x('undo'), key: `${MOD}Z`, off: () => lastDone.value < 0, press: () => step(true) },
    { name: 'redo', label: x('redo'), key: `${SHIFT}${MOD}Z`, off: () => nextUndone.value < 0, press: () => step(false) },
  ],
  [
    { name: 'copy', label: x('duplicate'), key: `${SHIFT}D`, off: nothing, press: duplicate },
    { name: 'toFloor', label: x('toFloor'), key: 'B', off: nothing, press: toFloor },
    { name: 'star', label: 'gallery.favorite', on: () => starred.value, off: () => !starring.value && !chosen().length, press: star },
    { name: 'remove', label: x('remove'), key: MAC ? '⌫' : 'Del', off: nothing, press: remove },
  ],
  [opens('sun', 'light'), { name: 'camera', label: x('viewAsCard'), press: takeView }],
]
const empty = () => !inScene.value.some((thing) => !thing.hidden)
/** While Blender renders, the button that started it stops it. */
const blenderbar = computed<Tool3d[]>(() => [
  rendering.value
    ? { name: 'stop', label: 'common.stop', press: () => rendering.value?.abort() }
    : { name: 'picture', label: x('render'), off: empty, press: render },
  { name: 'save', label: x('blendFile'), off: () => filing.value || empty(), press: saveBlend },
])
const toolbar = computed(() => (blender.value ? [...TOOLBAR, blenderbar.value] : TOOLBAR))
const VIEWBAR: Tool3d[] = [
  { name: 'hand', label: x('keys.panView'), on: () => shifting.value, press: switchShifting },
  { name: 'less', label: x('zoomOut'), key: '−', press: () => stage?.zoom(1.35) },
  { name: 'add', label: x('zoomIn'), key: '+', press: () => stage?.zoom(1 / 1.35) },
  { name: 'all', label: x('showAll'), key: 'H', press: () => stage?.look() },
  { name: 'focus', label: x('showSelected'), key: 'F', off: nothing, press: () => stage?.look(undefined, selected.value) },
  { name: 'cube', label: x('views'), on: () => viewsOpen.value, press: () => { viewsOpen.value = !viewsOpen.value } },
  opens('videocam', 'camera'),
  opens('keys', 'controls', '?'),
]
const barred = (name: DrawingName, bar = VIEWBAR) => bar.find((one) => one.name === name)!.press
/** Whether films are in the scene, and whether they run. */
const films = computed(() => { void seen.value; return stage?.films() ?? { there: false, rolling: false } })
const viewbar = computed<Tool3d[]>(() => films.value.there ? [{
  name: films.value.rolling ? 'pause' : 'play', label: x(films.value.rolling ? 'pause' : 'play'), key: 'P', press: rollFilms,
}, ...VIEWBAR] : VIEWBAR)
function rollFilms() {
  if (films.value.there) stage?.roll(!films.value.rolling)
}
const SIDES: { from: From; label: string; key?: string }[] = [
  { from: 'front', label: x('from.front'), key: '1' },
  { from: 'back', label: x('from.back') },
  { from: 'left', label: x('from.left') },
  { from: 'right', label: x('from.right'), key: '3' },
  { from: 'top', label: x('from.top'), key: '7' },
]
function lookFrom(from: From) {
  viewsOpen.value = false
  stage?.look(from)
}

/** What the gestures and keys do, in the panel that says so. */
const KEYS: { label: string; how?: string; keys?: string[] }[] = [
  { label: x('keys.turnView'), how: x('keys.drag') },
  { label: x('keys.panView'), how: x('keys.dragRight') },
  { label: x('keys.zoom'), how: x('keys.wheel'), keys: ['+', '−'] },
  { label: x('keys.select'), how: x('keys.click') },
  { label: x('several'), how: x('keys.shiftClick') },
  { label: x('keys.selectAll'), keys: [`${MOD}A`] },
  { label: x('move'), keys: ['G', '← ↑ ↓ →', SHIFT + '←'] },
  { label: x('keys.upDown'), keys: ['Page ↑', 'Page ↓'] },
  { label: x('turn'), keys: ['R'] },
  { label: x('size'), keys: ['S'] },
  { label: x('solid'), keys: ['C'] },
  { label: x('undo'), keys: [`${MOD}Z`] },
  { label: x('redo'), keys: [`${SHIFT}${MOD}Z`] },
  { label: x('duplicate'), keys: [`${SHIFT}D`] },
  { label: x('toFloor'), keys: ['B'] },
  { label: x('remove'), keys: [MAC ? '⌫' : 'Del'] },
  { label: x('measures'), keys: ['N'] },
  { label: x('keys.films'), keys: ['P'] },
  { label: x('showAll'), keys: ['H'] },
  { label: x('showSelected'), keys: ['F'] },
  { label: x('from.front'), keys: ['1'] },
  { label: x('from.right'), keys: ['3'] },
  { label: x('from.top'), keys: ['7'] },
  { label: x('deselect'), keys: ['Esc'] },
]

const steps = ref(false)
function switchSteps(e: Event) {
  steps.value = (e.target as HTMLInputElement).checked
  stage?.setSteps(steps.value)
}
const ownAxes = ref(false)
function switchAxes(e: Event) {
  ownAxes.value = (e.target as HTMLInputElement).checked
  stage?.setOwnAxes(ownAxes.value)
}

function pick(id: string, more: boolean) {
  if (!stage) return
  const piece = stage.find(id)
  if (more || several.value) stage.toggle(piece)
  else stage.select([piece])
}

function hide(id: string, on: boolean) {
  stage?.setHidden(stage.find(id), on)
  touched = true
}

/** The numbers of the one selected piece. */
const pose = computed(() => {
  void seen.value
  return stage && panel.value === 'measures' && selected.value.length === 1 ? stage.pose(selected.value[0]!) : null
})

/** One change of the tools to what is selected, with its entry in the line. */
function handwork(does: (on: Scene3dStage, some: Piece[], before: StageState) => [what: string, did: string]) {
  if (!stage || !selected.value.length) return
  endHandwork()
  const before = stage.capture()
  const [what, did] = does(stage, selected.value, before)
  byHand(what, did, before)
}
function remove() {
  handwork((on, some) => {
    const what = namesOf(some)
    on.carryOut({ do: 'remove', id: some.map((p) => p.id) })
    return [what, t(x('did.removed'))]
  })
}
function duplicate() {
  handwork((on, some) => {
    const copies = some.map((piece) => on.duplicate(piece, titled(piece.title)))
    on.select(copies)
    on.show(copies)
    return [namesOf(copies), t(x('did.copied'), { of: namesOf(some) })]
  })
}
function toFloor() {
  handwork((on, some, before) => {
    on.toFloor(some)
    return [namesOf(some), some.map((piece) => didOf(piece, before)).find(Boolean) ?? '']
  })
}
function setPose(to: Partial<Pose>) {
  handwork((on, [piece], before) => {
    on.setPose(piece!, to)
    return [nameOf(piece!), didOf(piece!, before)]
  })
}
function rename(name: string) {
  handwork((on, [piece]) => {
    const was = nameOf(piece!)
    on.rename(piece!, titled(name))
    return [was, t(x('did.named'), { name: piece!.title })]
  })
}

/** The objects that are selected, or that a selected part belongs to, as far as
 *  they are to be seen. */
function chosen(): Piece[] {
  const unseen = new Set(inScene.value.filter((thing) => thing.hidden).map((thing) => thing.id))
  return [...new Set(selected.value.map((p) => p.thing ?? p))].filter((p) => !unseen.has(p.id))
}
/** The way into the favourites, while something is on it. */
const starring = shallowRef<Promise<void> | null>(null)
/** Whether what is selected lies there as it is now. */
const starred = ref(false)
watch([selected, seen], () => { starred.value = false })
/** What was made well is kept by itself: as a 3D result of its own, with its
 *  parts, its measures and its origin, under the star of the platform. */
function star() {
  if (starred.value) return
  starring.value ??= starNow().finally(() => { starring.value = null })
}
async function starNow() {
  if (!stage) return
  endHandwork()
  const some = chosen()
  const was = [selected.value, seen.value] as const
  failure.value = ''
  try {
    const still = await stage.picture(some)
    const made = await stage.model({ excerpt: true }, some)
    if (made) await props.keepObject({ ...made, still })
    starred.value = selected.value === was[0] && seen.value === was[1]
  } catch (e) {
    console.error('[SCENE3D] an object did not reach the favourites:', e)
    if (!reportRefusal(e)) failure.value = t(x('starFailed'), { name: namesOf(some), cause: causeOf(e) })
  }
}

type Enter = (at?: Spot | null) => Piece[]
/** What is being opened, by the ids of the library and one for each drop. */
const fetching = ref<string[]>([])
async function bringIn(id: string, from: 'added' | 'kept', open: (on: Scene3dStage) => Promise<Enter>, at?: Spot | null) {
  if (!stage || fetching.value.includes(id)) return
  fetching.value.push(id)
  failure.value = ''
  try {
    const enter = await open(stage)
    await stage?.released()
    if (gone || !stage) return
    endHandwork()
    const before = stage.capture()
    const some = enter(at)
    stage.select(some)
    stage.show(some)
    byHand(namesOf(some), t(x(`did.${from}`), { from: originsOf(some) }), before)
  } catch (e) {
    if (!gone) failure.value = failureOf(e)
  } finally {
    fetching.value = fetching.value.filter((one) => one !== id)
  }
}
const originsOf = (some: Piece[]) => [...new Set(some.map((p) => p.origin))].join(', ')
/** A thing of the library comes in, where it was let go or where there is room.
 *  A ground covers the floor wherever it is let go. */
function takeIn(what: string, at?: Spot | null) {
  if (isGround(what)) return coverWith(what)
  const own = library.value.find(({ id }) => id === what)
  return bringIn(at ? DROP + ++drops : what, 'added', (on) => (own ? openOwn(on, own) : openFromLibrary(on, what)), at)
}

// ── The ground ──────────────────────────────────────────────────────────────

const isGround = (id: string) => !!shelf.value.find((thing) => thing.id === id)?.ground
const asGround = (id: string) =>
  [t(x('did.laid')), creditOf(shelf.value.find((thing) => thing.id === id)!)].filter(Boolean).join(' · ')

/** A ground of the library, opened and not yet on the floor. */
async function openGround(on: Scene3dStage, id: string): Promise<() => void> {
  const name = t(x(`things.${id}`))
  const from = await ofLibrary(id)
  if (!from?.ground) throw new Unfulfilled(t('x2xFlow.scene3d.cardFailed', { name, cause: id }))
  const { tile = 1, loose = false, colour } = from.ground
  return on.openGround({ id, url: apiBase() + from.url, tile, loose, colour })
    .catch((e) => { throw notOpened(name, e) })
}

async function coverWith(id: string) {
  if (!stage || fetching.value.includes(id) || id === stage.ground()) return
  failure.value = ''
  fetching.value = [...fetching.value, id]
  try {
    const lay = await openGround(stage, id)
    await stage.released()
    if (gone) return
    endHandwork()
    const before = stage.capture()
    lay()
    byHand(t(x(`things.${id}`)), asGround(id), before)
  } catch (e) {
    if (!gone) failure.value = failureOf(e)
  } finally {
    fetching.value = fetching.value.filter((one) => one !== id)
  }
}

// ── Out of the favourites ───────────────────────────────────────────────────

const favorites = useFavoritesStore()
/** Where the bar of the favourites stands while the window is open. */
const barEl = ref<HTMLElement | null>(null)
const panelEl = ref<HTMLElement | null>(null)
const library = shallowRef(props.ownThings)
function shelve(things: OwnThing[]) {
  library.value = things
  emit('shelve', things)
}

/** What lies in the library, as the panel shows it. */
const openFolders = ref<string[]>([])
const ownShelf = computed<ShelfThing[]>(() => library.value.map((own) => ({
  id: own.id, name: nameOfOwn(own), hint: originOf(own), thumb: own.thumb, film: own.kind === 'video' ? own.src : undefined,
})))
const brought = computed<ShelfThing[]>(() => shelf.value.map((thing) => ({
  id: thing.id, name: t(`x2xFlow.scene3d.things.${thing.id}`), folder: thing.folder, hint: creditOf(thing), thumb: apiBase() + thing.thumb,
})))
/** Who made it, under which licence. Where that licence asks for more than the
 *  name, also its title, its address, and that it was changed. */
const creditOf = ({ source, title, authors, license, page, reduced }: LibraryThing) => [...new Set([
  source, title, authors.join(', '), license,
  ...(license === 'CC0' ? [] : [page.replace('https://', ''), reduced && t('x2xFlow.scene3d.reduced')]),
])].filter(Boolean).join(' · ')

const nameOfOwn = ({ prompt, kind }: OwnThing) => cardName(prompt, kind === '3d' ? undefined : kind)
function originOf({ madeBy, madeAt, prompt }: OwnThing): string {
  const when = new Date(madeAt)
  return [madeBy, Number.isNaN(when.getTime()) ? '' : dated(when), prompt].filter(Boolean).join(' · ')
}
const openOwn = (on: Scene3dStage, own: OwnThing) => openNamed(on, {
  url: own.src,
  ...(own.kind === '3d' ? {} : { flat: own.kind }),
  measureless: true,
  title: nameOfOwn(own),
  origin: originOf(own),
})

/** What a plate is held over. */
const over = ref<'scene' | 'library' | null>(null)
const DROP = 'drop '
let drops = 0
const dropping = computed(() => fetching.value.some((id) => id.startsWith(DROP)))

function targetOf(e: DragEvent): typeof over.value {
  const types = e.dataTransfer?.types ?? []
  if (!stage || opening.value || !(types.includes(FAVORITE_DT) || types.includes(THING_DT))) return null
  if (e.target === canvasEl.value) return 'scene'
  return types.includes(FAVORITE_DT) && panel.value === 'library' && (e.target as Element).closest('.s3d-panel') ? 'library' : null
}
/** The library opens under a plate held over its button. */
function onLibraryButton(e: DragEvent) {
  if (!opening.value && e.dataTransfer?.types.includes(FAVORITE_DT)) panel.value = 'library'
}
function onDragOver(e: DragEvent) {
  const to = targetOf(e)
  over.value = to
  stage?.mark(to === 'scene' ? stage.spotAt(e) : null)
  if (!to) return
  e.preventDefault()
  e.dataTransfer!.dropEffect = 'copy'
}
function onDragLeave(e: DragEvent) {
  if (stageEl.value?.contains(e.relatedTarget as Node | null)) return
  over.value = null
  stage?.mark(null)
}
async function onDrop(e: DragEvent) {
  const to = targetOf(e)
  if (!to || !stage) return
  e.preventDefault()
  over.value = null
  const what = e.dataTransfer!.getData(THING_DT)
  if (what) {
    await takeIn(what, stage.spotAt(e))
    stage?.mark(null)
    return
  }
  const { run_id: run, media_type: kind } = JSON.parse(e.dataTransfer!.getData(FAVORITE_DT)) as { run_id: string; media_type: string }
  const found = () => ownThing(run, kind, props.nameOfConfig).catch((e) => {
    throw refusalKeyOf(e) ? e : notOpened(t(`x2xFlow.scene3d.${ownKindOf(kind) === '3d' ? 'unnamed' : `flat.${ownKindOf(kind)}`}`), e)
  })
  if (to === 'scene') {
    // The place stays marked until it is taken.
    await bringIn(DROP + ++drops, 'kept', async (on) => openOwn(on, await found()), stage.spotAt(e))
    stage?.mark(null)
    return
  }
  failure.value = ''
  try {
    const own = await found()
    if (!gone) shelve([own, ...library.value.filter(({ id }) => id !== own.id)])
  } catch (wrong) {
    if (!gone) failure.value = failureOf(wrong)
  }
}

/* A row of presses on the arrows is one change, as a pull at a handle is. It
 * ends with a pause, or with the next thing the hand does. */
const NUDGE_PAUSE = 900
let nudgeEnds = 0
let nudged: { some: Piece[]; before: StageState } | null = null
function nudge(key: string, far: number) {
  if (!stage || !selected.value.length) return
  if (nudged && nudged.some !== selected.value) endNudge()
  nudged ??= { some: selected.value, before: stage.capture() }
  const { right, toward } = stage.viewer()
  // Along the axis of the room that comes nearest to the way the key points.
  const along = ([a, b]: [number, number], sign: number): [number, number, number] =>
    Math.abs(a) > Math.abs(b) ? [Math.sign(a) * sign * far, 0, 0] : [0, 0, Math.sign(b) * sign * far]
  const by = {
    ArrowRight: () => along(right, 1), ArrowLeft: () => along(right, -1),
    ArrowDown: () => along(toward, 1), ArrowUp: () => along(toward, -1),
    PageUp: (): [number, number, number] => [0, far, 0], PageDown: (): [number, number, number] => [0, -far, 0],
  }[key]!()
  stage.carryOut({ do: 'move', id: selected.value.map((p) => p.id), by })
  clearTimeout(nudgeEnds)
  nudgeEnds = window.setTimeout(endNudge, NUDGE_PAUSE)
}
function endNudge() {
  clearTimeout(nudgeEnds)
  if (!nudged) return
  const { some, before } = nudged
  nudged = null
  byHand(namesOf(some), didOf(some[0]!, before), before)
}

// ── The keys ────────────────────────────────────────────────────────────────

const NUDGES = ['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown', 'PageUp', 'PageDown']
/** With nothing selected the arrows shift the view, by a share of its height. */
const SLIDES: Record<string, [number, number]> = {
  ArrowLeft: [-0.08, 0], ArrowRight: [0.08, 0], ArrowUp: [0, 0.08], ArrowDown: [0, -0.08],
}

/** The keys of the tools, as 3D programs have them. They hold while nobody
 *  writes and nothing lies over the window. */
function onKey(e: KeyboardEvent) {
  if (!stage || opening.value || e.isComposing || e.altKey) return
  if (document.querySelectorAll('.modal-overlay, .mfs').length > 1) return
  const on = e.target as HTMLElement | null
  if (on?.closest?.('input, textarea, select, [contenteditable]')) {
    // Out of the field first; the next press is meant for the window.
    if (e.key === 'Escape') { on.blur(); taken() }
    return
  }
  if (on !== document.body && on !== document.documentElement && !rootEl.value?.contains(on)) return
  function taken() {
    e.preventDefault()
    e.stopPropagation()
  }
  const key = e.key.length === 1 ? e.key.toLowerCase() : e.key
  const run = (does: () => void) => { taken(); does() }

  if (key === 'Escape') {
    if (playing.value) return run(endTravel)
    if (stage.abandon()) { live.value = ''; return taken() }
    if (viewsOpen.value) return run(() => { viewsOpen.value = false })
    if (panel.value) return run(() => { panel.value = null })
    if (selected.value.length) return run(deselect)
    return
  }
  if (e.metaKey || e.ctrlKey) {
    if (key === 'z') run(() => step(!e.shiftKey))
    else if (key === 'y') run(() => step(false))
    else if (key === 'a') run(() => stage!.selectAll())
    else if (key === 'd') run(duplicate)
    return
  }
  if (NUDGES.includes(key)) {
    if (selected.value.length) run(() => nudge(key, e.shiftKey ? 0.1 : 0.01))
    else if (SLIDES[key]) run(() => stage!.slide(...SLIDES[key]!))
    return
  }
  if (e.repeat && key !== '+' && key !== '-') return
  const does: Record<string, () => void> = {
    g: () => pickTool('translate'), r: () => pickTool('rotate'), s: () => pickTool('scale'),
    Delete: remove, Backspace: remove, b: toFloor, n: barred('measures', TOOLBAR[0]), '?': barred('keys'),
    c: switchSolid, p: rollFilms, h: () => stage!.look(), f: () => stage!.look(undefined, selected.value),
    '+': barred('add'), '=': barred('add'), '-': barred('less'),
    1: () => lookFrom('front'), 3: () => lookFrom('right'), 7: () => lookFrom('top'),
    ...(e.shiftKey ? { d: duplicate } : {}),
  }
  if (does[key]) run(does[key]!)
}
// ── The light ───────────────────────────────────────────────────────────────

const light = ref<Light>({ direction: 0, height: 0, cloud: 0 })
let unlit: StageState | null = null

function onLight() {
  if (!stage) return
  unlit ??= stage.capture()
  stage.setLight(light.value)
}
/** One entry per pull at a slider, and not one per step of it. */
function onLightSet() {
  if (!stage || !unlit) return
  history.add({
    role: 'entry', by: 'hand', what: t('x2xFlow.scene3d.light'),
    did: t('x2xFlow.scene3d.did.byHand', { did: lightSaid(light.value) }),
    before: unlit, after: stage.capture(),
  })
  unlit = null
}

/** What a hand is in the middle of ends here, with an entry of its own, so that
 *  taking back one change never takes another with it. */
function endHandwork() {
  stage?.letGo()
  endNudge()
  onLightSet()
  onSecondsSet()
}

// ── The camera ──────────────────────────────────────────────────────────────

const lens = ref<number>(LENS.first)
const travel = ref<Travel>({ stops: [], seconds: SECONDS.first })
/** While the camera travels, in the window or into a video, and until that
 *  video has arrived on the table. */
const playing = shallowRef<AbortController | null>(null)
/** How much of the video is written, while one is. */
const filming = ref<number | null>(null)
/** Whether the video is on its way to the table. */
const sending = ref(false)

/** The focal length is the camera's, as where it stands is: no change in the
 *  line, and kept with the scene. */
function onLens(mm: number) {
  if (!stage) return
  stage.setLens(mm)
  lens.value = stage.lens()
  touched = true
}

/** A change of the views the camera travels through, in the line. */
function travelBy(did: string, next: (was: Travel) => Travel) {
  if (!stage) return
  endHandwork()
  const before = stage.capture()
  stage.setTravel(next(stage.travel()))
  travel.value = stage.travel()
  history.add({
    role: 'entry', by: 'hand', what: t(x('travel')), did: t(x('did.byHand'), { did }), before, after: stage.capture(),
  })
}
function addStop() {
  const stop = stage?.stopHere()
  if (!stop) return
  travelBy(t(x('did.stopAdded'), { n: travel.value.stops.length + 1, lens: number(stop.lens) }), (was) => ({ ...was, stops: [...was.stops, stop] }))
}
function goToStop(index: number) {
  const stop = travel.value.stops[index]
  if (stop) stage?.goTo(stop)
}
function removeStop(index: number) {
  travelBy(t(x('did.stopRemoved'), { n: index + 1 }), (was) => ({ ...was, stops: was.stops.filter((_, i) => i !== index) }))
}

let untimed: StageState | null = null
function onSeconds(seconds: number) {
  if (!stage) return
  untimed ??= stage.capture()
  stage.setTravel({ ...stage.travel(), seconds })
  travel.value = stage.travel()
}
/** One entry per pull at the slider, as for the light. */
function onSecondsSet() {
  if (!stage || !untimed) return
  history.add({
    role: 'entry', by: 'hand', what: t(x('travel')),
    did: t(x('did.byHand'), { did: t(x('did.timed'), { n: travel.value.seconds }) }),
    before: untimed, after: stage.capture(),
  })
  untimed = null
}

async function play() {
  if (!stage || playing.value) return
  endHandwork()
  const run = new AbortController()
  playing.value = run
  try {
    await stage.play(run.signal)
  } catch (e) {
    if (!run.signal.aborted) console.error('[SCENE3D] the camera did not travel:', e)
  } finally {
    playing.value = null
  }
}
function stopTravel() {
  playing.value?.abort()
}
/** The travel ends with the window and with Escape. A video that is written goes
 *  on to the table; only its own button stops it there. */
function endTravel() {
  if (!sending.value) stopTravel()
}

/** The travel as a video, on the table as a video card. A video the check
 *  refuses is said by the safety window. */
async function filmTravel() {
  if (!stage || playing.value) return
  endHandwork()
  failure.value = ''
  const run = new AbortController()
  playing.value = run
  filming.value = 0
  try {
    const { blob, ending } = await stage.film(run.signal, (share) => { filming.value = share })
    filming.value = null
    sending.value = true
    const names = inScene.value.filter((thing) => !thing.hidden).map((thing) => thing.title)
    await props.takeFilm({ video: blob, ending, names, own: stage.hasOwn() }, run.signal)
  } catch (e) {
    if (run.signal.aborted) return
    console.error('[SCENE3D] no video on the table:', e)
    if (e instanceof NoFilm) failure.value = t(x('filmNone'))
    else if (!reportRefusal(e)) failure.value = t(x('filmFailed'), { cause: causeOf(e) })
  } finally {
    playing.value = null
    filming.value = null
    sending.value = false
  }
}

// ── The dialogue ────────────────────────────────────────────────────────────

const draft = ref('')
const modelId = computed(() => configuredModel('coding'))
/** Only a register that has arrived can say that no model is set. */
const registerIn = ref(false)
registerLoaded().finally(() => { registerIn.value = true })
const model = computed(() => llmPlace(modelId.value, t))
const canSend = computed(() => !!draft.value.trim() && !!modelId.value && !opening.value && !pending.value)
const { stopping, begin, cancel, settle } = useRunCancel()

interface Where { on?: string; beside?: string; side?: Side; x?: number; z?: number }
type Change =
  | Act
  | { do: 'undo' }
  | { do: 'list' }
  | ({ do: 'add'; what: string } & Where)
  | ({ do: 'build'; name: string; parts: PartPlan[] } & Where)
type Entry = Omit<ChangeLine<StageState>, 'id'>

function onEnter(e: KeyboardEvent) {
  // The Enter that ends a composed syllable belongs to the keyboard.
  if (e.isComposing) return
  // On the trigger Enter is a press: it sends, or stops what is out.
  if ((e.target as HTMLElement).closest('button')) return
  e.preventDefault()
  e.stopPropagation()
  if (canSend.value) void send()
}

async function send() {
  const text = draft.value.trim()
  if (!text || !stage) return
  const about = selected.value.length ? selectedName.value : ''
  pending.value = { text, about }
  draft.value = ''
  failure.value = ''
  const signal = begin()
  const offered = library.value
  try {
    const answer: { change: Change | null; reply: string; model_used?: string } = await apiPost('/api/flow/scene3d/turn', {
      message: text,
      selected: selectedIds.value,
      scene: stage.describe(),
      history: history.transcript(),
      library: offered.map((own, i) => ({ id: `own${i + 1}`, kind: own.kind, name: nameOfOwn(own), kept: own.kept })),
    }, { signal })
    let { reply } = answer
    let entry: Entry | null = null
    if (answer.change?.do === 'list') {
      // It names several objects: they come onto the list, where they are seen
      // before any of them is made.
      const { objects }: { objects: ListedObject[] } = await apiPost('/api/flow/scene3d/split', {
        text,
        there: [...inScene.value.map((thing) => thing.title), ...wanted.entries.value.filter(isOpen).map(({ name }) => name)],
      }, { signal })
      wanted.add(objects, text)
      if (objects.length) panel.value = 'wanted'
      reply = objects.length ? t(x('listed'), { names: objects.map(({ name }) => name).join(', ') }) : t(x('allThere'))
    } else if (answer.change && stage) {
      entry = await change(answer.change, madeOf(answer.model_used ?? '', text), offered, signal)
    }
    if (gone) return
    history.add(
      { role: 'user', content: text, about: about || undefined },
      ...(entry ? [entry] : []),
      ...(reply ? [{ role: 'assistant' as const, content: reply }] : []),
    )
  } catch (e) {
    if (gone) return
    // The message goes back into the field: nothing came of it, and it can be
    // sent again as it is.
    if (!draft.value.trim()) draft.value = text
    if (!isAbortError(e)) failure.value = failureOf(e)
  } finally {
    pending.value = null
    settle(signal)
  }
}

/** Who built something, when, and out of which words. */
interface Made { by: string; origin: string }
function madeOf(id: string, text: string): Made {
  const by = llmPlace(id, t)?.name ?? id
  return { by, origin: [by, dated(new Date()), text].filter(Boolean).join(' · ') }
}
const dated = (when: Date) =>
  new Intl.DateTimeFormat(locale.value, { dateStyle: 'short', timeStyle: 'short' }).format(when)

class Unfulfilled extends Error {}
const notOpened = (name: string, e: unknown) => new Unfulfilled(t('x2xFlow.scene3d.cardFailed', { name, cause: causeOf(e) }))

function failureOf(e: unknown): string {
  if (e instanceof PieceGone) return t('x2xFlow.scene3d.pieceGone')
  if (e instanceof Unfulfilled) return e.message
  reportRefusal(e)
  const refusal = refusalKeyOf(e)
  return refusal ? t(refusal) : generationErrorFor(t, e)
}

/** Carries out the one change of an answer and says what it did. It waits for a
 *  hand that holds a piece, and what a hand changes while a file opens is a
 *  change of its own. */
async function change(asked: Exclude<Change, { do: 'list' }>, made: Made, offered: OwnThing[], signal: AbortSignal): Promise<Entry> {
  const on = stage!
  const own = asked.do === 'add' && offered.find((_, i) => asked.what === `own${i + 1}`)
  const built = asked.do === 'build' ? on.build({ title: asked.name, origin: made.origin, parts: asked.parts }) : null
  const lay = asked.do === 'add' && isGround(asked.what) ? await openGround(on, asked.what) : null
  const enter: Enter | null = lay ? null : asked.do === 'add' ? await (own ? openOwn(on, own) : openFromLibrary(on, asked.what))
    : built && (() => named([built()]))
  await on.released()
  if (gone) throw new PieceGone()
  signal.throwIfAborted()
  endHandwork()
  const before = on.capture()
  const entry = (what: string, did: string, shown: Piece[] = []): Entry => {
    if (shown.length) on.show(shown)
    light.value = on.light()
    return { role: 'entry', by: 'dialogue', what, did, before, after: on.capture() }
  }
  if (lay && asked.do === 'add') {
    lay()
    return entry(t(x(`things.${asked.what}`)), asGround(asked.what))
  }
  if (asked.do === 'undo') {
    const last = history.lastChange()
    if (!last) throw new Unfulfilled(t('x2xFlow.scene3d.nothingToUndo'))
    on.restore(last.before)
    return { ...entry(last.what, t('x2xFlow.scene3d.did.takenBack', { did: last.did })), takesBack: last.id }
  }
  if (asked.do === 'add' || asked.do === 'build') {
    const { on: under, beside, side, x, z } = asked
    // Where it is to stand is looked up first: a thing that cannot go there
    // does not come in at all.
    if (under !== undefined) on.find(under)
    if (beside !== undefined) on.find(beside)
    const some = enter!()
    const id = some.map((p) => p.id)
    if (under !== undefined) on.carryOut({ do: 'put_on', id, on: under, x, z })
    else if (beside !== undefined) on.carryOut({ do: 'place', id, beside, side })
    else if (x !== undefined) on.carryOut({ do: 'place', id, x, z })
    return entry(namesOf(some), asked.do === 'add'
      ? t('x2xFlow.scene3d.did.added', { from: originsOf(some) })
      : t('x2xFlow.scene3d.did.built', { by: made.by }), some)
  }
  if (asked.do === 'alter') {
    const { parts = [], without = [], name } = asked
    const named = (list: { name: string }[]) => list.map((p) => p.name).join(', ')
    const fresh = parts.filter((p) => p.instead_of === undefined)
    const other = parts.filter((p) => p.instead_of !== undefined)
    const left = without.map((id) => ({ name: on.find(id).title }))
    const renamed = name && name !== on.find(asked.id).title ? titled(name) : undefined
    const [piece] = on.carryOut({ ...asked, name: renamed }, made.origin)
    const did = [
      fresh.length ? t('x2xFlow.scene3d.did.newParts', { parts: named(fresh) }) : '',
      other.length ? t('x2xFlow.scene3d.did.otherParts', { parts: named(other) }) : '',
      left.length ? t('x2xFlow.scene3d.did.withoutParts', { parts: named(left) }) : '',
      renamed && !parts.length && !left.length ? t('x2xFlow.scene3d.did.named', { name: renamed }) : '',
    ].filter(Boolean).join(' · ')
    return entry(piece!.title, did || t('x2xFlow.scene3d.did.nothing'), [piece!])
  }
  const some = on.carryOut(asked)
  if (asked.do === 'light' || !some.length) return entry(t('x2xFlow.scene3d.light'), lightSaid(on.light()))
  const what = namesOf(some)
  if (asked.do === 'remove') return entry(what, t('x2xFlow.scene3d.did.removed'))
  if (asked.do === 'put_on') return entry(what, t('x2xFlow.scene3d.did.putOn', { on: nameOf(on.find(asked.on)) }), some)
  if (asked.do === 'place' && asked.beside !== undefined) {
    return entry(what, t(`x2xFlow.scene3d.did.beside.${asked.side ?? 'right'}`, { of: nameOf(on.find(asked.beside)) }), some)
  }
  return entry(what, didOf(some[0]!, before) || t('x2xFlow.scene3d.did.nothing'), some)
}

// ── The list of objects ─────────────────────────────────────────────────────

const wanted = useScene3dWanted(() => inScene.value, () => {
  void seen.value
  return stage?.ground() ?? ''
})
// A kept list may name an object the library no longer holds. The list and the
// library arrive in either order.
watch([shelf, wanted.entries], () => {
  if (!shelf.value.length) return
  const known = new Set([BUILT, GENERATED, ...[...library.value, ...shelf.value].map(({ id }) => id)])
  for (const one of wanted.entries.value) if (!known.has(one.source)) one.source = BUILT
})
/** Nothing of it is in the scene, or no longer. */
const isOpen = (one: Wanted) => wanted.open(one)
const { making, stopping: halting, start: startMaking, stop: stopMaking } = useScene3dMaking<Wanted>({
  laneOf: ({ source }) => (source === BUILT ? 'built' : source === GENERATED ? 'generated' : 'library'),
  make: fulfilOne,
  failed: (one, cause) => {
    if (gone) return
    const said = failureOf(cause)
    missed.push({ name: one.name.trim(), said, whole: cause instanceof Unfulfilled || !!refusalKeyOf(cause) })
    failure.value = missedSaid()
  },
})
const makers = computed(() => [
  { id: BUILT, name: t(x('did.built'), { by: model.value?.name ?? '' }) },
  ...(props.generator ? [{ id: GENERATED, name: t(x('did.generated'), { by: props.generator.model }) }] : []),
])

function pickMade(one: Wanted) {
  if (stage) stage.select(wanted.there(one).flat().map(stage.find))
}

/** What did not come about since the list was last at rest. */
let missed: { name: string; said: string; whole: boolean }[] = []
/** One sentence for each cause, with the names of all it kept away. */
const missedSaid = () => [...new Set(missed.map(({ said }) => said))].map((said) => {
  const some = missed.filter((one) => one.said === said)
  return some[0]!.whole ? said : t(x('makeFailed'), { name: some.map(({ name }) => name).join(', '), cause: said })
}).join(' ')

/** Makes objects of the list. Each comes in when it is there, as a change of
 *  its own in the line. */
function fulfil(some: Wanted[]) {
  if (!stage) return
  if (!making.value.length) {
    missed = []
    failure.value = ''
  }
  startMaking(some)
}

const wordsOf = (one: Wanted) => [one.name.trim(), one.what.trim()].filter(Boolean).join(': ')
interface Built { parts: PartPlan[]; model_used?: string }
const builtBy = (one: Wanted, signal: AbortSignal): Promise<Built> => apiPost('/api/flow/scene3d/make', {
  name: one.name.trim(), what: one.what, size: one.size, text: one.text,
  others: wanted.entries.value.filter(({ id }) => id !== one.id).map((other) => other.name.trim()).filter(Boolean),
}, { signal })

async function fulfilOne(one: Wanted, signal: AbortSignal) {
  // Made in the meantime.
  if (!isOpen(one)) return
  const on = stage!
  const name = one.name.trim()
  const words = wordsOf(one)
  const own = library.value.find(({ id }) => id === one.source)
  let enter: Enter | null = null
  let lay = () => {}
  let did: (some: Piece[]) => string
  if (isGround(one.source)) {
    lay = await openGround(on, one.source)
    did = () => asGround(one.source)
  } else if (one.source === BUILT) {
    const { parts, model_used: id = '' } = await builtBy(one, signal)
    const { by, origin } = madeOf(id, words)
    const built = on.build({ title: name, origin, parts })
    enter = () => named([built()])
    did = () => t(x('did.built'), { by })
  } else if (one.source === GENERATED) {
    const { model: by, make } = props.generator!
    enter = await openNamed(on, {
      url: await make(words, signal), title: name, origin: [by, dated(new Date()), words].join(' · '),
      long: Math.max(...one.size),
    })
    did = () => t(x('did.generated'), { by })
  } else {
    enter = await (own ? openOwn(on, own) : openFromLibrary(on, one.source, name))
    did = (some) => t(x(own ? 'did.kept' : 'did.added'), { from: originsOf(some) })
  }
  await on.released()
  if (gone) throw new PieceGone()
  signal.throwIfAborted()
  endHandwork()
  const before = on.capture()
  if (!enter) {
    lay()
    history.add({ role: 'entry', by: 'list', what: name, did: did([]), before, after: on.capture() })
    return
  }
  try {
    const first = enter()
    const sets = [first]
    while (sets.length < one.count) sets.push(first.map((piece) => on.duplicate(piece, titled(piece.title))))
    one.made = sets.map((some) => some.map((piece) => piece.id))
    put(on, one, sets)
    const all = sets.flat()
    on.show(all)
    history.add({ role: 'entry', by: 'list', what: namesOf(all), did: did(first), before, after: on.capture() })
  } catch (e) {
    on.restore(before)
    throw e
  }
}

/** How the scene stood when the list last put what an entry made in its place. */
const putAt = new Map<number, StageState>()
/** Puts what was made from an entry in its place, and after it what came in
 *  sooner and belongs to it: the lamp onto the table that was still being built.
 *  What a hand has moved since stays where the hand put it. */
function put(on: Scene3dStage, one: Wanted, sets: Piece[][]) {
  arrange(on, one, sets)
  putAt.set(one.id, on.capture())
  for (const later of wanted.entries.value) {
    if (![later.on, later.beside, later.facing].includes(one.id)) continue
    const was = putAt.get(later.id)
    const its = wanted.there(later).map((set) => set.map(on.find))
    if (was && its.length && its.flat().every((piece) => !didOf(piece, was))) put(on, later, its)
  }
}

/** Where what was made from an entry goes: to what the list says it stands on or
 *  beside, as far as that is in the scene. Anything else stays where it came in,
 *  which is where there was room. */
function arrange(on: Scene3dStage, one: Wanted, sets: Piece[][]) {
  const { side } = one
  const middle = side === 'around' ? wanted.near(one.beside, 0) : null
  if (middle) return on.surround(sets, on.find(middle))
  sets.forEach((some, n) => {
    const id = some.map((piece) => piece.id)
    const under = wanted.near(one.on, n)
    const beside = wanted.near(one.beside, n) ?? (n && some.length > 1 ? sets[n - 1]![0]!.id : null)
    const to = wanted.near(one.facing, n)
    const put = () => {
      if (under) on.carryOut({ do: 'put_on', id, on: under })
      else if (beside) on.carryOut({ do: 'place', id, beside, side: side === 'around' ? 'right' : side })
    }
    put()
    if (!to) return
    on.face(some, on.find(to))
    // Turned, it covers another ground.
    put()
  })
}

/** A file, opened and not yet in the scene. */
const openNamed = (on: Scene3dStage, what: NewThing): Promise<Enter> => on.open(what).then(
  (enter) => (at) => named(enter(at)),
  (e) => { throw e instanceof PieceGone ? e : notOpened(what.title, e) },
)

/** What the library holds by this id. It is asked for again where it did not
 *  come when the window opened. */
async function ofLibrary(what: string): Promise<LibraryThing | undefined> {
  const known = () => shelf.value.find((thing) => thing.id === what)
  if (!known()) {
    await loadLibrary().catch((e) => {
      throw new Unfulfilled(t('x2xFlow.scene3d.notInLibrary', { cause: causeOf(e) }))
    })
  }
  return known()
}

/** An object the library came with. */
async function openFromLibrary(on: Scene3dStage, what: string, called = ''): Promise<Enter> {
  const from = await ofLibrary(what)
  const name = t(`x2xFlow.scene3d.things.${what}`)
  if (!from) throw new Unfulfilled(t('x2xFlow.scene3d.cardFailed', { name, cause: what }))
  return openNamed(on, {
    url: apiBase() + from.url,
    title: called || name,
    origin: creditOf(from),
    ...(from.long ? { long: from.long } : {}),
    ...(from.turn ? { turn: from.turn } : {}),
    ...(from.folder.startsWith('plants/') ? { leafy: true } : {}),
    parts: calledParts(from.parts),
  })
}

/** The parts by their words, told apart by a number where a word is used more
 *  than once: "Drawer 3". */
function calledParts(parts: LibraryThing['parts']) {
  const used: Record<string, number> = {}
  return parts.map(([node, word]) => {
    const title = t(`x2xFlow.scene3d.parts.${word}`)
    used[word] = (used[word] ?? 0) + 1
    return { node, title: parts.filter(([, other]) => other === word).length > 1 ? `${title} ${used[word]}` : title }
  })
}

// ── The view as a picture card ──────────────────────────────────────────────

const cards = ref<{ id: number; src: string; busy: boolean }[]>([])
let carded = 0

/** A card: the view at once, and what becomes of it when `make` is through,
 *  which answers with the address of another picture, with true, or with nothing
 *  where the picture was refused. */
async function layCard(make: (still: Blob, id: number) => Promise<string | boolean>, failed: string) {
  if (!stage) return
  failure.value = ''
  const id = ++carded
  try {
    const still = await stage.picture()
    if (gone) return
    const view = URL.createObjectURL(still)
    cards.value = [...cards.value, { id, src: view, busy: true }]
    const made = await make(still, id)
    if (!made) return drop(id)
    const src = typeof made === 'string' ? made : view
    if (src !== view) URL.revokeObjectURL(view)
    cards.value = cards.value.map((c) => (c.id === id ? { id, src, busy: false } : c))
  } catch (e) {
    drop(id)
    if (isAbortError(e)) return
    console.error('[SCENE3D] no picture on the table:', e)
    if (!reportRefusal(e)) failure.value = t(`x2xFlow.scene3d.${failed}`, { cause: causeOf(e) })
  }
}
function takeView() {
  void layCard(async (still, id) => {
    // Marked as the picture Blender renders of the same scene is.
    const { blob } = await markBlob(still, stage?.hasOwn())
    const laid = await props.takePicture(new File([blob], `scene-${id}.jpg`, { type: 'image/jpeg' }))
    return laid && URL.createObjectURL(blob)
  }, 'viewFailed')
}

/** The picture that is looked at large. */
const large = ref<string | null>(null)

// ── Blender ─────────────────────────────────────────────────────────────────

/** The stop of the picture Blender renders, while it does. */
const rendering = shallowRef<AbortController | null>(null)
const filing = ref(false)

/** The scene and how it is seen, as Blender reads it; for the Blender file with
 *  how the camera travels. */
async function asSeen(still: Blob, travelling = false): Promise<SeenScene> {
  const view = stage!.seen(travelling)
  const made = await stage!.model({ from: [...from] })
  if (!made) throw new Error('the scene is empty')
  return { ...made, still, view }
}

async function render() {
  const { signal } = (rendering.value = new AbortController())
  await layCard(async (still) => {
    const scene = await asSeen(still)
    if (signal.aborted) throw new RunAbortedError()
    return props.renderPicture(scene, signal)
  }, 'renderFailed')
  rendering.value = null
}

async function saveBlend() {
  if (!stage) return
  failure.value = ''
  filing.value = true
  try {
    const cause = downloadBlob(await blendFile(await asSeen(await stage.picture(), true)), unmarkedName('scene.blend'))
    if (cause) throw new Error(cause)
  } catch (e) {
    console.error('[SCENE3D] no Blender file:', e)
    if (!reportRefusal(e)) failure.value = t('x2xFlow.scene3d.blendFailed', { cause: causeOf(e) })
  } finally {
    filing.value = false
  }
}

function drop(id: number) {
  const card = cards.value.find((c) => c.id === id)
  if (card) URL.revokeObjectURL(card.src)
  cards.value = cards.value.filter((c) => c.id !== id)
}
onBeforeUnmount(() => cards.value.forEach((c) => URL.revokeObjectURL(c.src)))

// ── Leaving ─────────────────────────────────────────────────────────────────

/** Whether something was hidden or shown, which is no change in the line. */
let touched = false
/** Whether the scene is on its way to the table. */
const keeping = ref(false)

/** What was only looked at leaves no card. Anything else leaves as one 3D
 *  model, in place of the scene that was opened, and the window waits until the
 *  table has it: what does not arrive is said here, and closing again tries
 *  again. A picture the check refuses is said by the safety window, and nothing
 *  is kept. Not before all of it has come in: half of it would take the place
 *  of the whole. */
/** Whether the list is the table's, and came with none of the scenes. */
let ours = false
/** The list as the window opened with it. */
let listWas = ''
const listNow = () => wanted.kept(inScene.value.filter((thing) => !thing.hidden))

async function leave() {
  if (keeping.value) return
  // Nothing more comes into what is being kept.
  endTravel()
  stopMaking()
  endHandwork()
  if (starring.value) {
    await starring.value
    if (gone || failure.value) return
  }
  const list = listNow()
  const changed = !!props.scenes.length || touched || history.changed.value || JSON.stringify(list) !== listWas
  if (!stage || opening.value || !changed) {
    emit('close')
    return
  }
  keeping.value = true
  failure.value = ''
  try {
    const way = stage.travel()
    const made = await stage.model({
      from: [...from], ...(list.length ? { list } : {}), ground: stage.ground(), light: stage.light(),
      camera: { lens: stage.lens(), ...(way.stops.length ? { travel: way } : {}) },
    })
    if (made) {
      await props.keepModel({ ...made, still: await stage.picture(), replaces: replaces() })
    }
    // With nothing in the scene there is no model the list could go with.
    if (ours) emit('update:list', made ? [] : list)
    if (!gone) emit('close')
  } catch (e) {
    if (gone) return
    console.error('[SCENE3D] the scene was not kept:', e)
    if (reportRefusal(e)) emit('close')
    else failure.value = t('x2xFlow.scene3d.keepFailed', { cause: causeOf(e) })
  } finally {
    keeping.value = false
  }
}
</script>

<style scoped>
.s3d {
  flex: 1;
  min-height: 0;
  display: grid;
  grid-template: 'stage side' minmax(0, 1fr) 'bar side' auto / minmax(0, 1fr) clamp(300px, 27vw, 400px);
  font-size: var(--flow-fs-body);
  color: rgba(255, 255, 255, 0.9);
}
.s3d button { font: inherit; color: inherit; background: none; border: 0; padding: 0; cursor: pointer; }
.s3d svg { display: block; width: 20px; height: 20px; fill: currentColor; }

.s3d-bar { grid-area: bar; min-width: 0; }
.s3d-stage { grid-area: stage; position: relative; container-type: inline-size; min-width: 0; min-height: 0; overflow: hidden; background: var(--surface-1); }
.s3d-canvas { position: absolute; inset: 0; width: 100%; height: 100%; display: block; touch-action: none; cursor: grab; }
.s3d-canvas:active { cursor: grabbing; }
/* A plate of the favourites is held over it. */
.s3d-stage.receiving::after {
  content: ''; position: absolute; inset: 0; pointer-events: none; box-shadow: inset 0 0 0 2px rgba(255, 179, 0, 0.7);
}

/* What lies over the scene lets a press through beside its boxes. */
.s3d-over {
  position: absolute; inset: 1rem 1rem 5.25rem; display: flex; flex-direction: column; align-items: flex-start; gap: 10px;
  pointer-events: none;
}
.s3d-over > * { pointer-events: auto; }

.s3d-tools {
  display: flex; flex-wrap: wrap; gap: 2px; padding: 4px;
  background: rgb(var(--surface-2-rgb) / 0.88);
  border: 1px solid rgba(255, 255, 255, 0.1); border-radius: 10px;
}
.s3d-hint { color: rgba(255, 255, 255, 0.9); font-size: var(--flow-fs-sub); line-height: 1.45; text-align: start; }
.s3d-hint b { font-weight: 600; }
.s3d-hint p { margin: 3px 0 0; color: rgba(255, 255, 255, 0.7); }
.s3d button:focus-visible { outline: 2px solid #ffb300; outline-offset: -2px; }
.s3d-rule { width: 1px; margin: 8px 4px; background: rgba(255, 255, 255, 0.12); }

/* One row on a tablet held sideways. */
@container (max-width: 920px) {
  .s3d-over .s3d-tools { --s3t-wide: 40px; }
  .s3d-rule { margin-inline: 2px; }
}

.s3d-view { position: absolute; bottom: 1rem; inset-inline-end: 1rem; flex-wrap: nowrap; }
.s3d-views {
  position: absolute; bottom: calc(100% + 8px); inset-inline-end: 0; display: grid; padding: 4px;
  background: rgb(var(--surface-2-rgb) / 0.94);
  border: 1px solid rgba(255, 255, 255, 0.1); border-radius: 10px;
}
.s3d-views button { height: 40px; padding: 0 16px; border-radius: 7px; text-align: start; color: rgba(255, 255, 255, 0.65); }
.s3d-views button:hover { background: rgba(255, 255, 255, 0.08); color: #fff; }

.s3d-panel {
  width: 272px; max-width: 100%; min-height: 0; overflow-y: auto; padding: 12px 14px; display: grid; gap: 10px; align-content: start;
  background: rgb(var(--surface-2-rgb) / 0.94);
  border: 1px solid rgba(255, 255, 255, 0.1); border-radius: 10px;
  font-size: var(--flow-fs-sub);
}
.s3d-panel.receiving { border-color: #ffb300; background: var(--surface-2); }
.s3d-panel h2 { margin: 0; font-size: inherit; font-weight: 600; color: rgba(255, 255, 255, 0.9); }
.s3d-check { display: flex; align-items: center; gap: 8px; min-height: 32px; color: rgba(255, 255, 255, 0.7); }
.s3d-check input { accent-color: #ffb300; width: 16px; height: 16px; flex: none; }
.s3d-keys { margin: 0; display: grid; grid-template-columns: auto 1fr; gap: 7px 12px; color: rgba(255, 255, 255, 0.7); line-height: 1.35; }
.s3d-keys dd { margin: 0; text-align: end; color: rgba(255, 255, 255, 0.9); }
.s3d-hint kbd { margin-inline-start: 8px; }
.s3d-hint kbd, .s3d-keys kbd {
  display: inline-block; margin-inline-start: 5px; padding: 0 6px; font: inherit; white-space: nowrap;
  background: var(--surface-1); border: 1px solid rgba(255, 255, 255, 0.16); border-radius: 5px;
}

.s3d-light { display: grid; gap: 10px; }
.s3d-light label { display: grid; gap: 4px; color: rgba(255, 255, 255, 0.7); }
.s3d-light input { width: 100%; accent-color: #ffb300; }

/* Placed by the stage, in pixels from the corner of the canvas. */
.s3d-tag {
  position: absolute; left: 0; top: 0; max-width: 60%;
  padding: 2px 9px; border-radius: 6px;
  background: rgb(var(--surface-2-rgb) / 0.9); color: #ffb300;
  font-size: var(--flow-fs-sub); white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  pointer-events: none;
}
.s3d-tag b { margin-inline-start: 8px; color: #fff; font-weight: 600; }

.s3d-opening { position: absolute; left: 50%; top: 50%; transform: translate(-50%, -50%); color: #90caf9; font-size: 1.6rem; }

.s3d-cards { position: absolute; inset-inline: 1rem 306px; bottom: 1rem; display: flex; gap: 10px; overflow: hidden; pointer-events: none; }
/* Beside the panel that is open at the left. */
.s3d-cards.beside { inset-inline-start: calc(1rem + 282px); }
.s3d-cards .s3d-card {
  position: relative; flex: 0 0 172px; border-radius: 6px; overflow: hidden; pointer-events: auto;
  background: var(--surface-2); border: 1px solid rgba(255, 255, 255, 0.14);
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.5);
}
.s3d-card i { display: block; height: 14px; background: var(--surface-3); }
.s3d-card img { display: block; width: 100%; }
.s3d-card.busy { cursor: default; }
.s3d-card.busy img { opacity: 0.5; }
.s3d-waits { position: absolute; left: 50%; top: 50%; transform: translate(-50%, -50%); color: #90caf9; }

.s3d-side {
  grid-area: side;
  display: flex; flex-direction: column; min-width: 0; min-height: 0;
  /* The row the frame's × stands in. */
  padding-top: 4.25rem;
  border-inline-start: 1px solid rgba(255, 255, 255, 0.1);
}
.s3d-talk { flex: 1; padding: 0 8px; }

.s3d-change {
  display: flex; align-items: center; gap: 8px;
  padding: 2px 2px 2px 12px;
  border-inline-start: 2px solid rgba(76, 175, 80, 0.55);
  font-size: var(--flow-fs-sub); color: rgba(255, 255, 255, 0.65);
}
.s3d-change.hand { border-inline-start-color: rgba(255, 179, 0, 0.7); }
.s3d-change p { flex: 1; min-width: 0; margin: 0; line-height: 1.4; overflow-wrap: break-word; }
.s3d-change b { margin-inline-end: 6px; font-weight: 600; color: rgba(255, 255, 255, 0.9); }
.s3d-change button { flex: none; width: 36px; height: 36px; display: grid; place-items: center; border-radius: 6px; color: rgba(255, 255, 255, 0.55); }
.s3d-change button:hover { background: rgba(255, 255, 255, 0.1); color: #fff; }
.s3d-change.faded > :not(button) { opacity: 0.38; }

.s3d-failure { margin: 0 14px 10px; font-size: var(--flow-fs-sub); line-height: 1.4; color: #e57373; }

.s3d-field {
  flex: 0 0 auto; margin: 0 14px; padding: 10px;
  background: var(--surface-2); border: 1px solid rgba(255, 255, 255, 0.16); border-radius: 10px;
}
.s3d-field:focus-within { border-color: rgba(255, 255, 255, 0.4); }
.s3d-about {
  display: inline-flex; align-items: center; gap: 4px; max-width: 100%;
  margin-bottom: 6px; padding-inline: 10px 2px;
  border: 1px solid rgba(255, 179, 0, 0.5); border-radius: 999px;
  color: #ffb300; font-size: var(--flow-fs-sub);
}
.s3d-about span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.s3d-about button { flex: none; width: 28px; height: 28px; font-size: 1.1rem; line-height: 1; }
.s3d-line { display: flex; align-items: flex-end; gap: 8px; }
.s3d-input { flex: 1; min-width: 0; }

.s3d-model {
  display: flex; align-items: center; gap: 6px; min-height: 24px;
  margin: 6px 14px 12px; font-size: var(--flow-fs-sub); color: rgba(255, 255, 255, 0.5);
}
.s3d-model span { min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

/* Upright tablets: the dialogue under the scene. */
@media (max-width: 860px) {
  .s3d { grid-template: 'stage' minmax(0, 1fr) 'bar' auto 'side' 42% / minmax(0, 1fr); }
  /* The cross that closes the window lies over the scene here. */
  .s3d-over > .s3d-tools { margin-inline-end: 56px; }
  .s3d-side { padding-top: 8px; border-inline-start: 0; border-top: 1px solid rgba(255, 255, 255, 0.1); }
}
</style>
