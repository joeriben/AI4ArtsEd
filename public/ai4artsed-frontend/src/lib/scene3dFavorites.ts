/**
 * What the 3D window takes out of the favourites (components/Scene3dEditor.vue):
 * a generated 3D object as it is, a picture and a film on a sheet.
 */
import axios from 'axios'
import { keptOutput, modelPicture, wordsOfRun, type RunData } from '@/composables/useMaterialIntake'
import type { Flat } from '@/lib/scene3dSheets'

export type OwnKind = '3d' | Flat

const KINDS: Record<string, OwnKind> = { '3d': '3d', image: 'image', video: 'video', composition: 'video' }
export const ownKindOf = (mediaType: string): OwnKind | undefined => KINDS[mediaType]

/** A thing somebody drew into the library of the window: where it lies, and
 *  what it came from. */
export interface OwnThing {
  /** The run that made it. */
  id: string
  kind: OwnKind
  src: string
  /** A small picture of it; '' where there is none. */
  thumb: string
  /** The words it was made from. */
  prompt: string
  /** What made it, as the surface names it, and when. */
  madeBy: string
  madeAt: string
  /** Kept out of this window: it comes in as it stood there, in its own size. */
  kept?: boolean
}

/** What made a run of this window (KEPT_CONFIG in routes/scene3d_routes.py). */
const WINDOW = 'scene3d'

/** Looks up a favourite. Fails with what the server says. */
export async function ownThing(
  runId: string,
  mediaType: string,
  nameOf: (config: string) => string,
): Promise<OwnThing> {
  const { data } = await axios.get<RunData>(`/api/favorites/${runId}/restore`)
  const out = keptOutput(data, mediaType)
  const kind = ownKindOf(mediaType)
  if (!out?.url || !kind || ownKindOf(out.type ?? '') !== kind) throw new Error(`${runId}: ${mediaType}`)
  const picture = kind === 'image' ? out.url : kind === '3d' ? modelPicture(data) : ''
  return {
    id: runId,
    kind,
    src: out.url,
    thumb: picture && `${picture}/thumb`,
    prompt: wordsOfRun(data),
    madeBy: data.schema && data.schema !== 'unknown' ? nameOf(data.schema) : '',
    madeAt: typeof data.timestamp === 'string' ? data.timestamp : '',
    ...(data.schema === WINDOW ? { kept: true } : {}),
  }
}
