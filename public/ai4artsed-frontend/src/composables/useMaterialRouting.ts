import type { GenerationParams } from './useGenerationStream'
import type { MediumId } from './useMediumInference'

/**
 * Deterministic material → pipeline routing (Phase 1, no agent).
 *
 * The assemblage surface collects free material (text objects, images). The
 * Stage-4 config is NOT the medium alone: the i2i / i2v / multi-image chunk
 * lives in a *distinct* output config, and the backend never auto-switches on
 * image presence — it only forwards input_image / input_image1..3. So routing
 * to the right config, and mapping images to the right params, is the caller's
 * job. This resolver encodes that mapping (configs verified in
 * devserver/schemas/configs/output/).
 *
 * The medium is settled upstream, before the press (`settleMedium` below): by
 * a pick by hand, by a song's two texts, by an element in the Aktivkreis that
 * carries one (`mediumFromZone`), or read from the written words. An
 * *inferred* medium may be clamped here: two or more images force `image`, because the
 * multi-image pipeline (flux3_multi) is image-out. A medium picked by hand is
 * clamped in one case only — 3d without a picture, which has no path at all —
 * and material the chosen route cannot consume is READ INTO WORDS by the caller
 * (x2x_flow's readIntoWordsIds, marked "Tt") rather than silently dropped: its
 * reading goes into the prompt in front of what was written.
 *
 * A model picked by hand holds AS LONG AS THE MATERIAL CAN FEED IT. Picked with
 * too few pictures — an image model that reads pictures, on an empty board — it
 * is overridden by automatic routing, because the surface never refuses to
 * generate: it always finds something to make. What it settled
 * on is what the create box names, and the mark that says "your choice holds"
 * is withheld while a pick lies dropped.
 *
 * One route is exempt, and for a reason that is not a preference: 3d has no
 * text path at all. Giving way there would mean giving up the medium, so the
 * run makes the picture first and the mesh from it (`noOtherPath`, see
 * finishRun). Every other image-input route has a text path beside it.
 */

// Image-input configs.
const I2V_VIDEO = 'wan22_i2v_video' // 1 image → 5s video (WAN 2.2 i2v)
const MI2X_FLUX3 = 'flux3_multi' // 1–10 references → image; backend prunes unused slots
const I2_3D = 'hunyuan3d_text_to_3d' // 1 image → textured GLB mesh (Hunyuan3D-2)

/** How the consumed images are handed to the pipeline. */
export type ImageParam = 'none' | 'single' | 'multi'

/**
 * One image-input route, stated once. Everything the surface needs to know
 * about these four configs — the medium whose list they belong in, the name
 * they are shown under, how many images they take and how those are handed
 * over — is read from here and from nowhere else.
 *
 * Being in this table IS the statement "this config's input is an image", and
 * `minImages` is the count below which a hand-pick gives way to automatic
 * routing — unless `noOtherPath`, where the run makes the picture instead.
 * Either way none of these is ever dispatched empty. Note that hunyuan3d's file
 * name says "text_to_3d" but the chunk reads `input_image`: there is no text→3d
 * path on this platform, which is exactly why it carries `noOtherPath`.
 *
 * Until this table existed the same four configs were described in four
 * separate places, and a fifth one added to some but not all of them failed
 * quietly: no name on screen, or no gate, or a dispatch with no image at all.
 */
export interface RouteSpec {
  id: string
  /** Short name — these configs are not in the page's curated medium lists. */
  label: string
  medium: MediumId
  /** Fewest it can run with. Below this a hand-pick gives way to auto routing. */
  minImages: number
  /** Most it consumes; anything beyond is surplus, never silently dropped. */
  maxImages: number
  imageParam: ImageParam
  /**
   * The route automatic routing takes for this medium when images are in play.
   * Every other route of the medium is reached by hand.
   */
  standard?: boolean
  /**
   * The adaption of this model reads the pictures: they go to it with the text,
   * and a run whose adaption failed ends there with the cause.
   */
  adaptionReadsPictures?: boolean
  /**
   * There is no other way to this medium. Reached with too few pictures, this
   * route does NOT give way to automatic routing — the run makes the picture it
   * needs and then dispatches this: an SD3.5 image is generated as the natural
   * intermediate step, output as well, and the 3D is made from it. True for 3d
   * alone.
   */
  noOtherPath?: boolean
}

export const IMAGE_INPUT_ROUTES: RouteSpec[] = [
  // The one model of this page that makes a picture from pictures, since
  // 2026-12-18: one picture or several. It keeps every shape of its reference
  // that its prompt leaves unnamed, so a prompt that names only the new medium
  // brings the old picture back nearly unchanged; its adaption reads the
  // pictures and names the change (schemas/chunks/adaption_image_flux3.json).
  { id: MI2X_FLUX3, label: 'Flux 3 Multi', medium: 'image', minImages: 1, maxImages: 10, imageParam: 'multi', standard: true, adaptionReadsPictures: true },
  { id: I2V_VIDEO, label: 'Wan i2v', medium: 'video', minImages: 1, maxImages: 1, imageParam: 'single', standard: true },
  { id: I2_3D, label: 'Hunyuan3D', medium: '3d', minImages: 1, maxImages: 1, imageParam: 'single', noOtherPath: true, standard: true },
]

