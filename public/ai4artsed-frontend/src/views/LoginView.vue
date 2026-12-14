<!--
  Lab login (P1). Route: /login
  Follows the SettingsAuthModal.vue look (var(--bg-base), white text on dark).
  Two working tabs:
    - Course leader: email/username + password.
    - Participant: the code of a place (2026-09-23), NO password, NO name.
      A device that has entered goes to the start page.
  The page opens on Participant: a device arrives here to type the code of
  its place (the printed slip names /login). A leader's or an admin's page
  that sent its visitor here opens Course leader (2026-09-24).
  Every page but the start page and the legal pages sends its visitor here
  since 2026-11-15 (router/index.ts), and leads back after the sign-in.
  An account with a password agrees to the conditions of use with its
  sign-in (devserver/my_app/lab/terms.py): where it has not
  agreed to the version that stands, the server says so after checking the
  password, and the conditions stand under the password with the checkbox.
  The account is signed in with the agreement. A place agrees to nothing.
  A password the admin chose before 2026-11-20, or one the password rules
  refuse by now, signs nobody in: the server answers with a link, and the page
  leads to it (views/PasswordLinkView.vue) with the token in the state of the
  history entry, where the account sets its own. That page leads back here
  with the account's name filled in, a line that the password is set, and the
  page asked for before.
-->
<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { useLabAuthStore } from '../stores/labAuth'
import UsageTermsText from '../components/UsageTermsText.vue'
import DatenschutzModal from '../components/DatenschutzModal.vue'
import PasswordInput from '../components/PasswordInput.vue'
import { formatTermsVersion } from '../lib/termsVersion'
import { keepSignInTab, lastSignInTab } from '../lib/signInTab'

const auth = useLabAuthStore()
const router = useRouter()
const route = useRoute()
const { t, locale } = useI18n()

const tab = ref<'educator' | 'participant'>(openingTab())
const identifier = ref('')   // email or username (educator/admin)
const password = ref('')
const code = ref('')         // the code of a place (participant)
const localError = ref<string | null>(null)
/** The checkbox under the conditions of use. */
const agreed = ref(false)
/** The second mandatory checkbox (data protection & scientific use, from 2026-12-03). */
const privacyAgreed = ref(false)
const showDatenschutz = ref(false)

// The page behind a password link leads here with the account's name and a
// line that the password is set (views/PasswordLinkView.vue), in the state
// of the history entry: the address carries neither.
const arrival = (window.history.state ?? {}) as { identifier?: unknown; notice?: unknown }
const notice = ref<string | null>(arrival.notice === 'passwordSet' ? t('auth.passwordSet') : null)
if (typeof arrival.identifier === 'string') {
  identifier.value = arrival.identifier
  tab.value = 'educator'
}
// Read once: going back to this entry, or reloading it, shows neither again.
if (arrival.identifier !== undefined || arrival.notice !== undefined) {
  window.history.replaceState({ ...window.history.state, identifier: undefined, notice: undefined }, '')
}

const busy = computed(() => auth.loading)

// A request for the conditions belongs to the sign-in that got it; the page
// opens without one.
auth.termsRequired = null

/** The version of the conditions this account is asked to agree to, as a
 *  date in the reader's language; null while none is asked. */
const termsDate = computed(() =>
  auth.termsRequired === null ? null : formatTermsVersion(auth.termsRequired, locale.value))
const requiresPrivacyConsent = computed(() =>
  auth.termsRequired !== null && auth.termsRequired >= '2026-12-03')
const allTermsAgreed = computed(() =>
  agreed.value && (!requiresPrivacyConsent.value || privacyAgreed.value))

// The conditions stand for the account whose password was checked. Another
// name or another password is another sign-in, asked anew.
watch([identifier, password], () => {
  auth.termsRequired = null
  agreed.value = false
  privacyAgreed.value = false
})

/** The server's reasons for turning a code or a password away, in the
 *  reader's words. */
const CODE_ERRORS: Record<string, string> = {
  invalid_code: 'auth.codeUnknown',
  access_closed: 'auth.courseClosed',
  published_password: 'auth.passwordPublished',
}

const errorText = computed(() => {
  const raw = auth.error || localError.value
  // A place whose course closed while its page stood open waits here for the
  // course to open again (stores/labAuth.ts, `courseClosed`).
  if (!raw) return tab.value === 'participant' && auth.courseClosed ? t('auth.courseClosed') : null
  // The address has spent its budget of unknown codes; the number is the
  // server's own wait (devserver/my_app/lab/login_attempts.py).
  if (raw === 'too_many_attempts' && auth.retryAfter) {
    return tab.value === 'educator'
      ? t('password.tooManyAttempts', { n: auth.retryAfter })
      : t('auth.codeTooManyAttempts', { n: auth.retryAfter })
  }
  const key = CODE_ERRORS[raw]
  return key ? t(key) : raw
})

