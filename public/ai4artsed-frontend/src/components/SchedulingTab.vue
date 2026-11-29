<!--
  The tab "Scheduling" of the settings (views/SettingsView.vue, 2026-11-22),
  for the admin only: approve or decline the dates the course leaders
  request, and take an approval back (2026-11-21). Until 2026-11-22 the
  admin area at /admin. Project lead, 2026-11-22: „Safety und alles
  Admin-Bezogeen gheört in die Settings.“ Every listing this tab reads sets
  the number on the gear (stores/dateRequests.ts, App.vue). Recurring dates
  a leader asked for together stand in one card and count as one request
  (2026-11-23).
-->
<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { useDateRequestsStore } from '../stores/dateRequests'
import {
  adminCourseDatesApi,
  type AdminCourseDate,
  type AdminCourseDates,
  type DateOverlap,
  type SafetyLevel,
} from '../services/labApi'
import { momentText, spanText } from '../lib/dateSpan'

const dateRequests = useDateRequestsStore()
const { t, locale } = useI18n()

/** One request: a single date, or the dates of a series that a course
 *  leader asked for together (2026-11-23), keyed by the date's id or the
 *  series' id. */
interface RequestGroup {
  key: string
  seriesId: string | null
  dates: AdminCourseDate[]
}

/** The requests, with the dates of a series together where its first one
 *  stands; the listing keeps the order in which they were asked for. */
function groupRequests(requests: AdminCourseDate[]): RequestGroup[] {
  const groups: RequestGroup[] = []
  const bySeries = new Map<string, RequestGroup>()
  for (const r of requests) {
    const known = r.series_id ? bySeries.get(r.series_id) : undefined
    if (known) {
      known.dates.push(r)
      continue
    }
    const group = { key: r.series_id ?? String(r.id), seriesId: r.series_id, dates: [r] }
    if (r.series_id) bySeries.set(r.series_id, group)
    groups.push(group)
  }
  return groups
}

const listing = ref<AdminCourseDates>({ requests: [], approved: [] })
const groups = computed(() => groupRequests(listing.value.requests))
/** The listing on the page; its number of requests is the number on the gear,
 *  a series counted once, as the server counts it (course_dates
 *  .open_request_count). */
const adminDates = computed<AdminCourseDates>({
  get: () => listing.value,
  set: (next) => {
    listing.value = next
    dateRequests.set(groupRequests(next.requests).length)
  },
})
/** The reason typed for a request, by the key of its group. */
const reasons = ref<Record<string, string>>({})
const loading = ref(false)
const deciding = ref(false)
const error = ref<string | null>(null)
/** Whether a listing has been read: one that could not be read is said, and
 *  not drawn as a list in which no request waits. */
const read = ref(false)

/** Read the listing; the answer is why it could not be read, or null. A
 *  listing that could not be read is not drawn. */
async function readListing(): Promise<string | null> {
  try {
    adminDates.value = (await adminCourseDatesApi.list()).data
    read.value = true
    return null
  } catch (e: any) {
    read.value = false
    return e?.response?.data?.error ?? t('admin.courseDates.loadFailed')
  }
}

async function load() {
  loading.value = true
  error.value = null
  try {
    error.value = await readListing()
  } finally {
    loading.value = false
  }
}

/** Send one decision; the answer is the new listing. A refused decision
 *  brings the listing as it stands now (409, admin_course_dates_routes.py);
 *  any other failure reads it anew. The cause of the failure stays in view,
 *  with the cause of a reading that failed as well. */
async function decide(send: () => Promise<{ data: AdminCourseDates }>) {
  if (deciding.value) return
  deciding.value = true
  error.value = null
  try {
    adminDates.value = (await send()).data
  } catch (e: any) {
    const answer = e?.response?.data
    const cause = answer?.error ?? t('admin.courseDates.decideFailed')
    if (Array.isArray(answer?.requests) && Array.isArray(answer?.approved)) {
      adminDates.value = { requests: answer.requests, approved: answer.approved }
      error.value = cause
    } else {
      const unread = await readListing()
      error.value = unread === null ? cause : `${cause} ${unread}`
    }
  } finally {
    deciding.value = false
  }
}

function reasonOf(g: RequestGroup): string {
  return (reasons.value[g.key] ?? '').trim()
}

