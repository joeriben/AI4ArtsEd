<!--
  The tab "Member management" of the settings (views/SettingsView.vue,
  2026-11-22), for the admin only: managing EDUCATOR accounts (BAUPLAN
  Entscheid 3). Until 2026-11-22 the page "Manage users" at /admin/users.

  There is NO educator self-signup: admins create educators here, and
  deactivate, reactivate and delete them. Since 2026-11-20 the admin chooses
  and sees no password (devserver/my_app/lab/passwords.py): an account is made
  without one, and the server answers with a link with which the course
  leader sets it. The platform sends no mail. Since 2026-11-21 the page puts
  the link into an invitation text, and "Copy invitation text" copies it for
  the admin to send on (project lead, 2026-11-21: „Copy einladungstext“); a
  line under the row says so. The page holds the token in memory only, so the
  button stands in the row until the page is left, or until the list, asked
  again whenever the page comes back into view, no longer shows the
  invitation open; the list says for every account what its password is
  now, an accepted invitation included. "New invitation" asks first, takes
  the old password at once and ends every sign-in of the account. An
  invitation of an account that never had a password is valid 7 days, any
  other 24 hours (passwords.link_lifetime).
  Where the browser refuses to copy, the page names the cause and shows the
  text.
-->
<script setup lang="ts">
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import { useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { adminUsersApi, type AdminUser, type PasswordLink } from '../services/labApi'
import { formatAgreedAt } from '../lib/termsVersion'

const router = useRouter()
const { t, locale } = useI18n()

const users = ref<AdminUser[]>([])
const loading = ref(false)
const error = ref<string | null>(null)

const form = ref<{ email: string; display_name: string }>({ email: '', display_name: '' })
const creating = ref(false)
const createError = ref<string | null>(null)

/** The links this page made, by account: the address, which stands nowhere
 *  else, when it ends, whether the account never had a password (`first`),
 *  which chooses the invitation text, and whether this page made the
 *  account with it (`created`) or made a new invitation. */
interface HeldLink { url: string; expires_at: string; first: boolean; created: boolean }
const links = ref<Record<number, HeldLink>>({})
/** The account whose invitation text was just copied, and the account whose
 *  text the browser refused to copy, with the cause. */
const copied = ref<number | null>(null)
const copyRefused = ref<{ id: number; cause: string } | null>(null)
/** The account a new invitation is asked for. */
const confirming = ref<AdminUser | null>(null)
const issuing = ref(false)

const educators = computed(() => users.value.filter((u) => u.role === 'educator'))
const canSubmit = computed(() => form.value.email.trim().length > 0)

/** The server's reasons in the reader's words, where the page knows them. */
const SERVER_ERRORS: Record<string, string> = {
  'email already in use': 'admin.users.emailTaken',
  link_only_for_course_leaders: 'admin.users.invitationOnlyForCourseLeaders',
  account_inactive: 'admin.users.invitationAccountInactive',
  // The token of this page is older than the sign-in, even after asking
  // again (services/labApi.ts, `withCsrf`).
  csrf_token_invalid: 'admin.users.signInChanged',
}

function serverError(e: any, fallback: string): string {
  const raw = e?.response?.data?.error
  if (typeof raw === 'string' && SERVER_ERRORS[raw]) return t(SERVER_ERRORS[raw])
  return typeof raw === 'string' ? raw : t(fallback)
}

function who(u: AdminUser): string {
  return u.email || u.identifier
}

/** An address up to and with its @, and the rest. */
function mailLocal(mail: string): string {
  return mail.slice(0, mail.indexOf('@') + 1)
}
function mailDomain(mail: string): string {
  return mail.slice(mail.indexOf('@') + 1)
}

/** The address of a link: this platform's page that sets a password, with
 *  the token in the fragment, which no server receives. */
function linkUrl(link: PasswordLink): string {
  const href = router.resolve({ name: 'set-password', hash: `#${link.token}` }).href
  return new URL(href, window.location.origin).toString()
}

function keepLink(id: number, link: PasswordLink, created: boolean): void {
  links.value = {
    ...links.value,
    [id]: { url: linkUrl(link), expires_at: link.expires_at, first: link.first, created },
  }
}

/** The name of the time zone of `iso` in the reader's language ("MEZ",
 *  "GMT+1"), or null where the browser gives none. */
function zoneName(iso: string): string | null {
  try {
    const part = new Intl.DateTimeFormat(locale.value, { timeZoneName: 'short' })
      .formatToParts(new Date(iso))
      .find((p) => p.type === 'timeZoneName')
    return part?.value ?? null
  } catch {
    return null
  }
}

/** The text the admin sends on: the link, its end with the time zone, and
 *  the sign-in page of this platform, which opens on the tab of the course
 *  leaders (views/LoginView.vue, `openingTab`). The text of a new account
 *  where the account never had a password; else the one that says the
 *  previous password is revoked, which holds for every such account once
 *  the server has answered. Null where the end is unreadable. */
function invitationText(held: HeldLink): string | null {
  const until = formatAgreedAt(held.expires_at, locale.value)
  const zone = zoneName(held.expires_at)
  if (!until || !zone) return null
  const home = router.resolve({ name: 'educator-dashboard' }).fullPath
  const signIn = new URL(router.resolve({ name: 'login', query: { redirect: home } }).href,
    window.location.origin).toString()
  return t(held.first ? 'admin.users.invitationText' : 'admin.users.invitationTextRenewal', {
    link: held.url, date: until.date, time: until.time, zone, signIn,
  })
}

function forgetLink(id: number): void {
  const rest = { ...links.value }
  delete rest[id]
  links.value = rest
  if (copied.value === id) copied.value = null
  if (copyRefused.value?.id === id) copyRefused.value = null
  if (confirming.value?.id === id) confirming.value = null
}

/** What the account's password is now, in one line. */
function passwordLine(u: AdminUser): string {
  const state = u.password
  if (!state) return ''
  const at = formatAgreedAt(state.at, locale.value)
  switch (state.state) {
    case 'accepted':
      return at ? t('admin.users.invitationAcceptedAt', at) : t('admin.users.passwordSet')
    case 'set':
      return at ? t('admin.users.passwordSetAt', at) : t('admin.users.passwordSet')
    case 'chosen':
      return t('admin.users.passwordChosen')
    case 'link_open':
      return at ? t('admin.users.invitationOpenUntil', at) : ''
    case 'link_expired':
      return at ? t('admin.users.invitationExpiredAt', at) : ''
    case 'disabled':
      return at ? t('admin.users.passwordDisabledAt', at) : ''
    default:
      return t('admin.users.passwordNone')
  }
}

/** Lets go of every invitation the page holds that the list no longer
 *  shows open with the same end: accepted, expired, replaced from another
 *  page, or its account deleted. */
function pruneLinks(): void {
  const now = Date.now()
  for (const [key, held] of Object.entries(links.value)) {
    const id = Number(key)
    const state = users.value.find((x) => x.id === id)?.password
    const end = Date.parse(held.expires_at)
    const open = state?.state === 'link_open' && state.at !== null
      && Math.abs(Date.parse(state.at) - end) < 1000
    if (!open || end <= now) forgetLink(id)
  }
}

/** When this page last changed an account itself; a list asked for before
 *  that moment is older than the page and is dropped. */
let changedAt = 0
function changed(): void {
  changedAt = Date.now()
}

async function load() {
  loading.value = true
  error.value = null
  try {
    users.value = (await adminUsersApi.list()).data.users
    pruneLinks()
  } catch (e: any) {
    error.value = serverError(e, 'admin.users.loadFailed')
  } finally {
    loading.value = false
  }
}

/** The list again, without the loading line, whenever the page comes back
 *  into view, as when the admin returns from the mail program: an
 *  invitation accepted or expired meanwhile leaves the page's hands. */
let refreshing = false
async function refresh(): Promise<void> {
  if (document.visibilityState !== 'visible' || loading.value || refreshing) return
  refreshing = true
  const askedAt = Date.now()
  try {
    const listed = (await adminUsersApi.list()).data.users
    if (changedAt >= askedAt) return
    users.value = listed
    const asked = confirming.value
    if (asked) confirming.value = listed.find((x) => x.id === asked.id) ?? null
    pruneLinks()
  } catch (e: any) {
    error.value = serverError(e, 'admin.users.loadFailed')
  } finally {
    refreshing = false
  }
}

function onVisible(): void {
  void refresh()
}

async function createEducator() {
  if (!canSubmit.value) return
  creating.value = true
  createError.value = null
  try {
    const { data } = await adminUsersApi.create({
      email: form.value.email.trim(),
      display_name: form.value.display_name.trim() || undefined,
    })
    changed()
    users.value.unshift(data.user)
    keepLink(data.user.id, data.link, true)
    form.value = { email: '', display_name: '' }
  } catch (e: any) {
    createError.value = serverError(e, 'admin.users.createFailed')
  } finally {
    creating.value = false
  }
}

async function copyInvitation(u: AdminUser) {
  const held = links.value[u.id]
  if (!held) return
  copied.value = null
  copyRefused.value = null
  // An invitation that has ended goes out of the page's hands uncopied, and
  // the list says how it ended.
  if (Date.parse(held.expires_at) <= Date.now()) {
    forgetLink(u.id)
    void refresh()
    return
  }
  const text = invitationText(held)
  if (text === null) {
    error.value = t('admin.users.invitationTextFailed')
    return
  }
  try {
    if (!navigator.clipboard) throw new Error(t('admin.users.clipboardMissing'))
    await navigator.clipboard.writeText(text)
    copied.value = u.id
  } catch (e: any) {
    // The browser's sentence stands in parentheses: without its full stop.
    copyRefused.value = { id: u.id, cause: (e?.message || String(e)).replace(/\.\s*$/, '') }
  }
}

async function makeNewInvitation() {
  const u = confirming.value
  if (!u) return
  issuing.value = true
  error.value = null
  try {
    const { data } = await adminUsersApi.newLink(u.id)
    changed()
    Object.assign(users.value.find((x) => x.id === u.id) ?? u, data.user)
    keepLink(u.id, data.link, false)
    copied.value = null
    copyRefused.value = null
    confirming.value = null
  } catch (e: any) {
    error.value = serverError(e, 'admin.users.invitationFailed')
  } finally {
    issuing.value = false
  }
}

async function toggleActive(u: AdminUser) {
  try {
    const { data } = await adminUsersApi.update(u.id, { is_active: !u.is_active })
    changed()
    Object.assign(u, data.user)
    // Deactivating closes the account's link on the server
    // (admin_users_routes.py); the page lets go of its copy as well.
    if (!u.is_active) forgetLink(u.id)
  } catch (e: any) {
    error.value = serverError(e, 'admin.users.updateFailed')
  }
}

async function removeUser(u: AdminUser) {
  if (!confirm(t('admin.users.deleteConfirm', { who: u.display_name || who(u) }))) return
  try {
    await adminUsersApi.remove(u.id)
    changed()
    forgetLink(u.id)
    users.value = users.value.filter((x) => x.id !== u.id)
  } catch (e: any) {
    error.value = serverError(e, 'admin.users.deleteFailed')
  }
}

/** The confirmation names what stops working: the password, an open
 *  invitation, or nothing (an expired invitation, a locked password, none at
 *  all). */
function confirmText(u: AdminUser): string {
  const state = u.password?.state
  if (state === 'set' || state === 'accepted' || state === 'chosen') {
    return t('admin.users.newInvitationConfirmPassword', { who: who(u) })
  }
  if (state === 'link_open') return t('admin.users.newInvitationConfirmLink', { who: who(u) })
  return t('admin.users.newInvitationConfirm', { who: who(u) })
}

onMounted(() => {
  void load()
  window.addEventListener('focus', onVisible)
  document.addEventListener('visibilitychange', onVisible)
})
onBeforeUnmount(() => {
  window.removeEventListener('focus', onVisible)
  document.removeEventListener('visibilitychange', onVisible)
})
</script>

<template>
  <div class="members">
    <p class="sub">{{ $t('admin.users.subtitle') }}</p>

    <section class="create">
      <h2>{{ $t('admin.users.createEducator') }}</h2>
      <form class="form" @submit.prevent="createEducator">
        <label for="new-educator-email">{{ $t('admin.users.email') }}</label>
        <input id="new-educator-email" v-model="form.email" type="email" autocomplete="off" />
        <label for="new-educator-name">{{ $t('admin.users.displayName') }}</label>
        <input id="new-educator-name" v-model="form.display_name" autocomplete="off" />
        <p class="gloss">{{ $t('admin.users.displayNameHint') }}</p>
        <button class="primary" type="submit" :disabled="!canSubmit || creating">
          {{ creating ? $t('admin.users.creating') : $t('admin.users.create') }}
        </button>
        <p class="gloss">{{ $t('admin.users.invitationHint') }}</p>
      </form>
      <p v-if="createError" class="err">{{ createError }}</p>
    </section>

    <section class="list">
      <h2>{{ $t('admin.users.educators') }} <span class="count">({{ educators.length }})</span></h2>
      <p v-if="loading" class="muted">{{ $t('admin.users.loading') }}</p>
      <p v-if="error" class="err">{{ error }}</p>

      <div v-if="educators.length" class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>{{ $t('admin.users.colName') }}</th>
              <th>{{ $t('admin.users.colEmail') }}</th>
              <th>{{ $t('admin.users.colStatus') }}</th>
              <th>{{ $t('admin.users.colActions') }}</th>
            </tr>
          </thead>
          <tbody>
            <template v-for="u in educators" :key="u.id">
              <tr :class="{ inactive: !u.is_active, held: !!links[u.id] }">
                <td>{{ u.display_name }}</td>
                <!-- Breaks after the @ where the column is narrow. -->
                <td class="mail"><template v-if="u.email">{{ mailLocal(u.email) }}<wbr />{{ mailDomain(u.email) }}</template><template v-else>—</template></td>
                <td>
                  <span :class="['status', u.is_active ? 'active' : 'off']">
                    {{ u.is_active ? $t('admin.users.active') : $t('admin.users.inactive') }}
                  </span>
                  <span v-if="passwordLine(u)" class="pw-state"> · {{ passwordLine(u) }}</span>
                </td>
                <td><div class="actions">
                  <button v-if="links[u.id]" class="accent" @click="copyInvitation(u)">{{ $t('admin.users.copyInvitation') }}</button>
                  <button v-if="u.is_active" class="ghost" @click="confirming = u">{{ $t('admin.users.newInvitation') }}</button>
                  <button class="ghost" @click="toggleActive(u)">
                    {{ u.is_active ? $t('admin.users.deactivate') : $t('admin.users.activate') }}
                  </button>
                  <button class="danger" @click="removeUser(u)">{{ $t('admin.users.delete') }}</button>
                  <span v-if="copied === u.id" class="ok">{{ $t('admin.users.copied') }}</span>
                </div></td>
              </tr>
              <tr v-if="links[u.id]" class="sub-row notice-row">
                <td colspan="4">
                  <p class="notice">{{ links[u.id]?.created ? $t('admin.users.invitationCreated') : $t('admin.users.invitationRenewed') }}</p>
                </td>
              </tr>
              <tr v-if="copyRefused && copyRefused.id === u.id && links[u.id]" class="sub-row">
                <td colspan="4">
                  <p class="err">{{ $t('admin.users.copyRefused', { cause: copyRefused.cause }) }}</p>
                  <textarea class="link-out" :value="invitationText(links[u.id]!) ?? ''" readonly rows="8" @focus="($event.target as HTMLTextAreaElement).select()" />
                </td>
              </tr>
              <tr v-if="confirming && confirming.id === u.id" class="sub-row">
                <td colspan="4">
                  <div class="confirm">
                    <p>{{ confirmText(u) }}</p>
                    <div class="confirm-buttons">
                      <button class="ghost" :disabled="issuing" @click="confirming = null">{{ $t('common.cancel') }}</button>
                      <button class="primary" :disabled="issuing" @click="makeNewInvitation">{{ $t('admin.users.makeNewInvitation') }}</button>
                    </div>
                  </div>
                </td>
              </tr>
            </template>
          </tbody>
        </table>
      </div>
      <p v-else-if="!loading" class="muted">{{ $t('admin.users.noEducators') }}</p>
    </section>
  </div>
</template>

<style scoped>
.members {
  color: rgba(255, 255, 255, 0.9);
}
.sub { color: rgba(255, 255, 255, 0.5); font-size: 0.85rem; margin: 0; }
h2 { font-size: 1rem; margin: 24px 0 12px; }
.count { color: rgba(255, 255, 255, 0.4); font-weight: 400; }
.create .form { display: flex; flex-direction: column; align-items: flex-start; max-width: 460px; }
.create label { font-size: 0.8rem; color: rgba(255, 255, 255, 0.6); margin: 10px 0 4px; }
.create input { width: 100%; }
.gloss { font-size: 0.8rem; color: rgba(255, 255, 255, 0.6); line-height: 1.5; margin: 6px 0 0; }
.create .primary { margin-top: 12px; }
input { padding: 9px; border-radius: 8px; background: var(--surface-1); color: #fff; border: 1px solid rgba(255, 255, 255, 0.15); min-width: 200px; }
input:focus { outline: none; border-color: #4caf50; }
.table-wrap { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; margin-top: 8px; }
th, td { text-align: left; padding: 10px 12px; border-bottom: 1px solid rgba(255, 255, 255, 0.08); font-size: 0.88rem; vertical-align: top; }
th { color: rgba(255, 255, 255, 0.5); font-weight: 700; text-transform: uppercase; font-size: 0.72rem; letter-spacing: 0.04em; }
tr.inactive td { opacity: 0.5; }
.mail { overflow-wrap: break-word; }
.status.active { color: #4caf50; }
.status.off { color: rgba(255, 255, 255, 0.4); }
.pw-state { color: rgba(255, 255, 255, 0.7); }
.actions { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }
.sub-row td { border-bottom: 1px solid rgba(255, 255, 255, 0.08); }
.link-out { width: 100%; font-family: monospace; font-size: 0.8rem; margin-top: 6px; }
/* The line under a row whose invitation the page holds (2026-11-21). */
tr.held td { border-bottom: none; }
.notice-row td { padding-top: 0; }
.notice { margin: 0; font-size: 0.85rem; line-height: 1.5; color: rgba(255, 255, 255, 0.75); }
textarea.link-out {
  padding: 9px; border-radius: 8px; background: var(--surface-1); color: #fff;
  border: 1px solid rgba(255, 255, 255, 0.15); white-space: pre-wrap; resize: vertical;
}
.confirm { max-width: 520px; }
.confirm p { margin: 0 0 10px; line-height: 1.5; }
.confirm-buttons { display: flex; gap: 8px; }
.primary { background: #4caf50; color: #fff; border: none; border-radius: 8px; padding: 9px 16px; cursor: pointer; }
.primary:disabled { opacity: 0.4; cursor: not-allowed; }
.ghost { color: #fff; background: transparent; border: 1px solid rgba(255, 255, 255, 0.2); border-radius: 8px; padding: 6px 12px; cursor: pointer; }
.ghost:disabled { opacity: 0.4; cursor: not-allowed; }
.accent { color: #fff; background: transparent; border: 1px solid #4caf50; border-radius: 8px; padding: 6px 12px; cursor: pointer; }
.danger { color: #ff6b6b; background: transparent; border: 1px solid rgba(255, 107, 107, 0.4); border-radius: 8px; padding: 6px 12px; cursor: pointer; }
.err { color: #ff6b6b; font-size: 0.85rem; }
.ok { color: #4caf50; font-size: 0.85rem; }
.muted { color: rgba(255, 255, 255, 0.4); }
</style>
