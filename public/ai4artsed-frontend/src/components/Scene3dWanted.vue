<!--
  Scene3dWanted - the list a scene of the 3D window is made from
  (components/Scene3dEditor.vue, composables/useScene3dWanted.ts, 2026-12-18).
  One line for each object: its name, which can be rewritten, and where it comes
  from. The little picture opens what it looks like, how large it is and how
  many there are of it. The triangle brings this one into the scene, the one at
  the foot all that are still open; once it is there, a hook
  stands in its place, and a press on it selects it.
-->
<template>
  <div class="s3w">
    <p v-if="!entries.length" class="s3w-none">{{ t('x2xFlow.scene3d.listEmpty') }}</p>
    <ol ref="linesEl">
      <li v-for="entry in entries" :key="entry.id" :class="{ there: !isOpen(entry) }">
        <div class="s3w-line">
          <button
            type="button"
            class="s3w-look"
            :title="t('x2xFlow.scene3d.description')"
            :aria-label="`${entry.name} · ${t('x2xFlow.scene3d.description')}`"
            :aria-expanded="unfolded === entry.id"
            @click="unfolded = unfolded === entry.id ? null : entry.id"
          >
            <img v-if="sourceOf(entry)?.thumb" :src="sourceOf(entry)!.thumb" alt="" />
            <svg v-else viewBox="0 -960 960 960" aria-hidden="true"><path :d="DRAWING.cube" /></svg>
          </button>
          <input v-model="entry.name" type="text" :aria-label="t('x2xFlow.scene3d.name')" :disabled="making.includes(entry.id)" @keydown.enter="leave" />
          <b v-if="entry.count > 1">{{ entry.count }}×</b>
          <button v-if="!isOpen(entry)" type="button" class="s3w-there" :title="t('x2xFlow.scene3d.keys.select')" :aria-label="`${entry.name} · ${t('x2xFlow.scene3d.keys.select')}`" @click="emit('pick', entry)">
            <svg viewBox="0 -960 960 960" aria-hidden="true"><path :d="DRAWING.done" /></svg>
          </button>
          <FlowRunButton
            v-else
            class="s3w-go"
            :ready="!busy && !!entry.name.trim()"
            :running="making.includes(entry.id)"
            cancellable
            :stopping="stopping.includes(entry.id)"
            :title="t('x2xFlow.scene3d.bringOne')"
            @click="emit('make', [entry])"
            @cancel="emit('cancel', entry.id)"
          />
        </div>
        <div class="s3w-from">
          <select v-model="entry.source" :aria-label="t('x2xFlow.scene3d.source')" :disabled="making.includes(entry.id) || !isOpen(entry)">
            <option v-for="one in makers" :key="one.id" :value="one.id">{{ one.name }}</option>
            <optgroup v-for="shelf in shelvesFor(entry)" :key="shelf.label" :label="shelf.label">
              <option v-for="one in shelf.things" :key="one.id" :value="one.id">{{ one.name }}</option>
            </optgroup>
          </select>
          <button type="button" class="s3w-strike" :title="t('x2xFlow.scene3d.strike')" :aria-label="`${entry.name} · ${t('x2xFlow.scene3d.strike')}`" :disabled="making.includes(entry.id)" @click="emit('strike', entry.id)">×</button>
        </div>
        <div v-if="unfolded === entry.id" class="s3w-more">
          <textarea v-model="entry.what" rows="3" :aria-label="t('x2xFlow.scene3d.description')"></textarea>
          <fieldset>
            <legend>{{ t('x2xFlow.scene3d.dimensions') }} <i>cm</i></legend>
            <label v-for="(side, axis) in entry.size" :key="axis">
              <span>{{ 'xyz'[axis] }}</span>
              <input type="number" inputmode="decimal" step="any" :value="Math.round(side * 1000) / 10" @change="onSize(entry, axis, $event)" @keydown.enter="leave" />
            </label>
          </fieldset>
          <label class="s3w-count">{{ t('x2xFlow.scene3d.amount') }}<input type="number" inputmode="numeric" min="1" max="100" step="1" :value="entry.count" @change="onCount(entry, $event)" @keydown.enter="leave" /></label>
        </div>
      </li>
    </ol>
    <button type="button" class="s3w-add" @click="emit('add')">
      <svg viewBox="0 -960 960 960" aria-hidden="true"><path :d="DRAWING.add" /></svg>{{ t('x2xFlow.scene3d.addOne') }}
    </button>
    <div v-if="left.length > 1 || making.length > 1" class="s3w-foot">
      <FlowRunButton
        class="s3w-all"
        :ready="!busy"
        :running="left.length < 2"
        cancellable
        :stopping="stopping.length === making.length"
        :label="t('x2xFlow.scene3d.bringAll', { n: left.length })"
        @click="emit('make', left)"
        @cancel="emit('cancel')"
      />
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import FlowRunButton from '@/components/FlowRunButton.vue'
import type { ShelfThing } from '@/components/Scene3dLibrary.vue'
import type { Entry } from '@/composables/useScene3dWanted'
import { DRAWING } from '@/lib/scene3dDrawings'

