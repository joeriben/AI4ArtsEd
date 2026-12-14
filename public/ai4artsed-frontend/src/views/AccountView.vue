<!--
  "My area". Route: /account (any signed-in session, places included). The
  menu of the sign-in field in the header leads here (components/SignInField.vue).
  For an account with a password it shows when the account agreed to which
  version of the conditions of use, and their text
  (devserver/my_app/lab/terms.py; docs/DEVELOPMENT_DECISIONS.md, 2026-11-15),
  as in the sketch of 2026-11-14
  (docs/analysis/lieferungen/anmeldung_vereinbarung_skizze_2026-11-14/).
  A course leader changes their password here (2026-11-20,
  devserver/my_app/routes/auth_routes.py, `change_password`): the current
  one, the new one twice. Every other sign-in of the account ends with it.
  An admin account sets its password on the server
  (devserver/scripts/set_admin_account.py), and a place has none.
  Page background via var(--bg-base) per rule.
-->
<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useLabAuthStore } from '../stores/labAuth'
import UsageTermsText from '../components/UsageTermsText.vue'
import PasswordInput from '../components/PasswordInput.vue'
import { passwordApi } from '../services/labApi'
import { refusalText } from '../lib/passwordRefusal'
import { formatAgreedAt, formatTermsVersion } from '../lib/termsVersion'

const auth = useLabAuthStore()
const { t, locale } = useI18n()

/** The password section: a course leader's account alone. */
const ownsPassword = computed(() => auth.user?.role === 'educator')
const passwordSetAt = computed(() => formatAgreedAt(auth.password?.changed_at ?? null, locale.value))
const current = ref('')
const first = ref('')
const second = ref('')
const changing = ref(false)
const passwordError = ref<string | null>(null)
const passwordDone = ref(false)

async function changePassword(): Promise<void> {
  passwordError.value = null
  passwordDone.value = false
  if (first.value !== second.value) {
    passwordError.value = t('password.mismatch')
    return
  }
  changing.value = true
  try {
    await passwordApi.change(current.value, first.value)
    current.value = ''
    first.value = ''
    second.value = ''
    passwordDone.value = true
    await auth.fetchMe()
  } catch (e: any) {
    const status: number | undefined = e?.response?.status
    const answer = e?.response?.data
    if (status === 403 && answer?.error === 'current_password_wrong') {
      passwordError.value = t('account.currentPasswordWrong')
      // Too many wrong entries take the password, and the session with it.
      await auth.fetchMe()
    } else {
      passwordError.value = refusalText(t, status, answer) ?? answer?.error ?? t('account.passwordChangeFailed')
    }
  } finally {
    changing.value = false
  }
}

/** The latest agreement, in the reader's language; null for a place. */
const agreement = computed(() => {
  const terms = auth.terms
  if (terms === null) return null
  return {
    at: formatAgreedAt(terms.accepted_at, locale.value),
    version: formatTermsVersion(terms.version, locale.value),
    rawVersion: terms.version,
  }
})

/** Agreements from 2026-12-03 onward include the second consent block;
 *  historical 2026-03-17 agreements stay readable with the single block. */
const includesPrivacyBlock = computed(() =>
  agreement.value !== null && agreement.value.rawVersion >= '2026-12-03')

const privacyConsentSentence = computed(() =>
  t('usageAgreement.privacyCheckbox', {
    policy: t('usageAgreement.privacyPolicyLink'),
    email: 'ucdcae@fau.de',
  }))

// The sign-in itself answers with the account alone; the agreement comes
// with the session (/api/auth/me).
onMounted(() => { void auth.fetchMe() })
</script>

