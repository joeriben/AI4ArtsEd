<!--
  Scene3dLibrary - the library of the 3D window (components/Scene3dEditor.vue,
  2026-12-17): on top what somebody drew into it out of the favourites, below it
  the objects the platform brings, in folders that open and close (two levels,
  devserver/config/scene3d_library.json). A folder that is closed holds nothing
  in the page: its pictures are fetched once it is open. What is typed into the
  field looks through the names of all objects and folders.

  A press brings a thing into the scene where there is room; dragged into the
  scene it stands where it was let go (THING_DT).
-->
<template>
  <div class="s3b">
    <input v-model="wanted" type="search" class="s3b-find" :placeholder="t('x2xFlow.scene3d.search')" :aria-label="t('x2xFlow.scene3d.search')" @keydown.esc="clear" />
    <p v-if="!needle" class="s3b-drop">{{ t('x2xFlow.scene3d.dropHere') }}</p>
    <ul>
      <li v-for="row in rows" :key="row.key" :style="{ '--deep': row.deep }">
        <button v-if="row.folder" type="button" class="s3b-folder" :aria-expanded="row.open" @click="toggle(row.folder, $event)">
          <i aria-hidden="true"></i><span>{{ row.name }}</span><b>{{ row.count }}</b>
        </button>
        <template v-else>
          <button
            type="button"
            class="s3b-take"
            draggable="true"
            :class="{ 'wait-ring': fetching.includes(row.key) }"
            :disabled="fetching.includes(row.key)"
            :title="row.hint"
            @click="emit('take', row.key)"
            @dragstart="onDragStart($event, row.key)"
          >
            <img v-if="row.thumb" v-lazy-media="row.thumb" alt="" draggable="false" />
            <video v-else-if="row.film" v-lazy-media="row.film" muted playsinline preload="metadata"></video>
            <em v-else>3D</em>
            <span>{{ row.name }}</span>
          </button>
          <RemoveBadge v-if="row.own" :title="t('x2xFlow.scene3d.unshelve')" @remove="emit('unshelve', row.key)" />
        </template>
      </li>
    </ul>
    <p v-if="needle && !rows.length" class="s3b-none">{{ t('x2xFlow.scene3d.nothingFound') }}</p>
  </div>
</template>

<script lang="ts">
/** A thing of the library that is dragged, by its id. */
export const THING_DT = 'application/x-scene3d-thing'

export interface ShelfThing {
  id: string
  name: string
  /** "furniture/chairs", or one folder alone. What somebody drew in has none. */
  folder?: string
  /** Where it comes from. */
  hint: string
  /** A small picture, or the film itself. */
  thumb?: string
  film?: string
}
</script>

