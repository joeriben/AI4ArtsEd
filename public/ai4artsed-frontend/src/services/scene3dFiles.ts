/**
 * The scene of the 3D window (components/Scene3dEditor.vue) on its way to the
 * server (devserver/my_app/routes/scene3d_routes.py): kept as a run of its own,
 * rendered by Blender, or brought back as a Blender file (2026-12-19). Each call
 * rejects shaped as the window reads a refusal, the payload under
 * `response.data`.
 */
import { postStreamedRun } from '@/services/directRun'
import { apiBase } from '@/services/labApi'

/** Things of the scene as one model (binary glTF) and a picture of them, as
 *  every 3D result is. */
export interface KeptFile {
  mesh: Blob
  still: Blob
  names: string[]
  /** Whether a picture or a film somebody brought in stands among them. */
  own?: boolean
}

/** An even layer of clouds (lib/scene3dSky.ts). Light is counted as Blender
 *  counts it: red, green, blue. */
export interface CloudLayer {
  /** How much of the sky lies behind it, above 0 and up to 1. */
  share: number
  /** The light it gives off straight above; at the horizon it is a third. */
  overhead: [number, number, number]
  /** The light of the sun in the middle of the spot it makes behind it, and how
   *  far from there it has fallen to a third, in degrees. */
  spot: [number, number, number]
  wide: number
}

/** How the scene is seen: the camera, the sun, the clouds, the floor, and the
 *  shape of the picture. */
export interface SceneView {
  eye: {
    /** The world matrix of the camera, column by column. */
    matrix: number[]
    /** The upright angle, in degrees. */
    fov: number
    /** How far the picture lies beside the line of sight, with its height as one. */
    shift: number
    /** The focal length in millimetres, on a frame 36 millimetres along its
     *  longer side. */
    lens?: number
  }
  light: { direction: number; height: number }
  clouds: CloudLayer | null
  /** What covers the floor, by its id in the library. */
  ground: string
  /** What all light is multiplied by (lib/scene3dSky.ts). */
  exposure: number
  size: [wide: number, high: number]
  /** The camera travelling (lib/scene3dPath.ts), for the Blender file alone. */
  path?: SceneTravel | null
}
/** A travel picture by picture: so many a second, each with where the camera
 *  stands (its world matrix, column by column) and its focal length. */
export interface SceneTravel {
  rate: number
  frames: { matrix: number[]; lens: number }[]
}
/** The camera travelling through the scene, as the window wrote it, and the
 *  names of what stands in it. */
export interface SceneFilm {
  video: Blob
  ending: 'mp4' | 'webm'
  names: string[]
  own?: boolean
}
export interface SeenScene extends KeptFile {
  view: SceneView
}

const formOf = ({ mesh, still, names, own, view }: KeptFile & { view?: SceneView }, deviceId = '') => {
  const form = new FormData()
  form.append('mesh', mesh, 'scene.glb')
  form.append('still', still, 'scene.jpg')
  form.append('names', names.join(', '))
  if (own) form.append('own_picture', 'true')
  if (view) form.append('view', JSON.stringify(view))
  if (deviceId) form.append('device_id', deviceId)
  return form
}

async function sent(path: string, body: FormData): Promise<Response> {
  const res = await fetch(`${apiBase()}/api/flow/scene3d/${path}`, { method: 'POST', body, credentials: 'include' })
  if (res.ok) return res
  const data = await res.json().catch(() => ({}))
  throw Object.assign(new Error(data.error || res.statusText), { response: { status: res.status, data } })
}

/** The scene, or single things of it, as a 3D result. */
export const keepScene = async (kept: KeptFile, deviceId: string): Promise<{ run_id: string; mesh: string; still: string }> =>
  (await sent('keep', formOf(kept, deviceId))).json()

/** The scene as Blender renders it. It waits for the card, hence the stream.
 *  Aborting `signal` ends Blender. */
export const renderScene = async (seen: SeenScene, deviceId: string, signal?: AbortSignal) =>
  (await postStreamedRun<{ run_id: string; image: string }>('/api/flow/scene3d/render', formOf(seen, deviceId), { baseUrl: apiBase(), signal })).data

/** The camera travelling through the scene, as a video run. It waits for the
 *  check, which takes the card, hence the stream. Aborting `signal` ends it: the
 *  server keeps nothing of a video whose check it ended. */
export async function keepFilm({ video, ending, names, own }: SceneFilm, deviceId: string, signal?: AbortSignal) {
  const form = new FormData()
  form.append('film', video, `scene.${ending}`)
  form.append('names', names.join(', '))
  if (own) form.append('own_picture', 'true')
  form.append('device_id', deviceId)
  return (await postStreamedRun<{ run_id: string; video: string }>('/api/flow/scene3d/film', form, { baseUrl: apiBase(), signal })).data
}

/** The scene as a Blender file. */
export const blendFile = async (seen: SeenScene): Promise<Blob> => (await sent('blend', formOf(seen))).blob()
