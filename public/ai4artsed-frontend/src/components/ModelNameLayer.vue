<!--
  ModelNameLayer — every model's name on the platform opens the model's card.

  The ground rule (2026-12-19): no model's name is shown anywhere without it.
  A rule that each surface has to remember is kept by some of them, so the card
  does not hang on the surfaces. It hangs here, once, mounted in App.vue, and
  asks what stands under the pointer:

  1. A name that says which model it is (`data-model-key`, set by
     `components/ModelName.vue` and `components/ModelAxisLabel.vue`).
  2. The chosen entry of a drop-down list, and the entry of a settings field;
     while the list stands open, each of its entries (`ModelNameList`).
  3. Any text that names a model the models layer holds
     (`lib/modelNames.ts`): a status line, an error, a paragraph.

  A surface that prints a name in a way nobody thought of is covered by 3
  without knowing of it. That every name the platform prints IS one the layer
  holds is checked by lib/__tests__/modelNames.platform.spec.ts.

  What opens it: a resting pointer, the keyboard focus, a long press; and a tap
  where the name is not part of something that takes the tap itself. The card
  is the platform's (`InfoCard`, `InfoCardFacts`), the gesture `useInfoCard`,
  and its button opens the profile (`ModelSteckbrief`). A field that brings its
  own card for its model (`data-own-card`: a model chip, a model disc) keeps it,
  because that card also says the route, the size or the time.
-->
<template>
  <InfoCard
    :open="!!shown"
    :x="x"
    :y="y"
    :above="above"
    :side="side"
    interactive
    @enter="keep"
    @leave="dismiss"
  >
    <InfoCardFacts v-if="shown" :info="shown" @opened="close" />
  </InfoCard>
  <ModelNameList :held="() => byTouch && !!shown" @active="onListEntry" />
</template>

