/**
 * The floor of the 3D window (composables/useScene3dStage.ts, 2026-12-19): the
 * smooth one it begins with, or one of the grounds of the library, such as
 * grass, sand, paving or water, which covers it as far as one can see. Far
 * behind the things it goes over into the sky.
 *
 * devserver/blender_scripts/scene_in_blender.py (`floor`, `covered`) lays the
 * same pictures in the same places: what is changed here is changed there.
 */
import * as THREE from 'three'
import { pictureOf } from '@/lib/scene3dSheets'
import { SKY_GLSL, type Sky } from '@/lib/scene3dSky'

/* eslint-disable @typescript-eslint/no-explicit-any -- three carries no types here */

/** The smooth floor, by its id in the library. */
export const PLAIN = 'plain_floor'
const PLAIN_COLOUR = '#77746f'

export interface Ground {
  id: string
  /** The folder its three pictures lie in. */
  url: string
  /** How many metres one picture covers. */
  tile: number
  /** Without a pattern, such as grass: the pictures lie there twice, turned and
   *  in another size, in patches, and no eye finds them again. */
  loose: boolean
  /** Its colour on the average. */
  colour: string
}

/** Long waves over the floor, each by how fast it goes along x and along -z and
 *  where it begins. Their mean is nowhere twice the same. The first say where
 *  one picture passes into the other, counted by the size of the picture, the
 *  others where the ground is a little lighter and darker, in metres. */
const PATCHES = [[2.03, 0.41, 0.3], [-0.91, 1.82, 1.7], [1.22, -1.52, 4.1], [0.3, 2.74, 2.2], [2.63, 1.62, 5]]
const BROAD = [[0.61, 0.23, 1], [-0.37, 0.55, 2.4], [0.18, -0.71, 0.4], [0.83, -0.42, 3.3]]
const swell = (waves: number[][]) =>
  `( ${waves.map(([x, y, from]) => `sin( dot( at, vec2( ${x!.toFixed(2)}, ${y!.toFixed(2)} ) ) + ${from!.toFixed(2)} )`).join(' + ')} ) / ${waves.length}.0`
/** The second lie: turned by this, and larger by so much. */
const TURN = THREE.MathUtils.degToRad(37)
const LARGER = 1.37

/** A loose ground whose picture covers less than this many metres is made even. */
const SMALL = 5
/** How many fields a picture is taken apart into for that, across and down. */
const FIELDS = 16
const STEPS = 4095
const LIGHT = Float32Array.from({ length: 256 }, (_, i) => (i <= 10 ? i / 255 / 12.92 : ((i / 255 + 0.055) / 1.055) ** 2.4))
const SHADE = Uint8ClampedArray.from({ length: STEPS + 1 }, (_, i) => {
  const light = i / STEPS
  return 255 * (light <= 0.0031308 ? light * 12.92 : 1.055 * light ** (1 / 2.4) - 0.055)
})

/** Takes out of a picture what is lighter, darker or of another colour over a
 *  whole stretch of it. Where the picture lies beside itself many times, that
 *  would show from afar as a weave. The points are red, green, blue and cover,
 *  a square of `side`. */
export function even(points: Uint8ClampedArray, side: number) {
  const field = side / FIELDS
  const sums = new Float32Array(FIELDS * FIELDS * 3)
  const whole = [0, 0, 0]
  for (let y = 0; y < side; y++) for (let x = 0; x < side; x++) {
    const from = 4 * (y * side + x)
    const into = 3 * (Math.floor(y / field) * FIELDS + Math.floor(x / field))
    for (let c = 0; c < 3; c++) sums[into + c]! += LIGHT[points[from + c]!]!
  }
  sums.forEach((sum, i) => { whole[i % 3]! += sum / (FIELDS * FIELDS) })
  // Between the middles of the fields, over the edge into the next picture.
  const between = Array.from({ length: side }, (_, at) => {
    const along = (at + 0.5) / field - 0.5
    const first = Math.floor(along)
    return [(first + FIELDS) % FIELDS, (first + 1) % FIELDS, along - first] as const
  })
  for (let y = 0; y < side; y++) {
    const [above, below, down] = between[y]!
    for (let x = 0; x < side; x++) {
      const [left, right, across] = between[x]!
      const at = 4 * (y * side + x)
      for (let c = 0; c < 3; c++) {
        const sum = (row: number) => sums[3 * (row * FIELDS + left) + c]! * (1 - across) + sums[3 * (row * FIELDS + right) + c]! * across
        const here = sum(above) * (1 - down) + sum(below) * down
        points[at + c] = SHADE[Math.round(Math.min(1, (LIGHT[points[at + c]!]! * whole[c]!) / Math.max(here, 1e-6)) * STEPS)]!
      }
    }
  }
}

/** The picture of a texture, made even. */
function evened(texture: any) {
  const canvas = document.createElement('canvas')
  canvas.width = canvas.height = texture.image.width
  const draw = canvas.getContext('2d', { willReadFrequently: true })!
  draw.drawImage(texture.image, 0, 0)
  const points = draw.getImageData(0, 0, canvas.width, canvas.height)
  even(points.data, canvas.width)
  draw.putImageData(points, 0, 0)
  texture.image = canvas
  texture.needsUpdate = true
}

