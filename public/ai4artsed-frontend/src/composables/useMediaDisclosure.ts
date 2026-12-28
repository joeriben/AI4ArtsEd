import { ref, watch, type Ref } from 'vue'
import { HELD_ADDRESS, disclosedValue } from '@/lib/downloadMedia'

/** What the platform's own reader found in the delivered file (`read_media_disclosure`). */
export interface MediaDisclosure {
  /** Whether the file was there to be opened at all. */
  present: boolean
  marked: boolean
  description: string
  standard: string
  carrier: string
  digital_source_type: string
}

/**
 * The address the platform answers a file's AI-origin disclosure at, or '' where
 * there is no run to ask about.
 *
 * The medium's own address (`/api/media/<kind>/<run>[/<index>]`) is preferred
 * over a run id and a kind: a run that produced several pictures has one file
 * per index, and only the address says which of them is standing on the card.
 * Where a page hands an address that names no served file — a data: or blob:
 * URL it drew itself — there is nothing to open, and asking the run for "its
 * last file" instead would answer for a different picture than the one on the
 * card (Concept Algebra's result and reference cells share one run). The run
 * id arrives in several shapes on this platform — bare, or a path with the id
 * inside it — and only the id is meant; an upload (`/api/media/uploads/<id>`)
 * is nobody's run (`signOf` below asks for its marking at its own address).
 */
export function disclosureAddress(
  runId: string | null | undefined,
  mediaType: string | undefined,
  mediaUrl: string | undefined,
): string {
  return runAddress('disclosure', runId, mediaType, mediaUrl)
}

/** The same for what else the platform answers about one medium of a run:
 *  `sheet` is what its record says of it, for paper (lib/printBand.ts). */
export function runAddress(
  what: 'disclosure' | 'sheet',
  runId: string | null | undefined,
  mediaType: string | undefined,
  mediaUrl: string | undefined,
): string {
  let run = runId || ''
  let kind = mediaType || ''
  let index: string | undefined
  if (mediaUrl) {
    let path = ''
    try {
      path = new URL(mediaUrl, 'http://ai4artsed.invalid').pathname
    } catch {
      path = ''
    }
    const own = /^\/api\/media\/([^/?#]+)\/([^/?#]+)(?:\/(\d+))?/.exec(path)
    if (!own) return ''
    kind = own[1] || ''
    run = own[2] || ''
    index = own[3]
  }
  if (run.includes('/')) run = run.match(/(run_[^/]+)/)?.[1] || run
  if (!run.startsWith('run_')) return ''
  const query = kind ? `?type=${encodeURIComponent(kind)}` : ''
  return `/api/media/${what}/${encodeURIComponent(run)}${index !== undefined ? `/${index}` : ''}${query}`
}

/**
 * The AI-Origin Disclosure (EU AI Act Art. 50), read out of the DELIVERED file
 * of a run. Art. 50 asks for the disclosure to travel WITH the medium, so what
 * is shown is not what the page believes was written: the server opens the
 * file and reports what is in it — including nothing, where the file carries
 * none. Lay in `views/x2x_flow.vue` from 2026-08-15, for the back
 * of the flow's own inspect layer alone; since 2026-09-22 it is read here, for
 * the back of every surface.
 *
 * Read only while `active`: a card back is rendered face down under every
 * card of a grid, and one request per card at mount is what that avoids. A
 * late answer to a question no longer asked is dropped.
 */
export function useMediaDisclosure(
  runId: Ref<string | null | undefined>,
  mediaType: Ref<string | undefined>,
  mediaUrl: Ref<string | undefined>,
  active: Ref<boolean>,
) {
  const disclosure = ref<MediaDisclosure | null>(null)
  /** Which address the current read-out belongs to. */
  let asked = ''

  watch(
    [runId, mediaType, mediaUrl, active],
    async () => {
      if (!active.value) return
      const address = disclosureAddress(runId.value, mediaType.value, mediaUrl.value)
      if (address === asked) return
      asked = address
      disclosure.value = null
      if (!address) return
      try {
        const r = await fetch(address)
        if (!r.ok || asked !== address) return
        const d = await r.json()
        if (asked !== address) return
        disclosure.value = {
          present: !!d.present,
          marked: !!d.marked,
          description: String(d.description || ''),
          standard: String(d.standard || ''),
          carrier: String(d.carrier || ''),
          digital_source_type: String(d.digital_source_type || ''),
        }
      } catch {
        // No read-out. The back stands without the row rather than with a wrong one.
      }
    },
    { immediate: true },
  )

  return { disclosure }
}

/** The icon a medium calls for (components/AiSign.vue). */
export type Sign = 'generated' | 'modified'

/** What was found out about a file on the server. The bytes under an address
 *  do not change, and a grid asks for the same one on its card and at size. */
const told = new Map<string, Promise<Sign | null>>()

function once(address: string, ask: () => Promise<Sign | null>): Promise<Sign | null> {
  let answer = told.get(address)
  if (!answer) {
    answer = ask()
    told.set(address, answer)
    answer.catch(() => told.delete(address))
  }
  return answer
}

async function asked(address: string): Promise<Response> {
  const answer = await fetch(address)
  if (!answer.ok) throw new Error(`${answer.status} ${answer.statusText}`)
  return answer
}

async function askServer(address: string): Promise<Sign | null> {
  const { sign } = await (await asked(address)).json()
  return sign === 'generated' || sign === 'modified' ? sign : null
}

/** The value the bytes themselves carry. Bytes without one get no icon: they
 *  may be a photograph somebody is just bringing in, or one found on Wikimedia
 *  Commons. A voice calculated from rules says so in them and gets none. */
async function readBytes(address: string): Promise<Sign | null> {
  const value = await disclosedValue(await (await asked(address)).blob())
  if (value?.endsWith('/compositeWithTrainedAlgorithmicMedia')) return 'modified'
  return value?.endsWith('/trainedAlgorithmicMedia') ? 'generated' : null
}

/** Which icon the medium at this address gets, or null for none. */
export async function signOf(url: string): Promise<Sign | null> {
  if (HELD_ADDRESS.test(url)) return readBytes(url)
  const { origin, pathname } = new URL(url, window.location.origin)
  if (origin !== window.location.origin) return null
  const upload = /^\/api\/media\/uploads\/([^/]+)/.exec(pathname)?.[1]
  const address = upload
    ? `/api/media/uploads/${upload}/disclosure`
    : disclosureAddress(null, undefined, url)
  if (address) return once(address, () => askServer(address))
  // What the chain sang, and only that, lies there; a stack of songs loads
  // none of them before somebody presses play (PlayerStack).
  if (pathname.startsWith('/api/parrot/sung/')) return 'generated'
  return once(url, () => readBytes(url))
}

/** Whether a picture or a film is somebody's own, one that was found, or made
 *  out of one: what comes of it is edited and not generated
 *  (media_ref.is_own_picture). One that cannot be asked counts as generated. */
export async function isOwnPicture(url: string): Promise<boolean> {
  try {
    return (await signOf(url)) !== 'generated'
  } catch {
    return false
  }
}