<script setup lang="ts">
import { computed, nextTick, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import RemoveBadge from '@/components/RemoveBadge.vue'
import { vLazyMedia } from '@/composables/useLazyMedia'

const props = defineProps<{ own: ShelfThing[]; things: ShelfThing[]; fetching: string[] }>()
const emit = defineEmits<{ take: [id: string]; unshelve: [id: string] }>()
/** The folders that are open. */
const open = defineModel<string[]>('open', { required: true })
const { t, locale } = useI18n()

interface Row extends Pick<ShelfThing, 'name' | 'thumb' | 'film'> {
  key: string
  deep: number
  /** Set where the row is a folder and not a thing. */
  folder?: string
  open?: boolean
  count?: number
  hint?: string
  own?: boolean
}

const nameOf = (folder: string) => t(`x2xFlow.scene3d.folders.${folder.split('/').at(-1)}`)
const thingRow = ({ id, name, hint, thumb, film, folder }: ShelfThing, deep: number): Row =>
  ({ key: id, name, deep, hint, thumb, film, own: !folder })

const wanted = ref('')
const plain = (text: string) => text.toLocaleLowerCase(locale.value).normalize('NFKD').replace(/\p{M}/gu, '')
const needle = computed(() => plain(wanted.value.trim()))

const rows = computed<Row[]>(() => {
  if (needle.value) {
    const fits = ({ name, folder = '' }: ShelfThing) =>
      [name, ...folder.split('/').filter(Boolean).map(nameOf)].some((word) => plain(word).includes(needle.value))
    return [...props.own, ...props.things].filter(fits).map((thing) => thingRow(thing, 0))
  }
  const found: Row[] = props.own.map((thing) => thingRow(thing, 0))
  const seen = new Set<string>()
  for (const thing of props.things) {
    const way = thing.folder!.split('/').map((_, i, all) => all.slice(0, i + 1).join('/'))
    const shut = way.findIndex((folder) => !open.value.includes(folder))
    way.slice(0, shut < 0 ? way.length : shut + 1).forEach((folder, deep) => {
      if (seen.has(folder)) return
      seen.add(folder)
      const count = props.things.filter((one) => one.folder === folder || one.folder!.startsWith(`${folder}/`)).length
      found.push({ key: folder, name: nameOf(folder), deep, folder, open: open.value.includes(folder), count })
    })
    if (shut < 0) found.push(thingRow(thing, way.length))
  }
  return found
})

async function toggle(folder: string, e: MouseEvent) {
  const row = (e.currentTarget as HTMLElement).parentElement!
  const opens = !open.value.includes(folder)
  open.value = opens ? [...open.value, folder] : open.value.filter((one) => one !== folder)
  if (!opens) return
  await nextTick()
  // A folder at the lower edge shows the first of what it holds.
  let last: Element = row
  for (let i = 0; i < 3 && last.nextElementSibling; i++) last = last.nextElementSibling
  last.scrollIntoView?.({ block: 'nearest', behavior: 'smooth' })
}

/** Escape empties the field first; the next one closes what it always closes. */
function clear(e: KeyboardEvent) {
  if (!wanted.value) return
  e.stopPropagation()
  e.preventDefault()
  wanted.value = ''
}

function onDragStart(e: DragEvent, id: string) {
  e.dataTransfer!.setData(THING_DT, id)
  e.dataTransfer!.effectAllowed = 'copy'
}
</script>

<style scoped>
.s3b { display: grid; gap: 10px; }
.s3b button { font: inherit; color: inherit; background: none; border: 0; cursor: pointer; }
.s3b-find {
  position: sticky; top: 0; z-index: 1; width: 100%; min-height: 36px; padding: 4px 10px; box-sizing: border-box;
  font: inherit; color: #fff; background: var(--surface-1); border: 1px solid rgba(255, 255, 255, 0.16); border-radius: 6px;
}
.s3b-find:focus { outline: none; border-color: #ffb300; }
.s3b-find::-webkit-search-cancel-button { filter: grayscale(1) brightness(1.6); }
.s3b-find::placeholder { color: rgba(255, 255, 255, 0.45); }
.s3b-drop { margin: 0; padding: 10px 12px; border: 1px dashed rgba(255, 255, 255, 0.22); border-radius: 8px; line-height: 1.4; color: rgba(255, 255, 255, 0.6); }
.s3b-none { margin: 0; color: rgba(255, 255, 255, 0.6); }

.s3b ul { list-style: none; margin: 0 -8px; padding: 0; }
.s3b li { position: relative; padding-inline-start: calc(var(--deep) * 14px); }
.s3b-folder, .s3b-take { display: flex; align-items: center; width: 100%; border-radius: 6px; text-align: start; color: rgba(255, 255, 255, 0.8) !important; }
.s3b-folder { gap: 6px; min-height: 36px; padding: 4px 8px; }
.s3b-take { gap: 10px; min-height: 54px; padding: 3px 8px; }
.s3b-folder:hover, .s3b-take:hover:not(:disabled) { background: rgba(255, 255, 255, 0.08); color: #fff !important; }
.s3b-take:disabled { opacity: 0.5; cursor: default; }
.s3b-take:not(:only-child) { padding-inline-end: 40px; }
.s3b button:focus-visible { outline: 2px solid #ffb300; outline-offset: -2px; }
.s3b span { flex: 1; min-width: 0; overflow-wrap: anywhere; line-height: 1.3; }

.s3b-folder i { flex: none; width: 7px; height: 7px; margin-inline: 2px 5px; border: solid currentColor; border-width: 0 2px 2px 0; transform: rotate(-45deg); opacity: 0.7; }
.s3b-folder:dir(rtl) i { transform: rotate(135deg); }
.s3b-folder[aria-expanded='true'] i { transform: rotate(45deg); }
.s3b-folder b { flex: none; font-weight: 400; color: rgba(255, 255, 255, 0.45); }

.s3b-take > :not(span) {
  flex: none; width: 48px; height: 48px; padding: 2px; box-sizing: border-box; object-fit: contain;
  border-radius: 4px; background: rgba(255, 255, 255, 0.16);
  display: grid; place-items: center; font-style: normal; color: rgba(255, 255, 255, 0.6);
}
.s3b .remove-badge { top: calc(50% - 14px); right: auto; inset-inline-end: 4px; width: 28px; height: 28px; font-size: 1rem; color: rgba(255, 255, 255, 0.55); }
</style>
