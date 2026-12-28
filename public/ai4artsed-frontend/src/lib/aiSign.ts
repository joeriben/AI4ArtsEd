/**
 * The visible sign and the spoken announcement of the AI-origin disclosure,
 * where a course leader has them switched on (ARCHITECTURE PART 36, section
 * 12): for their own use and for the courses they lead.
 *
 * On the platform the sign stands at the card (components/AiSign.vue) and the
 * stored file stays as the model made it. What somebody saves or prints is the
 * signed copy, which the server makes on the way out (services/ai_sign).
 */
import { getActivePinia } from 'pinia'
import i18n from '@/i18n'
import { useLabAuthStore, type AiSignForm } from '@/stores/labAuth'

/** What a signed copy is asked for with: the language of the announcement in
 *  front of a sound, and the form of the sign in a picture or a film. */
export interface SignWish {
  language: string
  form: AiSignForm
}

/** What this session's files are signed with, or null where they are not. */
export function signWish(): SignWish | null {
  const form = getActivePinia() ? useLabAuthStore().aiSign : null
  return form ? { language: i18n.global.locale.value, form } : null
}

/** The addresses of this server that hand out the signed copy of a medium. */
const SIGNING = /^\/(api\/media|api\/latent-lab\/run|api\/parrot\/sung|exports\/json)\//

/** `url` as the address of the signed copy; any other address as it is. */
export function signedAddress(url: string, wish: SignWish): string {
  let path: string
  try {
    path = new URL(url, window.location.origin).pathname
  } catch {
    return url
  }
  if (!SIGNING.test(path)) return url
  return `${url}${url.includes('?') ? '&' : '?'}sign=${encodeURIComponent(wish.language)}&form=${wish.form}`
}
