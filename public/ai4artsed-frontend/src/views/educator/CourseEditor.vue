<!--
  Manage a single course (P1). Route: /educator/courses/:id  (requiresRole: 'educator')

  Sections: settings (name/safety/privacy), the PLACES, the palette, and a
  two-step cascade Delete-course flow (deletion-impact preview +
  confirmation).

  Places (2026-09-23): a course has numbered places, one per device, and each
  place has a code of five characters. Since 2026-11-22 every code stands in
  the row of its place, and the buttons under the list copy all of them,
  print them as slips, or show them full screen for a projector
  (components/PlaceCodesBoard.vue). Since 2026-11-14 every code of the course
  can be replaced at once, and each place keeps what it saved. A code enters its course during a date
  the admin approved (2026-11-21): the leader requests a date here, sees the
  times of the other courses' dates without their names, and ends a running
  date at once. The platform keeps no name for a place: which person uses
  which device is the institution's own record. Since 2026-11-23 the leader
  requests recurring dates at once (start date, end date, start time, end
  time, days of the week; the browser counts them in its own time zone), and
  every date carries an autostart, on by default: an approved date without it
  opens the course once the leader clicks "Open access" in its row. Since
  2026-12-02 (UCD-615 Stage 3) "End access" closes a running date and keeps
  its time, and "Open access" opens it again within it; beside the course's
  state the same pair opens or closes the course with one click, and for an
  admin opens a course without a date in its time with a date of two hours.

  Since 2026-08-15 also the PALETTE (P3): the opt-in list of perspectives this
  course shows its members. It narrows what the perspective chooser offers, and
  only for the GIVEN perspectives — a course-owned kept perspective is curated
  here but not yet offered in the chooser (that turns on whether participants may
  read and change their leader's wording, which is not decided). A palette with
  no given perspective in it therefore narrows nothing. Black background.
-->
<script setup lang="ts">
import { ref, onMounted, computed, watch } from 'vue'
import {
  coursesApi,
  type BusyDate,
  type Course,
  type CourseDate,
  type CourseDates,
  type CoursePlace,
  type DeletionImpact,
  type IssuedPlace,
  type PaletteItem,
  type PresetStyle,
} from '../../services/labApi'
import { useKeptPerspectivesStore } from '../../stores/keptPerspectives'
import { useI18n } from 'vue-i18n'
import SurfaceConfirm from '../../components/SurfaceConfirm.vue'
import OverlayFrame, { enterScreen } from '../../components/OverlayFrame.vue'
import { signInAddress } from '../../lib/placeCodesBoard'
import PlaceCodesBoard from '../../components/PlaceCodesBoard.vue'
import StatusBadge from '../../components/StatusBadge.vue'
import ChipSelect, { type ChipOption } from '../../components/ChipSelect.vue'
import { momentText, spanText, zoneText } from '../../lib/dateSpan'
import { useLeaderLayerStore } from '../../stores/leaderLayer'
import { useLabAuthStore } from '../../stores/labAuth'

// A layer over the page since 2026-11-22 (App.vue): the course comes from the
// layer, and the way back is the course overview in the same layer.
const props = defineProps<{ courseId: number }>()
const courseId = props.courseId
const leaderLayer = useLeaderLayerStore()
const auth = useLabAuthStore()

const course = ref<Course | null>(null)
const loading = ref(false)
const error = ref<string | null>(null)
const { t, locale } = useI18n()

// places
const deviceCount = ref<number | ''>(1)
const placesBusy = ref(false)
const copied = ref(false)
/** The number of the place whose code waits for the leader's yes before it
 *  is replaced. */
const replacing = ref<number | null>(null)
/** Every code of the course waits for the leader's yes before it is
 *  replaced. */
const replacingAll = ref(false)
/** Every code of the course, full screen for a projector. */
const showBoard = ref(false)

const places = computed<CoursePlace[]>(() => course.value?.places ?? [])
/** The numbers of the places whose code the page could not read anew: a
 *  replacement went out without an answer, so the place may have a new code,
 *  and the course has not been read since. Their rows show no code until it
 *  is. */
const unread = ref<Set<number>>(new Set())
/** The places whose code the page can show, in the order of their numbers:
 *  what "Copy", "Print" and "Fullscreen" take. */
const coded = computed<IssuedPlace[]>(() =>
  places.value.flatMap((p) =>
    p.code && !unread.value.has(p.number) ? [{ number: p.number, code: p.code }] : []),
)
const deviceCountValid = computed(() => {
  const n = deviceCount.value
  return typeof n === 'number' && Number.isInteger(n) && n >= 1 && n <= 100
})

// palette (P3)
const kept = useKeptPerspectivesStore()
const palette = ref<PaletteItem[]>([])
const presetStyles = ref<PresetStyle[]>([])
const paletteBusy = ref(false)
const addPreset = ref('')
const addKept = ref('')

/** The presets this course does not carry yet, by display name. */
const addablePresets = computed(() =>
  presetStyles.value
    .filter((s) => !s.in_palette)
    .sort((a, b) => presetLabel(a).localeCompare(presetLabel(b))),
)

/** What the leader keeps and has published — only a published perspective can
 *  be shown to a course, because the course reads it, not its author. */
const addableKept = computed(() =>
  kept.items.filter(
    (p) => p.is_published && !palette.value.some((i) => i.prompt_id === p.id),
  ),
)

function presetLabel(s: PresetStyle): string {
  return s.display_name?.en || s.display_name?.de || s.name
}

function itemLabel(i: PaletteItem): string {
  if (i.label) return i.label
  if (i.source_type === 'preset') {
    const s = presetStyles.value.find((x) => x.name === i.preset_name)
    return s ? presetLabel(s) : (i.preset_name ?? '')
  }
  return kept.byId(i.prompt_id ?? 0)?.name ?? i.style_key
}

// delete flow
const showDeleteModal = ref(false)
const deletionImpact = ref<DeletionImpact | null>(null)
const deleteConfirmText = ref('')
const busy = ref(false)

// dates (2026-11-21)
const dates = ref<CourseDate[]>([])
const takenDates = ref<BusyDate[]>([])
const dateStart = ref('')               // datetime-local, this browser's time zone
const dateEnd = ref('')
/** How many more dates the course takes ahead, as the server counts them. */
const datesRoom = ref(0)
/** One date, or recurring dates (2026-11-23). */
const dateKind = ref<'single' | 'series'>('single')
const seriesFirstDay = ref('')          // date inputs, this browser's time zone
const seriesLastDay = ref('')
const seriesStartTime = ref('')         // time inputs
const seriesEndTime = ref('')
/** The days of the week, as Date.getDay() numbers in strings. */
const seriesWeekdays = ref<string[]>([])
/** Whether the requested dates open the course at their start by themselves. */
const dateAutostart = ref(true)
/** The series whose dates wait for the leader's yes before they are withdrawn. */
const withdrawingSeries = ref<string | null>(null)

onMounted(async () => {
  await load()
  await loadDates()
  await loadPalette()
})

// ---- palette ---------------------------------------------------------------
async function loadPalette() {
  try {
    const [p, s] = await Promise.all([
      coursesApi.palette(courseId),
      coursesApi.availablePresets(courseId),
    ])
    palette.value = p.data.palette
    presetStyles.value = s.data.presets
    await kept.load()
  } catch (e: any) {
    error.value = e?.response?.data?.error ?? t('educator.paletteFailed')
  }
}

async function addToPalette(body: Parameters<typeof coursesApi.addPaletteItem>[1]) {
  paletteBusy.value = true
  error.value = null
  try {
    const { data } = await coursesApi.addPaletteItem(courseId, body)
    palette.value.push(data.item)
    const s = presetStyles.value.find((x) => x.name === data.item.preset_name)
    if (s) s.in_palette = true
  } catch (e: any) {
    error.value = e?.response?.data?.error ?? t('educator.paletteFailed')
  } finally {
    paletteBusy.value = false
  }
}

async function addPresetToPalette() {
  if (!addPreset.value) return
  await addToPalette({ source_type: 'preset', preset_name: addPreset.value })
  addPreset.value = ''
}

async function addKeptToPalette() {
  if (!addKept.value) return
  await addToPalette({ source_type: 'custom', prompt_id: Number(addKept.value) })
  addKept.value = ''
}

async function togglePaletteItem(i: PaletteItem) {
  error.value = null
  try {
    const { data } = await coursesApi.updatePaletteItem(courseId, i.id, { enabled: !i.enabled })
    Object.assign(i, data.item)
  } catch (e: any) {
    error.value = e?.response?.data?.error ?? t('educator.paletteFailed')
    await loadPalette()
  }
}

/** Move one entry by one place. Both rows are written, so the order the course
 *  reads is the order shown here. */
async function movePaletteItem(i: PaletteItem, delta: number) {
  const idx = palette.value.indexOf(i)
  const other = palette.value[idx + delta]
  if (!other) return
  paletteBusy.value = true
  error.value = null
  try {
    const a = i.position
    const b = other.position
    await coursesApi.updatePaletteItem(courseId, i.id, { position: b })
    await coursesApi.updatePaletteItem(courseId, other.id, { position: a })
    i.position = b
    other.position = a
    palette.value.sort((x, y) => x.position - y.position)
  } catch (e: any) {
    // The two writes are not one operation. If the second fails, both rows can
    // hold the same position and the order here would no longer be the order
    // the course reads — so the list is read back rather than guessed at.
    error.value = e?.response?.data?.error ?? t('educator.paletteFailed')
    await loadPalette()
  } finally {
    paletteBusy.value = false
  }
}

async function removePaletteItem(i: PaletteItem) {
  error.value = null
  try {
    await coursesApi.removePaletteItem(courseId, i.id)
    palette.value = palette.value.filter((x) => x.id !== i.id)
    const s = presetStyles.value.find((x) => x.name === i.preset_name)
    if (s) s.in_palette = false
  } catch (e: any) {
    error.value = e?.response?.data?.error ?? t('educator.paletteFailed')
    await loadPalette()
  }
}

async function load() {
  loading.value = true
  error.value = null
  try {
    const { data } = await coursesApi.get(courseId)
    course.value = {
      ...data.course,
      together_profile: data.course.together_profile ?? 'workshop',
    }
    unread.value = new Set()
  } catch (e: any) {
    error.value = e?.response?.data?.error ?? 'Failed to load course'
  } finally {
    loading.value = false
  }
}

// ---- settings --------------------------------------------------------------
async function saveSettings() {
  if (!course.value) return
  try {
    const { data } = await coursesApi.update(courseId, {
      title: course.value.name,
      safety_level: course.value.safety_level,
      together_profile: course.value.together_profile ?? 'workshop',
      educator_can_view_participant_works: course.value.educator_can_view_participant_works,
    })
    course.value = {
      ...course.value,
      ...data.course,
      together_profile: data.course.together_profile ?? course.value.together_profile ?? 'workshop',
    }
    if (auth.activeCourseId === courseId && typeof auth.fetchMe === 'function') {
      void auth.fetchMe()
    }
  } catch (e: any) {
    error.value = e?.response?.data?.error ?? 'Failed to save settings'
  }
}

// ---- places ----------------------------------------------------------------
/** A moment in the reader's language: day, month, (year,) hour and minute. */
function formatMoment(iso: string, withYear = true): string {
  return new Date(iso).toLocaleString(locale.value, {
    day: '2-digit',
    month: '2-digit',
    ...(withYear ? { year: 'numeric' as const } : {}),
    hour: '2-digit',
    minute: '2-digit',
  })
}

/** The time of a date (lib/dateSpan.ts). */
function formatRange(from: string, to: string): string {
  return t('educator.dateRange', spanText(from, to, locale.value))
}

/** Whether the server itself answered a failed request, with its own line.
 *  Without that answer a request that gives codes may have given them all
 *  the same: what is lost is the answer, which carried the new codes. */
function serverAnswered(e: unknown): boolean {
  return typeof (e as { response?: { data?: { error?: unknown } } } | null)?.response?.data?.error === 'string'
}

/** A failed place request in words: the server's own line, the status it
 *  answered with, or that the server gave no answer. */
function placesError(e: any): string {
  const said = e?.response?.data?.error
  if (said) return said
  const status = e?.response?.status
  return status ? t('educator.placesStatus', { status }) : t('educator.placesNoAnswer')
}

// ---- dates -----------------------------------------------------------------
/** Take what a date route answered: the course's dates, the other courses'
 *  times, and the course as the panel reads it (its places stay). */
function applyDates(data: CourseDates) {
  dates.value = data.dates
  takenDates.value = data.busy
  datesRoom.value = data.room
  if (course.value) course.value = { ...course.value, ...data.course }
}

/** One line of the list of dates: a date, or the head of a series whose
 *  dates follow it (2026-11-23). */
type DateLine =
  | { kind: 'date'; date: CourseDate; inSeries: boolean }
  | { kind: 'series'; id: string; dates: CourseDate[] }

/** The course's dates in the order of their beginning; the dates of a series
 *  stand together under its head, where its first date stands. */
const dateLines = computed<DateLine[]>(() => {
  const groups = new Map<string, CourseDate[]>()
  const order: (CourseDate | string)[] = []
  for (const d of dates.value) {
    if (!d.series_id) {
      order.push(d)
      continue
    }
    const group = groups.get(d.series_id)
    if (group) group.push(d)
    else {
      groups.set(d.series_id, [d])
      order.push(d.series_id)
    }
  }
  return order.flatMap<DateLine>((item) => {
    if (typeof item !== 'string') return [{ kind: 'date', date: item, inSeries: false }]
    const group = groups.get(item) ?? []
    return [
      { kind: 'series', id: item, dates: group },
      ...group.map((d) => ({ kind: 'date' as const, date: d, inSeries: true })),
    ]
  })
})

/** Whether a date's autostart can still be switched: it waits or is
 *  approved, and has not begun. */
function switchable(d: CourseDate): boolean {
  return (d.state === 'requested' || d.state === 'approved') && !begun(d)
}

/** Whether the leader can still take a date back: a request, or an approved
 *  date that has not begun. */
function withdrawable(d: CourseDate): boolean {
  return d.state === 'requested' || (d.state === 'approved' && !begun(d))
}

/** A series' autostart, as its dates that can still switch carry it. */
function seriesAutostart(group: CourseDate[]): boolean {
  return group.filter(switchable).every((d) => d.autostart)
}

async function loadDates() {
  try {
    applyDates((await coursesApi.dates(courseId)).data)
  } catch (e: any) {
    error.value = placesError(e)
  }
}

/** The state of a date as the tone of its chip. */
function dateTone(d: CourseDate): 'available' | 'caution' | 'unavailable' {
  if (d.state === 'approved') return 'available'
  if (d.state === 'requested') return 'caution'
  return 'unavailable'
}

/** A taken date as its line: its time and state. Whose it is stands in the
 *  settings, tab "Scheduling", not here, also for the admin (2026-11-22). */
function takenLine(b: BusyDate): string {
  return `${formatRange(b.starts_at, b.ends_at)} · ${t(`educator.dateState.${b.state}`)}`
}

/** Whether a date has begun; an approved date that has not can be cancelled. */
function begun(d: CourseDate): boolean {
  return new Date(d.starts_at).getTime() <= Date.now()
}

/** The times in the form, or null while they are not a span. */
const formSpan = computed<{ start: number; end: number } | null>(() => {
  if (!dateStart.value || !dateEnd.value) return null
  const start = new Date(dateStart.value).getTime()
  const end = new Date(dateEnd.value).getTime()
  if (Number.isNaN(start) || Number.isNaN(end) || end <= start) return null
  return { start, end }
})

/** The days of the week as fields, Monday first, named in the page's
 *  language. */
const weekdayOptions = computed<ChipOption[]>(() => {
  const name = new Intl.DateTimeFormat(locale.value, { weekday: 'short' })
  // 2026-11-23 was a Monday; the six days after it follow.
  return [0, 1, 2, 3, 4, 5, 6].map((i) => {
    const day = new Date(2026, 10, 23 + i)
    return { value: String(day.getDay()), label: name.format(day) }
  })
})

const dateKindOptions = computed<ChipOption[]>(() => [
  { value: 'single', label: t('educator.dateKind.single') },
  { value: 'series', label: t('educator.dateKind.series') },
])

/** A date input's day as a local Date at midnight, or null. */
function localDay(value: string): Date | null {
  const [y, m, d] = value.split('-').map(Number)
  if (!y || !m || !d) return null
  return new Date(y, m - 1, d)
}

/** A time input's hours and minutes, or null. */
function localTime(value: string): [number, number] | null {
  const [h, min] = value.split(':').map(Number)
  if (h === undefined || min === undefined || Number.isNaN(h) || Number.isNaN(min)) return null
  return [h, min]
}

// The first day of a series names its weekday, as long as the leader has
// picked none or only the one the first day named before.
watch(seriesFirstDay, (day, before) => {
  const now = localDay(day)
  if (!now) return
  const prior = before ? localDay(before) : null
  const picked = seriesWeekdays.value
  if (!picked.length || (prior && picked.length === 1 && picked[0] === String(prior.getDay()))) {
    seriesWeekdays.value = [String(now.getDay())]
  }
})

/** The dates of the series in the form, counted in this browser's time zone
 *  from the start date to the end date, on the days of the week chosen, from
 *  the start time to the end time. A date that has ended is left out, as the
 *  server would refuse it. Counted up to one past what the course takes, so
 *  that an end date years ahead costs no more than that. */
const series = computed<{ spans: { start: number; end: number }[]; problem: string | null } | null>(() => {
  const first = localDay(seriesFirstDay.value)
  const last = localDay(seriesLastDay.value)
  const from = localTime(seriesStartTime.value)
  const to = localTime(seriesEndTime.value)
  if (!first || !last || !from || !to || !seriesWeekdays.value.length) return null
  if (last < first) return { spans: [], problem: t('educator.seriesEndDateBeforeStart') }
  if (to[0] * 60 + to[1] <= from[0] * 60 + from[1]) {
    return { spans: [], problem: t('educator.seriesEndTimeBeforeStart') }
  }
  const days = new Set(seriesWeekdays.value)
  const now = Date.now()
  const spans: { start: number; end: number }[] = []
  for (const day = new Date(first); day <= last && spans.length <= datesRoom.value; day.setDate(day.getDate() + 1)) {
    if (!days.has(String(day.getDay()))) continue
    const y = day.getFullYear(), m = day.getMonth(), d = day.getDate()
    const start = new Date(y, m, d, from[0], from[1]).getTime()
    const end = new Date(y, m, d, to[0], to[1]).getTime()
    if (end > now) spans.push({ start, end })
  }
  if (spans.length > datesRoom.value) {
    return { spans: [], problem: t('educator.seriesTooMany', { n: datesRoom.value }, datesRoom.value) }
  }
  if (!spans.length) return { spans: [], problem: t('educator.seriesNone') }
  return { spans, problem: null }
})

/** The series in the form as a line: how many dates, the first and the last. */
const seriesPreview = computed(() => {
  const spans = series.value?.spans ?? []
  if (!spans.length) return ''
  const when = (s: { start: number; end: number }) =>
    formatRange(new Date(s.start).toISOString(), new Date(s.end).toISOString())
  return t('educator.seriesPreview',
    { n: spans.length, first: when(spans[0]!), last: when(spans[spans.length - 1]!) }, spans.length)
})

/** The times the form asks for: the one date, or the dates of the series. */
const asked = computed<{ start: number; end: number }[]>(() => {
  if (dateKind.value === 'series') return series.value?.spans ?? []
  return formSpan.value ? [formSpan.value] : []
})

/** The taken dates the times in the form overlap, each as its sentence. A
 *  single date names the overlap by its times; a series, which runs over
 *  several days, by its dates and times. */
const clashes = computed<string[]>(() => {
  const many = dateKind.value === 'series'
  const lines: string[] = []
  for (const span of asked.value) {
    for (const b of takenDates.value) {
      const from = Math.max(span.start, new Date(b.starts_at).getTime())
      const to = Math.min(span.end, new Date(b.ends_at).getTime())
      if (from >= to) continue
      const words = spanText(new Date(from).toISOString(), new Date(to).toISOString(), locale.value, !many)
      lines.push(t(`educator.${many ? 'seriesClash' : 'dateClash'}.${b.state}`, words))
    }
  }
  return lines
})

/** The approved dates of this course the times in the form overlap: the
 *  approval of the new date replaces them (devserver lab/course_dates.py, `replace_overlapped`). */
const replaced = computed<string[]>(() => {
  const spans = asked.value
  if (!spans.length) return []
  const key = dateKind.value === 'series' ? 'educator.seriesReplaces' : 'educator.dateReplaces'
  return dates.value
    .filter((d) => d.state === 'approved' && spans.some((span) =>
      new Date(d.starts_at).getTime() < span.end && span.start < new Date(d.ends_at).getTime()))
    .map((d) => t(key, { when: formatRange(d.starts_at, d.ends_at) }))
})

/** The time zone the form's times are read in: the browser's, at the start
 *  entered, else now (2026-11-22). The admin may read the same date in another. */
const formZone = computed(() => {
  const first = asked.value[0]
  const start = first ? new Date(first.start) : dateStart.value ? new Date(dateStart.value) : new Date()
  return zoneText(Number.isNaN(start.getTime()) ? new Date().toISOString() : start.toISOString(), locale.value)
})

async function requestDate() {
  if (!course.value || !dateStart.value || !dateEnd.value) return
  const start = new Date(dateStart.value)
  const end = new Date(dateEnd.value)
  if (Number.isNaN(start.getTime()) || Number.isNaN(end.getTime())) return
  if (end.getTime() <= start.getTime()) {
    error.value = t('educator.dateEndBeforeStart')
    return
  }
  if (end.getTime() <= Date.now()) {
    error.value = t('educator.dateEndPast')
    return
  }
  placesBusy.value = true
  error.value = null
  try {
    const { data } = await coursesApi.requestDate(
      courseId, start.toISOString(), end.toISOString(), dateAutostart.value)
    applyDates(data)
    dateStart.value = ''
    dateEnd.value = ''
  } catch (e: any) {
    error.value = placesError(e)
  } finally {
    placesBusy.value = false
  }
}

/** Request the dates of the series in the form, as one request. */
async function requestSeries() {
  const spans = series.value?.spans ?? []
  if (!course.value || !spans.length) return
  placesBusy.value = true
  error.value = null
  try {
    const { data } = await coursesApi.requestSeries(
      courseId,
      spans.map((s) => ({ starts_at: new Date(s.start).toISOString(), ends_at: new Date(s.end).toISOString() })),
      dateAutostart.value,
    )
    applyDates(data)
    seriesFirstDay.value = ''
    seriesLastDay.value = ''
    seriesStartTime.value = ''
    seriesEndTime.value = ''
    seriesWeekdays.value = []
  } catch (e: any) {
    error.value = placesError(e)
    await loadDates()
  } finally {
    placesBusy.value = false
  }
}

/** Run a date route and take its answer; on a refusal, its line and the
 *  dates as they stand now. */
async function changeDates(call: () => Promise<{ data: CourseDates }>) {
  placesBusy.value = true
  error.value = null
  try {
    applyDates((await call()).data)
  } catch (e: any) {
    error.value = placesError(e)
    await loadDates()
  } finally {
    placesBusy.value = false
  }
}

/** Open the course now for an approved date in its time that waits for its
 *  leader: one without autostart, or one closed during its time. */
function openAccess(d: CourseDate) {
  return changeDates(() => coursesApi.startDate(courseId, d.id))
}

/** "Open access" beside the course's state (UCD-615 Stage 3): offered where
 *  the course is closed and an approved date in its time waits, and to an
 *  admin wherever the course is closed, who opens it with a date of two
 *  hours from now where none is in its time. */
const canOpenNow = computed(() => {
  const c = course.value
  if (!c || c.access_open || c.archived) return false
  return auth.isAdmin || dates.value.some((d) => d.startable)
})

/** Open the course with one click (POST /api/courses/<id>/access). */
function openAccessNow() {
  return changeDates(() => coursesApi.openAccess(courseId))
}

/** Switch the autostart of a date, or of the dates of a series that have not
 *  begun. */
function setAutostart(target: CourseDate | string, on: boolean) {
  return changeDates(() => typeof target === 'string'
    ? coursesApi.setSeriesAutostart(courseId, target, on)
    : coursesApi.setDateAutostart(courseId, target.id, on))
}

/** Withdraw the dates of a series the leader can still take back, after the
 *  leader's yes. */
async function withdrawSeriesConfirmed() {
  const id = withdrawingSeries.value
  if (!id) return
  await changeDates(() => coursesApi.withdrawSeries(courseId, id))
  withdrawingSeries.value = null
}

/** How many dates of a series a withdrawal takes back. */
const withdrawingCount = computed(() =>
  dates.value.filter((d) => d.series_id === withdrawingSeries.value && withdrawable(d)).length)

/** Withdraw a request, or cancel an approved date that has not begun. */
function withdrawDate(d: CourseDate) {
  return changeDates(() => coursesApi.withdrawDate(courseId, d.id))
}

/** End every running date of the course now, without the admin. */
async function endAccess() {
  if (!course.value) return
  placesBusy.value = true
  error.value = null
  try {
    applyDates((await coursesApi.closeAccess(courseId)).data)
  } catch (e: any) {
    error.value = placesError(e)
  } finally {
    placesBusy.value = false
  }
}

async function makeCodes() {
  if (!deviceCountValid.value) return
  placesBusy.value = true
  error.value = null
  try {
    await coursesApi.addPlaces(courseId, deviceCount.value as number)
    copied.value = false
    await load()
  } catch (e: any) {
    error.value = placesError(e)
  } finally {
    placesBusy.value = false
  }
}

/** A new code for one place. The old one stops entering the course, and a
 *  device still signed in with it is signed out at its next request. */
async function issueCode(p: CoursePlace) {
  placesBusy.value = true
  error.value = null
  try {
    const { data } = await coursesApi.replacePlaceCode(courseId, p.number)
    p.code = data.place.code
    p.has_code = data.place.has_code
    p.code_issued_at = data.place.code_issued_at
    copied.value = false
  } catch (e) {
    const cause = placesError(e)
    if (!serverAnswered(e)) {
      // The place may have its new code: its row shows none until the page
      // has read the places anew.
      unread.value = new Set([...unread.value, p.number])
      await load()
    }
    error.value = cause
  } finally {
    placesBusy.value = false
  }
}

/** A place that has a code asks first: its new code signs out a device that
 *  entered with the old one. A place without a code gets its first at once.
 *  Behind the open delete dialog the list does nothing: a key still reaches
 *  its buttons there. */
function askIssueCode(p: CoursePlace) {
  if (showDeleteModal.value) return
  replacingAll.value = false
  if (p.has_code) replacing.value = p.number
  else issueCode(p)
}

/** The place is looked up anew: a reload of the course since the question
 *  holds other objects. */
async function replaceConfirmed() {
  const p = places.value.find((q) => q.number === replacing.value)
  replacing.value = null
  if (p) await issueCode(p)
}

/** Every place a new code at once (2026-11-14). A device that entered with
 *  an old code is signed out; each place keeps what it saved. */
function askReplaceAll() {
  if (showDeleteModal.value) return
  replacing.value = null
  replacingAll.value = true
}

async function replaceAllConfirmed() {
  replacingAll.value = false
  placesBusy.value = true
  error.value = null
  try {
    const { data } = await coursesApi.replaceAllCodes(courseId)
    // The rows take the new codes from the answer, so none shows an old code
    // should the course not be read again.
    const issued = new Map(data.places.map((q) => [q.number, q]))
    for (const p of places.value) {
      const q = issued.get(p.number)
      if (q) Object.assign(p, q)
    }
    copied.value = false
    await load()
  } catch (e) {
    const cause = placesError(e)
    if (!serverAnswered(e)) {
      // The codes may have been replaced all the same: no row shows a code
      // until the page has read the places anew.
      unread.value = new Set(places.value.map((p) => p.number))
      await load()
    }
    error.value = cause
  } finally {
    placesBusy.value = false
  }
}

/** The browser's fullscreen mode is asked for in this click: a browser grants
 *  it only from a gesture at the device (components/OverlayFrame.vue). */
function openBoard() {
  if (!coded.value.length) return
  enterScreen()
  showBoard.value = true
}

async function copyCodes() {
  if (!coded.value.length) return
  error.value = null
  const text = coded.value
    .map((p) => `${t('educator.placeLabel', { n: p.number })}: ${p.code}`)
    .join('\n')
  // A browser offers its clipboard in a secure context alone: HTTPS, or the
  // machine itself. An installation in a school network may be plain HTTP.
  if (!window.isSecureContext) {
    error.value = t('educator.clipboardHttpsOnly', coded.value.length)
    return
  }
  try {
    await navigator.clipboard.writeText(text)
    copied.value = true
    setTimeout(() => (copied.value = false), 2000)
  } catch {
    error.value = t('educator.copyFailed', coded.value.length)
  }
}

function esc(s: string): string {
  const map: Record<string, string> = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }
  return s.replace(/[&<>"']/g, (c) => map[c] ?? c)
}

const SLIP_CSS = [
  '@page { margin: 10mm; }',
  'body { margin: 0; font-family: system-ui, -apple-system, "Segoe UI", sans-serif; color: #000; }',
  '.sheet { display: grid; grid-template-columns: repeat(3, 1fr); }',
  '.slip { border: 1px dashed #888; padding: 8mm 4mm; text-align: center; break-inside: avoid; }',
  '.head { font-size: 10pt; }',
  '.code { font: 600 20pt ui-monospace, Menlo, Consolas, monospace; letter-spacing: 0.15em; margin: 3mm 0; }',
  '.where { font-size: 9pt; }',
].join('\n')

/** One slip per place, to cut out: course and place, the code, and where it
 *  is entered. The browser's print dialog does the rest. */
function printSlips() {
  if (!course.value || !coded.value.length) return
  error.value = null
  const w = window.open('', '_blank')
  if (!w) {
    error.value = t('educator.printBlocked')
    return
  }
  const name = esc(course.value.name)
  const where = esc(t('educator.slipSignIn', { address: signInAddress() }))
  const slips = coded.value
    .map((p) =>
      `<div class="slip"><div class="head">${name} · ${esc(t('educator.placeLabel', { n: p.number }))}</div>` +
      `<div class="code">${esc(p.code)}</div><div class="where">${where}</div></div>`)
    .join('')
  w.document.write(
    `<!doctype html><html lang="${esc(locale.value)}"><head><meta charset="utf-8"><title>${name}</title>` +
    `<style>${SLIP_CSS}</style></head>` +
    `<body onload="setTimeout(() => { window.print(); window.close() }, 150)"><div class="sheet">${slips}</div></body></html>`,
  )
  w.document.close()
}

// ---- delete course ---------------------------------------------------------
async function openDeleteModal() {
  replacing.value = null
  replacingAll.value = false
  busy.value = true
  try {
    deletionImpact.value = (await coursesApi.deletionImpact(courseId)).data.impact
    deleteConfirmText.value = ''
    replacing.value = null          // a row opened while the impact was read
    replacingAll.value = false
    showDeleteModal.value = true
  } finally {
    busy.value = false
  }
}

const deleteAcknowledged = computed(
  () => !!course.value && deleteConfirmText.value.trim() === course.value.name.trim(),
)

async function confirmDelete() {
  if (!deleteAcknowledged.value) return
  busy.value = true
  try {
    await coursesApi.remove(courseId, true)
    showDeleteModal.value = false
    leaderLayer.open({ name: 'dashboard' })
  } catch (e: any) {
    error.value = e?.response?.data?.error ?? 'Failed to delete course'
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <div class="course" v-if="course">
    <header>
      <div>
        <button type="button" class="back" @click="leaderLayer.open({ name: 'dashboard' })">&larr; {{ $t('common.back') }}</button>
        <h1>{{ course.name }}</h1>
      </div>
    </header>

    <p v-if="error" class="err">{{ error }}</p>

    <!-- settings -->
    <section class="block">
      <h2>{{ $t('educator.settings') }}</h2>
      <label>{{ $t('educator.promptName') }}</label>
      <input v-model="course.name" @blur="saveSettings" />
      <label>{{ $t('educator.safety') }}</label>
      <select v-model="course.safety_level" @change="saveSettings">
        <option value="kids">kids</option>
        <option value="youth">youth</option>
        <option value="installation">{{ $t('educator.safetyInstallation') }}</option>
      </select>
      <label>{{ $t('educator.togetherProfile') }}</label>
      <select v-model="course.together_profile" data-test="together-profile-select" @change="saveSettings">
        <option value="workshop">{{ $t('educator.togetherProfileOptions.workshop') }}</option>
        <option value="inquiry">{{ $t('educator.togetherProfileOptions.inquiry') }}</option>
        <option value="inquiry_switchable">{{ $t('educator.togetherProfileOptions.inquiry_switchable') }}</option>
      </select>
      <p class="help" data-test="together-profile-help">{{ $t(`educator.togetherProfileHelp.${course.together_profile || 'workshop'}`) }}</p>
      <label class="check">
        <input type="checkbox" v-model="course.educator_can_view_participant_works" @change="saveSettings" />
        {{ $t('educator.canViewWorks') }}
      </label>
    </section>

    <!-- places: one per device, each entered with its code -->
    <section class="block places">
      <h2>{{ $t('educator.places') }} <span class="count">({{ places.length }})</span></h2>
      <p class="status">
        <span v-if="course.access_open && course.open_until" class="access-on">
          {{ $t('educator.accessOpenUntil', { until: momentText(course.open_until, locale) }) }}
        </span>
        <span v-else class="access-off">{{ $t('educator.accessClosed') }}</span>
        <button v-if="course.access_open" class="danger small" :disabled="placesBusy" @click="endAccess">
          {{ $t('educator.closeAccess') }}
        </button>
        <button v-else-if="canOpenNow" class="primary small" :disabled="placesBusy" @click="openAccessNow">
          {{ $t('educator.openAccess') }}
        </button>
      </p>

      <!-- dates: requested here, approved by the admin -->
      <h3 class="sub">{{ $t('educator.dates') }}</h3>
      <p v-if="course.archived" class="help">{{ $t('educator.datesArchived') }}</p>
      <!-- The dates of a series stand under its head, which switches their
           autostart and withdraws them together (2026-11-23). -->
      <ul class="roster date-rows" v-if="dates.length">
        <template v-for="line in dateLines" :key="line.kind === 'series' ? `series-${line.id}` : line.date.id">
          <li v-if="line.kind === 'series'" class="series-head">
            <span class="date-when">{{ $t('educator.seriesHead', { n: line.dates.length }, line.dates.length) }}</span>
            <label v-if="line.dates.some(switchable)" class="check">
              <input
                type="checkbox"
                :checked="seriesAutostart(line.dates)"
                :disabled="placesBusy"
                @change="setAutostart(line.id, ($event.target as HTMLInputElement).checked)"
              />
              {{ $t('educator.autostart') }}
            </label>
            <button v-if="line.dates.some(withdrawable)" class="ghost small" :disabled="placesBusy" @click="withdrawingSeries = line.id">
              {{ $t('educator.withdrawSeries') }}
            </button>
          </li>
          <li v-else :class="{ 'in-series': line.inSeries }">
            <span class="date-when">{{ formatRange(line.date.starts_at, line.date.ends_at) }}</span>
            <StatusBadge :tone="dateTone(line.date)" flat>{{ $t(`educator.dateState.${line.date.state}`) }}</StatusBadge>
            <span v-if="line.date.state === 'declined' && line.date.reason" class="why">
              {{ $t('educator.dateReason', { reason: line.date.reason }) }}
            </span>
            <label v-if="!line.inSeries && switchable(line.date)" class="check">
              <input
                type="checkbox"
                :checked="line.date.autostart"
                :disabled="placesBusy"
                @change="setAutostart(line.date, ($event.target as HTMLInputElement).checked)"
              />
              {{ $t('educator.autostart') }}
            </label>
            <button v-if="line.date.running" class="danger small" :disabled="placesBusy" @click="endAccess">
              {{ $t('educator.closeAccess') }}
            </button>
            <button v-else-if="line.date.startable" class="primary small" :disabled="placesBusy" @click="openAccess(line.date)">
              {{ $t('educator.openAccess') }}
            </button>
            <button v-else-if="line.date.state === 'approved' && !begun(line.date)" class="ghost small" :disabled="placesBusy" @click="withdrawDate(line.date)">
              {{ $t('educator.cancelDate') }}
            </button>
            <button v-else-if="line.date.state === 'requested'" class="ghost small" :disabled="placesBusy" @click="withdrawDate(line.date)">
              {{ $t('educator.withdrawDate') }}
            </button>
          </li>
        </template>
      </ul>
      <div v-if="!course.archived" class="date-form">
        <ChipSelect
          :model-value="dateKind"
          :options="dateKindOptions"
          :columns="2"
          :disabled="placesBusy"
          @update:model-value="dateKind = $event as 'single' | 'series'"
        />
        <div v-if="dateKind === 'single'" class="row">
          <label class="inline" for="date-start">{{ $t('educator.dateStart') }}</label>
          <input id="date-start" v-model="dateStart" type="datetime-local" class="when" />
          <label class="inline" for="date-end">{{ $t('educator.dateEnd') }}</label>
          <input id="date-end" v-model="dateEnd" type="datetime-local" class="when" />
          <span class="zone">{{ formZone }}</span>
        </div>
        <template v-else>
          <div class="row">
            <label class="inline" for="series-first">{{ $t('educator.seriesStartDate') }}</label>
            <input id="series-first" v-model="seriesFirstDay" type="date" class="when" />
            <label class="inline" for="series-last">{{ $t('educator.seriesEndDate') }}</label>
            <input id="series-last" v-model="seriesLastDay" type="date" class="when" :min="seriesFirstDay || undefined" />
          </div>
          <div class="row">
            <label class="inline" for="series-from">{{ $t('educator.seriesStartTime') }}</label>
            <input id="series-from" v-model="seriesStartTime" type="time" class="when" />
            <label class="inline" for="series-to">{{ $t('educator.seriesEndTime') }}</label>
            <input id="series-to" v-model="seriesEndTime" type="time" class="when" />
            <span class="zone">{{ formZone }}</span>
          </div>
          <div class="pick">{{ $t('educator.seriesWeekdays') }}</div>
          <ChipSelect
            multiple
            :model-value="seriesWeekdays"
            :options="weekdayOptions"
            :columns="7"
            :disabled="placesBusy"
            @update:model-value="seriesWeekdays = $event as string[]"
          />
          <p v-if="series?.problem" class="clash">{{ series.problem }}</p>
          <p v-else-if="seriesPreview" class="help">{{ seriesPreview }}</p>
        </template>
        <label class="check">
          <input v-model="dateAutostart" type="checkbox" />
          {{ $t('educator.autostart') }}
        </label>
        <p class="help">{{ $t('educator.autostartGloss') }}</p>
        <div class="row">
          <button
            v-if="dateKind === 'single'"
            class="primary"
            :disabled="placesBusy || !dateStart || !dateEnd"
            @click="requestDate"
          >
            {{ $t('educator.requestDate') }}
          </button>
          <button
            v-else
            class="primary"
            :disabled="placesBusy || !series?.spans.length"
            @click="requestSeries"
          >
            {{ $t('educator.requestSeries') }}
          </button>
        </div>
      </div>
      <p v-for="(line, i) in replaced" :key="`replaces-${i}`" class="clash">{{ line }}</p>
      <div v-if="!course.archived" class="taken">
        <strong>{{ $t('educator.busy') }}</strong> {{ $t('educator.busyGloss') }}
        <ul v-if="takenDates.length">
          <li v-for="(b, i) in takenDates" :key="i">{{ takenLine(b) }}</li>
        </ul>
        <p v-else class="none">{{ $t('educator.busyNone') }}</p>
        <p v-if="clashes.length" class="clash">
          {{ [...clashes, $t('educator.dateClashAdminDecides')].join(' ') }}
        </p>
      </div>

      <div class="row">
        <label class="inline" for="device-count">{{ $t('educator.deviceCount') }}</label>
        <input id="device-count" v-model.number="deviceCount" type="number" min="1" max="100" step="1" class="num" />
        <button class="primary" :disabled="placesBusy || !deviceCountValid" @click="makeCodes">
          {{ $t('educator.makeCodes') }}
        </button>
      </div>

      <ul class="roster place-rows" v-if="places.length">
        <li v-for="p in places" :key="p.number">
          <span class="name">{{ $t('educator.placeLabel', { n: p.number }) }}</span>
          <span v-if="unread.has(p.number)" class="unread">{{ $t('educator.codeNotRead') }}</span>
          <code v-else-if="p.code" class="place-code">{{ p.code }}</code>
          <span v-else-if="p.has_code" class="unread">{{ $t('educator.codeOnlyChecksum') }}</span>
          <span v-if="p.has_code && p.code_issued_at" class="issued">
            {{ $t('educator.codeIssued', { when: formatMoment(p.code_issued_at, false) }) }}
          </span>
          <button class="ghost small" :disabled="placesBusy" @click="askIssueCode(p)">
            {{ p.has_code ? $t('educator.replaceCode') : $t('educator.makeCode') }}
          </button>
        </li>
      </ul>
      <div v-if="places.length" class="row all-codes">
        <template v-if="coded.length">
          <button class="ghost" @click="copyCodes">{{ copied ? $t('educator.copied') : $t('educator.copy') }}</button>
          <button class="ghost" @click="printSlips">{{ $t('educator.print') }}</button>
          <button class="ghost" @click="openBoard">{{ $t('educator.fullscreen') }}</button>
        </template>
        <button class="ghost replace-all" :disabled="placesBusy" @click="askReplaceAll">
          {{ $t('educator.replaceAllCodes') }}
        </button>
      </div>
      <p class="help">{{ $t('educator.placesHelp') }}</p>
    </section>

    <!-- palette: what this course shows -->
    <section class="block">
      <h2>
        {{ $t('educator.palette') }}
        <span class="count">({{ palette.length }})</span>
      </h2>
      <p class="help">
        {{ palette.length ? $t('educator.paletteHelp') : $t('educator.paletteEmptyHelp') }}
      </p>

      <ul class="roster" v-if="palette.length">
        <li v-for="(i, idx) in palette" :key="i.id" :class="{ off: !i.enabled }">
          <span class="name">{{ itemLabel(i) }}</span>
          <code class="uname">{{ i.style_key }}</code>
          <button class="icon" :disabled="idx === 0 || paletteBusy"
                  :aria-label="$t('educator.paletteUp')" @click="movePaletteItem(i, -1)">↑</button>
          <button class="icon" :disabled="idx === palette.length - 1 || paletteBusy"
                  :aria-label="$t('educator.paletteDown')" @click="movePaletteItem(i, 1)">↓</button>
          <button class="icon" :aria-label="$t('educator.paletteToggle')"
                  @click="togglePaletteItem(i)">{{ i.enabled ? '◉' : '○' }}</button>
          <button class="icon remove" :aria-label="$t('common.remove')"
                  @click="removePaletteItem(i)">✕</button>
        </li>
      </ul>

      <div class="row">
        <select v-model="addPreset">
          <option value="">{{ $t('educator.paletteAddPreset') }}</option>
          <option v-for="s in addablePresets" :key="s.name" :value="s.name">
            {{ presetLabel(s) }}
          </option>
        </select>
        <button class="primary" :disabled="!addPreset || paletteBusy" @click="addPresetToPalette">
          {{ $t('educator.paletteAdd') }}
        </button>
      </div>

      <div class="row">
        <select v-model="addKept">
          <option value="">{{ $t('educator.paletteAddKept') }}</option>
          <option v-for="p in addableKept" :key="p.id" :value="String(p.id)">
            {{ p.name }}
          </option>
        </select>
        <button class="primary" :disabled="!addKept || paletteBusy" @click="addKeptToPalette">
          {{ $t('educator.paletteAdd') }}
        </button>
      </div>
      <p class="help">{{ $t('educator.paletteKeptHelp') }}</p>
    </section>

    <!-- DANGER ZONE -->
    <section class="block danger-zone">
      <h2>{{ $t('educator.dangerZone') }}</h2>
      <p class="help">{{ $t('educator.deleteCourseHelp') }}</p>
      <button class="danger" :disabled="busy" @click="openDeleteModal">{{ $t('educator.deleteCourse') }}</button>
    </section>

    <!-- delete modal: a frame over the layer (components/OverlayFrame.vue) -->
    <OverlayFrame v-model="showDeleteModal" :title="$t('educator.deleteCourseTitle', { name: course.name })">
      <div class="modal" role="dialog" aria-modal="true">
        <p class="modal-warn">{{ $t('educator.deleteCourseWarning') }}</p>
        <ul class="impact" v-if="deletionImpact">
          <li>{{ $t('educator.impactParticipants', { n: deletionImpact.places }, deletionImpact.places) }}</li>
          <li>{{ $t('educator.impactWorks', { n: deletionImpact.course_works }) }}</li>
        </ul>
        <p class="dsgvo">{{ $t('educator.deleteCourseDsgvo') }}</p>
        <p class="preset-safe">{{ $t('educator.deleteCoursePresetsSafe') }}</p>
        <label>{{ $t('educator.deleteConfirmPrompt', { name: course.name }) }}</label>
        <input v-model="deleteConfirmText" type="text" :placeholder="course.name" />
        <div class="modal-actions">
          <button class="ghost" @click="showDeleteModal = false">{{ $t('common.cancel') }}</button>
          <button class="danger" :disabled="busy || !deleteAcknowledged" @click="confirmDelete">
            {{ $t('educator.deleteCourseConfirm') }}
          </button>
        </div>
      </div>
    </OverlayFrame>

    <!-- Replacing a code signs out a device that entered with the old one, so
         the leader says yes to it first. The yes waits while
         another change of the places is under way, as the buttons of the
         list do. In the layer (App.vue), over the page. -->
    <SurfaceConfirm
      v-if="replacing !== null"
      :text="$t('educator.replaceCodeConfirm', { n: replacing })"
      :yes="$t('educator.replaceCode')"
      :cancel="$t('common.cancel')"
      danger
      :disabled="placesBusy"
      @confirm="replaceConfirmed"
      @cancel="replacing = null"
    />

    <!-- Every code at once (2026-11-14), asked in the same row. -->
    <SurfaceConfirm
      v-if="replacingAll"
      :text="$t('educator.replaceAllCodesConfirm', { n: places.length }, places.length)"
      :yes="$t('educator.replaceAllCodes')"
      :cancel="$t('common.cancel')"
      danger
      :disabled="placesBusy"
      @confirm="replaceAllConfirmed"
      @cancel="replacingAll = false"
    />

    <!-- The dates of a series the leader can still take back, all at once
         (2026-11-23), after the leader's yes. -->
    <SurfaceConfirm
      v-if="withdrawingSeries !== null"
      :text="$t('educator.withdrawSeriesConfirm', { n: withdrawingCount }, withdrawingCount)"
      :yes="$t('educator.withdrawSeries')"
      :cancel="$t('common.cancel')"
      danger
      :disabled="placesBusy"
      @confirm="withdrawSeriesConfirmed"
      @cancel="withdrawingSeries = null"
    />

    <!-- Every code of the course, full screen for a projector. -->
    <OverlayFrame v-model="showBoard" size="screen">
      <PlaceCodesBoard v-if="showBoard" :course-name="course.name" :places="coded" />
    </OverlayFrame>
  </div>
</template>

<style scoped>
.roster li.off .name,
.roster li.off .uname { opacity: 0.45; }

.course { color: rgba(255,255,255,0.9); padding: 24px; max-width: 860px; }
header { display: flex; justify-content: space-between; align-items: flex-start; }
.zone { font-size: 0.8rem; color: rgba(255,255,255,0.6); }
.back { color: rgba(255,255,255,0.5); background: none; border: none; padding: 0; cursor: pointer; font-size: 0.8rem; }
h1 { font-size: 1.3rem; margin: 4px 0 0; }
.uname { color: #4caf50; }
.block { margin-top: 24px; padding-top: 16px; border-top: 1px solid rgba(255,255,255,0.1); }
h2 { font-size: 1rem; }
.count { color: rgba(255,255,255,0.4); font-weight: 400; }
label { display: block; font-size: 0.8rem; margin: 12px 0 4px; color: rgba(255,255,255,0.6); }
label.check { display: flex; gap: 8px; align-items: center; color: rgba(255,255,255,0.85); }
.help { font-size: 0.74rem; color: rgba(255,255,255,0.45); }
.row { display: flex; gap: 10px; align-items: center; flex-wrap: wrap; margin-top: 8px; }
input, select { padding: 9px; border-radius: 8px; background: var(--surface-1); color: #fff; border: 1px solid rgba(255,255,255,0.15); }
input:focus, select:focus { outline: none; border-color: #4caf50; }

/* places */
.places .status { margin: 6px 0; display: flex; flex-wrap: wrap; align-items: center; gap: 10px; }
.access-on { color: #4caf50; }
.access-off { color: rgba(255,255,255,0.4); }
.row label.inline { display: inline; margin: 0; }
.row input.when { flex: 0 1 240px; min-width: 200px; color-scheme: dark; }
.row input.num { flex: 0 0 90px; min-width: 0; }
.place-rows li { flex-wrap: wrap; }
.roster.place-rows .name { flex: 0 0 auto; min-width: 72px; }
.place-code { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 1.15rem; letter-spacing: 0.12em; color: #4caf50; min-width: 96px; }
.place-rows .unread { font-size: 0.78rem; color: #ffcc80; }
.place-rows .issued { font-size: 0.78rem; color: rgba(255,255,255,0.5); }
.place-rows button { margin-left: auto; }
/* dates */
.places h3.sub { font-size: 0.9rem; margin: 16px 0 4px; color: rgba(255,255,255,0.85); }
.date-rows li { flex-wrap: wrap; }
.date-rows .date-when { min-width: 250px; }
.date-rows .why { font-size: 0.8rem; color: rgba(255,255,255,0.55); }
.date-rows button { margin-left: auto; }
.date-rows label.check { margin: 0; font-size: 0.8rem; }
.date-rows li.series-head .date-when { font-weight: 600; }
.date-rows li.in-series { padding-inline-start: 18px; }
.date-form { margin-top: 8px; }
.date-form .pick { font-size: 0.8rem; margin: 12px 0 4px; color: rgba(255,255,255,0.6); }
.primary.small { padding: 4px 10px; font-size: 0.8rem; }
.danger.small { padding: 4px 10px; font-size: 0.8rem; }
.taken { background: var(--surface-1); border: 1px solid rgba(255,255,255,0.1); border-radius: 8px; padding: 10px 12px; margin-top: 10px; font-size: 0.82rem; color: rgba(255,255,255,0.65); }
.taken strong { color: rgba(255,255,255,0.85); font-weight: 600; }
.taken ul { margin: 4px 0 0; padding-left: 18px; }
.taken .none { margin: 4px 0 0; }
.clash { color: #ffcc80; font-size: 0.8rem; margin: 6px 0 0; }
/* "Replace all codes" ends where the buttons of the rows above end, 8 px inside */
.all-codes { padding-inline-end: 8px; }
.all-codes .replace-all { margin-left: auto; }
.ghost.small { padding: 4px 10px; font-size: 0.8rem; }
.ghost:disabled { opacity: 0.4; cursor: not-allowed; }

/* roster */
.roster { list-style: none; padding: 0; margin: 12px 0 0; }
.roster li { display: flex; gap: 10px; align-items: center; padding: 8px; border-bottom: 1px solid rgba(255,255,255,0.06); }
.roster .name { flex: 1; }
.icon { background: transparent; border: 1px solid rgba(255,255,255,0.15); color: #fff; border-radius: 6px; cursor: pointer; width: 26px; line-height: 1; padding: 3px 0; }
.icon.remove { border-color: rgba(255,107,107,0.4); color: #ff6b6b; }

.primary { background: #4caf50; color: #fff; border: none; border-radius: 8px; padding: 9px 16px; cursor: pointer; }
.primary:disabled { opacity: 0.4; cursor: not-allowed; }
.ghost { color: #fff; border: 1px solid rgba(255,255,255,0.2); border-radius: 8px; padding: 7px 14px; text-decoration: none; background: transparent; cursor: pointer; }
.danger { background: transparent; color: #ff6b6b; border: 1px solid rgba(255,107,107,0.5); border-radius: 8px; padding: 9px 16px; cursor: pointer; }
.danger:disabled { opacity: 0.4; cursor: not-allowed; }

/* danger zone */
.danger-zone { border-top-color: rgba(255,107,107,0.3); }

/* delete modal */
.modal { padding: 0 2rem 1.5rem; overflow-y: auto; color: rgba(255,255,255,0.9); }
.modal-warn { color: #ff6b6b; font-weight: 700; }
.impact { list-style: disc; padding-left: 20px; margin: 12px 0; }
.dsgvo { font-size: 0.78rem; color: #ffcc80; }
.preset-safe { font-size: 0.78rem; color: #80cbc4; }
.modal-actions { display: flex; justify-content: flex-end; gap: 10px; margin-top: 18px; }
.err { color: #ff6b6b; font-size: 0.85rem; }
</style>
