/**
 * The picture of a 3D object as it stands on its card, for a run whose model
 * reads pictures (the Flow, with an image model picked by hand).
 *
 * The card draws the object in a few hundred pixels. The picture is therefore
 * drawn once more by a second viewer of its own, out of sight and large enough
 * for a model, with the camera, the target, the opening angle and the turn of
 * the card's viewer, on the card's ground. The viewer is taken down again when
 * the picture is made.
 */

/** What of `<model-viewer>` is read and set here. */
interface MeshViewer extends HTMLElement {
  src: string | null
  readonly loaded: boolean
  readonly turntableRotation: number
  readonly updateComplete: Promise<unknown>
  getCameraOrbit(): { toString(): string }
  getCameraTarget(): { toString(): string }
  getFieldOfView(): number
  resetTurntableRotation(theta?: number): void
  jumpCameraToGoal(): void
  toBlob(options?: { mimeType?: string }): Promise<Blob>
}

/** A card that has not loaded its object yet has no view of its own: it will open on the viewer's first one. */
const FIRST_VIEW = 'first view'

/** The edge of the picture in pixels. */
const EDGE = 1536

/** How the object stands on its card, as one string. Two equal strings are one picture. */
export function meshView(card: Element): string {
  const v = card as MeshViewer
  if (!v.loaded) return FIRST_VIEW
  return [
    v.getCameraOrbit().toString(),
    v.getCameraTarget().toString(),
    v.getFieldOfView().toFixed(2),
    v.turntableRotation.toFixed(3),
  ].join(' | ')
}

const nextFrame = () => new Promise<void>((done) => requestAnimationFrame(() => done()))

export async function pictureOfMesh(card: Element): Promise<File> {
  const shown = card as MeshViewer
  const viewer = document.createElement('model-viewer') as MeshViewer
  for (const name of ['environment-image', 'shadow-intensity']) {
    const value = shown.getAttribute(name)
    if (value !== null) viewer.setAttribute(name, value)
  }
  if (shown.loaded) {
    viewer.setAttribute('camera-orbit', shown.getCameraOrbit().toString())
    viewer.setAttribute('camera-target', shown.getCameraTarget().toString())
    viewer.setAttribute('field-of-view', `${shown.getFieldOfView()}deg`)
  }
  viewer.setAttribute('loading', 'eager')
  viewer.setAttribute('interaction-prompt', 'none')
  viewer.setAttribute('aria-hidden', 'true')
  const edge = Math.round(EDGE / (window.devicePixelRatio || 1))
  // In the window and drawn, but seen by nobody: the viewer draws only what
  // stands in the window.
  viewer.style.cssText = `position:fixed;left:0;top:0;width:${edge}px;height:${edge}px;opacity:0;pointer-events:none;z-index:-1`
  const turn = shown.turntableRotation
  const ground = getComputedStyle(shown).backgroundColor
  try {
    await new Promise<void>((done, fail) => {
      viewer.addEventListener('load', () => done(), { once: true })
      viewer.addEventListener('error', () => fail(new Error('the 3D object could not be loaded')), { once: true })
      viewer.src = shown.src
      document.body.appendChild(viewer)
    })
    viewer.resetTurntableRotation(turn)
    viewer.jumpCameraToGoal()
    await viewer.updateComplete
    await nextFrame()
    await nextFrame()
    const drawn = await createImageBitmap(await viewer.toBlob({ mimeType: 'image/png' }))
    const sheet = document.createElement('canvas')
    sheet.width = drawn.width
    sheet.height = drawn.height
    const pen = sheet.getContext('2d')!
    pen.fillStyle = ground
    pen.fillRect(0, 0, sheet.width, sheet.height)
    pen.drawImage(drawn, 0, 0)
    const blob = await new Promise<Blob | null>((done) => sheet.toBlob(done, 'image/png'))
    if (!blob) throw new Error('the view of the 3D object could not be drawn')
    return new File([blob], 'object_view.png', { type: 'image/png' })
  } finally {
    viewer.remove()
  }
}
