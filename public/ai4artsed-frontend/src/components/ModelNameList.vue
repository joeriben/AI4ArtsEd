<!--
  ModelNameList — the open list of a drop-down that names models.

  The ground rule (2026-12-19) holds in an open list too, and there the browser
  stands in its way: the options of a native `<select>` and of a `<datalist>`
  are drawn by the operating system, outside the page, and nothing can open
  beside one. So wherever the entries of such a field name a model, this list
  opens in place of the browser's. The field stays what it is — a native
  `<select>` with its options, its binding and its `change` event —, and no
  surface does anything for it or can forget it: mounted once, by
  `ModelNameLayer`, it listens at the document. A field whose entries name no
  model keeps the browser's own list.

  The focus never leaves the field. The list follows the keys a drop-down
  follows (arrows, Home, End, Enter, Space, Escape, the first letters), and the
  entry the keyboard stands on is told to the layer (`active`), which opens its
  card as it does under a resting pointer.
-->
<template>
  <Teleport to="body">
    <div
      v-if="field"
      :id="LIST_ID"
      ref="listEl"
      class="model-name-list"
      role="listbox"
      data-card-beside
      :dir="dir"
      :style="box"
      @mousedown.prevent
    >
      <template v-for="(row, i) in rows" :key="i">
        <div v-if="row.group" class="mnl-group">{{ row.group }}</div>
        <div
          :id="`${LIST_ID}-${i}`"
          class="mnl-option"
          :class="{ active: i === active, chosen: row.chosen }"
          role="option"
          :aria-selected="row.chosen"
          :aria-disabled="row.disabled || undefined"
          :data-model-key="row.modelKey"
          :data-model-role="row.modelKey ? roleId : undefined"
          @pointermove="onPointer($event, i)"
          @click="choose(i)"
        >{{ row.text }}</div>
      </template>
    </div>
  </Teleport>
</template>

<script setup lang="ts">
import { nextTick, onBeforeUnmount, onMounted, ref, shallowRef, type CSSProperties } from 'vue'
import { modelNamesIn, resolveVariantKey } from '@/composables/useModelRegister'
import { splitModelEffort } from '@/lib/modelPlace'

const props = defineProps<{
  /** Whether a finger is just holding a card open: lifting it is no tap. */
  held: () => boolean
}>()
const emit = defineEmits<{
  /** The entry the keyboard stands on, null when there is none any more. */
  active: [el: HTMLElement | null]
}>()

type Field = HTMLSelectElement | HTMLInputElement
interface Row {
  option: HTMLOptionElement
  text: string
  /** The heading this entry is the first one under. */
  group?: string
  disabled: boolean
  chosen: boolean
  /** The model where the entry's value says it; else its words do, and the
   *  layer reads them. */
  modelKey?: string
}

const LIST_ID = 'model-name-list'
/** Less room than this under the field, and the list opens over it. */
const ROOM = 240
const EDGE = 8
const TAP_SLACK = 10

const field = shallowRef<Field | null>(null)
const rows = shallowRef<Row[]>([])
const active = ref(-1)
const box = ref<CSSProperties>({})
const dir = ref('ltr')
const roleId = ref<string | undefined>()
const listEl = ref<HTMLElement | null>(null)

/** The list a text field was given (`<input list>`). The attribute is taken off
 *  the field, or the browser would open its own beside this one. */
const datalists = new WeakMap<HTMLInputElement, HTMLDataListElement>()

function optionsOf(el: Field): HTMLOptionElement[] {
  return [...(el instanceof HTMLSelectElement ? el.options : datalists.get(el)?.options ?? [])]
}

function namesModels(options: HTMLOptionElement[]): boolean {
  return options.some(o => !!resolveVariantKey(o.value) || modelNamesIn(o.text).length > 0)
}

/** The field under an event, where its list is this one's to open. */
function fieldAt(target: EventTarget | null): Field | null {
  if (target instanceof HTMLSelectElement) {
    if (target.disabled || target.multiple || target.size > 1) return null
    return namesModels([...target.options]) ? target : null
  }
  if (target instanceof HTMLInputElement) {
    return !target.disabled && !target.readOnly && datalists.has(target) ? target : null
  }
  return null
}

/** Two providers can carry one path: the entry that stands in the field is the
 *  one of the provider the field names (`data-provider`), where it names one. */
