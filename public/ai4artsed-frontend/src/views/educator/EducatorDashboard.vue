<!--
  Course-leader area (P1). Route: /educator  (requiresRole: 'educator')
  Lists my courses (title, safety level, number of places, the running or
  next approved date and the requests waiting) and lets me create a new
  course. The admin reads here the courses they lead; the dates the admin
  decides and the accounts are tabs of the settings
  (components/SchedulingTab.vue, components/MemberManagementTab.vue, since
  2026-11-22). Since 2026-12-02 (UCD-615 Stage 3) a card opens or closes its
  course with one click: "Open access" where an approved date in its time
  waits, and for an admin wherever the course is closed; "End access" where
  it is open. The second tab holds the settings of the account
  (components/LeaderSettings.vue, 2026-12-23). Page background via
  var(--bg-base).
-->
<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { useLabAuthStore } from '../../stores/labAuth'
import { useLeaderLayerStore } from '../../stores/leaderLayer'
import { coursesApi, type Course, type SafetyLevel } from '../../services/labApi'
import { momentText, spanText } from '../../lib/dateSpan'
import LeaderSettings from '../../components/LeaderSettings.vue'

const auth = useLabAuthStore()
const router = useRouter()
// A layer over the page since 2026-11-22 (App.vue): a course opens in the
// same layer.
const leaderLayer = useLeaderLayerStore()
const { t, locale } = useI18n()

const tab = ref<'courses' | 'settings'>('courses')
const courses = ref<Course[]>([])
const loading = ref(false)
const error = ref<string | null>(null)

/** The course whose access a click on its card is opening or closing. */
const switching = ref<number | null>(null)

const newTitle = ref('')
const newSafety = ref<SafetyLevel>('youth')
const creating = ref(false)

// This page needs a sign-in; signed out, the sign-in page follows, as from
// the header (components/SignInField.vue).
async function signOut(): Promise<void> {
  await auth.logout()
  await router.push({ name: 'login' })
}

async function load() {
  loading.value = true
  error.value = null
  try {
    courses.value = (await coursesApi.list()).data.courses
  } catch (e: any) {
    error.value = e?.response?.data?.error ?? 'Failed to load courses'
  } finally {
    loading.value = false
  }
}

/** The card takes the course as the server answered it. */
function takeCourse(next: Course) {
  courses.value = courses.value.map((c) => (c.id === next.id ? { ...c, ...next } : c))
}

/** Whether a card offers "Open access": the course is closed, and an
 *  approved date in its time waits for it, or the reader is an admin, who
 *  opens a course without one with a date of two hours from now. */
function canOpen(c: Course): boolean {
  if (c.access_open || c.archived) return false
  return auth.isAdmin || c.next_date?.startable === true
}

/** Open or close a course from its card (POST or DELETE
 *  /api/courses/<id>/access). A refusal names its cause, and the card shows
 *  the course as the refusal answered it. */
async function switchAccess(c: Course, open: boolean) {
  if (switching.value !== null) return
  switching.value = c.id
  error.value = null
  try {
    const { data } = open ? await coursesApi.openAccess(c.id) : await coursesApi.closeAccess(c.id)
    takeCourse(data.course)
  } catch (e: any) {
    error.value = e?.response?.data?.error ?? String(e?.message ?? e)
    const answered = e?.response?.data?.course
    if (answered && typeof answered.id === 'number') takeCourse(answered)
  } finally {
    switching.value = null
  }
}

/** The time of a date (lib/dateSpan.ts). */
function formatRange(from: string, to: string): string {
  return t('educator.dateRange', spanText(from, to, locale.value))
}

async function createCourse() {
  if (!newTitle.value.trim() || creating.value) return
  creating.value = true
  error.value = null
  try {
    const { data } = await coursesApi.create({ title: newTitle.value.trim(), safety_level: newSafety.value })
    newTitle.value = ''
    leaderLayer.open({ name: 'course', id: data.course.id })
  } catch (e: any) {
    error.value = e?.response?.data?.error ?? 'Failed to create course'
  } finally {
    creating.value = false
  }
}

onMounted(load)
</script>

