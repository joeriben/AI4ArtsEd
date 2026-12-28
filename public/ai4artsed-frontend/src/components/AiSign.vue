<!--
  AiSign: "AI GENERATED" or "AI MODIFIED" at a medium the platform shows, where
  the course leader has it switched on (components/LeaderSettings.vue; PART 36,
  section 12). Nothing at all where it is off.

  Stand it BEHIND the medium in the same parent, or before a player with
  `at="row"`. It finds the medium itself (the nearest img, video, audio or
  model-viewer before it) and measures where the picture is actually painted,
  so it goes by the picture and not by the empty border `object-fit: contain`
  leaves. It takes no clicks: what lies under it stays the medium's.

  - `medium` (default): at the picture, the film or the 3D view, in the form
    the course leader chose: a chip bottom right in it, or a band below it.
    The band gets its room from a padding under the medium, which this
    component sets and takes away again; a canvas laid over the medium gets
    the same one.
  - `row`: a line of its own above a player
  - `above`: above a player whose box is laid out as a row

  Which sign it is stands in the file (the IPTC value of the AI-origin
  disclosure); a photograph somebody brought in has none and gets none. The
  sizes are the ones the server gives the file (services/ai_sign). The file
  itself is not touched.
-->
<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue'
import { disclosureAddress, signOf, type Sign } from '@/composables/useMediaDisclosure'
import { signWish } from '@/lib/aiSign'
import generatedBlack from '@/assets/ai-sign/ai_generated_black.svg'
import generatedWhite from '@/assets/ai-sign/ai_generated_white.svg'
import modifiedBlack from '@/assets/ai-sign/ai_modified_black.svg'
import modifiedWhite from '@/assets/ai-sign/ai_modified_white.svg'

const props = withDefaults(
  defineProps<{ src?: string | null; at?: 'medium' | 'row' | 'above' }>(),
  { src: null, at: 'medium' },
)

const LETTERS = {
  generated: { black: generatedBlack, white: generatedWhite, ratio: 1146.43 / 128.63 },
  modified: { black: modifiedBlack, white: modifiedWhite, ratio: 993.41 / 128.63 },
}
/** Height of the letters, as a share of the side a square of the same area
 *  has, and never lower, in px. */
const TALL = 0.018
const LEAST_TALL = 7
/** Everything around the letters, in heights of theirs. */
const MARGIN = 1.2
const CHIP_PAD = { x: 0.85, y: 0.6 }
const BAND = 3.2
/** The band keeps its right end free, in px: a card on the board has the
 *  corner there that resizes it. */
const LEAST_END = 18
/** A film with a control bar: the strip the browsers leave free below the
 *  timeline, in px. The chip goes in there and leaves the timeline alone. */
const UNDER_TIMELINE = { tall: 17, gap: 3 }
/** A miniature narrower than this has no room for letters anybody can read. */
const LEAST_PICTURE = 104
/** Beside a player: the height of the letters. */
const LINE_TALL = 8

const sign = ref<Sign | null>(null)
const tone = ref<'black' | 'white'>('white')
interface Place { left: number; top: number; width: number; height: number; tall: number; round?: string }
const place = ref<Place | null>(null)
const el = ref<HTMLElement | null>(null)
/** How it stands here, or null where the course leader has it off. */
const look = computed(() => {
  const form = signWish()?.form ?? null
  return form && props.at !== 'medium' ? props.at : form
})

/** The medium the sign belongs to: the nearest one before it. */
let medium: HTMLElement | null = null
/** What carries the room for the band: the medium, and a canvas over it. */
let padded: HTMLElement[] = []
let sizes: ResizeObserver | null = null

let turn = 0
watch([() => props.src, look], async () => {
  const mine = ++turn
  const url = props.src
  sign.value = null
  place.value = null
  leave()
  if (!url || !look.value) return giveBack()
  let found: Sign | null
  try {
    found = await signOf(url)
  } catch {
    // The file could not be asked. What a run made is generated; whose any
    // other medium is stays open, and it stands without a sign.
    found = disclosureAddress(null, undefined, url) ? 'generated' : null
  }
  if (mine !== turn) return
  sign.value = found
  // The room for a band stays until here: from one picture to the next in
  // the same place nothing moves.
  if (!found || look.value !== 'band') giveBack()
  if (!found || look.value === 'row') return
  await nextTick()
  if (mine === turn) stay()
}, { immediate: true })