<template>
  <div class="placeholder-page">
    <div class="placeholder-card">
      <h1>{{ $t('account.title') }}</h1>
      <p class="who" v-if="auth.user">
        {{ auth.user.display_name || auth.user.identifier }}
      </p>

      <section v-if="agreement !== null" class="terms">
        <h2>{{ $t('usageAgreement.title') }}</h2>
        <p v-if="agreement.at !== null" class="terms-when">
          {{ $t('account.termsAgreedAt', { date: agreement.at.date, time: agreement.at.time, version: agreement.version }) }}
        </p>
        <UsageTermsText />
        <p class="terms-sentence">
          {{ $t('account.termsAgreedSentence', { sentence: $t('usageAgreement.checkbox') }) }}
        </p>

        <div v-if="includesPrivacyBlock" class="terms-privacy">
          <h3>{{ $t('usageAgreement.privacyTitle') }}</h3>
          <p class="privacy-terms-text">{{ $t('usageAgreement.privacyText') }}</p>
          <p class="terms-sentence">
            {{ $t('account.termsAgreedSentence', { sentence: privacyConsentSentence }) }}
          </p>
        </div>
      </section>

      <section v-if="ownsPassword" class="password">
        <h2>{{ $t('account.passwordTitle') }}</h2>
        <p v-if="passwordSetAt !== null" class="terms-when">
          {{ $t('account.passwordSetAt', passwordSetAt) }}
        </p>
        <form @submit.prevent="changePassword">
          <!-- The name a password manager stores the password under. -->
          <input class="hidden-name" type="text" autocomplete="username" :value="auth.user?.identifier ?? ''" readonly tabindex="-1" aria-hidden="true" />
          <label for="current-password">{{ $t('password.currentLabel') }}</label>
          <PasswordInput id="current-password" v-model="current" autocomplete="current-password" required :disabled="changing" />
          <label for="new-password">{{ $t('password.newLabel') }}</label>
          <PasswordInput id="new-password" v-model="first" autocomplete="new-password" required :disabled="changing" />
          <label for="new-password-again">{{ $t('password.repeatLabel') }}</label>
          <PasswordInput id="new-password-again" v-model="second" autocomplete="new-password" required :disabled="changing" />
          <p v-if="auth.password" class="rules">{{ $t('password.rules', { minimum: auth.password.minimum }) }}</p>
          <p v-if="passwordError" class="error">{{ passwordError }}</p>
          <p v-if="passwordDone" class="ok">{{ $t('account.passwordChanged') }}</p>
          <button class="primary" type="submit" :disabled="changing || !current || !first || !second">
            {{ changing ? $t('account.changingPassword') : $t('account.changePassword') }}
          </button>
        </form>
      </section>

    </div>
  </div>
</template>

<style scoped>
.placeholder-page {
  min-height: 100%;
  background: var(--bg-base);
  display: flex; align-items: safe center; justify-content: center;
  padding: 28px 16px 76px;
  color: rgba(255, 255, 255, 0.92);
}
.placeholder-card {
  width: 520px; max-width: 90vw;
  background: var(--bg-base);
  border: 1px solid rgba(255, 255, 255, 0.12);
  border-radius: 12px; padding: 28px;
}
h1 { font-size: 1.3rem; margin: 0 0 8px; }
.who { font-size: 0.9rem; color: rgba(255, 255, 255, 0.6); margin: 0 0 16px; }
.terms {
  border-top: 1px solid rgba(255, 255, 255, 0.12);
  padding-top: 14px;
  margin: 4px 0 22px;
}
.terms h2 { font-size: 1rem; font-weight: 600; margin: 0 0 6px; }
.terms-when { font-size: 0.85rem; color: rgba(255, 255, 255, 0.6); margin: 0 0 10px; }
.terms-sentence { font-size: 0.85rem; line-height: 1.5; color: rgba(255, 255, 255, 0.85); margin: 10px 0 0; }
.terms-privacy { border-top: 1px solid rgba(255, 255, 255, 0.1); padding-top: 12px; margin-top: 14px; }
.terms-privacy h3 { font-size: 0.95rem; font-weight: 600; margin: 0 0 6px; }
.privacy-terms-text { font-size: 0.85rem; line-height: 1.5; color: rgba(255, 255, 255, 0.75); margin: 0; }
.password {
  border-top: 1px solid rgba(255, 255, 255, 0.12);
  padding-top: 14px;
  margin: 4px 0 22px;
}
.password h2 { font-size: 1rem; font-weight: 600; margin: 0 0 6px; }
.password label { display: block; font-size: 0.8rem; margin: 12px 0 4px; color: rgba(255, 255, 255, 0.6); }
.rules { font-size: 0.8rem; color: rgba(255, 255, 255, 0.6); line-height: 1.5; margin: 8px 0 0; }
.hidden-name { position: absolute; width: 1px; height: 1px; opacity: 0; pointer-events: none; }
.primary {
  margin-top: 14px; padding: 9px 14px; border: none; border-radius: 8px;
  background: #4CAF50; color: #fff; font-weight: 700; cursor: pointer;
}
.primary:disabled { opacity: 0.6; cursor: default; }
.error { color: #ff6b6b; font-size: 0.85rem; margin-top: 10px; line-height: 1.5; }
.ok { color: #4CAF50; font-size: 0.85rem; margin-top: 10px; line-height: 1.5; }
</style>
