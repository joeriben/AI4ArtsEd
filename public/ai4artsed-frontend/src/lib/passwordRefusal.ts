/**
 * A refused new password in the reader's words: the server's reason
 * (devserver/my_app/lab/password_policy.py, `Refusal`), the blocklist that is
 * missing on the server, the budget of the address, or two entries that
 * differ. Used where a password is set: views/PasswordLinkView.vue and
 * components/LeaderSettings.vue.
 */
import type { PasswordRefusal } from '@/services/labApi'

type Translate = (key: string, params?: Record<string, unknown>) => string

const REASONS: Record<PasswordRefusal['reason'], string> = {
  too_short: 'password.refused.tooShort',
  too_long: 'password.refused.tooLong',
  published: 'password.refused.published',
  repetitive: 'password.refused.repetitive',
  context: 'password.refused.context',
  blocklisted: 'password.refused.blocklisted',
}

/** The words for an answer of the server that refused a password, or null
 *  where the answer is none of the refusals named here. */
export function refusalText(t: Translate, status: number | undefined, answer: any): string | null {
  if (status === 422 && answer?.error === 'password_refused' && answer.reason in REASONS) {
    const refusal = answer as PasswordRefusal
    return t(REASONS[refusal.reason], {
      length: refusal.length, minimum: refusal.minimum, maximum: refusal.maximum,
    })
  }
  if (status === 503 && answer?.error === 'password_blocklist_missing') {
    return t('password.blocklistMissing')
  }
  if (status === 429 && typeof answer?.retry_after === 'number') {
    return t('password.tooManyAttempts', { n: answer.retry_after })
  }
  return null
}