<template>
  <div class="dash">
    <header>
      <div>
        <h1>{{ $t('educator.dashboard') }}</h1>
        <p class="who" v-if="auth.user">{{ auth.user.display_name || auth.user.identifier }}</p>
      </div>
      <div class="head-actions">
        <button class="ghost" @click="signOut">{{ $t('auth.logout') }}</button>
      </div>
    </header>

    <!-- The tabs of the settings (views/SettingsView.vue). -->
    <div class="tabs">
      <button :class="['tab-btn', { active: tab === 'courses' }]" @click="tab = 'courses'">
        {{ $t('educator.courses') }}
      </button>
      <button :class="['tab-btn', { active: tab === 'settings' }]" @click="tab = 'settings'">
        {{ $t('educator.settings') }}
      </button>
    </div>

    <LeaderSettings v-if="tab === 'settings'" />
    <template v-else>
    <section class="create">
      <input v-model="newTitle" :placeholder="$t('educator.newCourseName')" @keyup.enter="createCourse" />
      <select v-model="newSafety">
        <option value="kids">kids</option>
        <option value="youth">youth</option>
        <option value="installation">{{ $t('educator.safetyInstallation') }}</option>
      </select>
      <button class="primary" :disabled="!newTitle.trim() || creating" @click="createCourse">
        {{ $t('educator.createCourse') }}
      </button>
    </section>

    <p v-if="error" class="err">{{ error }}</p>
    <p v-if="loading" class="muted">{{ $t('common.loading') }}</p>

    <section class="courses" v-if="!loading">
      <article v-for="c in courses" :key="c.id" class="card" @click="leaderLayer.open({ name: 'course', id: c.id })">
        <h3>{{ c.name }}</h3>
        <p class="meta">
          {{ $t('educator.safety') }}: {{ c.safety_level === 'installation' ? $t('educator.safetyInstallation') : c.safety_level }} ·
          {{ $t('educator.placeCount', { n: c.place_count }, c.place_count) }}
          <template v-if="c.together_profile && c.together_profile !== 'workshop'">
            · {{ $t(`educator.togetherProfileShort.${c.together_profile}`) }}
          </template>
        </p>
        <p class="access">
          <span v-if="c.access_open && c.open_until" class="access-on">
            {{ $t('educator.accessOpenUntil', { until: momentText(c.open_until, locale) }) }}
          </span>
          <span v-if="c.next_date" :class="c.next_date.running ? 'access-on' : 'access-next'">
            {{ $t('educator.nextDate', { when: formatRange(c.next_date.starts_at, c.next_date.ends_at) }) }}
          </span>
          <span v-else class="access-off">{{ $t('educator.noApprovedDate') }}</span>
          <span v-if="c.requested_count" class="access-wait">
            {{ $t('educator.datesRequested', { n: c.requested_count }, c.requested_count) }}
          </span>
          <span v-if="c.declined_count" class="access-declined">
            {{ $t('educator.datesDeclined', { n: c.declined_count }, c.declined_count) }}
          </span>
        </p>
        <p v-if="c.access_open || canOpen(c)" class="card-actions">
          <button v-if="c.access_open" class="danger small" :disabled="switching !== null" @click.stop="switchAccess(c, false)">
            {{ $t('educator.closeAccess') }}
          </button>
          <button v-else class="primary small" :disabled="switching !== null" @click.stop="switchAccess(c, true)">
            {{ $t('educator.openAccess') }}
          </button>
        </p>
      </article>
      <p v-if="!courses.length" class="muted">{{ $t('educator.noCourses') }}</p>
    </section>
    </template>
  </div>
</template>

<style scoped>
.dash { color: rgba(255,255,255,0.9); padding: 24px; }
header { display: flex; justify-content: space-between; align-items: flex-start; padding-right: 3rem; }
h1 { font-size: 1.3rem; margin: 0; }
.who { font-size: 0.85rem; color: rgba(255,255,255,0.5); margin: 4px 0 0; }
.head-actions { display: flex; gap: 8px; }
.tabs { display: flex; flex-wrap: wrap; margin: 18px 0 20px; border-bottom: 1px solid var(--surface-4); }
.tab-btn {
  padding: 10px 20px; background: var(--bg-base); border: 1px solid var(--surface-4); border-bottom: none;
  cursor: pointer; font-size: 14px; color: #b0b0b0; font-weight: 400;
}
.tab-btn:hover { background: var(--surface-2); }
.tab-btn.active {
  background: var(--surface-1); color: #e0e0e0; font-weight: 700; border-top: 3px solid #007bff; padding-top: 8px;
}
.create { display: flex; gap: 10px; margin: 20px 0; flex-wrap: wrap; }
.create input { flex: 1; min-width: 200px; }
input, select { padding: 9px; border-radius: 8px; background: var(--surface-1); color: #fff; border: 1px solid rgba(255,255,255,0.15); }
input:focus, select:focus { outline: none; border-color: #4caf50; }
.courses { display: grid; grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); gap: 16px; }
.card { background: var(--surface-1); border: 1px solid rgba(255,255,255,0.1); border-radius: 10px; padding: 16px; cursor: pointer; }
.card:hover { border-color: #4caf50; }
.card h3 { margin: 0 0 6px; font-size: 1rem; }
.meta { font-size: 0.78rem; color: rgba(255,255,255,0.5); margin: 0 0 6px; }
.access { font-size: 0.74rem; margin: 0; }
.access span { display: block; }
.access-on { color: #4caf50; }
.access-off { color: rgba(255,255,255,0.4); }
.access-next { color: rgba(255,255,255,0.7); }
.access-wait { color: #ffcc80; }
.access-declined { color: #ff8a80; }
.primary { background: #4caf50; color: #fff; border: none; border-radius: 8px; padding: 9px 16px; cursor: pointer; }
.primary:disabled { opacity: 0.4; cursor: not-allowed; }
.card-actions { margin: 10px 0 0; }
.danger { background: transparent; color: #ff6b6b; border: 1px solid rgba(255,107,107,0.5); border-radius: 8px; cursor: pointer; }
.danger:disabled { opacity: 0.4; cursor: not-allowed; }
.small { padding: 4px 10px; font-size: 0.8rem; }
.ghost { color: #fff; border: 1px solid rgba(255,255,255,0.2); border-radius: 8px; padding: 7px 14px; text-decoration: none; background: transparent; cursor: pointer; }
.err { color: #ff6b6b; font-size: 0.85rem; }
.muted { color: rgba(255,255,255,0.4); }
</style>
