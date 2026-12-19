import { describe, it, expect } from 'vitest'
import { useScene3dHistory } from '../useScene3dHistory'

/** A scene that is one number: each change adds one to it. */
function talk() {
  const h = useScene3dHistory<number>()
  let state = 0
  const change = (by: 'hand' | 'dialogue', takesBack?: number) =>
    ({ role: 'entry' as const, by, what: 'Ladder', did: 'moved', before: state, after: ++state, takesBack })
  return { h, change, user: (content: string) => ({ role: 'user' as const, content }),
    assistant: (content: string) => ({ role: 'assistant' as const, content }) }
}

describe('the history of the 3D window', () => {
  it('takes a change back with everything later and does it again', () => {
    const { h, change, user } = talk()
    h.add(user('A ladder.'), change('dialogue'))
    h.add(change('hand'))
    expect(h.turnTo(1)).toBe(0)
    expect(h.at.value).toBe(0)
    expect(h.transcript()).toEqual([])
    expect(h.turnTo(2)).toBe(2)
    expect(h.at.value).toBe(3)
  })

  it('leaves what was said before a change by hand', () => {
    const { h, change, user, assistant } = talk()
    h.add(user('How high is it?'), assistant('1.34 m.'))
    h.add(change('hand'))
    h.turnTo(2)
    expect(h.at.value).toBe(2)
  })

  it('brings back what was said after a change, but no words of a change still taken back', () => {
    const { h, change, user, assistant } = talk()
    h.add(user('A ladder.'), change('dialogue'))
    h.add(user('How high is it?'), assistant('1.34 m.'))
    h.turnTo(1)
    h.turnTo(1)
    expect(h.at.value).toBe(4)
    h.add(user('Turn it.'), change('dialogue'))
    h.turnTo(1)
    h.turnTo(1)
    expect(h.at.value).toBe(2)
  })

  it('drops what was taken back once something new happens', () => {
    const { h, change } = talk()
    h.add(change('hand'))
    h.add(change('hand'))
    h.turnTo(1)
    h.add(change('hand'))
    expect(h.lines.value).toHaveLength(2)
  })

  it('finds the change a message takes back, one further each time', () => {
    const { h, change } = talk()
    h.add(change('hand'))
    h.add(change('hand'))
    const [first, second] = h.lines.value
    expect(h.lastChange()?.id).toBe(second!.id)
    h.add(change('dialogue', second!.id))
    expect(h.lastChange()?.id).toBe(first!.id)
    h.add(change('dialogue', first!.id))
    expect(h.lastChange()).toBeNull()
  })
})
