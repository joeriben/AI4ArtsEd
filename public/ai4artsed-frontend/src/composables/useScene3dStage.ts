/**
 * The scene of the 3D window: what stands in it, how a hand moves it, and the
 * changes the dialogue may make (components/Scene3dEditor.vue). What is drawn
 * with three.js is in this file and in six it uses: how the scene is looked
 * into (useScene3dView.ts), what is solid (lib/scene3dBodies.ts), the meshes of
 * what the dialogue builds
 * (lib/scene3dSolids.ts), the sheets pictures and films are on
 * (lib/scene3dSheets.ts), the sky with its light (lib/scene3dSky.ts) and the
 * floor (lib/scene3dGround.ts). Nothing outside them knows a mesh.
 *
 * A THING is one 3D card of the table, one object of the library, a picture or
 * a film on a sheet, or one the dialogue built. Where it consists of named
 * parts (the cabinet and its drawers), each PART can be moved on its own.
 * Things and parts are both pieces, with an id the dialogue names them by: "2"
 * and "2.4". A thing that consists of one part shows none.
 *
 * Every change names its pieces and touches them alone. What stands on a
 * cabinet stays where it is when the cabinet is moved: nothing here aligns or
 * follows unasked, and a hand's steps are even only while that is switched on.
 *
 * While things are SOLID (`setSolid`, on from the beginning) none goes into
 * another, nor into the floor. What a hand moves stops at what it meets. What a
 * number or a message puts where there is no room stands at the nearest place
 * that has some. What lay in another before stays there until it is moved.
 *
 * The camera TRAVELS through views somebody kept (`go`, lib/scene3dPath.ts),
 * and the travel becomes a video as the window draws it (`film`,
 * lib/scene3dFilm.ts).
 *
 * A scene LEAVES the window as one model (`model`), a binary glTF as every
 * other 3D result is one, in which each thing carries its name, its origin and
 * how it lies, and each part its own. `openCard` takes such a file apart again.
 *
 * KEPT (`keep`, `bring`) is how the table kept a scene until 2026-12-18: the
 * address of each thing's file or what its parts are built of, and how every
 * piece lies. A scene kept so is opened once more by `bring`, and leaves as a
 * model like any other.
 */
import * as THREE from 'three'
import { TransformControls } from 'three/examples/jsm/controls/TransformControls.js'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { GLTFExporter } from 'three/examples/jsm/exporters/GLTFExporter.js'
import { createScene3dView, type From, type KeptView } from '@/composables/useScene3dView'
import { endFilm, filmsIn, openSheet, type Flat } from '@/lib/scene3dSheets'
import { createCrowd, createGrip, FLAT, type Grip, type Hold } from '@/lib/scene3dBodies'
import { createFloor, type Ground } from '@/lib/scene3dGround'
import { openFilm, type FilmWriter } from '@/lib/scene3dFilm'
import { along, picturesOf, SECONDS, type Stop, type Travel } from '@/lib/scene3dPath'
import { widen } from '@/lib/scene3dShade'
import { createSky } from '@/lib/scene3dSky'
import { createSurfaces, type Make } from '@/lib/scene3dSolids'
import { GAP, placeAround, placeBeside, roomFor, roomOn, type Footprint, type Side } from '@/lib/scene3dSpace'
import { isOwnPicture } from '@/composables/useMediaDisclosure'
import type { KeptFile, SceneTravel, SceneView } from '@/services/scene3dFiles'
import type { KeptEntry } from '@/composables/useScene3dWanted'

/* eslint-disable @typescript-eslint/no-explicit-any -- three carries no types here */

export interface Piece {
  id: string
  title: string
  /** Where a thing comes from, in words; a part says it through its thing. */
  origin: string
  thing: Piece | null
  parts: Piece[]
  object: any
  /** What a part is made of, where the dialogue built it. */
  make?: Make
  /** The node of the file a part is, where it came with one; '' for the whole
   *  of the file. */
  node?: string
  /** The file a thing came from. */
  file?: ThingFile
}

export interface ThingFile {
  url: string
  /** A picture or a film, which stands on a sheet. Anything else is a model. */
  flat?: Flat
  /** Of these: somebody's own, or made out of one (isOwnPicture). */
  own?: boolean
  /** The names of the nodes that are parts, each with its title. */
  parts?: { node: string; title: string }[]
  /** A made mesh has no measure of its own: its longest side becomes one metre. */
  measureless?: boolean
  /** The longest side in metres, for a model drawn without a measure or meant
   *  to be smaller than it is. */
  long?: number
  /** Degrees about the upright axis until it faces forward. */
  turn?: number
  /** A plant, whose leaves give way to what is solid. */
  leafy?: boolean
}

/** A part the dialogue brings. */
export interface PartPlan extends Make {
  name: string
  /** The part it takes the place of, or the thing itself for all of it. */
  instead_of?: string
}

export interface Light {
  /** Degrees around the scene, 0 towards the front. */
  direction: number
  /** Degrees above the floor. */
  height: number
  /** How much of the light the clouds scatter, 0 to 100. What was kept before
   *  2026-12-20 says nothing of it and has none. */
  cloud?: number
}

/** Everything a change can be taken back by: how each piece lies in what it
 *  hangs in, whether it is there, and what it is called. */
export interface StageState {
  poses: Map<any, { m: any; v: boolean; title: string }>
  light: Light
  /** What covers the floor, by its id in the library. */
  ground: string
  /** The views the camera travels through. */
  travel: Travel
}

export type Tool = 'translate' | 'rotate' | 'scale'

export interface NewThing extends ThingFile {
  title: string
  origin: string
}

/** A piece as it is kept: `lies` is its matrix in what it hangs in. */
interface KeptPiece {
  title: string
  origin: string
  lies: number[]
  hidden?: true
}
export interface KeptThing extends KeptPiece {
  file?: ThingFile
  parts: (KeptPiece & Pick<Piece, 'node' | 'make'>)[]
}
export interface KeptStage {
  things: KeptThing[]
  light: Light
  view: KeptView
}

/** What a file the window wrote says of itself, beside what stands in it:
 *  `from` names the cards that went into a scene; `excerpt` says that it is no
 *  scene, and holds what somebody kept out of one as a favourite. */
export interface SceneAbout {
  from?: string[]
  excerpt?: true
  /** The list the scene is being made from (composables/useScene3dWanted.ts). */
  list?: KeptEntry[]
  /** The floor and the light it was left with, since 2026-12-19. */
  ground?: string
  light?: Light
  /** The focal length, and the views the camera travels through, since
   *  2026-12-20. */
  camera?: { lens: number; travel?: Travel }
}

/** What the dialogue may ask for (devserver/my_app/services/scene3d.py,
 *  read_change), without `add`, `build` and `undo`, which the window does
 *  itself. */
export type Act =
  | { do: 'place'; id: string | string[]; x?: number; z?: number; beside?: string; side?: Side }
  | { do: 'put_on'; id: string | string[]; on: string; x?: number; z?: number }
  | { do: 'alter'; id: string; parts?: PartPlan[]; without?: string[]; name?: string }
  | { do: 'move'; id: string | string[]; by: [number, number, number] }
  | { do: 'turn'; id: string | string[]; degrees: number; axis?: [number, number, number] }
  | { do: 'size'; id: string | string[]; factor: [number, number, number] }
  | { do: 'remove'; id: string | string[] }
  | { do: 'light'; direction: number; height: number; cloud?: number }

/** How far a piece went between two states, as it can be put in words. */
export interface Measured {
  /** Metres the middle of it moved. */
  moved: number
  /** Degrees it turned, signed where it turned about the upright axis. A piece
   *  that was sized did not turn. */
  turned: number
  /** Its extent along its own axes, as a share of what it was. */
  grown: [number, number, number]
}

/** Where a piece is, how it is turned and how large it is, in metres and
 *  degrees, the way a person enters it. */
export interface Pose {
  /** The middle of it along the floor, and its lowest point. */
  at: [number, number, number]
  /** About x, y and z. */
  turn: [number, number, number]
  /** Width, height and depth along its own axes. */
  size: [number, number, number]
}


/** A point something can stand at. */
export interface Spot {
  x: number
  y: number
  z: number
}

/** A thing in the list of what is there. */
export interface Listed {
  id: string
  title: string
  hidden: boolean
  parts: { id: string; title: string; hidden: boolean }[]
}

export interface StageEvents {
  selected: (pieces: Piece[]) => void
  /** A hand is moving, turning or sizing them. */
  handling: (pieces: Piece[], before: StageState) => void
  /** It let go of them. */
  handled: (pieces: Piece[], before: StageState) => void
  /** What is there, or how it stands, is another than before. */
  changed: () => void
  /** Asked for where something is brought into view (createScene3dView). */
  covered?: () => number
}

const { degToRad, radToDeg } = THREE.MathUtils
const UP = new THREE.Vector3(0, 1, 0)
const round = (n: number) => Math.round(n * 1000) / 1000
/** A hand sizes within the bounds a message is held to (services/scene3d.py). */
const SMALLEST = 0.02
const LARGEST = 50
/** How far from the middle something can be put down (services/scene3d.py). */
const FLOOR = 60
/** How high something may come to stand on what lies on the thing it is put on. */
const PILE = 3
/** A picture of a moving hand waits no longer than this for what is in the way,
 *  in milliseconds. */
