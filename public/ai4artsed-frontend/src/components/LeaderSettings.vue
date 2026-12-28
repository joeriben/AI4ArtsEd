<!--
  LeaderSettings: the settings of a course leader's account, the tab "Settings"
  of the course leader area (views/educator/EducatorDashboard.vue).

  - The visible AI sign (2026-12-23, ARCHITECTURE PART 36, section 12): whether
    what the account and its courses make carries it, and in which form
    (devserver/my_app/routes/auth_routes.py, `choose_ai_sign`).
  - The band under a picture on the print sheet and in the PDF export
    (2026-12-23, `choose_print_band`): whether there is one, and what of the
    record of a run it names (lib/printBand.ts).
  - How far the model chip of the Flow goes (2026-12-24,
    `choose_output_limits`): the highest resolution of a picture and of a
    video, and whether the length of a video or sound may be chosen there.
  - The password of a course leader (2026-11-20, `change_password`): the
    current one, the new one twice. Every other sign-in of the account ends
    with it. An admin account sets its password on the server
    (devserver/scripts/set_admin_account.py).
  - When the account agreed to which version of the conditions of use, and
    their text (devserver/my_app/lab/terms.py; docs/DEVELOPMENT_DECISIONS.md,
    2026-11-15).
-->
<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { SIZES } from '@/lib/runChoices'
import { useLabAuthStore, type AiSignForm, type OutputLimits, type PrintBand } from '@/stores/labAuth'
import ChipSelect from '@/components/ChipSelect.vue'
import UsageTermsText from '@/components/UsageTermsText.vue'
import PasswordInput from '@/components/PasswordInput.vue'
import { passwordApi } from '@/services/labApi'
import { refusalText } from '@/lib/passwordRefusal'
import { formatAgreedAt, formatTermsVersion } from '@/lib/termsVersion'
import { BAND_PARTS } from '@/lib/printBand'

const auth = useLabAuthStore()
const { t, locale } = useI18n()

/** Switched on, the sign starts as the band, which leaves the picture as it is. */
const signForms = computed(() => [
  { value: 'chip', label: t('educator.aiSignChip') },
  { value: 'band', label: t('educator.aiSignBand') },
])
const choosing = ref(false)
const signError = ref<string | null>(null)

async function toggleSign(event: Event): Promise<void> {
  const box = event.target as HTMLInputElement
  await chooseSign(box.checked ? 'band' : null)
  // The browser has set the tick already; after a refusal it goes back.
  box.checked = auth.ownAiSign !== null
}

async function chooseSign(form: AiSignForm | null): Promise<void> {
  signError.value = await refusalOf(auth.chooseAiSign(form))
}

/** Waits for a change of a setting and returns why it was refused, or null. */
async function refusalOf(change: Promise<void>): Promise<string | null> {
  choosing.value = true
  try {
    await change
    return null
  } catch (e: any) {
    return String(e?.response?.data?.error ?? e?.message ?? e)
  } finally {
    choosing.value = false
  }
}

/** Switched on, the band starts with everything it can say. */
const bandParts = computed(() => {
  const labels = {
    original: t('x2xFlow.backOriginalLabel'),
    interception: t('x2xFlow.backInterceptedLabel'),
    model: t('printBand.model'),
    numbers: t('educator.printBandNumbers'),
    date: t('educator.printBandDate'),
  }
  return BAND_PARTS.map((value) => ({ value, label: labels[value] }))
})
const bandError = ref<string | null>(null)

async function toggleBand(event: Event): Promise<void> {
  const box = event.target as HTMLInputElement
  await chooseBand(box.checked ? [...BAND_PARTS] : null)
  box.checked = auth.ownPrintBand !== null
}

async function chooseBand(parts: PrintBand): Promise<void> {
  bandError.value = await refusalOf(auth.choosePrintBand(parts))
}

const RESOLUTIONS = [
  { medium: 'image', label: 'x2xFlow.mImage' },
  { medium: 'video', label: 'x2xFlow.mVideo' },
] as const
const limitsError = ref<string | null>(null)

