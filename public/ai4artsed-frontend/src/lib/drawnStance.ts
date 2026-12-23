/**
 * What a random perspective drew.
 *
 * A perspective whose context is a pool (devserver/schemas/engine/config_loader.py,
 * `with_one_draw`) runs under another stance on every run. The server draws it
 * and says which one it was: in the `stage_start` event of an interception, and
 * in the result of a Canvas node.
 */
import { localized } from '@/i18n'

export interface DrawnStance {
  /** The stance's name by language; null where its entry carries none. */
  name: Record<string, string> | null
  /** The text the run went on with, in the run's language. */
  context: string
}

/** The draw as a server message or a kept board holds it, or null. */
export function drawnFrom(raw: unknown): DrawnStance | null {
  if (!raw || typeof raw !== 'object') return null
  const d = raw as { name?: unknown; context?: unknown }
  if (typeof d.context !== 'string' || !d.context.trim()) return null
  const name = d.name && typeof d.name === 'object' ? (d.name as Record<string, string>) : null
  return { name, context: d.context }
}

/** What the drawn stance is called for this reader; empty without a name. */
export function drawnName(drawn: DrawnStance | null | undefined, locale: string): string {
  return drawn?.name ? localized(drawn.name, locale) : ''
}
