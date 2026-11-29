<!--
  The page behind a link that sets an account's password (2026-11-20).
  Route: /set-password#<token>, open without a sign-in (router/index.ts,
  `meta.public`). The token stands in the fragment of the address, which the
  browser sends to no server; the page sends it in the body of its requests
  (devserver/my_app/routes/auth_routes.py, `password_link_state`,
  `set_password_with_link`). The sign-in hands its link over in the state of
  the history entry instead (views/LoginView.vue). Either way the page takes
  the token out of the address and of the history entry as soon as it has
  read it, so neither the address bar, the history of the browser nor a
  restored session keeps it; a reload finds no link, and the page says so.

  Two kinds of link lead here: the one in the invitation text the admin sends
  on for a new account or a forgotten password (components/MemberManagementTab.vue;
  valid 7 days where the account never had a password, else 24 hours),
  and the one the sign-in makes where the admin chose the account's password
  before 2026-11-20 (views/LoginView.vue, valid 10 minutes). The page names
  the account, takes the new password twice, and leads to the sign-in with
  the account's name filled in. A link that is used, replaced, expired, or
  whose account is deactivated, says so with its moment.

  Page background via var(--bg-base) per rule; the card follows the sign-in
  page (views/LoginView.vue).
-->
<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import PasswordInput from '../components/PasswordInput.vue'
import { passwordApi, type PasswordLinkState } from '../services/labApi'
import { refusalText } from '../lib/passwordRefusal'
import { formatAgreedAt } from '../lib/termsVersion'

const route = useRoute()
const router = useRouter()
const { t, locale } = useI18n()

const token = ref('')
/** The page asked for before the sign-in, from views/LoginView.vue. */
let redirect: string | null = null

/** Read the token from the fragment of the address or from the state of the
 *  history entry, and take it out of both at once. `force` replaces the
 *  entry where the address carries no fragment as well. */