function ofFieldsProvider(el: HTMLInputElement, option: HTMLOptionElement): boolean {
  const { provider } = el.dataset
  return !provider || !option.dataset.provider || option.dataset.provider === provider
}

/** The entries that hold every word of `typed`, in any order. */
function rowsOf(el: Field, typed = ''): Row[] {
  const wanted = typed.toLowerCase().split(/\s+/).filter(Boolean)
  const written = splitModelEffort(el.value).base
  let group = ''
  const out: Row[] = []
  for (const option of optionsOf(el)) {
    if (option.hidden) continue
    const text = option.text.trim()
    const words = `${text} ${option.value}`.toLowerCase()
    if (!wanted.every(word => words.includes(word))) continue
    const parent = option.parentElement
    const heading = parent instanceof HTMLOptGroupElement ? parent.label : ''
    out.push({
      option,
      text,
      group: heading && heading !== group ? heading : undefined,
      disabled: option.disabled || (parent instanceof HTMLOptGroupElement && parent.disabled),
      chosen: el instanceof HTMLSelectElement ? option.selected
        : option.value === written && ofFieldsProvider(el, option),
      modelKey: resolveVariantKey(option.value) ? option.value : undefined,
    })
    group = heading
  }
  return out
}

/** The reasoning level behind the model in the open field (lib/modelPlace); an
 *  entry taken from the list is written with it. */
let level: string | null = null

/** A level is a word of some names as well ('mistral medium'): typed, it is one
 *  behind an entry's whole value, or where no entry holds all the words. */
function narrowed(el: Field, typed: string): Row[] {
  const { base, effort } = splitModelEffort(typed || el.value)
  level = effort
  if (!typed) return rowsOf(el)
  if (effort && !optionsOf(el).some(o => o.value.toLowerCase() === base.toLowerCase())) {
    const named = rowsOf(el, typed)
    if (named.length) {
      level = null
      return named
    }
  }
  return rowsOf(el, base)
}

async function open(el: Field, typed = '') {
  const found = narrowed(el, typed)
  if (!found.length) {
    close()
    return
  }
  rows.value = found
  field.value = el
  roleId.value = el.dataset.modelRole
  dir.value = getComputedStyle(el).direction || 'ltr'
  active.value = found.findIndex(r => r.chosen)
  place()
  el.setAttribute('aria-expanded', 'true')
  el.setAttribute('aria-controls', LIST_ID)
  mark()
  await nextTick()
  inWindow()
  entry()?.scrollIntoView?.({ block: 'nearest' })
}

function close() {
  const el = field.value
  if (!el) return
  field.value = null
  rows.value = []
  active.value = -1
  for (const name of ['aria-expanded', 'aria-controls', 'aria-activedescendant']) el.removeAttribute(name)
  emit('active', null)
}

function place() {
  const r = field.value!.getBoundingClientRect()
  const under = window.innerHeight - r.bottom - EDGE
  const over = r.top - EDGE
  const below = under >= ROOM || under >= over
  box.value = {
    minWidth: `${r.width}px`,
    maxHeight: `${Math.max(120, (below ? under : over) - 4)}px`,
    ...(below ? { top: `${r.bottom + 4}px` } : { bottom: `${window.innerHeight - r.top + 4}px` }),
    ...(dir.value === 'rtl' ? { right: `${window.innerWidth - r.right}px` } : { left: `${r.left}px` }),
  }
}

/** A list wider than the room beside the field moves back into the window. */
function inWindow() {
  const r = listEl.value?.getBoundingClientRect()
  if (!r) return
  const edge = dir.value === 'rtl' ? 'right' : 'left'
  const off = edge === 'left' ? r.right - window.innerWidth + EDGE : EDGE - r.left
  if (off > 0) box.value = { ...box.value, [edge]: `${Math.max(EDGE, parseFloat(String(box.value[edge])) - off)}px` }
}

function entry(): HTMLElement | null {
  return document.getElementById(`${LIST_ID}-${active.value}`)
}

function mark() {
  if (active.value >= 0) field.value?.setAttribute('aria-activedescendant', `${LIST_ID}-${active.value}`)
  else field.value?.removeAttribute('aria-activedescendant')
}