const props = defineProps<{
  entries: Entry[]
  /** Whether nothing of an entry is in the scene. */
  isOpen: (entry: Entry) => boolean
  /** What makes an object that no library holds, by the name of the model. */
  makers: { id: string; name: string }[]
  /** What the person kept, and what the platform brings. */
  own: ShelfThing[]
  things: ShelfThing[]
  /** The entries that are on their way, and those of them that were stopped. */
  making: number[]
  stopping: number[]
  /** Nothing can be made at the moment. */
  busy: boolean
}>()
const emit = defineEmits<{
  make: [entries: Entry[]]
  /** Stops one, or all of them. */
  cancel: [id?: number]
  strike: [id: number]
  add: []
  pick: [entry: Entry]
}>()
const { t, locale } = useI18n()

const unfolded = ref<number | null>(null)
const linesEl = ref<HTMLElement | null>(null)
/** What comes onto a list that is open already comes into sight. */
watch(() => props.entries.length, async (now, before) => {
  if (now <= before) return
  await nextTick()
  linesEl.value?.children[before]?.scrollIntoView?.({ block: 'start', behavior: 'smooth' })
})
/** Those that are neither there nor on their way. */
const left = computed(() => props.entries.filter((entry) => props.isOpen(entry) && entry.name.trim() && !props.making.includes(entry.id)))

const byId = computed(() => new Map([...props.own, ...props.things].map((thing) => [thing.id, thing])))
const sourceOf = (entry: Entry) => byId.value.get(entry.source)

/** The folder of what covers the floor (devserver/config/scene3d_library.json). */
const GROUND = 'ground'
const plain = (text: string) => text.toLocaleLowerCase(locale.value).normalize('NFKD').replace(/\p{M}/gu, '')
/** What an entry can be taken from: what was found for it, what is chosen, and
 *  what is called by one of its words. Everything the person kept is offered,
 *  and for the ground every other one. */
function shelvesFor(entry: Entry) {
  const ground = sourceOf(entry)?.folder === GROUND
  const words = plain(entry.name).split(/[^\p{L}\p{N}]+/u).filter((word) => word.length > 2)
  const called = props.things.filter((thing) => thing.id === entry.found || thing.id === entry.source
    || (ground && thing.folder === GROUND)
    || plain(thing.name).split(/[^\p{L}\p{N}]+/u).some((own) => words.some((word) => own === word || (own.length > 3 && word.includes(own)))))
  return [
    { label: t('x2xFlow.scene3d.library'), things: called },
    { label: t('gallery.title'), things: props.own },
  ].filter(({ things }) => things.length)
}

