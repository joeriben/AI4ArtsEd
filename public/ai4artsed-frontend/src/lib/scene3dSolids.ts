/**
 * The meshes of an object the dialogue of the 3D window builds
 * (composables/useScene3dStage.ts, 2026-12-16): simple solids with measures,
 * as the language model describes them, and their surfaces.
 *
 * What may stand in a description is laid down at the server
 * (devserver/my_app/services/scene3d_parts.py, GRAMMAR), which lets nothing
 * else through; the types here are the same in TypeScript. Lengths are metres,
 * angles degrees, y points up and z to the front.
 */
import * as THREE from 'three'
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js'
import { mergeGeometries, toCreasedNormals } from 'three/examples/jsm/utils/BufferGeometryUtils.js'

/* eslint-disable @typescript-eslint/no-explicit-any -- three carries no types here */

export type Grain = 'wood' | 'leather' | 'cloth' | 'stone'
type V2 = [number, number]
type V3 = [number, number, number]

export interface Look {
  color: string
  roughness?: number
  metalness?: number
  opacity?: number
  glow?: number
  grain?: Grain
}

type Shape =
  | { solid: 'box'; size: V3; round?: number }
  | { solid: 'cylinder'; radius: number | V2; height: number }
  | { solid: 'ball'; size: V3 }
  | { solid: 'ring'; radius: number; rod: number; arc?: number }
  | { solid: 'turned'; profile: V2[]; curved?: boolean }
  | { solid: 'cut'; outline: V2[]; holes?: V2[][]; depth: number; round?: number; curved?: boolean }
  | { solid: 'bent'; path: V3[]; radius: number | number[]; closed?: boolean }

export type Copies = { count: number; by: V3 } | { count: number; about: V2; degrees: number }

export type Solid = Shape & {
  at?: V3
  turn?: V3
  look?: Look
  copies?: Copies[]
  mirror?: 'x' | 'z' | 'xz'
}

/** What a part is made of. */
export interface Make {
  look: Look
  solids: Solid[]
}

const { degToRad } = THREE.MathUtils
/** Two faces that meet at less than this run into each other, as on a vase;
 *  at more there is an edge. */
const EDGE = degToRad(36)

// ── The solids ──────────────────────────────────────────────────────────────

function outlineOf(points: V2[], curved?: boolean): any[] {
  const flat = points.map(([x, y]) => new THREE.Vector2(x, y))
  if (!curved) return flat
  return new THREE.CatmullRomCurve3(flat.map((p: any) => new THREE.Vector3(p.x, p.y, 0)), true, 'centripetal')
    .getPoints(points.length * 8).slice(0, -1).map((p: any) => new THREE.Vector2(p.x, p.y))
}

function bent({ path, radius, closed }: Extract<Shape, { solid: 'bent' }>, round: (sides: number) => number): any[] {
  const curve = new THREE.CatmullRomCurve3(path.map((p) => new THREE.Vector3(...p)), !!closed, 'centripetal')
  const radii = typeof radius === 'number' ? [radius] : radius
  const widest = Math.max(...radii)
  const steps = path.length === 2 && radii.length < 3 ? 1 : Math.min(400, round(12) * path.length)
  const around = round(14)
  const tube = new THREE.TubeGeometry(curve, steps, widest, around, !!closed)
  const at = (u: number) => {
    const place = u * (radii.length - 1)
    const i = Math.min(Math.floor(place), radii.length - 2)
    return radii.length === 1 ? widest : radii[i]! + (radii[i + 1]! - radii[i]!) * (place - i)
  }
  if (radii.length > 1) {
    const points = tube.attributes.position
    const v = new THREE.Vector3()
    for (let i = 0; i <= steps; i++) {
      const middle = curve.getPointAt(i / steps)
      for (let j = 0; j <= around; j++) {
        const n = i * (around + 1) + j
        v.fromBufferAttribute(points, n).sub(middle).multiplyScalar(at(i / steps) / widest).add(middle)
        points.setXYZ(n, v.x, v.y, v.z)
      }
    }
  }
  if (closed) return [tube]
  // The ends of a rod are round and not open.
  const ends = [0, 1].filter((u) => at(u) > 0).map((u) => {
    const p = curve.getPointAt(u)
    return new THREE.SphereGeometry(at(u), around, round(10)).translate(p.x, p.y, p.z)
  })
  return [tube, ...ends]
}