function choose(i: number) {
  const el = field.value
  const row = rows.value[i]
  if (!el || !row || row.disabled) return
  let changed: boolean
  if (el instanceof HTMLSelectElement) {
    changed = !row.option.selected
    row.option.selected = true
  } else {
    // The surface hears of every choice: two entries can carry the same value,
    // one per provider, and the event says which was taken.
    changed = true
    el.value = level ? `${row.option.value} ${level}` : row.option.value
  }
  close()
  if (!changed) return
  el.dispatchEvent(new CustomEvent('input', { bubbles: true, detail: { option: row.option } }))
  el.dispatchEvent(new Event('change', { bubbles: true }))
}

// --- the keyboard -----------------------------------------------------------

async function go(to: number, step: 1 | -1) {
  let i = to
  while (rows.value[i]?.disabled) i += step
  if (!rows.value[i]) return
  active.value = i
  mark()
  await nextTick()
  const el = entry()
  el?.scrollIntoView?.({ block: 'nearest' })
  emit('active', el)
}

let letters = ''
let lettersTimer: ReturnType<typeof setTimeout> | undefined

function toLetters(key: string) {
  clearTimeout(lettersTimer)
  lettersTimer = setTimeout(() => { letters = '' }, 700)
  letters += key.toLowerCase()
  const n = rows.value.length
  // The same letter again goes on to the next entry that begins with it.
  const from = active.value + (letters.length === 1 ? 1 : 0)
  for (let k = 0; k < n; k++) {
    const i = (Math.max(0, from) + k) % n
    if (!rows.value[i]!.disabled && rows.value[i]!.text.toLowerCase().startsWith(letters)) {
      void go(i, 1)
      return
    }
  }
}

function onKey(event: KeyboardEvent) {
  const el = fieldAt(event.target)
  if (!el || event.ctrlKey || event.metaKey) return
  const writing = el instanceof HTMLInputElement
  const last = rows.value.length - 1
  if (field.value !== el) {
    if (!(writing ? ['ArrowDown', 'ArrowUp'] : ['ArrowDown', 'ArrowUp', 'Enter', ' ', 'F4']).includes(event.key)) return
    void open(el)
  } else if (event.key === 'ArrowDown') void go(active.value + 1, 1)
  else if (event.key === 'ArrowUp') void go(active.value < 0 ? last : active.value - 1, -1)
  else if (event.key === 'Escape') close()
  else if (event.key === 'Enter' && active.value >= 0) choose(active.value)
  else if (event.key === 'Tab') {
    close()
    return
  } else if (writing) return
  else if (event.key === ' ' && !letters) choose(active.value)
  else if (event.key === 'Home') void go(0, 1)
  else if (event.key === 'End') void go(last, -1)
  else if (event.key.length === 1) toLetters(event.key)
  else return
  // The field's own list, and the page behind it: a Delete on the Canvas
  // removes a node, an Enter on a name opens its profile.
  event.preventDefault()
  event.stopPropagation()
}

/** What is typed into a field narrows its list; an entry taken from it, which
 *  `choose` reports with an event of its own, does not. */
function onInput(event: Event) {
  if (event instanceof CustomEvent || event.target !== document.activeElement) return
  if (!(event.target instanceof HTMLInputElement) || !datalists.has(event.target)) return
  void open(event.target, event.target.value)
}

// --- the pointer ------------------------------------------------------------

function onPointer(event: PointerEvent, i: number) {
  if (event.pointerType !== 'touch' && !rows.value[i]?.disabled) active.value = i
}

function toggle(el: Field) {
  el.focus({ preventScroll: true })
  if (field.value === el) close()
  else void open(el)
}

function onMouseDown(event: MouseEvent) {
  // The press comes before the focus it gives: the first one opens the list too.
  takeOver(event.target)
  const el = event.button === 0 ? fieldAt(event.target) : null
  if (!el) return
  // In a text field the press also sets the caret.
  if (el instanceof HTMLSelectElement) event.preventDefault()
  toggle(el)
}

let tapped: { el: Field; x: number; y: number } | null = null

function onTouchStart(event: TouchEvent) {
  const at = event.touches?.length === 1 ? event.touches[0]! : null
  const el = at && fieldAt(event.target)
  tapped = el ? { el, x: at.clientX, y: at.clientY } : null
}

/** A finger opens the browser's list with the click that follows its tap; taken
 *  here, no click follows. */
function onTouchEnd(event: TouchEvent) {
  const tap = tapped
  tapped = null
  const at = event.changedTouches[0]
  if (!tap || !at || tap.el instanceof HTMLInputElement) return
  if (Math.hypot(at.clientX - tap.x, at.clientY - tap.y) > TAP_SLACK) return
  event.preventDefault()
  if (!props.held()) toggle(tap.el)
}

