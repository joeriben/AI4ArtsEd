import { describe, expect, it } from 'vitest'
import { imageInputRoute, pictureReadingLabel, resolveRoute } from '../useMaterialRouting'

const base = { medium: 'image' as const, t2xConfigId: 'sd35_large' }

describe('the two multi-image routes', () => {
  it('names the one route whose adaption reads the pictures', () => {
    expect(imageInputRoute('flux3_multi')?.adaptionReadsPictures).toBe(true)
    expect(imageInputRoute('qwen_2511_multi')?.adaptionReadsPictures).toBeUndefined()
  })

  it('sends a hand-picked Flux 3 Multi every image up to ten', () => {
    expect(resolveRoute({ ...base, imageCount: 5, pinnedConfigId: 'flux3_multi' })).toEqual({
      outputConfigId: 'flux3_multi',
      medium: 'image',
      maxImages: 5,
      imageParam: 'multi',
    })
    expect(resolveRoute({ ...base, imageCount: 12, pinnedConfigId: 'flux3_multi' }).maxImages).toBe(10)
  })

  it('holds a hand-picked Flux 3 Multi with one image', () => {
    expect(resolveRoute({ ...base, imageCount: 1, pinnedConfigId: 'flux3_multi' })).toEqual({
      outputConfigId: 'flux3_multi',
      medium: 'image',
      maxImages: 1,
      imageParam: 'multi',
    })
  })

  it('gives a hand-picked Qwen Multi up with one image', () => {
    const route = resolveRoute({ ...base, imageCount: 1, pinnedConfigId: 'qwen_2511_multi' })
    expect(route.outputConfigId).toBe('qwen_img2img')
  })

  it('holds the Qwen models where they are picked by hand', () => {
    expect(resolveRoute({ ...base, imageCount: 3, pinnedConfigId: 'qwen_2511_multi' }).outputConfigId).toBe('qwen_2511_multi')
    expect(resolveRoute({ ...base, imageCount: 1, pinnedConfigId: 'qwen_img2img' })).toEqual({
      outputConfigId: 'qwen_img2img',
      medium: 'image',
      maxImages: 1,
      imageParam: 'single',
    })
  })

  it('takes Qwen Edit on its own for one image', () => {
    expect(resolveRoute({ ...base, imageCount: 1 })).toEqual({
      outputConfigId: 'qwen_img2img',
      medium: 'image',
      maxImages: 1,
      imageParam: 'single',
    })
  })

  it('takes Flux 3 Multi on its own for two to ten images', () => {
    expect(resolveRoute({ ...base, imageCount: 2 })).toEqual({
      outputConfigId: 'flux3_multi',
      medium: 'image',
      maxImages: 2,
      imageParam: 'multi',
    })
    expect(resolveRoute({ ...base, imageCount: 5 })).toEqual({
      outputConfigId: 'flux3_multi',
      medium: 'image',
      maxImages: 5,
      imageParam: 'multi',
    })
    expect(resolveRoute({ ...base, imageCount: 12 }).maxImages).toBe(10)
  })

  it('clamps an inferred medium to the image route with two images', () => {
    expect(resolveRoute({ ...base, medium: 'video', imageCount: 2 }).outputConfigId).toBe('flux3_multi')
  })

  it('leaves video and 3d on their own routes with one image', () => {
    expect(resolveRoute({ ...base, medium: 'video', imageCount: 1 }).outputConfigId).toBe('wan22_i2v_video')
    expect(resolveRoute({ ...base, medium: '3d', imageCount: 1 }).outputConfigId).toBe('hunyuan3d_text_to_3d')
  })

  it('names the route for the model picker', () => {
    expect(imageInputRoute('flux3_multi')).toMatchObject({ label: 'Flux 3 Multi', minImages: 1, maxImages: 10 })
  })
})

// #174: five pictures before Qwen Multi. Three go to the model as
// input_image1..3; the reading of the other two is labelled so that the
// adaption does not count them among the model's inputs.
describe('the label of a picture read into the words of a run', () => {
  it('keeps "Image N" for every picture the model receives as input_imageN', () => {
    const refs = resolveRoute({ ...base, imageCount: 5, pinnedConfigId: 'qwen_2511_multi' }).maxImages
    expect(refs).toBe(3)
    expect([1, 2, 3].map((p) => pictureReadingLabel(p, refs))).toEqual(['Image 1', 'Image 2', 'Image 3'])
  })

  it('marks the pictures past the limit as read into words, not handed to the model', () => {
    expect(pictureReadingLabel(4, 3)).toBe('Picture 4, read into words, not handed to the model')
    expect(pictureReadingLabel(5, 3)).toBe('Picture 5, read into words, not handed to the model')
    expect(pictureReadingLabel(11, 10)).toBe('Picture 11, read into words, not handed to the model')
  })

  it('has nothing to tell apart where the run hands over no picture', () => {
    expect(pictureReadingLabel(1, 0)).toBe('Image 1')
    expect(pictureReadingLabel(4, 0)).toBe('Image 4')
  })
})
