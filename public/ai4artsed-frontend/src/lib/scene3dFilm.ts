/**
 * A video written out of the canvas of the 3D window, picture by picture
 * (composables/useScene3dStage.ts, `film`, 2026-12-20). The browser's own
 * encoder does the work (WebCodecs); the pictures are put into a file by
 * "mediabunny" (MPL-2.0), which is loaded only when a video is written.
 *
 * H.264 in an MP4 where the browser can encode it, since every player and every
 * program plays that. Otherwise VP9, AV1 or VP8 in a WebM.
 */

export class NoFilm extends Error {}

export interface FilmWriter {
  /** The picture on the canvas now, at this second of the video, for so long. */
  add: (second: number, lasts: number) => Promise<void>
  finish: () => Promise<{ blob: Blob; ending: 'mp4' | 'webm' }>
  cancel: () => Promise<void>
}

export async function openFilm(canvas: HTMLCanvasElement, rate: number): Promise<FilmWriter> {
  if (typeof VideoEncoder === 'undefined') throw new NoFilm('this browser has no video encoder')
  const {
    BufferTarget, CanvasSource, Mp4OutputFormat, Output, QUALITY_HIGH, WebMOutputFormat, getFirstEncodableVideoCodec,
  } = await import('mediabunny')
  const { width, height } = canvas
  const codec = await getFirstEncodableVideoCodec(['avc', 'vp9', 'av1', 'vp8'], {
    width, height, quality: QUALITY_HIGH, frameRate: rate,
  })
  if (!codec) throw new NoFilm(`no codec encodes ${width} × ${height}`)
  const mp4 = codec === 'avc'
  const target = new BufferTarget()
  const output = new Output({
    format: mp4 ? new Mp4OutputFormat({ fastStart: 'in-memory' }) : new WebMOutputFormat(),
    target,
  })
  const source = new CanvasSource(canvas, { codec, quality: QUALITY_HIGH })
  output.addVideoTrack(source, { frameRate: rate })
  await output.start()
  return {
    add: (second, lasts) => source.add(second, lasts),
    async finish() {
      await output.finalize()
      if (!target.buffer) throw new Error('the video came out empty')
      return { blob: new Blob([target.buffer], { type: mp4 ? 'video/mp4' : 'video/webm' }), ending: mp4 ? 'mp4' : 'webm' }
    },
    cancel: () => output.cancel(),
  }
}