function stay() {
  const over: HTMLElement[] = []
  let before = el.value?.previousElementSibling ?? null
  while (before && !/^(IMG|VIDEO|AUDIO|MODEL-VIEWER)$/i.test(before.tagName)) {
    if (before instanceof HTMLCanvasElement) over.push(before)
    before = before.previousElementSibling
  }
  if (!(before instanceof HTMLElement)) return giveBack()
  medium = before
  if (!padded.includes(medium)) giveBack()
  if (look.value === 'band') padded = [medium, ...over]
  medium.addEventListener('load', settle)
  medium.addEventListener('loadedmetadata', settle)
  medium.addEventListener('loadeddata', settle)
  if (typeof ResizeObserver !== 'undefined') {
    // The boxes around it as well, up to the one the sign is placed in: a
    // centred medium moves when one of them grows.
    sizes = new ResizeObserver(settle)
    const last = medium.offsetParent
    for (let box: Element | null = medium; box; box = box === last ? null : box.parentElement) sizes.observe(box)
  }
  settle()
}

function leave() {
  medium?.removeEventListener('load', settle)
  medium?.removeEventListener('loadedmetadata', settle)
  medium?.removeEventListener('loadeddata', settle)
  sizes?.disconnect()
  sizes = null
  medium = null
}
function noRoom() {
  for (const held of padded) held.style.removeProperty('padding-bottom')
}
function giveBack() {
  noRoom()
  padded = []
}
onBeforeUnmount(() => {
  turn += 1
  leave()
  giveBack()
})

const roomUnder = (m: HTMLElement) => parseFloat(m.style.paddingBottom) || 0

/** Where the picture is painted inside the element: its place and size in px,
 *  and how many of them one pixel of the picture takes. Null for a picture
 *  that is not there yet; its `load` comes back to `settle`. */
function painted(m: HTMLElement) {
  const box = { width: m.clientWidth, height: m.clientHeight - roomUnder(m) }
  const picture = m instanceof HTMLImageElement
    ? { width: m.naturalWidth, height: m.naturalHeight }
    : m instanceof HTMLVideoElement
      ? { width: m.videoWidth, height: m.videoHeight }
      : null
  if (picture && !picture.width) return null
  let shown = box
  let scale = 1
  if (picture) {
    const fits = [box.width / picture.width, box.height / picture.height] as const
    const cover = getComputedStyle(m).objectFit === 'cover'
    scale = cover ? Math.max(...fits) : Math.min(...fits)
    shown = {
      width: Math.min(box.width, picture.width * scale),
      height: Math.min(box.height, picture.height * scale),
    }
  }
  return {
    picture, box, scale, ...shown,
    left: (box.width - shown.width) / 2,
    top: (box.height - shown.height) / 2,
  }
}

function settle() {
  const m = medium
  const kind = sign.value
  if (!m || !kind || !m.offsetWidth) return
  const { ratio } = LETTERS[kind]
  if (look.value === 'above') {
    const width = LINE_TALL * ratio
    place.value = {
      left: m.offsetLeft + m.offsetWidth - width,
      top: Math.max(4, m.offsetTop - LINE_TALL - 9),
      width,
      height: LINE_TALL,
      tall: LINE_TALL,
    }
    return
  }
  const tallIn = (at: { width: number; height: number }) => Math.min(
    Math.max(Math.sqrt(at.width * at.height) * TALL, LEAST_TALL), (at.width * 0.6) / ratio)
  let at = painted(m)
  if (!at) return
  // A picture the band made this narrow may have had room for letters: what
  // counts is its width without the band.
  if (at.width < LEAST_PICTURE && roomUnder(m)) {
    noRoom()
    at = painted(m)
    if (!at) return
  }
  if (at.width < LEAST_PICTURE) {
    place.value = null
    return
  }
  const corner = { left: m.offsetLeft + m.clientLeft, top: m.offsetTop + m.clientTop }

  if (look.value === 'band') {
    // The room makes the picture smaller where its box is fixed, and a smaller
    // picture needs less room: within a pixel it holds.
    for (let i = 0; i < 4; i += 1) {
      const room = Math.round(tallIn(at) * BAND)
      if (Math.abs(room - roomUnder(m)) <= 1) break
      for (const held of padded) held.style.paddingBottom = `${room}px`
      at = painted(m)
      if (!at) return
    }
    const css = getComputedStyle(m)
    const atEnd = at.top < 1 && at.left < 1
    tone.value = 'white'
    place.value = {
      left: corner.left + at.left,
      top: corner.top + at.top + at.height,
      width: at.width,
      height: roomUnder(m),
      tall: tallIn(at),
      // The band ends where the medium ends, with its corners.
      round: atEnd ? `0 0 ${css.borderBottomRightRadius} ${css.borderBottomLeftRadius}` : undefined,
    }
    return
  }

  const lines = 1 + 2 * CHIP_PAD.y
  const played = m instanceof HTMLVideoElement && m.controls
  const tall = played ? Math.min(tallIn(at), UNDER_TIMELINE.tall / lines) : tallIn(at)
  const width = tall * (ratio + 2 * CHIP_PAD.x)
  const height = tall * lines
  const left = at.left + at.width - width - tall * MARGIN
  const top = at.top + at.height - height - (played ? UNDER_TIMELINE.gap : tall * MARGIN)
  if (at.picture) {
    // The same corner in the picture's own pixels.
    tone.value = toneUnder(m as HTMLImageElement | HTMLVideoElement, {
      x: (left - (at.box.width - at.picture.width * at.scale) / 2) / at.scale,
      y: (top - (at.box.height - at.picture.height * at.scale) / 2) / at.scale,
      width: width / at.scale,
      height: height / at.scale,
    })
  }
  place.value = { left: corner.left + left, top: corner.top + top, width, height, tall }
}

