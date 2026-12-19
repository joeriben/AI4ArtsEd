/**
 * The sky over the scene of the 3D window (composables/useScene3dStage.ts,
 * 2026-12-19): what is seen of it, the light it gives and the light of its sun,
 * for every height the sun can stand at. It is the sky Blender renders the same
 * scene under (devserver/blender_scripts/scene_in_blender.py), measured there
 * once (bake_sky.py), so that a rendered picture has the sky and the light that
 * were there before.
 *
 * Light is counted as Blender counts it and multiplied by one number that
 * depends on the height of the sun alone, as a camera is set for the hour
 * (`exposure`): whatever is brought into the scene leaves the brightness of the
 * rest as it was. Blender is handed the same number.
 */
import * as THREE from 'three'
import type { Light } from '@/composables/useScene3dStage'
import baked from '@/assets/scene3dSky.json'

/* eslint-disable @typescript-eslint/no-explicit-any -- three carries no types here */

const { heights: HEIGHTS, sun: SUN, down: DOWN, across: ACROSS, up: UP } = baked
const RADIANCE = new Uint16Array(Uint8Array.from(atob(baked.sky), (c) => c.charCodeAt(0)).buffer)
const { clamp, lerp, degToRad } = THREE.MathUtils
const { fromHalfFloat, toHalfFloat } = THREE.DataUtils

type Colour = [number, number, number]
const brightness = ([r, g, b]: number[]) => 0.2126 * r! + 0.7152 * g! + 0.0722 * b!

/** What the sky is at a height of the sun: between two that were measured. */
function at(height: number) {
  const n = clamp(HEIGHTS.filter((h) => h <= height).length - 1, 0, HEIGHTS.length - 2)
  const share = clamp((height - HEIGHTS[n]!) / (HEIGHTS[n + 1]! - HEIGHTS[n]!), 0, 1)
  const mix = (rows: number[][]) => rows[n]!.map((one, i) => lerp(one, rows[n + 1]![i]!, share)) as Colour
  const points = ACROSS * UP * 3
  return {
    sun: mix(SUN),
    down: mix(DOWN),
    sky: (i: number) => lerp(fromHalfFloat(RADIANCE[n * points + i]!), fromHalfFloat(RADIANCE[(n + 1) * points + i]!), share),
  }
}

/** What the middle of a picture is brought to, half of it sky and half of it a
 *  floor as light as the one the window begins with. */
const BRIGHT = 0.3
const FLOOR = 0.17
/** The rows of the sky that reach 30 degrees up. */
const LOW_ROWS = Math.round(Math.sqrt(30 / 90) * (UP - 1))

export function exposureAt(height: number): number {
  const { sun, down, sky } = at(height)
  const floor = (FLOOR / Math.PI) * (brightness(sun) * Math.sin(degToRad(height)) + brightness(down))
  let sum = 0
  for (let i = 0; i < ACROSS * LOW_ROWS; i++) sum += brightness([0, 1, 2].map((c) => sky(3 * i + c)))
  return BRIGHT / Math.sqrt(floor * (sum / (ACROSS * LOW_ROWS)))
}

/** The colour of the sky in a direction. `farOff` is what the eye sees there: in
 *  the last degrees above the horizon and below it the colour a little higher
 *  up, as in scene_in_blender.py (LOW), since the air turns dark there. */
export const SKY_GLSL = /* glsl */ `
uniform sampler2D skyOver;
uniform vec3 sunWay;
uniform vec2 sunAcross;
vec3 skyAt( vec3 way ) {
  float up = asin( clamp( way.y, 0.0, 1.0 ) ) / 1.57079632679;
  float across = acos( clamp( dot( normalize( way.xz + 1e-6 ), sunAcross ), -1.0, 1.0 ) ) / 3.14159265359;
  vec2 size = vec2( ${ACROSS}.0, ${UP}.0 );
  return texture2D( skyOver, ( vec2( across, sqrt( up ) ) * ( size - 1.0 ) + 0.5 ) / size ).rgb;
}
vec3 farOff( vec3 way ) {
  way = normalize( way );
  return skyAt( normalize( vec3( way.x, max( way.y, 0.06 ), way.z ) ) );
}
`

/* Colours come onto the screen as Blender develops them, with its view transform
   "AgX" and the look "Medium High Contrast". Three has that transform without a
   look and with a curve that is close to it; the curve here goes through what
   Blender 4.5 makes of greys from twelve stops below the middle one to five
   above it, two steps of 255 beside it at most. */
const CURVE = /* glsl */ `
vec3 developed( vec3 x ) {
  vec3 along = 2.8515 * ( x - 0.6456 );
  vec3 low = along / 0.5894;
  vec3 high = along / 0.7781;
  low = 0.5894 * low / pow( 1.0 + pow( abs( low ), vec3( 2.2625 ) ), vec3( 1.0 / 2.2625 ) );
  high = 0.7781 * high / pow( 1.0 + pow( abs( high ), vec3( 1.1321 ) ), vec3( 1.0 / 1.1321 ) );
  return max( 0.5689 + mix( low, high, step( 0.0, along ) ), 0.0 );
}
`
const tones: string = THREE.ShaderChunk.tonemapping_pars_fragment
const agx = tones.slice(tones.indexOf('vec3 AgXToneMapping'), tones.indexOf('vec3 NeutralToneMapping'))
THREE.ShaderChunk.tonemapping_pars_fragment = tones.replace(
  /vec3 CustomToneMapping\([^)]*\)\s*\{[^}]*\}/,
  CURVE + agx.replace('AgXToneMapping', 'CustomToneMapping')
    .replace(/color = clamp\( color, 0\.0, 1\.0 \);\s*color = agxDefaultContrastApprox\( color \);/, 'color = developed( color );'),
)

