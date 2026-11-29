import { describe, expect, it } from 'vitest'
import { useAssemblageBoard } from '../useAssemblageBoard'

describe('a 3D model on the flow board', () => {
  it('is a card of its own kind that carries the model and the picture the run made of it', () => {
    const board = useAssemblageBoard()
    const card = board.addMesh('/api/media/3d/run-m', '/api/media/image/run-m/0', 'run-m')

    expect(card.kind).toBe('3d')
    expect(card.src).toBe('/api/media/3d/run-m')
    expect(card.thumb).toBe('/api/media/image/run-m/0')
    expect(card.runId).toBe('run-m')
  })

  it('has no picture where the run made none', () => {
    const board = useAssemblageBoard()
    const card = board.addMesh('/api/media/3d/run-m', '', 'run-m')

    expect(card.thumb).toBeUndefined()
  })

  it('is no material: no run reads it as a picture, a sound or a film', () => {
    const board = useAssemblageBoard()
    board.addMesh('/api/media/3d/run-m', '/api/media/image/run-m/0', 'run-m')

    expect(board.imageItems.value).toHaveLength(0)
    expect(board.audioItems.value).toHaveLength(0)
    expect(board.videoItems.value).toHaveLength(0)
  })
})