/** The geometries of one solid around its own origin; `smooth` ones already
 *  carry the normals they need. One that stands there in great number, such as a
 *  leaf or a nail, has fewer sides. */
function shapeOf(s: Shape, places: number): { geometries: any[]; smooth: boolean } {
  const share = Math.max(0.25, Math.min(1, Math.sqrt(60 / places)))
  const round = (sides: number) => Math.max(Math.min(sides, 6), Math.round(sides * share))
  const rim = Math.ceil(3 * share)
  switch (s.solid) {
    case 'box': {
      const edge = Math.min(s.round ?? 0, Math.min(...s.size) / 2 - 1e-5)
      return {
        geometries: [edge > 1e-4 ? new RoundedBoxGeometry(...s.size, rim, edge) : new THREE.BoxGeometry(...s.size)],
        smooth: true,
      }
    }
    case 'cylinder': {
      const [foot, top] = typeof s.radius === 'number' ? [s.radius, s.radius] : s.radius
      return { geometries: [new THREE.CylinderGeometry(top, foot, s.height, round(48))], smooth: true }
    }
    case 'ball':
      return { geometries: [new THREE.SphereGeometry(0.5, round(40), round(28)).scale(...s.size)], smooth: true }
    case 'ring': {
      const arc = s.arc ?? 360
      const rod = new THREE.TorusGeometry(s.radius, s.rod, round(14), Math.max(8, round(Math.ceil(arc / 5))), degToRad(arc))
      const ends = arc >= 360 ? [] : [0, degToRad(arc)].map((a) => new THREE.SphereGeometry(s.rod, round(14), round(10))
        .translate(s.radius * Math.cos(a), s.radius * Math.sin(a), 0))
      return { geometries: [rod, ...ends], smooth: true }
    }
    case 'turned': {
      const profile = s.profile.map(([r, y]) => new THREE.Vector2(r, y))
      const points = s.curved && profile.length > 2
        ? new THREE.SplineCurve(profile).getPoints(8 * (profile.length - 1)).map((p: any) => p.setX(Math.max(0, p.x)))
        : profile
      return { geometries: [new THREE.LatheGeometry(points, round(56))], smooth: false }
    }
    case 'cut': {
      const shape = new THREE.Shape(outlineOf(s.outline, s.curved))
      shape.holes = (s.holes ?? []).map((hole) => new THREE.Path(outlineOf(hole, s.curved)))
      const edge = Math.min(s.round ?? 0, s.depth / 2 - 1e-5)
      const bevel = edge > 1e-4
      const cut = new THREE.ExtrudeGeometry(shape, {
        depth: bevel ? s.depth - 2 * edge : s.depth,
        bevelEnabled: bevel, bevelThickness: edge, bevelSize: edge, bevelOffset: -edge, bevelSegments: rim,
        curveSegments: 1,
      })
      return { geometries: [cut.translate(0, 0, (bevel ? edge : 0) - s.depth / 2)], smooth: false }
    }
    case 'bent':
      return { geometries: bent(s, round), smooth: false }
  }
}

/** Every place a solid stands in, as matrices in the measure of the object. */
function placesOf(s: Solid): any[] {
  const own = new THREE.Matrix4().compose(
    new THREE.Vector3(...(s.at ?? [0, 0, 0])),
    // First about x, then y, then z, along the axes of the object.
    new THREE.Quaternion().setFromEuler(new THREE.Euler(...(s.turn ?? [0, 0, 0]).map(degToRad), 'ZYX')),
    new THREE.Vector3(1, 1, 1),
  )
  let places = [own]
  for (const row of s.copies ?? []) {
    places = Array.from({ length: row.count }, (_, n) => {
      if ('by' in row) return new THREE.Matrix4().makeTranslation(row.by[0] * n, row.by[1] * n, row.by[2] * n)
      const [x, z] = row.about
      return new THREE.Matrix4().makeTranslation(x, 0, z)
        .multiply(new THREE.Matrix4().makeRotationY(degToRad(row.degrees * n)))
        .multiply(new THREE.Matrix4().makeTranslation(-x, 0, -z))
    }).flatMap((step) => places.map((place) => step.clone().multiply(place)))
  }
  for (const axis of (s.mirror ?? '').split('')) {
    const other = new THREE.Matrix4().makeScale(axis === 'x' ? -1 : 1, 1, axis === 'z' ? -1 : 1)
    places = places.flatMap((place) => [place, other.clone().multiply(place)])
  }
  return places
}