const ROUTE_BY_ID = new Map(IMAGE_INPUT_ROUTES.map((r) => [r.id, r]))

/**
 * The label a picture's reading carries in the words of a run (#174).
 *
 * `place` is the picture's place in the material (1-based), `references` the
 * number of pictures this run hands to the model as input_image1..N. A picture
 * within that count is "Image N", the same N as its input. A picture past it
 * is read into words and handed to no model; labelled "Image 4" and "Image 5"
 * like the others, it made the adaption of a three-image model write "fuse
 * these five images" about two pictures the model never received. A run that
 * hands over no picture at all has nothing to tell apart.
 */
export function pictureReadingLabel(place: number, references: number): string {
  return references > 0 && place > references
    ? `Picture ${place}, read into words, not handed to the model`
    : `Image ${place}`
}

/** The route this config id names, if its input is an image. */
export function imageInputRoute(id: string): RouteSpec | undefined {
  return ROUTE_BY_ID.get(id)
}

/**
 * What a run of `id` is sent for pictures an agent named (Together, Contesting),
 * each by run_id or upload_id, in their order. The run writes the adaption to
 * them itself. Nothing for a config that reads no pictures this way.
 */
export function namedPictureParams(
  id: string,
  refs: readonly string[],
): Pick<GenerationParams, 'adapt_to_pictures' | `input_image${number}`> {
  const route = imageInputRoute(id)
  if (!route?.adaptionReadsPictures) return {}
  const params: Pick<GenerationParams, 'adapt_to_pictures' | `input_image${number}`> = {
    adapt_to_pictures: true,
  }
  refs.slice(0, route.maxImages).forEach((ref, i) => { params[`input_image${i + 1}`] = ref })
  return params
}

/** The route a medium takes for the pictures in play, if it has one. */
function standardRoute(medium: MediumId): RouteSpec | undefined {
  return IMAGE_INPUT_ROUTES.find((r) => r.standard && r.medium === medium)
}

/**
 * Short display labels for route configs not present in configsByMedium. The
 * two Qwen models left the choice on 2026-12-18; cards they made still lie on
 * kept boards and name them.
 */
export const ROUTE_LABELS: Record<string, string> = {
  qwen_img2img: 'Qwen Edit',
  qwen_2511_multi: 'Qwen Multi',
  ...Object.fromEntries(IMAGE_INPUT_ROUTES.map((r) => [r.id, r.label])),
}

export interface MaterialRoute {
  /** Stage-4 output config id. */
  outputConfigId: string
  /** Medium after clamping (≥2 images ⇒ image). */
  medium: MediumId
  /** How many images this route consumes (0, 1, or up to the route's maxImages). */
  maxImages: number
  /** How to send the consumed images. */
  imageParam: ImageParam
}

export interface RouteInput {
  imageCount: number
  /** The medium settled before the press (`settleMedium`), before clamping. */
  medium: MediumId
  /**
   * What to make when no image is consumed (from configsByMedium). For a medium
   * that has no text path at all — 3d, whose only chunk reads a picture — the
   * caller passes the image default: from words alone, a picture is what there
   * is to make.
   */
  t2xConfigId: string
  /** A model the user picked by hand. Honoured wherever the material feeds it. */
  pinnedConfigId?: string | null
  /**
   * True when `medium` was asserted rather than read from the text — by hand, by
   * the two-text constellation, or by an element in the Aktivkreis — which
   * forbids clamping it.
   */
  mediumPinned?: boolean
}

/**
 * A perspective in the Aktivkreis as the configs route describes it: the two
 * fields of its config this rule reads. Undefined while the list of configs
 * has not arrived.
 */
export interface ZonePerspectiveConfig {
  /** `technical_imaging` files the perspective under Photography & Media. */
  properties?: string[]
  media_preferences?: { default_output?: string }
}

/**
 * The medium the elements in the Aktivkreis settle before the written words
 * are read (since 2026-11-22: the automatic reading of all the elements in the
 * circle decides, or a pick by hand, and nothing after the press moves it).
 * A video and a sound the platform made, lying there together, settle it
 * first: the press lays the sound under the video (planComposition,
 * `video_plus_audio`) and runs no model, whatever else lies beside them, so
 * what comes out is a video. The caller passes whether they lie there
 * (`laysSoundUnderVideo`). Three elements carry a medium of their own:
 * - a perspective filed under Photography & Media (`technical_imaging`) writes
 *   a photograph: image;
 * - a perspective that writes for code (`default_output` "code", the two p5.js
 *   perspectives) writes the plan of a sketch: code;
 * - a LoRA, lying in the circle or brought by a perspective there, adapts an
 *   image model: image. The caller passes whether one is carried by a model the
 *   surface offers and that answers (x2x_flow's `loraRouteBase`); only image
 *   models carry one.
 * The last perspective in the chain that carries a medium decides, since it
 * writes the text the run sends; a LoRA decides where no perspective does. The
 * written words no longer move such a medium: with a LoRA for SD 3.5 and a
 * photography perspective in the circle, a film scene in the prompt is what
 * the picture shows, a film still, and not a video. `default_output` "image"
 * settles nothing: nearly every perspective carries it, the poetry ones
 * included. `devserver/tests/test_flow_zone_medium_configs.py` holds the
 * configs to these two fields.
 */