/** The tab the page opens on: "Course leader" where the page asked for needs
 *  a leader, else the tab of the last sign-in on this device
 *  (lib/signInTab.ts), else "Participant". */
function openingTab(): 'educator' | 'participant' {
  const redirect = route.query.redirect
  if (typeof redirect === 'string' && redirect.startsWith('/')) {
    const role = router.resolve(redirect).meta.requiresRole
    if (role === 'educator' || role === 'admin') return 'educator'
  }
  return lastSignInTab() ?? 'participant'
}

/** Where a sign-in leads: the page asked for, or the home of the role. */
function target(): string {
  return (route.query.redirect as string) || defaultHome()
}

// A sign-in that holds again while this page stands (a session the router
// could not read when the page was asked for, read at the next check, or a
// sign-in in another tab) leads on as a sign-in here does.
let submitting = false
watch(() => auth.isAuthenticated, (now, before) => {
  if (now && !before && !submitting) void router.replace(target())
})

async function submit() {
  localError.value = null
  notice.value = null
  let ok = false
  submitting = true
  try {
    if (tab.value === 'participant') {
      ok = await auth.participantLogin(code.value.trim())
    } else if (auth.termsRequired !== null) {
      if (!allTermsAgreed.value) return
      ok = await auth.login(identifier.value.trim(), password.value,
        { version: auth.termsRequired, language: locale.value })
    } else {
      ok = await auth.login(identifier.value.trim(), password.value)
    }
  } finally {
    submitting = false
  }
  if (!ok && auth.passwordChange !== null) {
    // The admin chose this password, or the rules refuse it by now: the
    // account sets its own first. The token goes in the state of the history
    // entry, which the next page empties at once, never into the address.
    const token = auth.passwordChange
    auth.passwordChange = null
    password.value = ''
    const redirect = typeof route.query.redirect === 'string' ? route.query.redirect : null
    await router.push({ name: 'set-password', state: { passwordToken: token, redirect } })
    return
  }
  if (!ok) return
  keepSignInTab(tab.value)
  router.push(target())
}

function defaultHome() {
  if (auth.isEducator) return '/educator'
  if (auth.isParticipant) return '/'
  return '/account'
}

function switchTab(t: 'educator' | 'participant') {
  tab.value = t
  auth.error = null
  auth.termsRequired = null
  agreed.value = false
  privacyAgreed.value = false
  localError.value = null
}
</script>

<template>
  <div class="login-page">
    <div class="login-card" :class="{ wide: tab === 'educator' && termsDate !== null }">
      <h1>{{ $t('auth.title') }}</h1>

      <div class="tabs">
        <button :class="{ active: tab === 'educator' }" @click="switchTab('educator')">
          {{ $t('auth.tabEducator') }}
        </button>
        <button :class="{ active: tab === 'participant' }" @click="switchTab('participant')">
          {{ $t('auth.tabParticipant') }}
        </button>
      </div>

      <p v-if="notice" class="notice">{{ notice }}</p>

      <form v-if="tab === 'educator'" @submit.prevent="submit">
        <label>{{ $t('auth.identifier') }}</label>
        <input v-model="identifier" type="text" autocomplete="username" required />

        <label for="sign-in-password">{{ $t('auth.password') }}</label>
        <PasswordInput id="sign-in-password" v-model="password" autocomplete="current-password" required />

        <section v-if="termsDate !== null" class="terms">
          <p class="terms-pending">{{ $t('auth.termsPending', { date: termsDate }) }}</p>
          <h2>{{ $t('usageAgreement.title') }}</h2>
          <UsageTermsText />
          <label class="terms-check">
            <input v-model="agreed" type="checkbox" />
            <span>{{ $t('usageAgreement.checkbox') }}</span>
          </label>

          <div v-if="requiresPrivacyConsent" class="terms-privacy">
            <h2>{{ $t('usageAgreement.privacyTitle') }}</h2>
            <p class="privacy-terms-text">{{ $t('usageAgreement.privacyText') }}</p>
            <label class="terms-check">
              <input v-model="privacyAgreed" type="checkbox" />
              <i18n-t keypath="usageAgreement.privacyCheckbox" tag="span">
                <template #policy>
                  <button type="button" class="inline-policy-link" @click.stop.prevent="showDatenschutz = true">
                    {{ $t('usageAgreement.privacyPolicyLink') }}
                  </button>
                </template>
                <template #email>ucdcae@fau.de</template>
              </i18n-t>
            </label>
          </div>
        </section>

        <p v-if="errorText" class="error">{{ errorText }}</p>

        <button class="primary" type="submit" :disabled="busy || (termsDate !== null && !allTermsAgreed)">
          {{ busy ? $t('auth.loggingIn') : termsDate !== null ? $t('auth.agreeAndSignIn') : $t('auth.login') }}
        </button>
      </form>

      <form v-else @submit.prevent="submit">
        <p class="place-privacy-notice">
          <i18n-t keypath="auth.placeNotice" tag="span">
            <template #policy>
              <button type="button" class="inline-policy-link" @click="showDatenschutz = true">
                {{ $t('usageAgreement.privacyPolicyLink') }}
              </button>
            </template>
          </i18n-t>
        </p>

        <label for="place-code">{{ $t('auth.code') }}</label>
        <input id="place-code" v-model="code" type="text" autocomplete="off" autocapitalize="characters"
               spellcheck="false" placeholder="XXXXX" required />

        <p v-if="errorText" class="error">{{ errorText }}</p>

        <button class="primary" type="submit" :disabled="busy">
          {{ busy ? $t('auth.loggingIn') : $t('auth.login') }}
        </button>
      </form>
    </div>
    <DatenschutzModal v-model="showDatenschutz" />
  </div>
