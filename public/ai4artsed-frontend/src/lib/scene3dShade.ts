/**
 * The shadows of the 3D window under clouds (lib/scene3dSky.ts, 2026-12-20).
 * Without clouds three draws them, with the edge the sun gives them. Behind
 * clouds the light comes from a wide spot, and where it is all covered from the
 * whole of the sky: a shadow is sharp where a thing touches what it falls on,
 * and the softer, the further away the thing is.
 *
 * A light is marked as such a wide one by a negative radius of its shadow
 * (`widen`). The shader then looks at the shadow map within the cone the light
 * comes from: first how far above the place something stands in the way, then
 * how much of the cone it covers.
 *
 * Of a covered sky only what lies within 45 degrees of straight above is looked
 * at like that, through the second light with a shadow, which has no light of
 * its own: it darkens what the surroundings give (`OVERHEAD`). So things stand
 * on the floor and do not float over it.
 */
import * as THREE from 'three'

/* eslint-disable @typescript-eslint/no-explicit-any -- three carries no types here */

/** What lies within 45 degrees of straight above gives this share of the light a
 *  covered sky throws on the floor. */
export const OVERHEAD = 0.58

/** Makes the shadows of a light as soft as if it came from a cone: `half`, from
 *  the middle of the cone to its edge, in radians; 0 leaves them to three. The
 *  shadow map then begins right above `stands`, the box around what is there:
 *  the shader looks no further than that for what is in the way. To be called
 *  again whenever the light or the box changes. */
export function widen(light: any, half: number, stands: any) {
  const eye = light.shadow.camera
  const away = light.position.length()
  const highest = stands.isEmpty() ? 0 : ['x', 'y', 'z'].reduce((sum, axis) => {
    const way = light.position[axis] / away
    return sum + way * (way > 0 ? stands.max : stands.min)[axis]
  }, 0)
  const near = half ? THREE.MathUtils.clamp(away - highest - 0.05, 0.5, away) : 0.5
  if (near !== eye.near) {
    eye.near = near
    eye.updateProjectionMatrix()
  }
  light.shadow.radius = half ? (-Math.tan(half) * (eye.far - near)) / (2 * eye.right) : 0
}

const chunk = THREE.ShaderChunk as Record<string, string>
function put(name: string, old: string, now: string) {
  if (!chunk[name]!.includes(old)) throw new Error(`three has changed: ${name}`)
  chunk[name] = chunk[name]!.replace(old, now)
}

const HEAD = 'float getShadow( sampler2D shadowMap, vec2 shadowMapSize, float shadowIntensity, float shadowBias, float shadowRadius, vec4 shadowCoord ) {'
put('shadowmap_pars_fragment', HEAD, /* glsl */ `
#define LOOKS 20
#define RAYS 32
vec2 ray( int i, int all, float power, float turn ) {
  float angle = float( i ) * 2.39996323 + turn;
  return pow( ( float( i ) + 0.5 ) / float( all ), power ) * vec2( cos( angle ), sin( angle ) );
}
/* How much of a cone of light reaches a place. \`wide\` is how far the cone opens
   in the shadow map for one unit of its depth. \`flat_\` follows the surface itself,
   so that it does not shade itself where the light falls on it aslant. */
float coneOf( sampler2D shadowMap, float wide, float bias, bool flat_, vec3 at ) {
  vec3 across = dFdx( at );
  vec3 up = dFdy( at );
  if ( any( lessThan( at.xy, vec2( 0.0 ) ) ) || any( greaterThan( at, vec3( 1.0 ) ) ) ) return 1.0;
  vec2 slope = vec2( 0.0 );
  float area = across.x * up.y - across.y * up.x;
  if ( flat_ && abs( area ) > 1e-14 ) {
    slope = vec2( up.y * across.z - across.y * up.z, across.x * up.z - up.x * across.z ) / area;
    slope *= min( 1.0, 20.0 / max( length( slope ), 1e-6 ) );
  }
  float turn = 6.28318531 * fract( 52.9829189 * fract( dot( gl_FragCoord.xy, vec2( 0.06711056, 0.00583715 ) ) ) );
  float furthest = min( at.z * wide, 0.25 );
  float found = 0.0;
  float total = 0.0;
  for ( int i = 0; i < LOOKS; i ++ ) {
    vec2 to = furthest * ray( i, LOOKS, 1.0, turn );
    float over = at.z + min( dot( slope, to ), 0.0 ) + bias - unpackRGBAToDepth( texture2D( shadowMap, at.xy + to ) );
    if ( over > 0.0 && over * wide > length( to ) ) { found += 1.0; total += over; }
  }
  if ( found == 0.0 ) return 1.0;
  float spread = min( total / found * wide, 0.25 );
  float open = 0.0;
  for ( int i = 0; i < RAYS; i ++ ) {
    vec2 to = spread * ray( i, RAYS, 0.5, turn );
    float rises = flat_ ? min( dot( slope, to ), 0.0 ) : - 0.3 * length( to ) / wide;
    open += step( at.z + rises + bias, unpackRGBAToDepth( texture2D( shadowMap, at.xy + to ) ) );
  }
  return open / float( RAYS );
}
${HEAD}
  if ( shadowRadius < 0.0 ) return mix( 1.0, coneOf( shadowMap, - shadowRadius, shadowBias, true, shadowCoord.xyz ), shadowIntensity );
`)

// A light without light needs no shadow of its own.
put('lights_fragment_begin', 'directLight.color *= ( directLight.visible && receiveShadow ) ? getShadow( directionalShadowMap',
  'directLight.color *= ( directLight.visible && receiveShadow && directLight.color != vec3( 0.0 ) ) ? getShadow( directionalShadowMap')

// An upright surface sees half of the cone at the best, which what the
// surroundings give it already counts.
const FROM_AROUND = 'iblIrradiance += getIBLIrradiance( geometryNormal );'
put('lights_fragment_maps', FROM_AROUND, /* glsl */ `${FROM_AROUND}
#if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS == 2
  if ( receiveShadow && directionalLightShadows[ 1 ].shadowRadius < 0.0 ) {
    float best = max( 0.5 + 0.5 * inverseTransformDirection( geometryNormal, viewMatrix ).y, 0.2 );
    float open = coneOf( directionalShadowMap[ 1 ], - directionalLightShadows[ 1 ].shadowRadius,
      directionalLightShadows[ 1 ].shadowBias, false, vDirectionalShadowCoord[ 1 ].xyz );
    iblIrradiance *= mix( 1.0, min( open / best, 1.0 ), directionalLightShadows[ 1 ].shadowIntensity );
  }
#endif`)