/** The sun is half a degree wide. */
const DISC = degToRad(0.27)

export function createSky(renderer: any, scene: any, sun: any) {
  renderer.toneMapping = THREE.CustomToneMapping
  renderer.toneMappingExposure = 1

  const over = new THREE.DataTexture(new Uint16Array(ACROSS * UP * 4), ACROSS, UP, THREE.RGBAFormat, THREE.HalfFloatType)
  over.minFilter = over.magFilter = THREE.LinearFilter
  /** Shared by everything the sky is drawn on (lib/scene3dGround.ts). */
  const uniforms = {
    skyOver: { value: over }, sunWay: { value: new THREE.Vector3(0, 1, 0) }, sunAcross: { value: new THREE.Vector2(0, 1) },
  }
  const under = { value: new THREE.Color() }
  const disc = { value: new THREE.Color() }

  const shell = (seen: string) => {
    const dome = new THREE.Mesh(new THREE.SphereGeometry(1, 32, 16), new THREE.ShaderMaterial({
      uniforms: { ...uniforms, under, disc },
      vertexShader: /* glsl */ `
varying vec3 way;
void main() {
  way = position;
  gl_Position = projectionMatrix * vec4( mat3( viewMatrix ) * position, 1.0 );
  gl_Position.z = gl_Position.w;
}`,
      fragmentShader: /* glsl */ `
#include <common>
#include <dithering_pars_fragment>
varying vec3 way;
uniform vec3 under;
uniform vec3 disc;
${SKY_GLSL}
void main() {
  vec3 to = normalize( way );
  ${seen}
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
  #include <dithering_fragment>
}`,
      // Its colours change so slowly that the steps of the screen would show.
      side: THREE.BackSide, depthWrite: false, dithering: true,
    }))
    dome.frustumCulled = false
    dome.renderOrder = -1
    return dome
  }
  // What is seen, and what gives light: the whole of the sky without its sun,
  // which is a light of its own, and below it the floor.
  const dome = shell(`gl_FragColor = vec4( farOff( to ) + disc * step( 0.06, to.y )
    * smoothstep( ${(1.1 * DISC).toFixed(6)}, ${(0.9 * DISC).toFixed(6)}, length( to - sunWay ) ), 1.0 );`)
  scene.add(dome)
  const around = new THREE.Scene()
  around.add(shell('gl_FragColor = vec4( to.y < 0.0 ? under : skyAt( to ), 1.0 );'))

  const surroundings = new THREE.PMREMGenerator(renderer)
  let lit: any = null
  let exposure = 1
  let stale = true
  let floor: Colour = [0, 0, 0]
  let falls: Colour = [0, 0, 0]

  /** The light of the hour, on the sky and from the sun. */
  function set({ direction, height }: Light) {
    const { sun: rays, down, sky } = at(height)
    const a = degToRad(direction)
    const h = degToRad(height)
    uniforms.sunAcross.value.set(Math.sin(a), Math.cos(a))
    uniforms.sunWay.value.set(Math.sin(a) * Math.cos(h), Math.sin(h), Math.cos(a) * Math.cos(h))
    exposure = exposureAt(height)
    const { data } = over.image
    for (let i = 0; i < ACROSS * UP; i++) {
      for (let c = 0; c < 3; c++) data[4 * i + c] = toHalfFloat(Math.min(sky(3 * i + c) * exposure, 65000))
      data[4 * i + 3] = 15360 // one
    }
    over.needsUpdate = true
    const strongest = Math.max(...rays)
    sun.color.setRGB(...(rays.map((one) => one / strongest) as Colour))
    sun.intensity = strongest * exposure
    const share = exposure / (Math.PI * DISC ** 2)
    disc.value.setRGB(...(rays.map((one) => Math.min(one * share, 5000)) as Colour))
    falls = rays.map((one, i) => one * Math.sin(h) + down[i]!) as Colour
    throwBack(floor)
  }

  /** The light the floor throws back, from its colour. */
  function throwBack(colour: Colour) {
    floor = colour
    under.value.setRGB(...(falls.map((one, i) => (one * floor[i]! * exposure) / Math.PI) as Colour))
    stale = true
  }

  /** Before a picture is drawn: what the things of the scene are lit by. */
  function settle() {
    if (!stale) return
    stale = false
    const was = lit
    lit = surroundings.fromScene(around)
    scene.environment = lit.texture
    was?.dispose()
  }

  function dispose() {
    lit?.dispose()
    surroundings.dispose()
    over.dispose()
    for (const one of [dome, ...around.children]) {
      one.geometry.dispose()
      one.material.dispose()
    }
  }

  return { set, throwBack, settle, uniforms, exposure: () => exposure, dispose }
}

export type Sky = ReturnType<typeof createSky>