export function mediumFromZone(
  perspectives: Array<ZonePerspectiveConfig | undefined>,
  loraCarried: boolean,
  soundUnderVideo = false
): MediumId | null {
  if (soundUnderVideo) return 'video'
  for (let i = perspectives.length - 1; i >= 0; i--) {
    const p = perspectives[i]
    if (p?.properties?.includes('technical_imaging')) return 'image'
    if (p?.media_preferences?.default_output === 'code') return 'code'
  }
  return loraCarried ? 'image' : null
}

/**
 * The medium a press goes to, before clamping, in this order: a pick by hand;
 * a song's two texts, lyrics and a style (x2x_flow's `musicRoles`), which held
 * this place before 2026-11-22 and keep it; an element in the Aktivkreis that
 * carries a medium (`mediumFromZone`); the written words. What a Prompt
 * Interception writes is none of these.
 */
export function settleMedium(s: {
  manual: MediumId | null
  song: boolean
  zone: MediumId | null
  written: MediumId
}): MediumId {
  return s.manual ?? (s.song ? 'sound' : (s.zone ?? s.written))
}

export function resolveRoute({
  imageCount,
  medium,
  t2xConfigId,
  pinnedConfigId = null,
  mediumPinned = false,
}: RouteInput): MaterialRoute {
  // A hand-picked model wins over everything the canvas suggests, as far as the
  // material carries it. If it is a text-only config, the images on the board
  // are read into words instead — pick SD3.5 with three images present and you
  // get SD3.5, with all three pictures read into its prompt.
  const pinned = pinnedConfigId ? ROUTE_BY_ID.get(pinnedConfigId) : undefined
  // Too few pictures for what was picked: an image model that reads pictures,
  // on an empty board. Nothing could come of dispatching it, so the pick
  // gives way and the automatic route below decides. The pick is not forgotten:
  // drag a picture that already lies there into the ring and it takes effect
  // again. (Adding a NEW picture from outside releases every hand-pick — that
  // is the older rule, and it is the one the tooltip states.)
  // `noOtherPath` is the exception: there is nothing to give way TO, so the run
  // makes the picture rather than the medium being dropped.
  const pinServed =
    !!pinnedConfigId && (!pinned || pinned.noOtherPath || imageCount >= pinned.minImages)
  if (pinnedConfigId && pinServed) {
    const consumed = pinned ? Math.min(pinned.maxImages, Math.max(0, imageCount)) : 0
    return {
      outputConfigId: pinnedConfigId,
      medium,
      maxImages: consumed,
      imageParam: consumed > 0 ? pinned!.imageParam : 'none',
    }
  }

  // No images → pure text-to-X, medium as inferred. Except 3d, which has no
  // text path at all: it keeps its config, and the run makes the picture that
  // config reads (finishRun) before dispatching it. The intermediate picture
  // falls on the table like every other artifact.
  if (imageCount <= 0) {
    if (medium === '3d') {
      return { outputConfigId: I2_3D, medium: '3d', maxImages: 0, imageParam: 'none' }
    }
    return { outputConfigId: t2xConfigId, medium, maxImages: 0, imageParam: 'none' }
  }

  // Exactly one image → image-conditioned, if the medium has an i-path.
  if (imageCount === 1) {
    const spec = standardRoute(medium)
    if (spec) {
      return { outputConfigId: spec.id, medium, maxImages: 1, imageParam: spec.imageParam }
    }
    // sound and code: no image→x pipeline. Run t2x; the image is read into words.
    return { outputConfigId: t2xConfigId, medium, maxImages: 0, imageParam: 'none' }
  }

  // Two or more images → multi-image fusion (image-out), which is only reachable
  // by clamping the medium to `image`. A hand-picked medium forbids that: it
  // holds, takes what its own path can consume, and the rest becomes surplus.
  if (mediumPinned && medium !== 'image') {
    const spec = standardRoute(medium)
    if (spec) {
      return { outputConfigId: spec.id, medium, maxImages: 1, imageParam: spec.imageParam }
    }
    return { outputConfigId: t2xConfigId, medium, maxImages: 0, imageParam: 'none' }
  }

  // The backend prunes the unused slots.
  const multi = standardRoute('image')!
  return {
    outputConfigId: multi.id,
    medium: 'image',
    maxImages: Math.min(multi.maxImages, imageCount),
    imageParam: multi.imageParam,
  }
}