/** Lays the surface on: from the side each face looks to, in metres, with the
 *  grain along the longest measure of the solid. */
function unwrap(geometry: any) {
  geometry.computeBoundingBox()
  const size = geometry.boundingBox.getSize(new THREE.Vector3()).toArray() as number[]
  const { position, normal } = geometry.attributes
  const uv = new Float32Array(position.count * 2)
  for (let i = 0; i < position.count; i += 3) {
    const look = [0, 0, 0]
    for (let k = 0; k < 3; k++) {
      look[0]! += normal.getX(i + k)
      look[1]! += normal.getY(i + k)
      look[2]! += normal.getZ(i + k)
    }
    const facing = look.map(Math.abs).indexOf(Math.max(...look.map(Math.abs)))
    const [a, b] = [0, 1, 2].filter((axis) => axis !== facing) as [number, number]
    const [along, across] = size[a]! >= size[b]! ? [a, b] : [b, a]
    for (let k = 0; k < 3; k++) {
      uv[2 * (i + k)] = position.getComponent(i + k, along)
      uv[2 * (i + k) + 1] = position.getComponent(i + k, across)
    }
  }
  geometry.setAttribute('uv', new THREE.BufferAttribute(uv, 2))
}

/** A mirrored solid shows its faces from behind until they run the other way. */
function turnFaces(geometry: any) {
  for (const attribute of Object.values(geometry.attributes) as any[]) {
    const { array, itemSize } = attribute
    for (let i = 0; i < array.length; i += 3 * itemSize) {
      for (let k = 0; k < itemSize; k++) {
        const kept = array[i + itemSize + k]
        array[i + itemSize + k] = array[i + 2 * itemSize + k]
        array[i + 2 * itemSize + k] = kept
      }
    }
  }
}

function geometriesOf(s: Solid): any[] {
  const places = placesOf(s)
  const { geometries, smooth } = shapeOf(s, places.length)
  const bodies = geometries.map((raw) => {
    let body = smooth ? raw : toCreasedNormals(raw, EDGE)
    if (body.index) body = body.toNonIndexed()
    for (const name of Object.keys(body.attributes)) {
      if (name !== 'position' && name !== 'normal') body.deleteAttribute(name)
    }
    body.clearGroups()
    unwrap(body)
    if (body !== raw) raw.dispose()
    return body
  })
  return places.flatMap((place) => bodies.map((body) => {
    const one = body.clone().applyMatrix4(place)
    if (place.determinant() < 0) turnFaces(one)
    return one
  }))
}

// ── The surfaces ────────────────────────────────────────────────────────────

/** Noise that closes at its edges, so that it can be laid side by side: a
 *  field of `nx` by `ny` values, blended in between. */
function noise(nx: number, ny: number, seed: number) {
  let state = seed
  const value = () => {
    state = (state * 1664525 + 1013904223) >>> 0
    return state / 4294967296
  }
  const field = Array.from({ length: nx * ny }, value)
  const soft = (t: number) => t * t * (3 - 2 * t)
  return (u: number, v: number) => {
    const x = u * nx, y = v * ny
    const i = Math.floor(x), j = Math.floor(y)
    const at = (a: number, b: number) => field[(((b % ny) + ny) % ny) * nx + (((a % nx) + nx) % nx)]!
    const s = soft(x - i), t = soft(y - j)
    return (at(i, j) * (1 - s) + at(i + 1, j) * s) * (1 - t) + (at(i, j + 1) * (1 - s) + at(i + 1, j + 1) * s) * t
  }
}

/** How bright a surface is at a point of it, 0 to 1, how many metres one piece
 *  of it covers, and how deep it goes. */