/** Black letters on a light ground, white ones on a dark one. */
function toneUnder(
  from: HTMLImageElement | HTMLVideoElement,
  spot: { x: number; y: number; width: number; height: number },
): 'black' | 'white' {
  const canvas = document.createElement('canvas')
  canvas.width = 20
  canvas.height = 4
  const ctx = canvas.getContext('2d', { willReadFrequently: true })
  if (!ctx) return 'white'
  // What is transparent shows the dark surface of the platform.
  ctx.fillStyle = '#000'
  ctx.fillRect(0, 0, 20, 4)
  try {
    ctx.drawImage(from, spot.x, spot.y, spot.width, spot.height, 0, 0, 20, 4)
    const { data } = ctx.getImageData(0, 0, 20, 4)
    let light = 0
    for (let i = 0; i < data.length; i += 4) {
      light += 0.299 * data[i]! + 0.587 * data[i + 1]! + 0.114 * data[i + 2]!
    }
    return light / (data.length / 4) >= 128 ? 'black' : 'white'
  } catch {
    // A picture of another host does not let itself be read.
    return 'white'
  }
}

const style = computed(() => {
  if (look.value === 'row') return undefined
  const at = place.value
  return at
    ? {
        left: `${at.left}px`, top: `${at.top}px`, width: `${at.width}px`, height: `${at.height}px`,
        paddingInlineEnd: look.value === 'band' ? `${Math.max(at.tall * MARGIN, LEAST_END)}px` : undefined,
        borderRadius: look.value === 'band' ? at.round : undefined,
      }
    : { visibility: 'hidden' as const, width: '0' }
})
const tall = computed(() => (look.value === 'row' ? LINE_TALL : place.value?.tall ?? 0))
</script>

<template>
  <span v-if="sign" ref="el" class="ai-sign" :class="[look, tone]" :style="style" dir="ltr">
    <img
      :src="LETTERS[sign][tone]"
      :alt="`AI ${sign}`"
      :style="{ height: `${tall}px`, width: `${tall * LETTERS[sign].ratio}px` }"
      draggable="false"
    />
  </span>
</template>

<style scoped>
.ai-sign {
  position: absolute;
  display: flex;
  align-items: center;
  justify-content: flex-end;
  /* No z-index: it lies over the medium before it, and what a page lays there
     after it (a caption, the corner that resizes a card) lies over the sign. */
  pointer-events: none;
}
.ai-sign > img {
  display: block;
  flex: none;
  max-width: none;
}
.ai-sign.chip {
  justify-content: center;
  border-radius: 999px;
  background: rgba(0, 0, 0, 0.5);
}
.ai-sign.chip.black {
  background: rgba(255, 255, 255, 0.5);
}
.ai-sign.band {
  background: var(--surface-1);
}
/* A line of its own above the player, at its right end. */
.ai-sign.row {
  position: static;
  align-self: flex-end;
  flex: none;
  margin: 0 0 9px auto;
}
</style>