function takeToken(): void {
  const arrival = (window.history.state ?? {}) as { passwordToken?: unknown; redirect?: unknown }
  token.value = route.hash.replace(/^#/, '')
    || (typeof arrival.passwordToken === 'string' ? arrival.passwordToken : '')
  if (typeof arrival.redirect === 'string' && arrival.redirect.startsWith('/')) redirect = arrival.redirect
  void router.replace({ name: 'set-password', state: { passwordToken: null, redirect }, force: true })
}
takeToken()
const link = ref<PasswordLinkState | null>(null)
/** The link is unknown to the server, or the address carries none. */
const unknown = ref(false)
const loading = ref(true)
const loadError = ref<string | null>(null)

const first = ref('')
const second = ref('')
const busy = ref(false)
const error = ref<string | null>(null)

/** The moment of a closed link, in the reader's language. */
const moment = computed(() => formatAgreedAt(link.value?.at ?? null, locale.value))

/** What stands instead of the form where the link sets nothing. */
const closedText = computed(() => {
  if (unknown.value) return t('passwordLink.unknown')
  const state = link.value?.state
  if (state === 'used' && moment.value) return t('passwordLink.used', moment.value)
  if (state === 'expired' && moment.value) return t('passwordLink.expired', moment.value)
  if (state === 'replaced') return t('passwordLink.replaced')
  if (state === 'inactive') return t('passwordLink.inactive')
  return null
})

/** How a closed link goes on: a link of the admin comes again from the
 *  admin; a link of the sign-in comes again with the next sign-in. A used
 *  link, or one of a deactivated account, shows none. */
const nextStep = computed(() => {
  if (unknown.value) return t('passwordLink.unknownNext')
  if (link.value?.state === 'used' || link.value?.state === 'inactive') return null
  return link.value?.purpose === 'sign_in' ? t('passwordLink.signInAgain') : t('passwordLink.askAdmin')
})

/** The words for a network that has spent its attempts: an unknown link
 *  costs one, as a wrong password does (lab/login_attempts.py). */
function waitText(status: number | undefined, answer: any): string | null {
  return status === 429 && typeof answer?.retry_after === 'number'
    ? t('passwordLink.tooManyAttempts', { n: answer.retry_after })
    : null
}

async function load(): Promise<void> {
  link.value = null
  unknown.value = false
  loadError.value = null
  error.value = null
  first.value = ''
  second.value = ''
  if (!token.value) {
    unknown.value = true
    loading.value = false
    return
  }
  loading.value = true
  try {
    link.value = (await passwordApi.linkState(token.value)).data
  } catch (e: any) {
    const status: number | undefined = e?.response?.status
    if (status === 404) unknown.value = true
    else loadError.value = waitText(status, e?.response?.data) ?? t('passwordLink.loadFailed')
  } finally {
    loading.value = false
  }
}

onMounted(load)
// A second link opened while this page stands changes only the fragment of
// the address, and the page stays: it takes that token as it took the first.
watch(() => route.hash, (hash) => {
  if (!hash) return
  takeToken()
  void load()
})

async function submit(): Promise<void> {
  error.value = null
  if (first.value !== second.value) {
    error.value = t('password.mismatch')
    return
  }
  busy.value = true
  try {
    const { data } = await passwordApi.setWithLink(token.value, first.value)
    await router.push({
      name: 'login',
      query: redirect ? { redirect } : {},
      state: { identifier: data.identifier, notice: 'passwordSet' },
    })
  } catch (e: any) {
    const status: number | undefined = e?.response?.status
    const answer = e?.response?.data
    if (status === 410 && answer?.error === 'link_closed') {
      // Another request used the link first, or it ended meanwhile: the
      // page shows what the link is now, with its moment.
      try {
        link.value = (await passwordApi.linkState(token.value)).data
      } catch {
        unknown.value = true
      }
      return
    }
    error.value = waitText(status, answer) ?? refusalText(t, status, answer) ?? t('passwordLink.setFailed')
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <div class="link-page">
    <div class="link-card">
      <h1>{{ $t('passwordLink.title') }}</h1>

      <p v-if="loading" class="muted">{{ $t('passwordLink.loading') }}</p>
      <p v-else-if="loadError" class="error">{{ loadError }}</p>

      <template v-else-if="closedText">
        <p class="error">{{ closedText }}</p>
        <p v-if="nextStep" class="muted">{{ nextStep }}</p>
        <button class="primary" @click="router.push({ name: 'login' })">{{ $t('passwordLink.toSignIn') }}</button>
      </template>

      <form v-else-if="link && link.account" @submit.prevent="submit">
        <p class="account">{{ $t('passwordLink.account', { identifier: link.account.identifier }) }}</p>
        <p v-if="link.purpose === 'sign_in'" class="muted">{{ $t('passwordLink.purposeSignIn') }}</p>

        <!-- The name a password manager stores the password under. -->
        <input class="hidden-name" type="text" autocomplete="username" :value="link.account.identifier" readonly tabindex="-1" aria-hidden="true" />

        <label for="new-password">{{ $t('password.newLabel') }}</label>
        <PasswordInput id="new-password" v-model="first" autocomplete="new-password" required :disabled="busy" />

        <label for="new-password-again">{{ $t('password.repeatLabel') }}</label>
        <PasswordInput id="new-password-again" v-model="second" autocomplete="new-password" required :disabled="busy" />

        <p v-if="link.minimum" class="rules">{{ $t('password.rules', { minimum: link.minimum }) }}</p>

        <p v-if="error" class="error">{{ error }}</p>

        <button class="primary" type="submit" :disabled="busy || !first || !second">
          {{ busy ? $t('passwordLink.submitting') : $t('passwordLink.submit') }}
        </button>
      </form>
    </div>
  </div>
</template>

<style scoped>
/* Mandatory: page background via var(--bg-base). */
.link-page {
  position: fixed; inset: 0;
  background: var(--bg-base);
  display: flex; align-items: safe center; justify-content: center;
  overflow-y: auto;
  padding: 24px 0;
  color: rgba(255, 255, 255, 0.92);
}
.link-card {
  width: 400px; max-width: calc(100vw - 32px);
  background: var(--bg-base);
  border: 1px solid rgba(255, 255, 255, 0.12);
  border-radius: 12px; padding: 28px;
}
h1 { font-size: 1.3rem; margin: 0 0 10px; }
.account { font-size: 0.9rem; color: rgba(255, 255, 255, 0.75); margin: 0 0 6px; overflow-wrap: anywhere; }
.muted { font-size: 0.85rem; color: rgba(255, 255, 255, 0.6); line-height: 1.5; margin: 6px 0; }
label { display: block; font-size: 0.8rem; margin: 12px 0 4px; color: rgba(255, 255, 255, 0.6); }
.rules { font-size: 0.8rem; color: rgba(255, 255, 255, 0.6); line-height: 1.5; margin: 8px 0 0; }
.hidden-name { position: absolute; width: 1px; height: 1px; opacity: 0; pointer-events: none; }
.primary {
  width: 100%; margin-top: 18px; padding: 11px; border: none; border-radius: 8px;
  background: #4CAF50; color: #fff; font-weight: 700; cursor: pointer;
}
.primary:disabled { opacity: 0.6; cursor: default; }
.error { color: #ff6b6b; font-size: 0.85rem; margin-top: 10px; line-height: 1.5; }
</style>