const SURFACES: Record<Grain, { metres: number; depth: number; bright: () => (u: number, v: number) => number }> = {
  wood: {
    metres: 0.7, depth: 0.6,
    bright: () => {
      const [wide, fine, pores, bend] = [noise(2, 14, 7), noise(3, 70, 11), noise(24, 180, 13), noise(3, 3, 17)]
      return (u, v) => {
        const w = v + 0.05 * (bend(u, v) - 0.5)
        return 0.62 + 0.2 * wide(u, w) + 0.12 * fine(u, w) + 0.06 * pores(u, w)
      }
    },
  },
  leather: {
    metres: 0.16, depth: 1.6,
    bright: () => {
      const [cells, folds, tone] = [noise(44, 44, 3), noise(22, 22, 5), noise(4, 4, 9)]
      return (u, v) => 0.74 + 0.12 * Math.abs(2 * cells(u, v) - 1) + 0.08 * Math.abs(2 * folds(u, v) - 1) + 0.06 * tone(u, v)
    },
  },
  cloth: {
    metres: 0.06, depth: 1.4,
    bright: () => {
      const tone = noise(6, 6, 21)
      return (u, v) => 0.78 + 0.1 * Math.sin(u * 40 * Math.PI) * Math.sin(v * 40 * Math.PI) + 0.12 * tone(u, v)
    },
  },
  stone: {
    metres: 0.9, depth: 0.8,
    bright: () => {
      const parts = [noise(4, 4, 31), noise(11, 11, 33), noise(37, 37, 35), noise(120, 120, 37)]
      return (u, v) => 0.62 + 0.16 * parts[0]!(u, v) + 0.1 * parts[1]!(u, v) + 0.07 * parts[2]!(u, v) + 0.05 * parts[3]!(u, v)
    },
  },
}

const PIXELS = 256

/** The surfaces and materials of one window. It frees them with itself. */
export function createSurfaces() {
  const textures = new Map<Grain, any>()
  const materials = new Map<string, any>()

  function textureOf(grain: Grain) {
    const known = textures.get(grain)
    if (known) return known
    const { metres, bright } = SURFACES[grain]
    const at = bright()
    const data = new Uint8Array(PIXELS * PIXELS * 4)
    for (let y = 0; y < PIXELS; y++) {
      for (let x = 0; x < PIXELS; x++) {
        const grey = Math.round(255 * Math.min(1, Math.max(0, at(x / PIXELS, y / PIXELS))))
        data.set([grey, grey, grey, 255], 4 * (y * PIXELS + x))
      }
    }
    const texture = new THREE.DataTexture(data, PIXELS, PIXELS)
    Object.assign(texture, {
      wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping,
      magFilter: THREE.LinearFilter, minFilter: THREE.LinearMipmapLinearFilter,
      generateMipmaps: true, anisotropy: 8, needsUpdate: true,
    })
    texture.repeat.set(1 / metres, 1 / metres)
    textures.set(grain, texture)
    return texture
  }

  function materialOf(look: Look) {
    const key = JSON.stringify([look.color, look.roughness, look.metalness, look.opacity, look.glow, look.grain])
    const known = materials.get(key)
    if (known) return known
    const texture = look.grain ? textureOf(look.grain) : null
    const material = new THREE.MeshStandardMaterial({
      color: look.color,
      roughness: look.roughness ?? 0.6,
      metalness: look.metalness ?? 0,
      side: THREE.DoubleSide,
      ...(texture ? { map: texture, bumpMap: texture, bumpScale: SURFACES[look.grain!].depth } : {}),
      ...(look.opacity !== undefined && look.opacity < 1
        ? { transparent: true, opacity: look.opacity, depthWrite: look.opacity > 0.5 } : {}),
      ...(look.glow ? { emissive: look.color, emissiveIntensity: look.glow } : {}),
    })
    materials.set(key, material)
    return material
  }

  /** A part as one object, a mesh for each look in it. */
  function partOf(make: Make): any {
    const by = new Map<any, any[]>()
    for (const solid of make.solids) {
      const material = materialOf(solid.look ?? make.look)
      by.set(material, [...(by.get(material) ?? []), ...geometriesOf(solid)])
    }
    const part = new THREE.Group()
    for (const [material, geometries] of by) {
      const mesh = new THREE.Mesh(mergeGeometries(geometries, false), material)
      geometries.forEach((g) => g.dispose())
      // Glass lets the light through.
      mesh.castShadow = !material.transparent
      mesh.receiveShadow = true
      part.add(mesh)
    }
    return part
  }

  function dispose() {
    textures.forEach((t) => t.dispose())
    materials.forEach((m) => m.dispose())
  }

  return { partOf, dispose }
}
