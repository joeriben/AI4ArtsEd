/**
 * The pictures and films of the 3D window: flat things, each on a sheet that
 * stands upright (composables/useScene3dStage.ts).
 */
import * as THREE from 'three'
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js'

/* eslint-disable @typescript-eslint/no-explicit-any -- three carries no types here */

export type Flat = 'image' | 'video'

/** What the server says about an address that did not open. */
async function refusedWith(url: string): Promise<Error | null> {
  const response = await fetch(url, { method: 'HEAD', credentials: 'include' })
  return response.ok ? null : Object.assign(new Error(`HTTP ${response.status}`), { response })
}

/** A picture of this server, as a texture. */
export async function pictureOf(url: string): Promise<any> {
  const response = await fetch(url, { credentials: 'include' })
  if (!response.ok) throw Object.assign(new Error(`HTTP ${response.status}`), { response })
  const local = URL.createObjectURL(await response.blob())
  try {
    return await new THREE.TextureLoader().loadAsync(local)
  } catch {
    throw new Error(`${response.headers.get('Content-Type') ?? ''} ${url}`.trim())
  } finally {
    URL.revokeObjectURL(local)
  }
}

/** A film plays without its sound, over and over. It begins to play here, as a
 *  phone loads none before that; whether it goes on is the stage's. */
async function filmOf(url: string): Promise<any> {
  const film = document.createElement('video')
  Object.assign(film, { muted: true, loop: true, playsInline: true, preload: 'auto', src: url })
  try {
    await new Promise((done, fail) => {
      film.addEventListener('loadeddata', done, { once: true })
      film.addEventListener('error', fail, { once: true })
      film.play().catch(() => {})
    })
  } catch {
    const cause = film.error?.message
    film.removeAttribute('src')
    throw (await refusedWith(url)) ?? new Error(cause || url)
  }
  return new THREE.VideoTexture(film)
}

/**
 * The sheet with the picture on its front, one metre high. From behind the
 * picture is seen mirrored, as one printed on film is. Each side is a surface
 * of its own: one that is seen from both sides is lit as if the sun always
 * stood before it, and lies in its own shadow on the other.
 *
 * It gives off a part of its light itself, so that the picture can still be
 * made out with the sun behind it, and takes the rest from the scene.
 */
export async function openSheet(url: string, flat: Flat): Promise<any> {
  const map = flat === 'video' ? await filmOf(url) : await pictureOf(url)
  map.colorSpace = THREE.SRGBColorSpace
  map.anisotropy = 8
  const { image } = map
  const front = new THREE.PlaneGeometry((image.videoWidth || image.width) / (image.videoHeight || image.height), 1)
  const back = front.clone().rotateY(Math.PI)
  const { uv } = back.attributes
  for (let i = 0; i < uv.count; i++) uv.setX(i, 1 - uv.getX(i))
  return new THREE.Mesh(mergeGeometries([front, back]), new THREE.MeshStandardMaterial({
    map, roughness: 1, color: '#9a9a9a', emissive: '#ffffff', emissiveMap: map, emissiveIntensity: 0.45,
    // Where a picture is see-through, so is the sheet, and its shadow with it.
    alphaTest: 0.5,
    // Laid on the floor or hung on a wall it lies over it.
    polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2,
  }))
}

/** The films that can be seen in an object. */
export function filmsIn(object: any, shown: (o: any) => boolean): HTMLVideoElement[] {
  const films: HTMLVideoElement[] = []
  object.traverseVisible((o: any) => {
    if (o.material?.map?.isVideoTexture && shown(o)) films.push(o.material.map.image)
  })
  return films
}

/** Ends a film: one that is only let go of goes on loading. */
export function endFilm(film: HTMLVideoElement) {
  film.pause()
  film.removeAttribute('src')
  film.load()
}