/** Approve a request: the single date, or every date of the series that
 *  waits. */
function approve(g: RequestGroup) {
  return decide(() => g.seriesId
    ? adminCourseDatesApi.approveSeries(g.seriesId)
    : adminCourseDatesApi.approve(g.dates[0]!.id))
}

/** Decline a request: the single date, or every date of the series that
 *  waits, with the reason typed for it. */
function decline(g: RequestGroup) {
  return decide(() => g.seriesId
    ? adminCourseDatesApi.declineSeries(g.seriesId, reasonOf(g))
    : adminCourseDatesApi.decline(g.dates[0]!.id, reasonOf(g)))
}

/** Decline one date of a series, with the reason typed for the series. */
function declineOne(g: RequestGroup, r: AdminCourseDate) {
  return decide(() => adminCourseDatesApi.decline(r.id, reasonOf(g)))
}

function revoke(a: AdminCourseDate) {
  return decide(() => adminCourseDatesApi.revoke(a.id))
}

function levelText(level: SafetyLevel): string {
  return level === 'installation' ? t('educator.safetyInstallation') : level
}

/** The line under a request's course: leader, places, level, when asked. */
function requestFacts(r: AdminCourseDate): string {
  const parts: string[] = []
  if (r.course.leaders.length) parts.push(t('admin.courseDates.leader', { name: r.course.leaders.join(', ') }))
  parts.push(t('educator.placeCount', { n: r.course.place_count }, r.course.place_count))
  parts.push(levelText(r.course.safety_level))
  if (r.requested_at) {
    parts.push(t('admin.courseDates.requestedAt', { when: momentText(r.requested_at, locale.value) }))
  }
  return parts.join(' · ')
}

function overlapLine(o: DateOverlap): string {
  const words = {
    ...spanText(o.overlap_from, o.overlap_to, locale.value, true),
    course: o.course.name,
    leaders: o.leaders.join(', '),
    state: t(`educator.dateState.${o.state}`),
    when: formatRange(o.starts_at, o.ends_at),
  }
  // A course whose leader account is gone has no leader to name.
  return t(o.leaders.length ? 'admin.courseDates.overlap' : 'admin.courseDates.overlapNoLeader', words)
}

/** The time of a date (lib/dateSpan.ts). */
function formatRange(from: string, to: string): string {
  return t('educator.dateRange', spanText(from, to, locale.value))
}

onMounted(load)
</script>

<template>
  <div class="scheduling">
    <p v-if="error" class="err">{{ error }}</p>
    <p v-if="loading" class="muted">{{ $t('common.loading') }}</p>

    <!-- the admin decides the dates the course leaders request -->
    <section v-else-if="read" class="date-admin">
      <h2>{{ $t('admin.courseDates.requests') }} <span class="count">({{ groups.length }})</span></h2>
      <p v-if="!groups.length" class="muted none">{{ $t('admin.courseDates.noRequests') }}</p>
      <template v-else>
        <!-- One card per request; the dates of a series stand in one card,
             each with what it overlaps, and are decided together, or one of
             them declined on its own (2026-11-23). -->
        <article v-for="g in groups" :key="g.key" class="req">
          <div class="top">
            <span class="name">{{ g.dates[0]!.course.name }}</span>
            <span class="by">{{ requestFacts(g.dates[0]!) }}</span>
          </div>
          <div v-if="g.seriesId" class="span">
            {{ $t('educator.seriesHead', { n: g.dates.length }, g.dates.length) }}
          </div>
          <div v-for="r in g.dates" :key="r.id" :class="{ 'series-date': g.seriesId }">
            <div class="when">
              <span class="span">{{ formatRange(r.starts_at, r.ends_at) }}</span>
              <button v-if="g.seriesId" class="ghost small" :disabled="deciding" @click="declineOne(g, r)">
                {{ $t('admin.courseDates.decline') }}
              </button>
            </div>
            <p v-for="(o, i) in r.overlaps" :key="i" class="clash">{{ overlapLine(o) }}</p>
            <p v-for="(w, i) in r.replaces" :key="`replaces-${i}`" class="clash">
              {{ $t('admin.courseDates.replaces', { when: formatRange(w.starts_at, w.ends_at) }) }}
            </p>
          </div>
          <p v-if="g.dates.every((r) => !r.overlaps.length)" class="facts">{{ $t('admin.courseDates.noOverlap') }}</p>
          <div class="row">
            <button class="primary" :disabled="deciding" @click="approve(g)">
              {{ $t(g.seriesId ? 'admin.courseDates.approveSeries' : 'admin.courseDates.approve') }}
            </button>
            <input v-model="reasons[g.key]" class="reason" maxlength="500"
                   :placeholder="$t('admin.courseDates.reasonPlaceholder')" />
            <button class="danger" :disabled="deciding" @click="decline(g)">
              {{ $t(g.seriesId ? 'admin.courseDates.declineSeries' : 'admin.courseDates.decline') }}
            </button>
          </div>
        </article>
      </template>
      <template v-if="adminDates.approved.length">
        <h2>{{ $t('admin.courseDates.approved') }}</h2>
        <ul class="approved">
          <li v-for="a in adminDates.approved" :key="a.id">
            <span class="span">{{ formatRange(a.starts_at, a.ends_at) }}</span>
            <span>{{ [a.course.name, ...a.course.leaders].join(' · ') }}</span>
            <button class="ghost small" :disabled="deciding" @click="revoke(a)">{{ $t('admin.courseDates.revoke') }}</button>
          </li>
        </ul>
      </template>
    </section>
  </div>