</template>

<style scoped>
/* Mandatory: page background via var(--bg-base). */
.login-page {
  min-height: 100%;
  background: var(--bg-base);
  display: flex; align-items: safe center; justify-content: center;
  padding: 28px 16px 48px;
  color: rgba(255, 255, 255, 0.92);
}
.login-card {
  width: 360px; max-width: 90vw;
  background: var(--bg-base);
  border: 1px solid rgba(255, 255, 255, 0.12);
  border-radius: 12px; padding: 28px;
}
/* With the conditions of use the card is wider, and a hairline sets them off
   from the password (the sketch of 2026-11-14). */
.login-card.wide { width: 520px; }
.terms-privacy {
  margin-top: 18px; padding-top: 14px;
  border-top: 1px solid rgba(255, 255, 255, 0.12);
}
.privacy-terms-text {
  font-size: 0.85rem; line-height: 1.5;
  color: rgba(255, 255, 255, 0.75); margin: 0 0 8px;
}
.place-privacy-notice {
  font-size: 0.8rem; line-height: 1.5;
  color: rgba(255, 255, 255, 0.74);
  background: var(--surface-1);
  border-inline-start: 2px solid rgba(76, 175, 80, 0.6);
  border-radius: 6px;
  padding: 10px 12px;
  margin: 0 0 10px;
}
.inline-policy-link {
  display: inline; padding: 0; margin: 0; border: none; background: transparent;
  color: #4CAF50; font: inherit; text-decoration: underline; cursor: pointer;
}
.inline-policy-link:hover { color: #66BB6A; }
.terms {
  margin-top: 18px; padding-top: 16px;
  border-top: 1px solid rgba(255, 255, 255, 0.12);
}
.terms-pending { font-size: 0.85rem; color: rgba(255, 255, 255, 0.6); margin: 0 0 12px; line-height: 1.5; }
.terms h2 { font-size: 1rem; font-weight: 600; margin: 0 0 6px; }
.terms-check {
  display: flex; align-items: flex-start; gap: 10px;
  margin: 16px 0 0; font-size: 0.9rem; line-height: 1.5;
  color: rgba(255, 255, 255, 0.85); cursor: pointer;
}
.terms-check input { width: 18px; height: 18px; flex: 0 0 auto; margin-top: 2px; accent-color: #4CAF50; }
h1 { font-size: 1.3rem; margin: 0 0 18px; }
.tabs { display: flex; gap: 8px; margin-bottom: 18px; }
.tabs button {
  flex: 1; padding: 8px; border-radius: 8px; cursor: pointer;
  background: transparent; color: rgba(255, 255, 255, 0.6);
  border: 1px solid rgba(255, 255, 255, 0.15);
}
.tabs button.active { color: #fff; border-color: #4CAF50; }
label { display: block; font-size: 0.8rem; margin: 12px 0 4px; color: rgba(255, 255, 255, 0.6); }
input {
  width: 100%; padding: 10px; border-radius: 8px;
  background: var(--surface-1); color: #fff; border: 1px solid rgba(255, 255, 255, 0.15);
}
.primary {
  width: 100%; margin-top: 18px; padding: 11px; border: none; border-radius: 8px;
  background: #4CAF50; color: #fff; font-weight: 700; cursor: pointer;
}
.primary:disabled { opacity: 0.6; cursor: default; }
.error { color: #ff6b6b; font-size: 0.85rem; margin-top: 10px; }
.notice { color: #4CAF50; font-size: 0.85rem; margin: 0 0 6px; }
</style>