async function chooseLimit(part: Partial<OutputLimits>): Promise<void> {
  if (auth.ownOutputLimits === null) return
  limitsError.value = await refusalOf(auth.chooseOutputLimits({ ...auth.ownOutputLimits, ...part }))
}

async function toggleSeconds(event: Event): Promise<void> {
  const box = event.target as HTMLInputElement
  await chooseLimit({ seconds: box.checked })
  box.checked = auth.ownOutputLimits?.seconds === true
}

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
  <div class="leader-settings">
    <section>
      <label class="check">
        <input
          type="checkbox"
          data-test="ai-sign"
          :checked="auth.ownAiSign !== null"
          :disabled="choosing"
          @change="toggleSign"
        />
        {{ $t('educator.aiSign') }}
      </label>
      <ChipSelect
        v-if="auth.ownAiSign !== null"
        class="forms"
        :model-value="auth.ownAiSign"
        :options="signForms"
        :columns="2"
        :disabled="choosing"
        @update:model-value="chooseSign($event as AiSignForm)"
      />
      <p v-if="signError" class="error">{{ signError }}</p>
    </section>

    <section>
      <label class="check">
        <input
          type="checkbox"
          data-test="print-band"
          :checked="auth.ownPrintBand !== null"
          :disabled="choosing"
          @change="toggleBand"
        />
        {{ $t('educator.printBand') }}
      </label>
      <ChipSelect
        v-if="auth.ownPrintBand !== null"
        class="forms"
        multiple
        :model-value="auth.ownPrintBand"
        :options="bandParts"
        :columns="2"
        :disabled="choosing"
        @update:model-value="chooseBand($event as PrintBand)"
      />
      <p v-if="bandError" class="error">{{ bandError }}</p>
    </section>

    <section v-if="auth.ownOutputLimits !== null" class="limits" data-test="output-limits">
      <h2>{{ $t('educator.highestResolution') }}</h2>
      <div v-for="row in RESOLUTIONS" :key="row.medium" class="limit">
        <span>{{ $t(row.label) }}</span>
        <ChipSelect
          :model-value="auth.ownOutputLimits[row.medium]"
          :options="SIZES[row.medium].map((value) => ({ value, label: value }))"
          :columns="3"
          :disabled="choosing"
          @update:model-value="chooseLimit({ [row.medium]: $event })"
        />
      </div>
    </section>

    <section v-if="auth.ownOutputLimits !== null">
      <label class="check">
        <input
          type="checkbox"
          data-test="choose-seconds"
          :checked="auth.ownOutputLimits.seconds"
          :disabled="choosing"
          @change="toggleSeconds"
        />
        {{ $t('educator.chooseSeconds') }}
      </label>
      <p v-if="limitsError" class="error">{{ limitsError }}</p>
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
  </div>
</template>

<style scoped>
.leader-settings { max-width: 560px; }
section + section {
  border-top: 1px solid rgba(255, 255, 255, 0.12);
  padding-top: 14px;
  margin-top: 22px;
}
.check { display: flex; gap: 9px; align-items: center; font-size: 0.9rem; cursor: pointer; }
.forms { margin: 12px 0 0 24px; }
.limits h2 { font-size: 0.9rem; font-weight: 400; margin: 0; }
.limit { display: grid; grid-template-columns: 4.5rem 1fr; gap: 10px; align-items: center; margin-top: 12px; }
.limit > span { font-size: 0.85rem; color: rgba(255, 255, 255, 0.6); }
.terms h2 { font-size: 1rem; font-weight: 600; margin: 0 0 6px; }
.terms-when { font-size: 0.85rem; color: rgba(255, 255, 255, 0.6); margin: 0 0 10px; }
.terms-sentence { font-size: 0.85rem; line-height: 1.5; color: rgba(255, 255, 255, 0.85); margin: 10px 0 0; }
.terms-privacy { border-top: 1px solid rgba(255, 255, 255, 0.1); padding-top: 12px; margin-top: 14px; }
.terms-privacy h3 { font-size: 0.95rem; font-weight: 600; margin: 0 0 6px; }
.privacy-terms-text { font-size: 0.85rem; line-height: 1.5; color: rgba(255, 255, 255, 0.75); margin: 0; }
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
