/**
 * The window over the page (composables/useFloatingWindow.ts): moved by its
 * title bar, resized at an edge with the opposite edge standing still, never
 * outside the browser window or above the header, kept on the machine.
 */
import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { defineComponent, h, ref } from 'vue'
import { mount, type VueWrapper } from '@vue/test-utils'
import { useFloatingWindow, type FloatingWindow } from '../useFloatingWindow'

let win: FloatingWindow
let wrapper: VueWrapper | undefined

function build() {
  wrapper = mount(defineComponent({
    setup() {
      win = useFloatingWindow({
        storageKey: 'test-window',
        minWidth: 300,
        minHeight: 200,
        margin: 8,
        ceiling: ref(50),
        initial: () => ({ left: 500, top: 60, width: 400, height: 500 }),
      })
      return () => h('div', [
        h('div', { class: 'head', onPointerdown: win.startMove }, [h('button', 'x')]),
        h('div', { class: 'w', onPointerdown: (e: PointerEvent) => win.startResize('w', e) }),
        h('div', { class: 'se', onPointerdown: (e: PointerEvent) => win.startResize('se', e) }),
      ])
    },
  }), { attachTo: document.body })
}

function fire(el: Element, type: string, x: number, y: number) {
  const e = new MouseEvent(type, { clientX: x, clientY: y, button: 0, bubbles: true, cancelable: true })
  Object.defineProperty(e, 'pointerId', { value: 1 })
  el.dispatchEvent(e)
}
function drag(selector: string, dx: number, dy: number) {
  const el = wrapper!.find(selector).element
  fire(el, 'pointerdown', 100, 100)
  fire(el, 'pointermove', 100 + dx, 100 + dy)
  fire(el, 'pointerup', 100 + dx, 100 + dy)
}

beforeEach(() => {
  localStorage.clear()
  Object.assign(window, { innerWidth: 1200, innerHeight: 800 })
  build()
})
afterEach(() => wrapper?.unmount())

describe('useFloatingWindow', () => {
  it('moves by its title bar and keeps the place', () => {
    drag('.head', -200, 40)
    expect(win.box.value).toEqual({ left: 300, top: 100, width: 400, height: 500 })
    wrapper!.unmount()
    build()
    expect(win.box.value.left).toBe(300)
  })

  it('leaves a press on a button to the button', () => {
    drag('.head button', -200, 40)
    expect(win.box.value.left).toBe(500)
  })

  it('stays inside the browser window and under the header', () => {
    drag('.head', 5000, -5000)
    expect(win.box.value).toEqual({ left: 792, top: 50, width: 400, height: 500 })
  })

  it('resizes at the left edge with the right edge standing still', () => {
    drag('.w', -100, 0)
    expect(win.box.value).toEqual({ left: 400, top: 60, width: 500, height: 500 })
    drag('.w', 900, 0)
    expect(win.box.value).toEqual({ left: 600, top: 60, width: 300, height: 500 })
  })

  it('grows at the corner as far as the browser window allows', () => {
    drag('.se', 5000, 5000)
    expect(win.box.value).toEqual({ left: 500, top: 60, width: 692, height: 732 })
  })

  it('returns to its first place and size', () => {
    drag('.head', -200, 40)
    win.reset()
    expect(win.box.value.left).toBe(500)
    expect(localStorage.getItem('test-window')).toBeNull()
  })
})