const PATIENCE = 24
/** The least and the most the sun reaches with its shadows, from the middle. */
const SHADOWS = [4, 40] as const
/** The steps of a hand while they are even: metres, degrees, share. */
const STEP = { along: 0.05, turn: 15, size: 0.1 }
/** Pictures a second of a travel as a video, and how many pixels its longer
 *  side has at most. */
const RATE = 30
const FILM = 1920
/** How long the last picture of a travel in the window stays, in milliseconds,
 *  before the view comes back. */
const HOLD = 500

export class PieceGone extends Error {}

export function createScene3dStage(
  host: HTMLElement,
  canvas: HTMLCanvasElement,
  tag: HTMLElement,
  events: StageEvents,
) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true })
  renderer.shadowMap.enabled = true
  renderer.shadowMap.type = THREE.PCFSoftShadowMap

  const scene = new THREE.Scene()
  const sun = new THREE.DirectionalLight()
  sun.castShadow = true
  sun.shadow.mapSize.set(2048, 2048)
  sun.shadow.normalBias = 0.02
  Object.assign(sun.shadow.camera, { left: -4, right: 4, top: 4, bottom: -4, near: 0.5 })
  // Straight above, and without light: what stands under something gets less of a
  // covered sky (lib/scene3dShade.ts).
  const cover = new THREE.DirectionalLight('#000000')
  cover.castShadow = true
  cover.shadow.mapSize.set(1024, 1024)
  cover.shadow.normalBias = 0.02
  scene.add(sun, sun.target, cover, cover.target)
  let light: Light = { direction: 38, height: 46, cloud: 0 }
  let travel: Travel = { stops: [], seconds: SECONDS.first }
  /** While the camera travels, nothing else moves it, and nothing else draws. */
  let travelling = false
  /** The box around everything that stands there. */
  const stands = new THREE.Box3()
  const sky = createSky(renderer, scene, sun, cover)
  const floor = createFloor(sky, Math.min(16, renderer.capabilities.getMaxAnisotropy()))
  scene.add(floor.mesh)

  let stale = true
  const redraw = () => { stale = true }

  const view = createScene3dView(host, canvas, redraw, events.covered)
  const { camera } = view
  /** What lies over the scene to mark it keeps its own colours. */
  const marks = (object: any) => object.traverse((o: any) => [o.material].flat().forEach((m) => { if (m) m.toneMapped = false }))

  // The handle does not sit on the piece, whose own origin may lie anywhere,
  // but on a helper in the middle of it; what the helper does, the piece does.
  const handle = new TransformControls(camera, canvas)
  handle.setSize(window.matchMedia?.('(pointer: coarse)').matches ? 1.05 : 0.8)
  marks(handle.getHelper())
  scene.add(handle.getHelper())
  const anchor = new THREE.Object3D()
  scene.add(anchor)

  function framed(colour: string) {
    const frame = new THREE.Box3Helper(new THREE.Box3(), colour)
    frame.material.transparent = true
    frame.material.opacity = 0.75
    marks(frame)
    scene.add(frame)
    return frame
  }
  /** A frame for each selected piece. */
  const frames: any[] = []
  const frameOf = (i: number) => (frames[i] ??= framed('#ffb300'))
  /** And one around what a hand has run into. */
  const bump = framed('#ff5a4d')
  bump.visible = false

  const grid = new THREE.GridHelper(20, 40, '#b7b3ab', '#a19d96')
  grid.material.transparent = true
  grid.material.opacity = 0.35
  grid.position.y = 0.002
  grid.visible = false
  scene.add(grid)

  /** Where what is being dragged over the scene would stand. */
  const landing = new THREE.Mesh(
    new THREE.RingGeometry(0.13, 0.17, 48).rotateX(-Math.PI / 2),
    new THREE.MeshBasicMaterial({ color: '#ffb300', transparent: true, depthTest: false }),
  )
  landing.renderOrder = 1
  marks(landing)
  landing.visible = false
  scene.add(landing)

  const surfaces = createSurfaces()

  // ── Things and parts ───────────────────────────────────────────────────────

  const things: Piece[] = []
  let numbered = 0
  const loader = new GLTFLoader()
  let disposed = false

  const pieces = () => things.flatMap((t) => [t, ...t.parts])
  const there = (p: Piece) => p.object.visible && (!p.thing || p.thing.object.visible)
  const standing = () => things.filter(there)
  /** The parts that are there, of a thing that consists of more than one. */
  function partsOf(thing: Piece): Piece[] {
    const parts = thing.parts.filter(there)
    return parts.length > 1 ? parts : []
  }

  function find(id: string): Piece {
    const piece = pieces().find((p) => p.id === id)
    if (!piece || !there(piece)) throw new PieceGone(id)
    return piece
  }

  /** The box around what is there of an object, along the axes of the room or of
   *  the frame given. */
  function boxOf(object: any, frame?: any): any {
    const box = new THREE.Box3()
    const to = new THREE.Matrix4()
    const point = new THREE.Vector3()
    object.updateWorldMatrix(true, true)
    object.traverseVisible((o: any) => {
      if (!o.isMesh) return
      to.copy(o.matrixWorld)
      if (frame) to.premultiply(frame)
      const { position } = o.geometry.attributes
      for (let i = 0; i < position.count; i++) box.expandByPoint(point.fromBufferAttribute(position, i).applyMatrix4(to))
    })
    return box
  }
  function around(some: Piece[]): any {
    return some.reduce((box, piece) => box.union(boxOf(piece.object)), new THREE.Box3())
  }

  function footprintOf(box: any): Footprint {
    const size = box.getSize(new THREE.Vector3())
    const middle = box.getCenter(new THREE.Vector3())
    return { x: middle.x, z: middle.z, w: size.x, d: size.z }
  }
  const footprint = (object: any) => footprintOf(boxOf(object))

  /** The ground that is taken for something of this height, part by part: in
   *  the middle of a room there is none, and none on a carpet. */
  function taken(height: number, ...but: Piece[]): Footprint[] {
    return standing().filter((t) => !but.includes(t))
      .flatMap((t) => partsOf(t).length ? partsOf(t) : [t])
      .map((p) => boxOf(p.object))
      .filter((box) => box.max.y > FLAT && box.min.y < height)
      .map(footprintOf)
  }

  /** The height something stands at on the floor, or on what lies flat on it. */
  function groundAt(x: number, z: number, ...but: Piece[]): number {
    const flat = standing().filter((t) => !but.includes(t))
      .flatMap((t) => partsOf(t).length ? partsOf(t) : [t])
      .filter((p) => { const box = boxOf(p.object); return box.max.y <= FLAT && box.min.y > -FLAT })
    return Math.max(0, ...flat.map((p) => surfaceAt(p.object, x, z) ?? 0))
  }

  // ── Solid bodies ──────────────────────────────────────────────────────────

  let solid = true

  /** These pieces against everything else that is there. The parts of one thing
   *  are made to go into one another, a drawer into its cabinet. */
  function crowdOf(some: Piece[], how?: { sunk: boolean }) {
    const own = some.map((p) => p.thing ?? p)
    return createCrowd(some.map((p) => p.object),
      standing().filter((t) => !own.includes(t)).map((what) => ({ what, object: what.object })), how)
  }

  /** Finds room for things that came to lie in another: a little higher, as on
   *  an uneven seat, or as high as `rise` allows, else at the nearest place on
   *  the same height. Where there is none they stay as they are. */
  function loosen(some: Piece[], rise = FLAT) {
    if (!solid || some.some((p) => p.thing)) return
    const crowd = crowdOf(some)
    const up = crowd.raise(rise)
    if (up === 0) return
    const go = (x: number, y: number, z: number) => some.forEach((p) => shift(p.object, new THREE.Vector3(x, y, z)))
    if (up !== null) return go(0, up, 0)
    const box = around(some)
    const { x, z } = footprintOf(box)
    const others = standing().filter((t) => !some.includes(t)).map((t) => t.object)
    /** The height of what is under a point, from this height down. */
    const under = (px: number, pz: number) =>
      others.reduce((high, o) => Math.max(high, surfaceAt(o, px, pz, box.min.y + FLAT) ?? 0), 0)
    const stands = Math.abs(under(x, z) - box.min.y) < 2 * FLAT
    const { right } = view.viewer()
    const first = Math.atan2(right[1], right[0])
    const long = box.getSize(new THREE.Vector3()).length()
    for (let far = Math.max(0.05, long / 30); far < 6 + long; far *= 1.2) {
      for (let n = 0; n < 16; n++) {
        const turn = first + (n % 2 ? -1 : 1) * Math.ceil(n / 2) * (Math.PI / 8)
        const [dx, dz] = [Math.cos(turn) * far, Math.sin(turn) * far]
        const y = stands ? under(x + dx, z + dz) - box.min.y : 0
        if (Math.abs(y) > 2 * FLAT) continue
        const higher = crowd.raise(FLAT, new THREE.Matrix4().makeTranslation(dx, y, dz))
        if (higher !== null) return go(dx, y + higher, dz)
      }
    }
    const over = crowd.raise(PILE)
    if (over !== null) go(0, over, 0)
  }

  /** As far as there is room on a straight way. */
  function glide(some: Piece[], by: any) {
    let way = by
    if (solid) {
      const hold: Hold = { at: new THREE.Vector3(), turn: new THREE.Quaternion(), size: new THREE.Vector3(1, 1, 1) }
      way = createGrip(crowdOf(some, { sunk: true }), hold, true).follow({ ...hold, at: by }).at
    }
    some.forEach((p) => shift(p.object, way))
  }

  type Own = Omit<Piece, 'id' | 'thing' | 'parts'>
  /** Makes a thing known, with its parts. It is in the scene from here on. */
  function take(thing: Own, parts: Own[]): Piece {
    const piece: Piece = { ...thing, id: String(++numbered), thing: null, parts: [] }
    parts.forEach((part, i) => piece.parts.push({ ...part, id: `${piece.id}.${i + 1}`, thing: piece, parts: [] }))
    // A piece is moved by its matrix and not by position, rotation and scale:
    // a drawer turned in a cabinet that was made wider leans in the cabinet's
    // own measure, and those three cannot say that.
    for (const { object: o } of [piece, ...piece.parts]) {
      o.updateMatrix()
      o.matrixAutoUpdate = false
    }
    things.push(piece)
    scene.add(piece.object)
    return piece
  }

  /** Brings a new thing in and stands it where it was let go, or else where
   *  there is room at that moment. */
  function enter(thing: Own, parts: Omit<Own, 'origin'>[], at?: Spot | null): Piece {
    const { object, origin } = thing
    const own = parts.map((part) => ({ ...part, origin }))
    if (thing.file?.flat) {
      // A sheet that comes in edgeways shows nothing: it faces whoever looks,
      // in a quarter turn, as everything else lies along the room.
      const [x, z] = view.viewer().toward
      object.rotation.y = Math.round(Math.atan2(x, z) / (Math.PI / 2)) * (Math.PI / 2)
    }
    if (thing.file?.leafy) object.userData.leafy = true
    const { x, y, z } = at ?? roomIn(boxOf(object))
    const piece = take(thing, own)
    stand(object, x, y, z)
    loosen([piece])
    settle()
    return piece
  }

  /** Where there is room on the floor, at this moment, for what fills a box. */
  function roomIn(box: any, ...but: Piece[]): Spot {
    const foot = footprintOf(box)
    const high = box.max.y - box.min.y
    const others = taken(high, ...but)
    const near = { x: view.target().x, z: view.target().z }
    const { right, toward } = view.viewer()
    const before = around(standing().filter((t) => !but.includes(t)))
    let room = roomFor(foot, others, near)
    if (!before.isEmpty() && high > 2 * (before.max.y - before.min.y)) {
      // What towers over everything stands behind it: in front it would hide
      // the scene.
      const all = footprintOf(before)
      const deep = (f: Footprint) => (Math.abs(toward[0]) * f.w + Math.abs(toward[1]) * f.d) / 2
      const far = deep(all) + deep(foot) + 2 * GAP
      room = roomFor(foot, others, { x: all.x - toward[0] * far, z: all.z - toward[1] * far })
    } else if (Math.hypot(room.x - near.x, room.z - near.z) > 0.05) {
      // Where the middle of the view is taken, a place at the side of it is
      // looked for rather than one behind what stands there.
      room = roomFor(foot, others, {
        x: near.x + right[0] * 0.8 + toward[0] * 0.3, z: near.z + right[1] * 0.8 + toward[1] * 0.3,
      })
    }
    return { ...room, y: groundAt(room.x, room.z, ...but) }
  }

  /** Stands what belongs together at a spot, or where there is room for all of
   *  it. Each thing keeps its place among the others. */
  function together(some: Piece[], at?: Spot | null) {
    const box = around(some)
    if (box.isEmpty()) return
    const { x, y, z } = at ?? roomIn(box, ...some)
    stand(some.map((t) => t.object), x, y, z)
    loosen(some)
    settle()
  }

  /** A figure that hangs on bones stands as it was drawn. Its skin follows the
   *  bones and not its own place, and nothing here that measures, copies or
   *  takes apart knows of bones. */
  function offBones(body: any) {
    const skins: any[] = []
    body.traverse((o: any) => { if (o.isSkinnedMesh) skins.push(o) })
    if (!skins.length) return
    body.updateMatrixWorld(true)
    const point = new THREE.Vector3()
    for (const skin of skins) {
      const geometry = skin.geometry.clone()
      const { position } = geometry.attributes
      for (let i = 0; i < position.count; i++) {
        skin.getVertexPosition(i, point)
        position.setXYZ(i, point.x, point.y, point.z)
      }
      const plain = new THREE.Mesh(geometry, skin.material)
      plain.name = skin.name
      skin.matrix.decompose(plain.position, plain.quaternion, plain.scale)
      skin.parent.add(plain)
      skin.removeFromParent()
      skin.geometry.dispose()
      skin.skeleton.dispose()
    }
  }

  /** The content of a file in a frame of its own, the middle of it over the
   *  frame's origin and its lowest point on it. */
  async function unpack(what: ThingFile, loaded?: any): Promise<{ object: any; body: any }> {
    const body = loaded ?? (what.flat ? await openSheet(what.url, what.flat) : (await loader.loadAsync(what.url)).scene)
    films.push(...filmsIn(body, () => true).map(follow))
    if (disposed) {
      release(body)
      throw new PieceGone(what.url)
    }
    const object = new THREE.Group()
    object.add(body)
    offBones(body)
    // A part may hang in another, an arm in the torso. Here each is a piece of
    // its own: what becomes of the one leaves the other as it is.
    const parts = (what.parts ?? []).map(({ node }) => body.getObjectByName(node)).filter(Boolean)
    for (const part of parts) {
      let above = part.parent
      while (above !== body && !parts.includes(above)) above = above.parent
      if (above !== body) body.attach(part)
    }
    if (what.turn) body.rotation.y = degToRad(what.turn)
    const long = what.long ?? (what.measureless ? 1 : 0)
    if (long) {
      const size = boxOf(object).getSize(new THREE.Vector3())
      body.scale.multiplyScalar(long / (Math.max(size.x, size.y, size.z) || 1))
    }
    const box = boxOf(object)
    const middle = box.getCenter(new THREE.Vector3())
    body.position.sub(new THREE.Vector3(middle.x, box.min.y, middle.z))
    object.traverse((o: any) => { if (o.isMesh) o.castShadow = o.receiveShadow = true })
    return { object, body }
  }

  /** The parts a file came with. One model of one piece is a part as well: what
   *  is built onto it stands beside it as another. */
  function cameWith(body: any, { parts = [] }: ThingFile, title = ''): { title: string; object: any; node: string }[] {
    const named = parts.map((part) => ({ ...part, object: body.getObjectByName(part.node) })).filter((part) => part.object)
    return named.length ? named : [{ title, object: body, node: '' }]
  }

  /** Opens a file. What comes back stands what is in it at the spot given, or
   *  on the floor where there is room at that moment: opening takes a while, and
   *  a hand may go on working in it. A file this window wrote (`model`) comes
   *  apart into what stood in it, with its names, origins, measures and parts,
   *  and `about` is what it says of itself; its things stand among each other as
   *  they stood, and with 'there' at the very places they had. Any other file is
   *  one thing. */
  async function openCard({ title, origin, ...file }: NewThing): Promise<{
    about?: SceneAbout
    place: (at?: Spot | 'there' | null) => Piece[]
  }> {
    const loaded = file.flat ? undefined : (await loader.loadAsync(file.url)).scene
    const about = loaded?.userData?.scene3d
    if (!about || typeof about !== 'object') {
      const [{ object, body }, own] = await Promise.all([unpack(file, loaded), !!file.flat && isOwnPicture(file.url)])
      if (own) file.own = true
      return {
        place: (at) => [enter({ title, origin, object, file }, cameWith(body, file, title), at === 'there' ? null : at)],
      }
    }
    if (disposed) {
      release(loaded)
      throw new PieceGone(file.url)
    }
    return {
      about,
      place: (at) => {
        const came = takeApart(loaded)
        if (at !== 'there') together(came, at)
        return came
      },
    }
  }
  const open = async (what: NewThing): Promise<(at?: Spot | null) => Piece[]> => (await openCard(what)).place

  /** The things of a scene the window left, each where it stood. */
  function takeApart(loaded: any): Piece[] {
    // The matrix as it was written: one taken apart into place, turn and size
    // loses a part that was sized across a turn.
    const lie = (o: any, kept: unknown) => {
      if (Array.isArray(kept) && kept.length === 16) o.matrix.fromArray(kept)
    }
    const placed = [...loaded.children].filter((o: any) => o.userData?.scene3d).map((object: any) => {
      const { title = '', origin = '', flat, own, lies } = object.userData.scene3d
      const parts: (Omit<Piece, 'id' | 'thing' | 'parts'> & { lies?: unknown })[] = []
      object.traverse((o: any) => {
        const part = o.userData?.scene3dPart
        if (part && o !== object) {
          parts.push({ title: part.title ?? '', origin, object: o, lies: part.lies, ...(part.make ? { make: part.make } : { node: o.name }) })
        }
        if (o.isMesh) o.castShadow = o.receiveShadow = true
      })
      loaded.remove(object)
      delete object.userData.scene3d
      parts.forEach((p) => delete p.object.userData.scene3dPart)
      const piece = take(
        { title, origin, object, ...(flat ? { file: { url: '', flat, ...(own ? { own } : {}) } } : {}) },
        parts.map(({ lies: _, ...part }) => part),
      )
      lie(object, lies)
      parts.forEach((p) => lie(p.object, p.lies))
      object.updateWorldMatrix(true, true)
      return piece
    })
    settle()
    return placed
  }

  /** Whether one of these shows a picture somebody brought in. */
  const hasOwn = (some = standing()) => some.some((t) => !!t.file?.own && !hidden.has(t))

  /** The scene, or some things of it, as one model, a binary glTF as every
   *  other 3D result is one, of what is not hidden. Each thing carries its name, its
   *  origin and how it lies (`extras.scene3d`), each part its own
   *  (`extras.scene3dPart`), and the scene what it is told (`about`), so that
   *  `openCard` takes the file apart again. A film goes in as the picture it
   *  shows at this moment. Null where nothing stands. */
  async function model(about: SceneAbout, some = standing()): Promise<Pick<KeptFile, 'mesh' | 'names' | 'own'> | null> {
    const kept = some.filter((t) => !hidden.has(t))
    if (!kept.length) return null
    const lies = (o: any) => o.matrix.toArray().map((n: number) => Number(n.toPrecision(8)))
    for (const t of kept) {
      t.object.userData.scene3d = {
        title: t.title, origin: t.origin, lies: lies(t.object), ...(t.file?.flat ? { flat: t.file.flat } : {}),
        ...(t.file?.own ? { own: true } : {}),
      }
      for (const p of t.parts) {
        p.object.userData.scene3dPart = { title: p.title, lies: lies(p.object), ...(p.make ? { make: p.make } : {}) }
      }
    }
    // What is hidden stays out, as what was removed does.
    const shut = [...hidden].filter((p) => p.object.visible)
    shut.forEach((p) => { p.object.visible = false })
    const filmsBack = filmsAsStills(kept)
    const out = new THREE.Scene()
    out.userData = { scene3d: about }
    // Listed and not added: each thing stays where it hangs.
    out.children.push(...kept.map((t) => t.object))
    try {
      const mesh = await new GLTFExporter().parseAsync(out, { binary: true, onlyVisible: true, maxTextureSize: 2048 })
      return { mesh: new Blob([mesh as ArrayBuffer], { type: 'model/gltf-binary' }), names: kept.map((t) => t.title), own: hasOwn(kept) }
    } finally {
      out.children.length = 0
      shut.forEach((p) => { p.object.visible = true })
      filmsBack()
      for (const t of kept) {
        delete t.object.userData.scene3d
        t.parts.forEach((p) => delete p.object.userData.scene3dPart)
      }
    }
  }

  /** Each film in these things as the picture it shows now, until what comes
   *  back is called. A file holds no film. A sheet carries its film twice, as
   *  its picture and as the light it gives off, and both become the still. */
  function filmsAsStills(some: Piece[]): () => void {
    const swapped: { material: any; key: string; film: any; still: any }[] = []
    for (const t of some) {
      t.object.traverse((o: any) => {
        for (const material of [o.material].flat().filter(Boolean)) {
          for (const [key, film] of Object.entries(material) as [string, any][]) {
            if (!film?.isVideoTexture) continue
            const still = swapped.find((s) => s.film === film)?.still ?? stillOf(film)
            swapped.push({ material, key, film, still })
            material[key] = still
          }
        }
      })
    }
    return () => {
      for (const { material, key, film, still } of swapped) {
        material[key] = film
        still.dispose()
      }
    }
  }

  function stillOf(film: any): any {
    const video = film.image as HTMLVideoElement
    const frame = document.createElement('canvas')
    frame.width = video.videoWidth || 1
    frame.height = video.videoHeight || 1
    frame.getContext('2d')?.drawImage(video, 0, 0, frame.width, frame.height)
    const still = new THREE.CanvasTexture(frame)
    still.colorSpace = film.colorSpace
    still.flipY = film.flipY
    return still
  }

  // ── Films ─────────────────────────────────────────────────────────────────

  const films: HTMLVideoElement[] = []
  let rolling = !window.matchMedia?.('(prefers-reduced-motion: reduce)').matches

  /** The scene is drawn again with every picture of a film that runs. */
  function follow(film: HTMLVideoElement): HTMLVideoElement {
    const next = () => {
      redraw()
      film.requestVideoFrameCallback?.(next)
    }
    next()
    return film
  }

  const filmsSeen = () => standing().flatMap((t) => filmsIn(t.object, (o) => o.layers.test(camera.layers)))

  /** The films in the scene run, all or none; one that was removed stands. */
  function roll(on = rolling) {
    rolling = on
    const seen = filmsSeen()
    for (const film of films) {
      if (!rolling || !seen.includes(film)) film.pause()
      else if (film.paused) {
        film.play().catch((e) => {
          // A device that saves power lets no film begin by itself.
          if (e?.name !== 'NotAllowedError') return
          rolling = false
          events.changed()
        })
      }
    }
  }

  /** Lets go of what was loaded, once the window is closed. */
  function release(object: any) {
    object.traverse((o: any) => {
      o.geometry?.dispose?.()
      for (const material of [o.material].flat().filter(Boolean)) {
        for (const value of Object.values(material) as any[]) if (value?.isTexture) value.dispose()
        material.dispose()
      }
    })
    films.forEach(endFilm)
  }

  /** What the dialogue built, not yet in the scene. */
  function build(what: { title: string; origin: string; parts: PartPlan[] }): () => Piece {
    const object = new THREE.Group()
    const parts = what.parts.map(({ name, look, solids }) => {
      const make = { look, solids }
      const part = { title: name, object: surfaces.partOf(make), make }
      object.add(part.object)
      return part
    })
    return () => enter({ title: what.title, origin: what.origin, object }, parts)
  }

  const add = async (what: NewThing) => (await open(what))()[0]!

  /** The things in a row, the middle of it in the middle of the floor. What
   *  came in one file stays together. */
  function lineUp(groups = things.map((t) => [t])) {
    const space = 0.35
    const sizes = groups.map((some) => footprintOf(around(some)))
    let x = -(sizes.reduce((sum, s) => sum + s.w, 0) + space * (sizes.length - 1)) / 2
    groups.forEach((some, i) => {
      stand(some.map((t) => t.object), x + sizes[i]!.w / 2, 0, 0)
      x += sizes[i]!.w + space
    })
    view.look(around(standing()), 'first')
    settle()
  }

  // ── Kept between two openings of the window ───────────────────────────────

  function keep(): KeptStage {
    const piece = (p: Piece): KeptPiece => ({
      title: p.title,
      origin: p.origin,
      lies: p.object.matrix.toArray().map((n: number) => Number(n.toPrecision(8))),
      ...(hidden.has(p) ? { hidden: true as const } : {}),
    })
    return {
      things: standing().map((t) => ({
        ...piece(t),
        ...(t.file ? { file: t.file } : {}),
        parts: t.parts.filter(there).map((p) => ({
          ...piece(p), ...(p.make ? { make: p.make } : { node: p.node }),
        })),
      })),
      light: { ...light },
      view: view.keep(),
    }
  }

  /** Opens a kept thing. What comes back puts it where it stood. */
  async function bring(kept: KeptThing): Promise<() => Piece> {
    const { object, body } = kept.file ? await unpack(kept.file) : { object: new THREE.Group(), body: null }
    return () => {
      const own = body ? cameWith(body, kept.file!) : []
      const used = new Set<any>()
      const parts = kept.parts.flatMap((part) => {
        if (part.make) {
          const built = surfaces.partOf(part.make)
          object.add(built)
          return [{ part, object: built }]
        }
        const came = own.find(({ node }) => node === part.node)?.object
        if (!came) return []
        // A part that was duplicated is one node more than once.
        const again = used.has(came)
        const one = again ? came.clone(true) : came
        used.add(came)
        if (again) came.parent.add(one)
        return [{ part, object: one }]
      })
      own.forEach(({ object: o }) => { if (!used.has(o)) o.visible = false })
      const { title, origin, file } = kept
      const piece = take({ title, origin, object, ...(file ? { file } : {}) }, parts.map(({ part: p, object: o }) => ({
        title: p.title, origin: p.origin, object: o, ...(p.make ? { make: p.make } : { node: p.node }),
      })))
      object.matrix.fromArray(kept.lies)
      parts.forEach(({ part, object: o }) => o.matrix.fromArray(part.lies))
      object.updateWorldMatrix(true, true)
      if (kept.hidden) setHidden(piece, true)
      parts.forEach(({ part }, i) => { if (part.hidden) setHidden(piece.parts[i]!, true) })
      settle()
      return piece
    }
  }

  // ── States ────────────────────────────────────────────────────────────────

  function capture(): StageState {
    const poses = new Map(pieces().map(({ object: o, title }) => [
      o, { m: o.matrix.clone(), v: o.visible, title },
    ]))
    return { poses, light: { ...light }, ground: floor.lies(), travel: copied(travel) }
  }

  function restore(state: StageState) {
    for (const piece of pieces()) {
      const o = piece.object
      const was = state.poses.get(o)
      // What came later was not there yet.
      if (!was) { o.visible = false; continue }
      o.matrix.copy(was.m)
      o.visible = was.v
      piece.title = was.title
    }
    things.forEach((t) => t.object.updateWorldMatrix(true, true))
    floor.lay(state.ground)
    setLight(state.light)
    travel = copied(state.travel)
    settle()
  }

  /** After any change: the handle goes where its pieces went, and a piece that
   *  is no longer there is no longer selected. */
  function settle() {
    if (selected.some((p) => !there(p))) select(selected.filter(there))
    anchorAt()
    spreadShadows()
    roll()
    redraw()
    events.changed()
  }

  /** The sun throws shadows as far as things stand, and no further: the finer
   *  they are. The floor goes over into the sky behind what stands there. */
  function spreadShadows() {
    const box = around(standing())
    stands.copy(box)
    const far = box.isEmpty() ? 0 : Math.max(...[box.min.x, box.max.x, box.max.y, box.min.z, box.max.z].map(Math.abs))
    floor.reach(far)
    const reach = THREE.MathUtils.clamp(far + 1, ...SHADOWS)
    const { camera: eye } = sun.shadow
    if (eye.right === reach) return
    Object.assign(eye, { left: -reach, right: reach, top: reach, bottom: -reach })
    shineFrom(light)
  }

  function measure(piece: Piece, before: StageState): Measured {
    const o = piece.object
    const lies = () => {
      const middle = boxOf(o).getCenter(new THREE.Vector3())
      return { middle, world: o.matrixWorld.clone(), size: new THREE.Vector3().setFromMatrixScale(o.matrixWorld) }
    }
    const now = lies()
    const local = o.matrix.clone()
    o.matrix.copy(before.poses.get(o)?.m ?? local)
    const was = lies()
    o.matrix.copy(local)
    o.updateWorldMatrix(true, true)
    const grown: Measured['grown'] = [now.size.x / was.size.x, now.size.y / was.size.y, now.size.z / was.size.z]
    const moved = now.middle.distanceTo(was.middle)
    if (grown.some((g) => Math.abs(g - 1) > 1e-3)) return { moved, turned: 0, grown }
    // The way from where it lay to where it lies is a turn and a move.
    const turn = new THREE.Quaternion().setFromRotationMatrix(
      new THREE.Matrix4().extractRotation(now.world.clone().multiply(was.world.clone().invert())))
    if (turn.w < 0) turn.set(-turn.x, -turn.y, -turn.z, -turn.w)
    const angle = radToDeg(2 * Math.acos(Math.min(1, turn.w)))
    const upright = Math.abs(turn.x) < 1e-3 && Math.abs(turn.z) < 1e-3
    return { moved, turned: upright && turn.y < 0 ? -angle : angle, grown }
  }

  // ── Selecting and handling ────────────────────────────────────────────────

  let selected: Piece[] = []
  let tool: Tool = 'translate'
  let ownAxes = false

  /** The helper in the middle of a part, under the middle of a thing, and in
   *  the middle of several. Sizing goes along the piece's own axes, everything
   *  else along the room's, or along its own as well where that is chosen. */
  function anchorAt() {
    const box = around(selected)
    if (box.isEmpty()) return
    box.getCenter(anchor.position)
    const [one] = selected
    if (selected.length > 1 || !one!.thing) anchor.position.y = box.min.y
    if (selected.length === 1 && (ownAxes || tool === 'scale')) one!.object.getWorldQuaternion(anchor.quaternion)
    else anchor.quaternion.identity()
    anchor.scale.set(1, 1, 1)
    anchor.updateMatrixWorld(true)
  }

  function select(some: Piece[]) {
    letGo()
    // A part goes with its thing: selected beside it, it would go twice.
    selected = some.filter((p, i) => some.indexOf(p) === i && !(p.thing && some.includes(p.thing)))
    handle.detach()
    if (selected.length) {
      anchorAt()
      handle.attach(anchor)
    }
    redraw()
    events.selected(selected)
  }

  /** One more, or one fewer. A part and its thing are never selected both: the
   *  one named last stays. */
  function toggle(piece: Piece) {
    select(selected.includes(piece)
      ? selected.filter((p) => p !== piece)
      : [...selected.filter((p) => p !== piece.thing && p.thing !== piece), piece])
  }

  function setTool(next: Tool) {
    letGo()
    tool = next
    handle.setMode(next)
    anchorAt()
    redraw()
  }

  function setOwnAxes(on: boolean) {
    letGo()
    ownAxes = on
    handle.setSpace(on ? 'local' : 'world')
    anchorAt()
    redraw()
  }

  /** Even steps for the hand, and the lines they go by. */
  function setSteps(on: boolean) {
    handle.setTranslationSnap(on ? STEP.along : null)
    handle.setRotationSnap(on ? degToRad(STEP.turn) : null)
    handle.setScaleSnap(on ? STEP.size : null)
    grid.visible = on
    redraw()
  }

  /** A world matrix onto a piece, through whatever it hangs in. */
  function setWorld(object: any, world: any) {
    const local = world.clone()
    if (object.parent) {
      object.parent.updateWorldMatrix(true, false)
      local.premultiply(object.parent.matrixWorld.clone().invert())
    }
    object.matrix.copy(local)
    object.updateWorldMatrix(false, true)
  }

  let held: {
    pieces: { piece: Piece; world: any }[]
    from: any
    before: StageState
    /** Where the hand has it. */
    goal: Hold
    grip: Grip<Piece> | null
  } | null = null
  const waiting: (() => void)[] = []
  let dragged = false

  /** At a right angle to the plane the hand moves something in, where it does so
   *  in a plane and not along an axis. */
  function across(): any {
    const axis = (handle.axis ?? '') as string
    if (tool !== 'translate' || axis.length < 2) return null
    if (axis === 'XYZ') return camera.getWorldDirection(new THREE.Vector3())
    const left = ['X', 'Y', 'Z'].findIndex((one) => !axis.includes(one))
    const way = new THREE.Vector3().setComponent(left, 1)
    return ownAxes ? way.applyQuaternion(anchor.quaternion) : way
  }

  /** Takes what is held to where the hand has it, or as far as there is room. */
  function pull(within = PATIENCE) {
    const { pieces: some, from: start, before, goal, grip } = held!
    if (grip) {
      const { at, turn, size } = grip.follow(goal, { turns: tool !== 'translate', across: across(), within })
      anchor.position.copy(at)
      anchor.quaternion.copy(turn)
      anchor.scale.copy(size)
      const met = grip.met()
      bump.visible = !!met
      if (met) bump.box.copy(boxOf((partUnder(met.what, met.mesh) ?? met.what).object))
    }
    anchor.updateMatrixWorld(true)
    const went = anchor.matrixWorld.clone().multiply(start)
    for (const { piece, world } of some) setWorld(piece.object, went.clone().multiply(world))
    redraw()
    events.handling(selected, before)
  }

  handle.addEventListener('objectChange', () => {
    if (!held) return
    const { scale } = anchor
    // Several are sized alike: wider along the room, a turned one would lean.
    if (held.pieces.length > 1) {
      const most = [scale.x, scale.y, scale.z].reduce((a, b) => Math.abs(Math.log(Math.abs(b) || 1e-6)) > Math.abs(Math.log(Math.abs(a) || 1e-6)) ? b : a)
      scale.setScalar(most)
    }
    scale.clampScalar(SMALLEST, LARGEST)
    held.goal = holdOf()
    pull()
  })
  const holdOf = (): Hold =>
    ({ at: anchor.position.clone(), turn: anchor.quaternion.clone(), size: anchor.scale.clone() })
  handle.addEventListener('change', redraw)
  handle.addEventListener('dragging-changed', (e: { value: unknown }) => {
    view.follow(!e.value)
    if (e.value && selected.length) {
      dragged = true
      anchor.updateMatrixWorld(true)
      held = {
        pieces: selected.map((piece) => {
          piece.object.updateWorldMatrix(true, true)
          return { piece, world: piece.object.matrixWorld.clone() }
        }),
        from: anchor.matrixWorld.clone().invert(),
        before: capture(),
        goal: holdOf(),
        grip: solid ? createGrip(crowdOf(selected, { sunk: true }), holdOf(), selected.length > 1 || !selected[0]!.thing) : null,
      }
    } else if (held) {
      if (held.grip?.late) pull(Infinity)
      const { pieces: some, before } = held
      held = null
      bump.visible = false
      settle()
      events.handled(some.map((one) => one.piece), before)
      waiting.splice(0).forEach((go) => go())
    }
  })

  /** Takes the piece out of a hand that still holds it. What the hand did so
   *  far holds, and the rest of its movement does nothing: the view does not
   *  begin to turn under the same finger. */
  function letGo() {
    if (!handle.dragging) return
    handle.dragging = false
    handle.axis = null
    view.follow(false)
  }

  /** Takes back what a hand is in the middle of. False where none holds
   *  anything. */
  function abandon(): boolean {
    if (!held) return false
    const { before } = held
    held = null
    bump.visible = false
    letGo()
    restore(before)
    waiting.splice(0).forEach((go) => go())
    return true
  }

  /** Resolves once no hand holds a piece: a change that arrives from the
   *  dialogue waits for it, or each would be taken back with the other. */
  const released = () => held ? new Promise<void>((go) => waiting.push(go)) : Promise.resolve()

  setTool('translate')

  /** A drag shifts the view, also where the handle is. */
  function setShifting(on: boolean) {
    view.shifting(on)
    handle.enabled = !on
    handle.axis = null
    redraw()
  }

  const ray = new THREE.Raycaster()
  /** Finds what is hidden as well: something stands on a hidden shelf, too. */
  const plumb = new THREE.Raycaster()
  plumb.layers.enableAll()
  let several = false
  let pressed: { x: number; y: number } | null = null
  canvas.addEventListener('pointerdown', (e) => {
    pressed = e.isPrimary ? { x: e.clientX, y: e.clientY } : null
  })
  // A touch the system takes away (a gesture of its own, a call) ends without
  // `pointerup`, which is all the handle listens for.
  canvas.addEventListener('pointercancel', () => {
    letGo()
    view.follow(true)
    pressed = null
    dragged = false
  })
  /** A press takes the thing, a second one on it the part under it. With Shift
   *  it comes to what is selected, or goes from it. */
  canvas.addEventListener('pointerup', (e) => {
    if (!handle.dragging) view.follow(true)
    const from = pressed
    pressed = null
    if (dragged) { dragged = false; return }
    if (!from || Math.hypot(e.clientX - from.x, e.clientY - from.y) > 6) return
    const hit = underPointer(e)
    if (e.shiftKey || several) {
      if (hit) toggle(hit.thing)
      return
    }
    if (!hit) return select([])
    const open = selected.length === 1 && (selected[0] === hit.thing || selected[0]!.thing === hit.thing)
    select([(open && partUnder(hit.thing, hit.h.object)) || hit.thing])
  })
  /** The thing a pointer is over, and where it meets it. */
  function underPointer(e: { clientX: number; clientY: number }): { thing: Piece; h: any } | undefined {
    const b = canvas.getBoundingClientRect()
    ray.setFromCamera(new THREE.Vector2(
      ((e.clientX - b.left) / b.width) * 2 - 1, 1 - ((e.clientY - b.top) / b.height) * 2), camera)
    return standing()
      .flatMap((thing) => ray.intersectObject(thing.object, true)
        .filter((h: any) => shown(h.object)).slice(0, 1).map((h: any) => ({ thing, h })))
      .sort((a, b2) => a.h.distance - b2.h.distance)[0]
  }

  /** Where something let go over the scene stands: on what lies level under the
   *  pointer, before what rises there, else on the floor. Null beside it. */
  function spotAt(e: { clientX: number; clientY: number }): Spot | null {
    const hit = underPointer(e)
    const way = hit?.h.face?.normal.clone().transformDirection(hit.h.object.matrixWorld)
    // A surface seen from its back faces whoever looks all the same.
    if (way?.dot(ray.ray.direction) > 0) way.negate()
    if (way?.y > 0.9) return { x: hit!.h.point.x, y: hit!.h.point.y, z: hit!.h.point.z }
    const at = hit
      ? hit.h.point.clone().addScaledVector(way.setY(0).normalize(), 0.3)
      : ray.ray.intersectPlane(new THREE.Plane(UP), new THREE.Vector3())
    if (!at || Math.hypot(at.x, at.z) > FLOOR) return null
    return { x: at.x, y: groundAt(at.x, at.z), z: at.z }
  }

  /** Shows that place, or none. */
  function mark(at: Spot | null) {
    landing.visible = !!at
    if (at) landing.position.set(at.x, at.y + 0.004, at.z)
    redraw()
  }

  function shown(object: any): boolean {
    for (let o = object; o; o = o.parent) if (!o.visible) return false
    return true
  }
  function partUnder(thing: Piece, object: any): Piece | undefined {
    for (let o = object; o && o !== thing.object; o = o.parent) {
      const part = partsOf(thing).find((p) => p.object === o)
      if (part) return part
    }
    return undefined
  }

  // ── Changes by dialogue ───────────────────────────────────────────────────

  /** Moves an object, or several as one, so that the middle of the box around
   *  them lies over a point, its lowest point at the height given. */
  function stand(objects: any, x: number, y: number, z: number) {
    const some = [objects].flat()
    const box = some.reduce((all, o) => all.union(boxOf(o)), new THREE.Box3())
    const middle = box.getCenter(new THREE.Vector3())
    const by = new THREE.Vector3(x - middle.x, y - box.min.y, z - middle.z)
    some.forEach((o) => shift(o, by))
  }
  function shift(object: any, by: any) {
    object.updateWorldMatrix(true, false)
    setWorld(object, new THREE.Matrix4().makeTranslation(by.x, by.y, by.z).multiply(object.matrixWorld))
  }

  /** The highest point of a piece over a point of the floor, or the highest
   *  below a height. */
  function surfaceAt(object: any, x: number, z: number, below = 50): number | null {
    plumb.set(new THREE.Vector3(x, below, z), new THREE.Vector3(0, -1, 0))
    const hit = plumb.intersectObject(object, true).find((h: any) => shown(h.object))
    return hit ? hit.point.y : null
  }

  /** Where things go that are to stand on another: the middle of it, or next to
   *  what stands there already. */
  function placeOn(some: Piece[], on: Piece): { x: number; z: number } {
    const under = footprint(on.object)
    const own = around(some)
    const size = footprintOf(own)
    const y = topOf(on.object, under.x, under.z, size)
    const others = standing().filter((t) => !some.includes(t) && t !== on).map((t) => t.object)
      .filter((o) => {
        const box = boxOf(o)
        return box.max.y > y + 0.005 && box.min.y < y + own.max.y - own.min.y
      })
    return roomOn(under, size, others.map(footprint), (x, z) => {
      const here = surfaceAt(on.object, x, z)
      return here !== null && Math.abs(here - y) < 0.02
    })
  }

  /** The height of what a thing would stand on: the surface under the middle of
   *  it, or the highest one under the rest of it where the middle is open. */
  function topOf(object: any, x: number, z: number, size: Footprint): number {
    const middle = surfaceAt(object, x, z)
    if (middle !== null) return middle
    const around = [-0.4, 0, 0.4]
      .flatMap((i) => [-0.4, 0, 0.4].map((j) => surfaceAt(object, x + i * size.w, z + j * size.d)))
      .filter((y): y is number => y !== null)
    return around.length ? Math.max(...around) : boxOf(object).max.y
  }

  /** Turns or sizes pieces about the point their handle stands at. A thing keeps
   *  its lowest point at the height it had: one that is tipped over lies on
   *  what it stood on. `make` says how far it is at a share of the way: a part
   *  that is solid goes as far as there is room. */
  function about(some: Piece[], own: boolean, make: (m: any, share: number) => any) {
    const box = around(some)
    const onFloor = some.length > 1 || !some[0]!.thing
    const at = box.getCenter(new THREE.Vector3())
    if (onFloor) at.y = box.min.y
    const q = own && some.length === 1 ? some[0]!.object.getWorldQuaternion(new THREE.Quaternion()) : new THREE.Quaternion()
    const frameAt = new THREE.Matrix4().compose(at, q, new THREE.Vector3(1, 1, 1))
    const by = (share: number) => frameAt.clone().multiply(make(new THREE.Matrix4(), share)).multiply(frameAt.clone().invert())
    const went = by(solid && !onFloor ? farthest(some, by) : 1)
    for (const { object: o } of some) setWorld(o, went.clone().multiply(o.matrixWorld))
    if (!onFloor) return
    const up = new THREE.Vector3(0, box.min.y - around(some).min.y, 0)
    some.forEach((p) => shift(p.object, up))
  }

  function farthest(some: Piece[], by: (share: number) => any): number {
    const crowd = crowdOf(some, { sunk: true })
    crowd.begin()
    return crowd.advance(by)
  }

  /** Changes what a thing consists of. It stands at the height it stood at,
   *  whatever came in under it. */
  function alter(thing: Piece, { parts = [], without = [], name }: Extract<Act, { do: 'alter' }>, origin: string) {
    const o = thing.object
    const low = boxOf(o).min.y
    const places = parts.map(({ instead_of: place }) =>
      place === undefined ? [] : place === thing.id ? thing.parts.filter(there) : [find(place)])
    const gone = [...places.flat(), ...without.map(find)]
    parts.forEach(({ name: title, look, solids }, i) => {
      const make = { look, solids }
      const object = surfaces.partOf(make)
      // It lies as the part it is there for, which was built in the same measure.
      const [was] = places[i]!
      if (was?.make && places[i]!.length === 1) object.matrix.copy(was.object.matrix)
      object.matrixAutoUpdate = false
      o.add(object)
      thing.parts.push({ id: `${thing.id}.${thing.parts.length + 1}`, title, origin, thing, parts: [], object, make })
    })
    gone.forEach((p) => { p.object.visible = false })
    if (name) thing.title = name
    const box = boxOf(o)
    if (box.isEmpty()) o.visible = false
    else shift(o, new THREE.Vector3(0, low - box.min.y, 0))
  }

  function remove(some: Piece[]) {
    for (const piece of some) {
      piece.object.visible = false
      // With its last part a thing is gone as well.
      if (piece.thing && boxOf(piece.thing.object).isEmpty()) piece.thing.object.visible = false
    }
  }

  /** Carries out one change. The pieces it was made to; none for the light. */
  /** Turns things, as one, until the front of the first looks at another. */
  function face(some: Piece[], to: Piece) {
    const middle = (of: Piece[]) => around(of).getCenter(new THREE.Vector3())
    const way = middle([to]).sub(middle(some))
    const front = new THREE.Vector3(0, 0, 1).transformDirection(some[0]!.object.matrixWorld)
    if (Math.hypot(way.x, way.z) < 0.01 || Math.hypot(front.x, front.z) < 0.01) return
    const by = Math.atan2(way.x, way.z) - Math.atan2(front.x, front.z)
    about(some, false, (m) => m.makeRotationY(by))
    settle()
  }

  /** Spreads things around another, each with its front to it. */
  function surround(sets: Piece[][], base: Piece) {
    sets.forEach((some, n) => {
      const put = () => {
        const box = around(some)
        const { w, d } = footprintOf(box)
        const others = taken(box.max.y - box.min.y, base, ...sets.slice(n).flat())
        const { x, z } = placeAround(footprint(base.object), { w, d }, n, sets.length, view.viewer(), others)
        stand(some.map((p) => p.object), x, groundAt(x, z, ...some), z)
      }
      put()
      face(some, base)
      // Turned, it covers another ground.
      put()
    })
    settle()
  }

  function carryOut(act: Act, origin = ''): Piece[] {
    if (act.do === 'light') {
      setLight({ ...act, cloud: act.cloud ?? light.cloud })
      events.changed()
      return []
    }
    const some = [act.id].flat().map(find)
    const box = around(some)
    const objects = some.map((p) => p.object)
    if (act.do === 'place') {
      const beside = act.beside === undefined ? null : find(act.beside)
      const to = beside
        ? placeBeside(footprint(beside.object), footprintOf(box), act.side ?? 'right', view.viewer(),
          taken(box.max.y - box.min.y, ...some, beside))
        : { x: act.x ?? 0, z: act.z ?? 0 }
      stand(objects, to.x, groundAt(to.x, to.z, ...some), to.z)
      loosen(some)
    } else if (act.do === 'put_on') {
      const on = find(act.on)
      const { x, z } = act.x !== undefined && act.z !== undefined ? { x: act.x, z: act.z } : placeOn(some, on)
      stand(objects, x, topOf(on.object, x, z, footprintOf(box)), z)
      loosen(some, PILE)
    } else if (act.do === 'alter') {
      alter(some[0]!, act, origin)
      if (there(some[0]!)) loosen(some)
    } else if (act.do === 'move') {
      glide(some, new THREE.Vector3(...act.by))
    } else if (act.do === 'turn') {
      const axis = act.axis ? new THREE.Vector3(...act.axis).normalize() : UP
      about(some, false, (m, share) => m.makeRotationAxis(axis, degToRad(act.degrees) * share))
      loosen(some)
    } else if (act.do === 'size') {
      about(some, true, (m, share) => m.makeScale(...act.factor.map((f) => 1 + (f - 1) * share)))
      loosen(some)
    } else if (act.do === 'remove') {
      remove(some)
    }
    settle()
    return some
  }

  // ── Changes from the tools of the window ──────────────────────────────────

  /** The same once more, with room beside it. A part stands in the same thing. */
  function duplicate(piece: Piece, title: string): Piece {
    const object = piece.object.clone(true)
    let copy: Piece
    if (piece.thing) {
      const { thing } = piece
      copy = { ...piece, id: `${thing.id}.${thing.parts.length + 1}`, title, object }
      piece.object.parent.add(object)
      const { w } = footprint(piece.object)
      const { right } = view.viewer()
      shift(object, new THREE.Vector3(right[0], 0, right[1]).multiplyScalar(w * 1.1))
      thing.parts.push(copy)
    } else {
      const same = new Map<any, any>()
      const copies: any[] = []
      object.traverse((o: any) => copies.push(o))
      piece.object.traverse((o: any) => same.set(o, copies.shift()))
      copy = { ...piece, id: String(++numbered), title, object, parts: [] }
      copy.parts = piece.parts.filter(there)
        .map((p, i) => ({ ...p, id: `${copy.id}.${i + 1}`, thing: copy, object: same.get(p.object) }))
      const box = boxOf(piece.object)
      const foot = footprintOf(box)
      const room = roomFor(foot, taken(box.max.y - box.min.y), foot)
      things.push(copy)
      scene.add(object)
      stand(object, room.x, groundAt(room.x, room.z, copy), room.z)
      loosen([copy])
    }
    settle()
    return copy
  }

  /** Down to the floor, or to what lies flat on it. */
  function toFloor(some: Piece[]) {
    for (const piece of some) {
      const { x, z } = footprint(piece.object)
      stand(piece.object, x, groundAt(x, z, piece.thing ?? piece), z)
      loosen([piece])
    }
    settle()
  }

  function rename(piece: Piece, title: string) {
    piece.title = title
    settle()
  }

  /** The extent of a piece along its own axes, in metres. */
  function extent(piece: Piece): any {
    const o = piece.object
    o.updateWorldMatrix(true, true)
    const size = boxOf(o, o.matrixWorld.clone().invert()).getSize(new THREE.Vector3())
    return size.multiply(new THREE.Vector3().setFromMatrixScale(o.matrixWorld))
  }
  const turnOf = (o: any) => new THREE.Euler().setFromQuaternion(o.getWorldQuaternion(new THREE.Quaternion()), 'YXZ')

  function pose(piece: Piece): Pose {
    const box = boxOf(piece.object)
    const { x, z } = footprintOf(box)
    const turn = turnOf(piece.object)
    return {
      at: [x, box.min.y, z],
      turn: [turn.x, turn.y, turn.z].map(radToDeg) as Pose['turn'],
      size: extent(piece).toArray(),
    }
  }

  /** Puts a piece where a number says, in one of the three. */
  function setPose(piece: Piece, to: Partial<Pose>) {
    if (to.at && piece.thing) glide([piece], new THREE.Vector3(...to.at).sub(new THREE.Vector3(...pose(piece).at)))
    else if (to.at) stand(piece.object, ...to.at)
    if (to.turn) {
      const wanted = new THREE.Quaternion().setFromEuler(new THREE.Euler(...(to.turn.map(degToRad) as Pose['turn']), 'YXZ'))
      const by = wanted.multiply(piece.object.getWorldQuaternion(new THREE.Quaternion()).invert())
      about([piece], false, (m, share) => m.makeRotationFromQuaternion(new THREE.Quaternion().slerp(by, share)))
    }
    if (to.size) {
      const is = extent(piece).toArray() as number[]
      const factor = to.size.map((n, i) => is[i]! < 1e-6 ? 1 : Math.max(n, 0.001) / is[i]!) as Pose['size']
      about([piece], true, (m, share) => m.makeScale(...factor.map((f) => 1 + (f - 1) * share)))
    }
    loosen([piece])
    settle()
  }

  /** Hidden pieces are there, and nobody sees them: a wall that stands before
   *  everything else. The light goes through them, and a press as well. */
  const hidden = new Set<Piece>()
  function setHidden(piece: Piece, on: boolean) {
    if (on) hidden.add(piece)
    else hidden.delete(piece)
    const root = (piece.thing ?? piece).object
    root.traverse((o: any) => o.layers.set(0))
    for (const one of hidden) {
      if ((one.thing ?? one).object === root) one.object.traverse((o: any) => o.layers.set(1))
    }
    roll()
    redraw()
    events.changed()
  }

  const list = (): Listed[] => standing().map((t) => ({
    id: t.id, title: t.title, hidden: hidden.has(t),
    parts: partsOf(t).map((p) => ({ id: p.id, title: p.title, hidden: hidden.has(p) })),
  }))

  // ── Light, and the scene in numbers ───────────────────────────────────────

  function setLight(next: Light) {
    light = { direction: next.direction, height: next.height, cloud: next.cloud ?? 0 }
    sky.set(light)
    shineFrom(light)
  }
  /** Under clouds the shadows are soft, as far as things stand: with those a hand
   *  is moving where they are now, by the frames around them. */
  function soften() {
    const box = stands.clone()
    selected.forEach((_, i) => box.union(frameOf(i).box))
    widen(sun, sky.wide(), box)
    widen(cover, sky.clouds() ? Math.PI / 4 : 0, box)
  }
  function shineFrom({ direction, height }: Light) {
    const a = degToRad(direction)
    const h = degToRad(height)
    // Beyond everything that throws a shadow.
    const { camera: eye } = sun.shadow
    const far = eye.right + 6
    // Over the floor a shadow is the longer, the lower the sun stands, until the
    // floor has gone over into the sky. The gap that keeps a surface from
    // shading itself stays the same length on that way.
    eye.far = 2 * far + Math.min(eye.right / Math.tan(h), 20 * eye.right)
    eye.updateProjectionMatrix()
    sun.shadow.bias = (-0.0004 * 2 * far) / eye.far
    sun.position.set(Math.sin(a) * Math.cos(h) * far, Math.sin(h) * far, Math.cos(a) * Math.cos(h) * far)
    const { right } = eye
    Object.assign(cover.shadow.camera, { left: -right, right, top: right, bottom: -right, near: 0.5, far: far + 1 })
    cover.shadow.camera.updateProjectionMatrix()
    cover.shadow.bias = -0.0004
    cover.position.set(0, far, 0)
    soften()
    redraw()
  }
  setLight(light)

  /** Opens a ground of the library. What comes back covers the floor with it. */
  async function openGround(ground: Ground): Promise<() => void> {
    await floor.load(ground)
    return () => {
      floor.lay(ground.id)
      redraw()
      events.changed()
    }
  }

  /** The scene as numbers, the way the dialogue reads it. */
  function describe() {
    const corners = (box: any) => ({
      from: [box.min.x, box.min.y, box.min.z].map(round),
      to: [box.max.x, box.max.y, box.max.z].map(round),
    })
    return {
      things: standing().map((t) => {
        const o = t.object
        const front = new THREE.Vector3(0, 0, 1).transformDirection(o.matrixWorld)
        const own = o.matrixWorld.clone().invert()
        const parts = partsOf(t)
        const piece = (p: Piece, make?: Make) => ({
          id: p.id,
          name: p.title,
          ...corners(boxOf(p.object)),
          own: corners(boxOf(p.object, own)),
          ...(make ? { built: make } : {}),
        })
        return {
          // What consists of one part alone is described at the thing.
          ...piece(t, parts.length ? undefined : t.parts.find(there)?.make),
          front: [round(front.x), round(front.z)],
          // As long as the sheet itself is there.
          ...(t.file?.flat && t.parts.some((p) => there(p) && !p.make) ? { flat: t.file.flat } : {}),
          ...(parts.length ? { parts: parts.map((p) => piece(p, p.make)) } : {}),
        }
      }),
      viewer: view.viewer(),
      light: { ...light },
      ground: floor.lies(),
    }
  }

  // ── Drawing ───────────────────────────────────────────────────────────────

  /** What the window shows, without handle, frames and lines, or things of the
   *  scene alone, large in the middle of the picture. The canvas holds it until
   *  the browser draws next: `read` takes it at once. */
  function unmarked<T>(read: () => T, of?: Piece[]): T {
    const eye = of ? view.portrait(around(of)) : camera
    const out = [
      handle.getHelper(), grid, landing, bump, ...frames,
      ...(of ? standing().filter((t) => !of.includes(t)).map((t) => t.object) : []),
    ]
    const were = out.map((o) => o.visible)
    out.forEach((o) => { o.visible = false })
    sky.settle()
    renderer.render(scene, eye)
    const taken = read()
    out.forEach((o, i) => { o.visible = were[i]! })
    redraw()
    return taken
  }

  /** The view as a picture file, or one of these things alone. */
  async function picture(of?: Piece[]): Promise<Blob> {
    const blob = await unmarked(() => new Promise<Blob | null>((done) => canvas.toBlob(done, 'image/jpeg', 0.92)), of)
    if (!blob) throw new Error('the browser gave no picture')
    return blob
  }

  /** How the scene is seen, for Blender to see it the same; with `travelling`,
   *  how the camera travels too. */
  const seen = (travelling = false): SceneView => ({
    eye: view.eye(), light: { ...light }, clouds: sky.clouds(), ground: floor.lies(), exposure: sky.exposure(),
    size: [canvas.clientWidth, canvas.clientHeight],
    ...(travelling ? { path: travelFor(RATE) } : {}),
  })

  // ── The camera travelling ─────────────────────────────────────────────────

  const copied = ({ stops, seconds }: Travel): Travel => ({
    stops: stops.map(({ at, target, lens }) => ({ at: [...at], target: [...target], lens })), seconds,
  })
  function setTravel(next: Travel) {
    travel = copied({ stops: next.stops, seconds: THREE.MathUtils.clamp(next.seconds, SECONDS.least, SECONDS.most) })
  }
  /** The view as it is, as one the camera can travel through. */
  function stopHere(): Stop {
    const { at, target, lens } = view.keep()
    return { at, target, lens: lens ?? view.lens() }
  }

  /** Waits for the next picture of the screen. */
  const frame = (signal: AbortSignal) => new Promise<void>((done, fail) => {
    requestAnimationFrame(() => (signal.aborted ? fail(signal.reason) : done()))
  })
  /** And from there until the time has come. */
  async function until(time: number, signal: AbortSignal) {
    do await frame(signal)
    while (performance.now() < time - 4)
  }

  /** The camera goes the way of the travel and comes back to the view it left.
   *  In the window the way takes the time set, however fast the pictures come.
   *  With `take` each picture is drawn, `rate` of them a second, handed over as
   *  soon as it is, and the travel waits for it. What marks the scene is not
   *  drawn meanwhile, and no hand moves the view or a thing. */
  async function go(signal: AbortSignal, take?: { rate: number; add: (index: number, count: number) => Promise<void> }) {
    if (travel.stops.length < 2 || travelling) return
    const shot = along(travel)
    const { seconds } = travel
    const was = view.keep()
    const out = [handle.getHelper(), grid, landing, bump, ...frames]
    const were = out.map((o) => o.visible)
    travelling = true
    view.follow(false)
    handle.enabled = false
    tag.style.visibility = 'hidden'
    const show = (time: number) => {
      const { at, target, lens } = shot(time)
      view.pose(new THREE.Vector3().fromArray(at), new THREE.Vector3().fromArray(target), lens)
      out.forEach((o) => { o.visible = false })
      sky.settle()
      if (sky.clouds()) soften()
      renderer.render(scene, camera)
    }
    try {
      const began = performance.now()
      if (take) {
        const count = picturesOf(seconds, take.rate)
        for (let i = 0; i < count; i++) {
          const time = (i / (count - 1)) * seconds
          await until(began + time * 1000, signal)
          show(time)
          await take.add(i, count)
        }
      } else {
        for (let time = 0; ; time = Math.min((performance.now() - began) / 1000, seconds)) {
          await frame(signal)
          show(time)
          if (time >= seconds) break
        }
        await until(performance.now() + HOLD, signal)
      }
    } finally {
      out.forEach((o, i) => { o.visible = were[i]! })
      tag.style.visibility = ''
      handle.enabled = true
      view.follow(true)
      travelling = false
      view.goBack(was)
      redraw()
    }
  }

  /** The travel as a video, as the window draws it, with at most FILM pixels
   *  along the longer side of the picture. `progress` hears how much is done. */
  async function film(signal: AbortSignal, progress: (share: number) => void) {
    if (travel.stops.length < 2 || travelling) throw new Error('the camera has no way to travel')
    const { width, height } = host.getBoundingClientRect()
    const share = Math.min(window.devicePixelRatio || 1, 2, FILM / Math.max(width, height))
    renderer.setPixelRatio(1)
    renderer.setSize(2 * Math.round((width * share) / 2), 2 * Math.round((height * share) / 2), false)
    let writer: FilmWriter | null = null
    try {
      writer = await openFilm(canvas, RATE)
      const into = writer
      await go(signal, {
        rate: RATE,
        add: async (i, count) => {
          progress(i / (count - 1))
          await into.add(i / RATE, 1 / RATE)
        },
      })
      signal.throwIfAborted()
      return await into.finish()
    } catch (e) {
      await writer?.cancel().catch(() => {})
      throw e
    } finally {
      resize()
    }
  }

  /** The travel picture by picture, for Blender. Null where there is none. */
  function travelFor(rate: number): SceneTravel | null {
    if (travel.stops.length < 2) return null
    const shot = along(travel)
    const count = picturesOf(travel.seconds, rate)
    return {
      rate,
      frames: Array.from({ length: count }, (_, i) => {
        const { at, target, lens } = shot((i / (count - 1)) * travel.seconds)
        return { matrix: view.placeOf(new THREE.Vector3().fromArray(at), new THREE.Vector3().fromArray(target)), lens: round(lens) }
      }),
    }
  }

  function resize() {
    const { width, height } = host.getBoundingClientRect()
    if (!width || !height) return
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2))
    renderer.setSize(width, height, false)
    view.resize(width, height)
    // A canvas that was sized is empty until it is drawn to: left to the next
    // picture, it flickers while something beside it opens or closes.
    draw()
  }

  const corner = new THREE.Vector3()
  function draw() {
    stale = false
    sky.settle()
    selected.forEach((piece, i) => frameOf(i).box.copy(boxOf(piece.object)))
    frames.forEach((frame, i) => { frame.visible = i < selected.length })
    if (sky.clouds()) soften()
    const box = around(selected)
    if (!box.isEmpty()) {
      corner.set((box.min.x + box.max.x) / 2, box.max.y + 0.05, (box.min.z + box.max.z) / 2).project(camera)
      tag.style.transform = `translate(${((corner.x + 1) / 2) * canvas.clientWidth}px, ${((1 - corner.y) / 2) * canvas.clientHeight}px) translate(-50%, -100%)`
    }
    renderer.render(scene, camera)
  }
  const watcher = new ResizeObserver(resize)
  watcher.observe(host)
  resize()
  renderer.setAnimationLoop(() => {
    if (travelling) return
    view.tick()
    if (held?.grip?.late) pull()
    if (stale) draw()
  })

  function dispose() {
    disposed = true
    renderer.setAnimationLoop(null)
    watcher.disconnect()
    handle.detach()
    handle.dispose()
    view.dispose()
    surfaces.dispose()
    release(scene)
    floor.dispose()
    sky.dispose()
    renderer.dispose()
    renderer.forceContextLoss()
  }

  return {
    list, find, open, openCard, model, build, add, lineUp, keep, bring, goBack: view.goBack, capture, restore, measure,
    select, toggle, selectAll: () => select(standing()), setSeveral: (on: boolean) => { several = on },
    setTool, setShifting, setOwnAxes, setSteps, letGo, abandon, released,
    /** Whether things go into one another. Switching it moves nothing. */
    setSolid: (on: boolean) => { solid = on },
    carryOut, face, surround, duplicate, toFloor, rename, pose, setPose, setHidden,
    spotAt, mark,
    /** Whether films are in the scene, and whether they run. */
    films: () => ({ there: filmsSeen().length > 0, rolling }), roll: (on: boolean) => { roll(on); events.changed() },
    show: (some: Piece[]) => view.show(around(some)),
    /** The whole scene, or the pieces given, from a side or from here. */
    look: (from?: From, some?: Piece[]) => view.look(around(some?.length ? some : standing()), from),
    zoom: view.zoom, slide: view.slide, viewer: view.viewer,
    setLight, light: () => ({ ...light }), openGround, ground: floor.lies, describe, picture, hasOwn, seen, dispose,
    lens: view.lens, setLens: view.setLens,
    travel: () => copied(travel), setTravel, stopHere,
    /** A kept view, on the way there. */
    goTo: (stop: Stop) => view.goBack(stop, false),
    /** The travel in the window, until it is through or stopped. */
    play: (signal: AbortSignal) => go(signal),
    film,
  }
}

export type Scene3dStage = ReturnType<typeof createScene3dStage>
