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
}

/** How the scene is seen: the camera, the sun, the floor, and the shape of the
 *  picture. */
export interface SceneView {
  eye: {
    /** The world matrix of the camera, column by column. */
    matrix: number[]
    /** The upright angle, in degrees. */
    fov: number
    /** How far the picture lies beside the line of sight, with its height as one. */
    shift: number
  }
  light: { direction: number; height: number }
  /** What covers the floor, by its id in the library. */
  ground: string
  /** What all light is multiplied by (lib/scene3dSky.ts). */
  exposure: number
  size: [wide: number, high: number]
}
export interface SeenScene extends KeptFile {
  view: SceneView
}

const formOf = ({ mesh, still, names, view }: KeptFile & { view?: SceneView }, deviceId = '') => {
  const form = new FormData()
  form.append('mesh', mesh, 'scene.glb')
  form.append('still', still, 'scene.jpg')
  form.append('names', names.join(', '))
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

/** The scene as Blender renders it. It waits for the card, hence the stream. */
export const renderScene = async (seen: SeenScene, deviceId: string) =>
  (await postStreamedRun<{ run_id: string; image: string }>('/api/flow/scene3d/render', formOf(seen, deviceId), { baseUrl: apiBase() })).data

/** The scene as a Blender file. */
export const blendFile = async (seen: SeenScene): Promise<Blob> => (await sent('blend', formOf(seen))).blob()