<script setup lang="ts">
import { onBeforeUnmount, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import InfoCard from '@/components/InfoCard.vue'
import InfoCardFacts from '@/components/InfoCardFacts.vue'
import ModelNameList from '@/components/ModelNameList.vue'
import type { ChipInfo } from '@/components/ChipSelect.vue'
import { useInfoCard, type CardAnchor } from '@/composables/useInfoCard'
import { modelNamesIn, resolveVariantKey, useModelRegister } from '@/composables/useModelRegister'
import { openModelSteckbrief } from '@/composables/useModelSteckbrief'
import type { NameHit } from '@/lib/modelNames'

const { t } = useI18n()
const register = useModelRegister()
const { shown, x, y, above, side, enter, leave, keep, dismiss, close, down, up, show, consumePress } =
  useInfoCard<ChipInfo>()

interface Named {
  /** The same name is the same object, so a pointer moving within it does not
   *  start the waiting time again. */
  at: CardAnchor
  info: ChipInfo
  /** The element the name stands in. */
  el: Element
}

const EXPLICIT = '[data-model-key]'
/** The card is the answer, and the profile is the longer answer: neither opens
 *  another card over itself. */
const ANSWERS = '.info-card, .steckbrief-body'
const TAKES_THE_TAP =
  'a, button, input, select, textarea, label, summary, option, [role="button"], [role="option"], [contenteditable="true"]'

/** A label a little off the glyphs is still that label. */
const SLACK = 3

const marks = new WeakMap<Text, { text: string; hits: NameHit[]; anchors: (CardAnchor | null)[] }>()
const infos = new WeakMap<Element, { key: string; named: Named }>()

function contains(r: DOMRect, px: number, py: number): boolean {
  return px >= r.left - SLACK && px <= r.right + SLACK && py >= r.top - SLACK && py <= r.bottom + SLACK
}

function infoOf(keys: string[], name: string, roleId?: string | null): ChipInfo {
  const all = keys.map(k => register.infoFor(k, name, t, roleId)).filter((i): i is ChipInfo => !!i)
  const first = all[0]
  if (!first) return { name }
  if (all.length === 1) return first
  // A generation named without a size: what holds for each of its members.
  const info: ChipInfo = { name, anySize: true }
  if (all.every(i => i.line === first.line)) info.line = first.line
  if (all.every(i => i.mark?.level === first.mark?.level)) info.mark = first.mark
  if (first.modelKey) info.modelKey = first.modelKey
  return info
}

/** An element that stands for one model as a whole. */
function whole(el: Element, keys: string[], name: string, roleId?: string | null): Named {
  const key = `${keys.join(' ')}|${name}|${roleId ?? ''}`
  const known = infos.get(el)
  if (known?.key === key) return known.named
  const named = { at: el as HTMLElement, el, info: infoOf(keys, name, roleId) }
  // Before the register has arrived there is nothing to keep.
  if (named.info.modelKey) infos.set(el, { key, named })
  return named
}

/** What a control shows as its chosen model: the value where it is an id, else
 *  the words of the entry. */
function inControl(el: HTMLSelectElement | HTMLInputElement): Named | null {
  const words = (el instanceof HTMLSelectElement ? el.selectedOptions[0]?.text ?? '' : el.value).trim()
  const named = resolveVariantKey(el.value) ? [el.value] : modelNamesIn(words)[0]?.keys
  if (!named) return null
  return whole(el, named, words, el.dataset.modelRole)
}

function inText(el: Element, px: number, py: number): Named | null {
  for (const node of el.childNodes) {
    if (node.nodeType !== Node.TEXT_NODE) continue
    const textNode = node as Text
    let mark = marks.get(textNode)
    if (!mark || mark.text !== textNode.data) {
      const hits = modelNamesIn(textNode.data)
      mark = { text: textNode.data, hits, anchors: hits.map(() => null) }
      if (hits.length) marks.set(textNode, mark)
    }
    for (const [i, hit] of mark.hits.entries()) {
      const range = document.createRange()
      range.setStart(textNode, hit.start)
      range.setEnd(textNode, hit.end)
      const box = [...range.getClientRects()].find(r => contains(r, px, py))
      if (!box) continue
      const at = mark.anchors[i] ?? {
        get isConnected() { return textNode.isConnected },
        dir: getComputedStyle(el).direction,
        beside: el.closest('[data-card-beside]'),
        // A name broken over two lines: the card stands at the part pointed at
        // first.
        getBoundingClientRect: () => range.getClientRects()[0] ?? range.getBoundingClientRect(),
      }
      mark.anchors[i] = at
      return { at, el, info: infoOf(hit.keys, mark.text.slice(hit.start, hit.end)) }
    }
  }
  return null
}

function namedAt(target: EventTarget | null, px: number, py: number): Named | null {
  if (!(target instanceof Element) || target.closest(ANSWERS)) return null
  const explicit = target.closest<HTMLElement | SVGElement>(EXPLICIT)
  if (explicit?.dataset.modelKey) {
    const name = (explicit.dataset.modelName || explicit.textContent || '').trim()
    const key = explicit.dataset.modelKey
    // A run can report two files at once ('… + …'); the words then say which
    // model they belong to.
    const keys = resolveVariantKey(key) ? [key] : modelNamesIn(name)[0]?.keys ?? [key]
    return whole(explicit, keys, name, explicit.dataset.modelRole)
  }
  if (target.closest('[data-own-card]')) return null
  if (target instanceof HTMLSelectElement || target instanceof HTMLInputElement) return inControl(target)
  if (target instanceof HTMLTextAreaElement) return null
  const svgText = target.closest('text')
  if (svgText) {
    const words = (svgText.textContent || '').trim()
    const hits = modelNamesIn(words)
    // A formula can name several ('a·CLIP + b·T5'): then the one pointed at.
    if (hits.length > 1) return inText(target, px, py)
    const hit = hits[0]
    return hit ? whole(svgText, hit.keys, words.slice(hit.start, hit.end)) : null
  }
  return inText(target, px, py)
}

// --- the pointer ------------------------------------------------------------

let current: CardAnchor | null = null
/** What the last press came from: a click does not say it in every browser. */
let byTouch = false

function rest(named: Named | null, event: Event) {
  const at = named?.at ?? null
  if (at === current) return
  current = at
  if (named) enter(named.info, event, named.at)
  else leave()
}

function onMove(event: PointerEvent) {
  if (event.pointerType === 'touch') return
  // On the way from the name to its card, and on the card itself.
  if (event.target instanceof Element && event.target.closest('.info-card')) {
    current = null
    return
  }
  // A button held down is a drag, not a question.
  rest(event.buttons ? null : namedAt(event.target, event.clientX, event.clientY), event)
}

function onOut(event: PointerEvent) {
  if (event.pointerType !== 'touch' && !event.relatedTarget) rest(null, event)
}

// --- the finger -------------------------------------------------------------

function onDown(event: PointerEvent) {
  byTouch = event.pointerType === 'touch'
  if (!byTouch) return
  const named = namedAt(event.target, event.clientX, event.clientY)
  if (named) down(named.info, event, named.at)
}

function onUp(event: PointerEvent) {
  if (event.pointerType === 'touch') up()
}

function onClick(event: MouseEvent) {
  // The click that ends a long press belongs to the press.
  if (consumePress()) {
    event.preventDefault()
    event.stopPropagation()
    return
  }
  const target = event.target
  if (!(target instanceof Element) || target.closest(TAKES_THE_TAP)) return
  if (window.getSelection()?.toString()) return
  const named = namedAt(target, event.clientX, event.clientY)
  if (!named) return
  current = named.at
  show(named.info, named.at, byTouch)
}

// --- the keyboard -----------------------------------------------------------

function onFocusIn(event: FocusEvent) {
  const el = event.target
  if (!(el instanceof Element) || !el.matches(EXPLICIT) || !el.matches(':focus-visible')) return
  rest(namedAt(el, 0, 0), event)
}

function onFocusOut(event: FocusEvent) {
  if (event.target instanceof Element && event.target.matches(EXPLICIT)) rest(null, event)
}

/** The entry the keyboard stands on in an open list. */
function onListEntry(el: HTMLElement | null) {
  const r = el?.getBoundingClientRect()
  rest(el && r ? namedAt(el, r.left + r.width / 2, r.top + r.height / 2) ?? namedAt(el, r.left + 16, r.top + r.height / 2) : null, new Event('focus'))
}

function onKey(event: KeyboardEvent) {
  if (event.key === 'Escape' && shown.value) {
    close()
    return
  }
  const el = event.target
  if (event.key !== 'Enter' || !(el instanceof Element) || !el.matches(EXPLICIT)) return
  const named = namedAt(el, 0, 0)
  if (!named?.info.modelKey) return
  close()
  openModelSteckbrief({ modelKey: named.info.modelKey, roleId: named.info.roleId ?? null })
}

/** The card stands at fixed coordinates; what it belongs to has moved away. */
function onScroll(event: Event) {
  if (!shown.value) return
  if (event.target instanceof Element && event.target.closest('.info-card')) return
  current = null
  close()
}

const passive = { passive: true } as const
onMounted(() => {
  document.addEventListener('pointermove', onMove, passive)
  document.addEventListener('pointerout', onOut, passive)
  document.addEventListener('pointerdown', onDown, passive)
  document.addEventListener('pointerup', onUp, passive)
  document.addEventListener('pointercancel', onUp, passive)
  document.addEventListener('click', onClick, true)
  document.addEventListener('focusin', onFocusIn)
  document.addEventListener('focusout', onFocusOut)
  document.addEventListener('keydown', onKey)
  document.addEventListener('scroll', onScroll, { passive: true, capture: true })
})
onBeforeUnmount(() => {
  document.removeEventListener('pointermove', onMove)
  document.removeEventListener('pointerout', onOut)
  document.removeEventListener('pointerdown', onDown)
  document.removeEventListener('pointerup', onUp)
  document.removeEventListener('pointercancel', onUp)
  document.removeEventListener('click', onClick, true)
  document.removeEventListener('focusin', onFocusIn)
  document.removeEventListener('focusout', onFocusOut)
  document.removeEventListener('keydown', onKey)
  document.removeEventListener('scroll', onScroll, true)
})
</script>