const FRAGMENT_PARS = /* glsl */ `
varying vec3 place;
uniform float reach;
${SKY_GLSL}
#ifdef COVERED
uniform sampler2D groundColour;
uniform sampler2D groundNormal;
uniform sampler2D groundRough;
uniform float tile;
float patches( vec2 at ) { return ${swell(PATCHES)}; }
float broad( vec2 at ) { return ${swell(BROAD)}; }
#endif
`
const COVER = /* glsl */ `
#ifdef COVERED
  vec2 spot = vec2( place.x, - place.z );
  vec3 groundTint = texture2D( groundColour, spot / tile ).rgb;
  vec3 groundSlope = texture2D( groundNormal, spot / tile ).xyz * 2.0 - 1.0;
  float groundHow = texture2D( groundRough, spot / tile ).g;
  #ifdef LOOSE
    const mat2 turned = mat2( ${Math.cos(TURN).toFixed(6)}, ${Math.sin(TURN).toFixed(6)}, ${(-Math.sin(TURN)).toFixed(6)}, ${Math.cos(TURN).toFixed(6)} );
    vec2 other = turned * spot / ( tile * ${LARGER} );
    float share = smoothstep( -0.12, 0.12, patches( spot / tile ) );
    vec3 otherSlope = texture2D( groundNormal, other ).xyz * 2.0 - 1.0;
    otherSlope.xy = otherSlope.xy * turned;
    groundTint = mix( groundTint, texture2D( groundColour, other ).rgb, share );
    groundSlope = mix( groundSlope, otherSlope, share );
    groundHow = mix( groundHow, texture2D( groundRough, other ).g, share );
  #endif
  diffuseColor.rgb = groundTint * ( 1.0 + 0.15 * broad( spot ) );
#endif
`

export function createFloor(sky: Sky, anisotropy: number) {
  const its = {
    reach: { value: 10 }, tile: { value: 1 }, groundColour: { value: null as any }, groundNormal: { value: null as any }, groundRough: { value: null as any },
  }
  const material = new THREE.MeshStandardMaterial({ color: PLAIN_COLOUR, roughness: 0.95, dithering: true })
  material.onBeforeCompile = (shader: any) => {
    Object.assign(shader.uniforms, sky.uniforms, its)
    const put = (code: string, after: string, what: string) => code.replace(`#include <${after}>`, `#include <${after}>\n${what}`)
    shader.vertexShader = put(put(shader.vertexShader, 'common', 'varying vec3 place;'),
      'begin_vertex', 'place = ( modelMatrix * vec4( position, 1.0 ) ).xyz;')
    let code = put(shader.fragmentShader, 'common', FRAGMENT_PARS)
    code = put(code, 'map_fragment', COVER)
    code = put(code, 'roughnessmap_fragment', '#ifdef COVERED\n roughnessFactor = groundHow;\n#endif')
    code = put(code, 'normal_fragment_maps',
      '#ifdef COVERED\n normal = normalize( mat3( viewMatrix ) * vec3( groundSlope.x, groundSlope.z, - groundSlope.y ) );\n#endif')
    shader.fragmentShader = put(code, 'opaque_fragment', `gl_FragColor.rgb = mix( gl_FragColor.rgb, farOff( place - cameraPosition ),
      smoothstep( 2.0 * reach, 20.0 * reach, distance( place, cameraPosition ) ) );`)
  }
  const mesh = new THREE.Mesh(new THREE.CircleGeometry(2500, 80), material)
  mesh.rotation.x = -Math.PI / 2
  mesh.receiveShadow = true

  const loaded = new Map<string, { ground: Ground; colour: any; normal: any; rough: any }>()
  let lies = PLAIN

  /** Fetches the pictures of a ground; `lay` is at once from then on. */
  async function load(ground: Ground) {
    if (ground.id === PLAIN || loaded.has(ground.id)) return
    const [colour, normal, rough] = await Promise.all(['color', 'normal', 'rough'].map((name) => pictureOf(`${ground.url}/${name}.jpg`)))
    for (const one of [colour, normal, rough]) Object.assign(one, { wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping, anisotropy })
    colour.colorSpace = THREE.SRGBColorSpace
    if (ground.loose && ground.tile < SMALL) evened(colour)
    loaded.set(ground.id, { ground, colour, normal, rough })
  }

  const throwsBack = (colour: string) => sky.throwBack(new THREE.Color(colour).toArray())
  throwsBack(PLAIN_COLOUR)

  /** Covers the floor with a ground that was fetched, or with none. */
  function lay(id: string) {
    if (id === lies) return
    const found = loaded.get(id)
    const { STANDARD } = material.defines
    lies = found ? id : PLAIN
    material.defines = { STANDARD, ...(found ? { COVERED: '' } : {}), ...(found?.ground.loose ? { LOOSE: '' } : {}) }
    material.needsUpdate = true
    if (found) {
      its.tile.value = found.ground.tile
      its.groundColour.value = found.colour
      its.groundNormal.value = found.normal
      its.groundRough.value = found.rough
    }
    throwsBack(found?.ground.colour ?? PLAIN_COLOUR)
  }

  function dispose() {
    loaded.forEach(({ colour, normal, rough }) => [colour, normal, rough].forEach((one) => one.dispose()))
  }

  return {
    mesh, load, lay, lies: () => lies,
    /** How far things reach from the middle: the floor goes over into the sky
     *  from twice as far on. */
    reach: (far: number) => { its.reach.value = Math.max(10, far) },
    dispose,
  }
}