const leave = (e: KeyboardEvent) => (e.target as HTMLElement).blur()
function onSize(entry: Entry, axis: number, e: Event) {
  const field = e.target as HTMLInputElement
  const given = field.valueAsNumber / 100
  if (given > 0 && given <= 30) entry.size[axis] = given
  else field.value = String(Math.round(entry.size[axis]! * 1000) / 10)
}
function onCount(entry: Entry, e: Event) {
  const field = e.target as HTMLInputElement
  const given = field.valueAsNumber
  if (Number.isInteger(given) && given >= 1 && given <= 100) entry.count = given
  else field.value = String(entry.count)
}
</script>

<style scoped>
.s3w { display: grid; gap: 12px; }
.s3w-none { margin: 0; line-height: 1.45; color: rgba(255, 255, 255, 0.6); }
.s3w ol { list-style: none; margin: 0; padding: 0; display: grid; gap: 10px; }
.s3w ol:empty { display: none; }
.s3w li { display: grid; gap: 4px; padding-bottom: 10px; border-bottom: 1px solid rgba(255, 255, 255, 0.1); }
.s3w button:not(.fl-run) { font: inherit; color: rgba(255, 255, 255, 0.65); background: none; border: 0; padding: 0; cursor: pointer; border-radius: 6px; }
.s3w button:not(.fl-run):hover:not(:disabled) { background: rgba(255, 255, 255, 0.08); color: #fff; }
.s3w button:disabled { opacity: 0.4; cursor: default; }
.s3w button:focus-visible { outline: 2px solid #ffb300; outline-offset: -2px; }
.s3w svg:not(.play) { display: block; width: 20px; height: 20px; fill: currentColor; }

.s3w-line { display: flex; align-items: center; gap: 6px; }
.s3w-line > button { flex: none; width: 36px; height: 36px; display: grid; place-items: center; }
.s3w-look { background: rgba(255, 255, 255, 0.12) !important; }
.s3w-look img { width: 36px; height: 36px; object-fit: contain; }
.s3w-line b { flex: none; font-weight: 600; color: rgba(255, 255, 255, 0.7); }
.s3w-there { color: #4caf50 !important; }
.s3w li.there .s3w-line input { color: rgba(255, 255, 255, 0.6); }

.s3w-from { display: flex; align-items: center; gap: 6px; padding-inline-start: 42px; }
.s3w-strike { flex: none; width: 36px; height: 30px; font-size: 1.1rem !important; line-height: 1; }

.s3w input, .s3w select, .s3w textarea {
  flex: 1; width: 100%; min-width: 0; min-height: 34px; padding: 4px 6px; box-sizing: border-box; font: inherit;
  color: rgba(255, 255, 255, 0.92); background: var(--surface-1); border: 1px solid rgba(255, 255, 255, 0.16); border-radius: 6px;
}
.s3w select { min-height: 30px; padding: 2px 4px; color: rgba(255, 255, 255, 0.7); }
.s3w textarea { resize: vertical; line-height: 1.4; }
.s3w input[type='number'] { appearance: textfield; }
.s3w input::-webkit-inner-spin-button, .s3w input::-webkit-outer-spin-button { appearance: none; margin: 0; }
.s3w :is(input, select, textarea):focus { outline: none; border-color: #ffb300; }

.s3w-more { display: grid; gap: 8px; padding-inline-start: 42px; }
.s3w fieldset { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 6px; margin: 0; padding: 0; border: 0; }
.s3w legend { padding: 0 0 4px; color: rgba(255, 255, 255, 0.7); }
.s3w legend i { font-style: normal; color: rgba(255, 255, 255, 0.45); }
.s3w label { display: flex; align-items: center; gap: 5px; min-width: 0; color: rgba(255, 255, 255, 0.7); }
.s3w-count input { flex: 0 0 72px; margin-inline-start: auto; }

.s3w .s3w-add { display: flex; align-items: center; gap: 8px; min-height: 36px; padding: 0 8px; justify-self: start; }
/* In sight however long the list is; the panel around it scrolls (12px of its own below). */
.s3w-foot { position: sticky; bottom: -12px; margin: 0 -14px -12px; padding: 10px 14px 12px; background: var(--surface-2); }
</style>