</template>

<style scoped>
.scheduling { color: rgba(255,255,255,0.9); }
input { padding: 9px; border-radius: 8px; background: var(--surface-1); color: #fff; border: 1px solid rgba(255,255,255,0.15); }
input:focus { outline: none; border-color: #4caf50; }
.date-admin { margin: 0 0 24px; max-width: 900px; }
.date-admin h2 { font-size: 1rem; margin: 0 0 8px; }
.date-admin .req + h2, .date-admin .none + h2 { margin-top: 22px; }
.date-admin .none { font-size: 0.85rem; margin: 0; }
.count { color: rgba(255,255,255,0.4); font-weight: 400; }
.req { background: var(--surface-1); border: 1px solid rgba(255,255,255,0.1); border-radius: 10px; padding: 14px 16px; margin-bottom: 12px; }
.req .top { display: flex; gap: 12px; align-items: baseline; flex-wrap: wrap; }
.req .name { font-weight: 600; }
.req .by { font-size: 0.82rem; color: rgba(255,255,255,0.55); }
.req .span { font-size: 0.95rem; margin-top: 4px; }
.req .when { display: flex; gap: 12px; align-items: baseline; flex-wrap: wrap; }
.req .series-date { padding: 6px 0 6px 14px; border-bottom: 1px solid rgba(255,255,255,0.06); }
.req .series-date .span { margin-top: 0; font-size: 0.9rem; }
.req .series-date .when button { margin-left: auto; }
.req .facts { font-size: 0.8rem; color: rgba(255,255,255,0.5); margin: 4px 0 0; }
.clash { color: #ffcc80; font-size: 0.8rem; margin: 8px 0 0; }
.req .row { display: flex; gap: 10px; align-items: center; flex-wrap: wrap; margin-top: 10px; }
.req .reason { flex: 0 1 300px; min-width: 200px; }
.approved { list-style: none; padding: 0; margin: 8px 0 0; }
.approved li { display: flex; gap: 14px; align-items: center; flex-wrap: wrap; padding: 8px; border-bottom: 1px solid rgba(255,255,255,0.06); font-size: 0.9rem; }
.approved .span { min-width: 250px; }
.approved button { margin-left: auto; }
.danger { background: transparent; color: #ff6b6b; border: 1px solid rgba(255,107,107,0.5); border-radius: 8px; padding: 9px 16px; cursor: pointer; }
.danger:disabled, .ghost:disabled { opacity: 0.4; cursor: not-allowed; }
.ghost.small { padding: 4px 10px; font-size: 0.8rem; }
.primary { background: #4caf50; color: #fff; border: none; border-radius: 8px; padding: 9px 16px; cursor: pointer; }
.primary:disabled { opacity: 0.4; cursor: not-allowed; }
.ghost { color: #fff; border: 1px solid rgba(255,255,255,0.2); border-radius: 8px; padding: 7px 14px; text-decoration: none; background: transparent; cursor: pointer; }
.err { color: #ff6b6b; font-size: 0.85rem; }
.muted { color: rgba(255,255,255,0.4); }
</style>