function onOutside(event: Event) {
  if (!field.value || !(event.target instanceof Node)) return
  if (event.target === field.value || listEl.value?.contains(event.target)) return
  // The card beside an entry belongs to the list, and so does its button.
  if (event.target instanceof Element && event.target.closest('.info-card')) return
  close()
}

function onScroll(event: Event) {
  if (field.value && !(event.target instanceof Node && listEl.value?.contains(event.target))) onOutside(event)
}

function takeOver(el: EventTarget | null) {
  if (!(el instanceof HTMLInputElement) || !el.list || !namesModels([...el.list.options])) return
  datalists.set(el, el.list)
  el.removeAttribute('list')
  el.classList.add('lists-models')
}

function onFocusIn(event: FocusEvent) {
  takeOver(event.target)
}

function onFocusOut(event: FocusEvent) {
  if (event.target === field.value) close()
}

const capture = { capture: true } as const
onMounted(() => {
  document.addEventListener('mousedown', onMouseDown, capture)
  document.addEventListener('touchstart', onTouchStart, { capture: true, passive: true })
  document.addEventListener('touchend', onTouchEnd, { capture: true, passive: false })
  document.addEventListener('keydown', onKey, capture)
  document.addEventListener('input', onInput, capture)
  document.addEventListener('focusin', onFocusIn, capture)
  document.addEventListener('focusout', onFocusOut, capture)
  document.addEventListener('pointerdown', onOutside, capture)
  document.addEventListener('scroll', onScroll, { capture: true, passive: true })
  window.addEventListener('resize', close)
})
onBeforeUnmount(() => {
  clearTimeout(lettersTimer)
  document.removeEventListener('mousedown', onMouseDown, capture)
  document.removeEventListener('touchstart', onTouchStart, capture)
  document.removeEventListener('touchend', onTouchEnd, capture)
  document.removeEventListener('keydown', onKey, capture)
  document.removeEventListener('input', onInput, capture)
  document.removeEventListener('focusin', onFocusIn, capture)
  document.removeEventListener('focusout', onFocusOut, capture)
  document.removeEventListener('pointerdown', onOutside, capture)
  document.removeEventListener('scroll', onScroll, capture)
  window.removeEventListener('resize', close)
})
</script>

<style scoped>
.model-name-list {
  position: fixed;
  /* Over every layer a field can stand in, and under the card (InfoCard). */
  z-index: 10040;
  box-sizing: border-box;
  max-width: min(34rem, calc(100vw - 16px));
  padding: 0.25rem;
  overflow-y: auto;
  overscroll-behavior: contain;
  scrollbar-width: thin;
  scrollbar-color: var(--surface-4) transparent;
  background: var(--surface-2);
  border: 1px solid var(--surface-4);
  border-radius: 8px;
  box-shadow: 0 6px 22px rgba(0, 0, 0, 0.55);
}

.mnl-group {
  padding: 0.45rem 0.6rem 0.2rem;
  font-size: 0.7rem;
  color: rgba(255, 255, 255, 0.45);
}

.mnl-option {
  padding: 0.3rem 0.6rem;
  border-radius: 5px;
  font-size: 0.8rem;
  line-height: 1.35;
  color: rgba(255, 255, 255, 0.8);
  cursor: pointer;
}

.mnl-option.chosen { color: #fff; font-weight: 500; }
.mnl-option.active { background: var(--surface-4); }
.mnl-option[aria-disabled='true'] { color: rgba(255, 255, 255, 0.35); cursor: default; }

@media (pointer: coarse) {
  .mnl-option { padding-block: 0.6rem; }
}
</style>

<style>
/* The mark of a list on a text field, which the browser draws only for a list
   of its own, and there under the pointer alone. A surface that wants it to
   stand from the start writes the class itself. Over the field's own
   `background`, whose shorthand would take the mark away again. */
input.lists-models {
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 12 12' fill='none' stroke='white' stroke-opacity='.6' stroke-width='1.5'%3E%3Cpath d='M3 4.5 6 7.5 9 4.5'/%3E%3C/svg%3E") !important;
  background-repeat: no-repeat !important;
  background-position: right 0.5rem center !important;
  background-size: 12px !important;
  padding-right: 1.6rem !important;
}
input.lists-models::-webkit-calendar-picker-indicator { display: none !important; }
</style>
