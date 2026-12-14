/**
 * API client for the Lab User/Course system (P1).
 *
 * Follows the P0 labAuth store conventions exactly: a per-call `apiBase()`
 * (cross-origin in dev: 5173 -> 17802) and cookie sessions (`withCredentials`).
 * Kept separate from services/api.ts because the lab endpoints need credentialed
 * requests and the dev cross-origin base, unlike the same-origin apiClient there.
 *
 * Style keys ("preset:*" / "custom:*") and the palette API belong to P3 and are
 * intentionally absent here.
 */
import axios, { type AxiosInstance, type InternalAxiosRequestConfig } from 'axios'

/**
 * The development base URL, once. In dev the frontend is cross-origin
 * (5173 -> 17802) and every call that goes to the backend directly reads
 * the address from here; in production it is '' and every path is
 * relative. Until 2026-10-10 the same expression stood in 44 files.
 */
export function apiBase(): string {
  return import.meta.env.DEV ? 'http://localhost:17802' : ''
}

const cfg = { withCredentials: true } as const

// The session's token against cross-site requests (devserver/my_app/lab/
// auth_service.py, `enforce_session_csrf`): since UCD-591 F2.1 (2026-11-30)
// every POST, PUT, PATCH and DELETE of a signed-in session carries it in
// X-CSRF-Token, whichever route it goes to. `installCsrfAxios` (main.ts,
// services/api.ts, views/TrainingView.vue) and `installCsrfFetch` (main.ts)
// add it to such a request to this page's origin or to `apiBase()`; the
// requests of the sign-in itself, those of a link to set a password, and the
// token's own request go without it (CSRF_EXEMPT_PATHS and the paths below
// them). Asked for once and kept; a sign-in or a sign-out on this page
// forgets it (stores/labAuth.ts), a session that is not signed in gets none
// and sends the request without it, and a request refused for an old token
// asks again and is sent once more.
export const CSRF_HEADER = 'X-CSRF-Token'
const CSRF_METHODS = new Set(['POST', 'PUT', 'PATCH', 'DELETE'])
const CSRF_EXEMPT_PATHS = [
  '/api/auth/csrf',
  '/api/auth/login',
  '/api/auth/participant-login',
  '/api/auth/password-link',
]
let csrfToken: string | null = null
let csrfAsked: Promise<string | null> | null = null

/** Forget the token: the sign-in of this page changed (stores/labAuth.ts). */
export function forgetCsrfToken(): void {
  csrfToken = null
  csrfAsked = null
}

/** The session's token, asked for once; null where the session has none to
 *  give (not signed in), and the request then goes without it. */
function sessionCsrfToken(): Promise<string | null> {
  if (csrfToken !== null) return Promise.resolve(csrfToken)
  if (csrfAsked === null) {
    const asked: Promise<string | null> = axios
      .get<{ csrf_token: string }>(`${apiBase()}/api/auth/csrf`, cfg)
      .then(({ data }) => {
        if (csrfAsked === asked) csrfToken = data.csrf_token
        return data.csrf_token
      })
      .catch(() => null)
      .finally(() => {
        if (csrfAsked === asked) csrfAsked = null
      })
    csrfAsked = asked
  }
  return csrfAsked
}

/** Ask for the session's token ahead of a request that has to leave in the
 *  same call as the page closes (the board's last save,
 *  composables/useFlowBoardStore.ts): held by then, it goes out with it. */
export function holdCsrfToken(): void {
  void sessionCsrfToken()
}

/** Whether a request with `method` to `url` carries the token: a changing
 *  method, to this page's origin or to `apiBase()`, outside CSRF_EXEMPT_PATHS. */
export function needsCsrf(method: string | undefined, url: string): boolean {
  if (!CSRF_METHODS.has((method ?? 'GET').toUpperCase())) return false
  const origin = globalThis.location?.origin ?? 'http://localhost'
  let target: URL
  try {
    target = new URL(url, origin)
  } catch {
    return false
  }
  const base = apiBase()
  const ours = target.origin === origin || (base !== '' && target.origin === new URL(base).origin)
  const path = target.pathname.replace(/\/+$/, '')
  return ours && !CSRF_EXEMPT_PATHS.some((exempt) => path === exempt || path.startsWith(`${exempt}/`))
}

function isCsrfRefusal(status: number | undefined, body: unknown): boolean {
  return status === 403
    && typeof body === 'object' && body !== null
    && (body as { error?: unknown }).error === 'csrf_token_invalid'
}

type CsrfConfig = InternalAxiosRequestConfig & { csrfRetried?: boolean }

/** Give every changing request of `instance` the session's token, and send a
 *  request refused for an old token once more with a new one. */
export function installCsrfAxios(instance: AxiosInstance): void {
  instance.interceptors.request.use(async (config) => {
    const url = (config.baseURL && !/^[a-z][a-z\d+.-]*:/i.test(config.url ?? ''))
      ? `${config.baseURL.replace(/\/+$/, '')}/${(config.url ?? '').replace(/^\/+/, '')}`
      : (config.url ?? '')
    if (needsCsrf(config.method, url)) {
      const token = await sessionCsrfToken()
      if (token !== null) config.headers.set(CSRF_HEADER, token)
    }
    return config
  })
  instance.interceptors.response.use(
    (response) => response,
    async (error) => {
      const config = error?.config as CsrfConfig | undefined
      if (config && !config.csrfRetried
          && isCsrfRefusal(error?.response?.status, error?.response?.data)) {
        forgetCsrfToken()
        config.csrfRetried = true
        return instance.request(config)
      }
      return Promise.reject(error)
    },
  )
}

/** Give every changing request of `fetch` on this page (main.ts) the
 *  session's token, and send a request refused for an old token once more
 *  with a new one; a request whose body is a stream is not sent again. Where
 *  the token is held, the request leaves in the same call, so a request with
 *  `keepalive` sent while the page closes still goes out
 *  (views/cover_band.vue, `abandon`). */
export function installCsrfFetch(target: { fetch: typeof fetch } = globalThis): void {
  const native = target.fetch.bind(target)
  target.fetch = (input: RequestInfo | URL, init?: RequestInit): Promise<Response> => {
    const request = typeof Request !== 'undefined' && input instanceof Request ? input : null
    const method = init?.method ?? request?.method ?? 'GET'
    const url = request ? request.url : String(input)
    if (!needsCsrf(method, url)) return native(input, init)
    const send = (token: string | null): Promise<Response> => {
      if (token === null) return native(input, init)
      const headers = new Headers(init?.headers ?? request?.headers)
      headers.set(CSRF_HEADER, token)
      return native(input, { ...init, headers })
    }
    const sendOnce = (token: string | null): Promise<Response> =>
      send(token).then(async (response) => {
        if (response.status !== 403 || request !== null
            || (typeof ReadableStream !== 'undefined' && init?.body instanceof ReadableStream)) {
          return response
        }
        const body: unknown = await response.clone().json().catch(() => null)
        if (!isCsrfRefusal(403, body)) return response
        forgetCsrfToken()
        return send(await sessionCsrfToken())
      })
    return csrfToken !== null ? sendOnce(csrfToken) : sessionCsrfToken().then(sendOnce)
  }
}

// ---- types -----------------------------------------------------------------
export type Role = 'admin' | 'educator' | 'participant'
// What a course carries: kids or youth, or `installation` for a course that
// runs at the installation's level (services/safety_level_resolver.py).
export type SafetyLevel = 'kids' | 'youth' | 'installation'
// Together conversational role profile for a course (2026-12-07, UCD-688).
export type TogetherProfile = 'workshop' | 'inquiry' | 'inquiry_switchable'

export interface AdminUser {
  id: number
  role: Role
  email: string | null
  username: string | null
  display_name: string
  identifier: string
  locale: string
  is_active: boolean
  created_by: number | null
  created_at: string | null
  /** What the account's password is now (devserver/my_app/lab/passwords.py,
   *  `password_state`); absent for the account of a place. */
  password?: PasswordState
}

/** chosen: the admin chose it before 2026-11-20; accepted: the account set
 *  its own with the admin's invitation, `at`, and kept it since; set: the
 *  account set or changed its own, `at`; link_open: no password, an
 *  invitation open until `at`; link_expired: no password, the last
 *  invitation ended at `at`; disabled: taken after too many failed attempts,
 *  at `at`; none: no password and no invitation. */
export type PasswordStateName = 'chosen' | 'accepted' | 'set' | 'link_open' | 'link_expired' | 'disabled' | 'none'

export interface PasswordState {
  state: PasswordStateName
  at: string | null
}

/** A link with which an account sets its password, in the one answer that
 *  carries it: the token, which stands nowhere else, when it ends, and
 *  whether the account never had a password (`first`), which chooses the
 *  page's invitation text. The invitation of an account that never had a
 *  password is valid 7 days, any other 24 hours. */
export interface PasswordLink {
  token: string
  expires_at: string
  first: boolean
}

/** Why the server refused a new password (devserver/my_app/lab/
 *  password_policy.py, `Refusal`). */
export interface PasswordRefusal {
  error: 'password_refused'
  reason: 'too_short' | 'too_long' | 'published' | 'repetitive' | 'context' | 'blocklisted'
  length: number
  minimum: number
  maximum: number
}

/** What a link is now (POST /api/auth/password-link). */
export interface PasswordLinkState {
  state: 'open' | 'used' | 'replaced' | 'expired' | 'inactive'
  at: string | null
  purpose: 'admin' | 'sign_in'
  account?: { username: string | null; email: string | null; display_name: string; identifier: string }
  minimum?: number
  maximum?: number
}

export interface CourseEducatorRef {
  user_id: number
  role: 'owner'
}

/** A place of a course (2026-09-23): a number, its code and since when it has
 *  it (2026-11-22). `code` is null for a place without a code, and for one
 *  whose code is stored as a checksum alone until the server recovers it;
 *  `has_code` tells the two apart. */
export interface CoursePlace {
  number: number
  code: string | null
  has_code: boolean
  code_issued_at: string | null
}

/** A place with its code: on the printed slips, on the board for a projector
 *  and in the responses that make codes. */
export interface IssuedPlace {
  number: number
  code: string
}

export interface Course {
  id: number
  name: string
  description: string
  safety_level: SafetyLevel
  together_profile?: TogetherProfile
  educator_can_view_participant_works: boolean
  archived: boolean
  educators: CourseEducatorRef[]
  place_count: number
  /** Whether the codes of the places enter the course now: an approved date runs. */
  access_open: boolean
  /** Until when, counted through the approved dates that follow on (ISO 8601 with offset). */
  open_until: string | null
  /** The approved date that runs, or else the next one. `startable`: it is in
   *  its time and waits for its leader's "Open access", without autostart
   *  (2026-11-23) or closed by its leader (2026-12-02). */
  next_date: { starts_at: string; ends_at: string; running: boolean; startable: boolean } | null
  /** How many requests for a date wait for the admin. */
  requested_count: number
  /** How many of its dates ahead the admin declined or took back. */
  declined_count: number
  /** Only on GET /api/courses/:id, and only for the course's leaders. */
  places?: CoursePlace[]
}

/** A date of a course (2026-11-21): the leader asks, the admin approves or declines. */
export type CourseDateState = 'requested' | 'approved' | 'declined'

export interface CourseDate {
  id: number
  starts_at: string
  ends_at: string
  state: CourseDateState
  /** It keeps the course open now: approved, in its time, and started. */
  running: boolean
  /** Approved and in its time, and not keeping the course open: without
   *  autostart and not yet opened (2026-11-23), or closed by its leader
   *  (2026-12-02). "Open access" opens it. */
  startable: boolean
  /** Whether the approved date opens the course at its start (default). */
  autostart: boolean
  /** When its leader opened the course with it, for a date without autostart. */
  started_at: string | null
  /** When "End access" closed the course in this date's time; null while it
   *  stands open or never ran (UCD-615 Stage 3, 2026-12-02). */
  ended_early_at: string | null
  /** The mark the dates of one recurring request share (2026-11-23). */
  series_id: string | null
  /** The admin's reason for a decline. */
  reason: string
  requested_at: string | null
  decided_at: string | null
}

/** A date of another course, as a leader sees it: its time alone. */
export interface BusyDate {
  starts_at: string
  ends_at: string
  state: 'requested' | 'approved'
}

/** What the date routes of a course answer. */
export interface CourseDates {
  dates: CourseDate[]
  busy: BusyDate[]
  course: Course
  /** How many more dates the course takes ahead (2026-11-23). */
  room: number
}

/** A date of another course that overlaps a request, as the admin sees it. */
export interface DateOverlap {
  course: { id: number; name: string }
  leaders: string[]
  state: 'requested' | 'approved'
  starts_at: string
  ends_at: string
  overlap_from: string
  overlap_to: string
}

/** A date as the admin sees it. */
export interface AdminCourseDate extends CourseDate {
  course: { id: number; name: string; safety_level: SafetyLevel; place_count: number; leaders: string[] }
  overlaps: DateOverlap[]
  /** The approved dates of its own course that approving the request replaces. */
  replaces: { starts_at: string; ends_at: string }[]
}

export interface AdminCourseDates {
  requests: AdminCourseDate[]
  approved: AdminCourseDate[]
}

export interface DeletionImpact {
  places: number
  course_works: number
  course_custom_prompts: number
}

// ---- admin: educator management (admin only) -------------------------------
/** The password of an account: the link with which it sets one, before any
 *  sign-in, and the change of a course leader's own (devserver/my_app/routes/
 *  auth_routes.py). The token travels in the body. */
export const passwordApi = {
  linkState: (token: string) =>
    axios.post<PasswordLinkState>(`${apiBase()}/api/auth/password-link`, { token }, cfg),
  setWithLink: (token: string, password: string) =>
    axios.post<{ identifier: string }>(`${apiBase()}/api/auth/password-link/set`, { token, password }, cfg),
  change: (current: string, next: string) =>
    axios.post<{ success: boolean }>(
      `${apiBase()}/api/auth/password`, { current, new: next }, cfg),
}

export const adminUsersApi = {
  list: (role?: Role) =>
    axios.get<{ users: AdminUser[] }>(
      `${apiBase()}/api/admin/users${role ? `?role=${role}` : ''}`, cfg),
  create: (payload: { email: string; display_name?: string }) =>
    axios.post<{ user: AdminUser; link: PasswordLink }>(
      `${apiBase()}/api/admin/users`, { role: 'educator', ...payload }, cfg),
  /** A new link: the account's password is taken at once. */
  newLink: (id: number) =>
    axios.post<{ user: AdminUser; link: PasswordLink }>(
      `${apiBase()}/api/admin/users/${id}/password-link`, {}, cfg),
  update: (id: number, patch: { is_active?: boolean; display_name?: string }) =>
    axios.patch<{ user: AdminUser }>(
      `${apiBase()}/api/admin/users/${id}`, patch, cfg),
  remove: (id: number) =>
    axios.delete(`${apiBase()}/api/admin/users/${id}`, cfg),
}

/** The admin approves the dates of the courses (2026-11-21). */
export const adminCourseDatesApi = {
  list: () =>
    axios.get<AdminCourseDates>(`${apiBase()}/api/admin/course-dates`, cfg),
  /** The number of the open requests, for the gear (2026-11-22). */
  count: () =>
    axios.get<{ requests: number }>(`${apiBase()}/api/admin/course-dates/count`, cfg),
  approve: (id: number) =>
    axios.post<AdminCourseDates>(
      `${apiBase()}/api/admin/course-dates/${id}/approve`, {}, cfg),
  decline: (id: number, reason: string) =>
    axios.post<AdminCourseDates>(
      `${apiBase()}/api/admin/course-dates/${id}/decline`, { reason }, cfg),
  revoke: (id: number) =>
    axios.post<AdminCourseDates>(
      `${apiBase()}/api/admin/course-dates/${id}/revoke`, {}, cfg),
  /** The waiting dates of a recurring request, together (2026-11-23). */
  approveSeries: (seriesId: string) =>
    axios.post<AdminCourseDates>(
      `${apiBase()}/api/admin/course-dates/series/${seriesId}/approve`, {}, cfg),
  declineSeries: (seriesId: string, reason: string) =>
    axios.post<AdminCourseDates>(
      `${apiBase()}/api/admin/course-dates/series/${seriesId}/decline`, { reason }, cfg),
}

// ---- courses ---------------------------------------------------------------
/** One entry of a course palette: a given perspective or a kept one. */
export interface PaletteItem {
  id: number
  course_id: number
  source_type: 'preset' | 'custom'
  preset_name: string | null
  prompt_id: number | null
  label: string | null
  position: number
  enabled: boolean
  style_key: string
  forked_from_preset?: string | null
}

/** A given perspective, and whether this course already carries it. */
export interface PresetStyle {
  style_key: string
  name: string
  display_name: Record<string, string> | null
  source_type: 'preset'
  in_palette?: boolean
}

export const coursesApi = {
  list: () =>
    axios.get<{ courses: Course[] }>(`${apiBase()}/api/courses`, cfg),
  create: (payload: { title: string; safety_level?: SafetyLevel; together_profile?: TogetherProfile; description?: string }) =>
    axios.post<{ course: Course }>(`${apiBase()}/api/courses`, payload, cfg),
  get: (id: number) =>
    axios.get<{ course: Course }>(`${apiBase()}/api/courses/${id}`, cfg),
  update: (id: number, patch: Partial<Pick<Course, 'name' | 'safety_level' | 'together_profile' | 'description' | 'educator_can_view_participant_works' | 'archived'>> & { title?: string }) =>
    axios.patch<{ course: Course }>(`${apiBase()}/api/courses/${id}`, patch, cfg),

  // places (2026-09-23); since 2026-11-22 GET carries every code as well
  addPlaces: (id: number, count: number) =>
    axios.post<{ places: IssuedPlace[]; course: Course }>(
      `${apiBase()}/api/courses/${id}/places`, { count }, cfg),
  replacePlaceCode: (id: number, number: number) =>
    axios.post<{ place: CoursePlace & { code: string } }>(
      `${apiBase()}/api/courses/${id}/places/${number}/code`, {}, cfg),
  // every place a new code at once; each place keeps what it saved (2026-11-14)
  replaceAllCodes: (id: number) =>
    axios.post<{ places: (CoursePlace & { code: string })[]; course: Course }>(
      `${apiBase()}/api/courses/${id}/places/codes`, {}, cfg),

  // the dates (2026-11-21): the codes enter the course during a date the admin approved
  dates: (id: number) =>
    axios.get<CourseDates>(`${apiBase()}/api/courses/${id}/dates`, cfg),
  requestDate: (id: number, startsAt: string, endsAt: string, autostart: boolean) =>
    axios.post<CourseDates & { date: CourseDate }>(
      `${apiBase()}/api/courses/${id}/dates`, { starts_at: startsAt, ends_at: endsAt, autostart }, cfg),
  // recurring dates as one request (2026-11-23); the page counts them out
  requestSeries: (id: number, dates: { starts_at: string; ends_at: string }[], autostart: boolean) =>
    axios.post<CourseDates & { series_id: string }>(
      `${apiBase()}/api/courses/${id}/dates/series`, { dates, autostart }, cfg),
  withdrawDate: (id: number, dateId: number) =>
    axios.delete<CourseDates>(`${apiBase()}/api/courses/${id}/dates/${dateId}`, cfg),
  withdrawSeries: (id: number, seriesId: string) =>
    axios.delete<CourseDates>(`${apiBase()}/api/courses/${id}/dates/series/${seriesId}`, cfg),
  setDateAutostart: (id: number, dateId: number, autostart: boolean) =>
    axios.patch<CourseDates>(`${apiBase()}/api/courses/${id}/dates/${dateId}`, { autostart }, cfg),
  setSeriesAutostart: (id: number, seriesId: string, autostart: boolean) =>
    axios.patch<CourseDates>(`${apiBase()}/api/courses/${id}/dates/series/${seriesId}`, { autostart }, cfg),
  // "Open access": an approved date without autostart opens the course now,
  // and one closed in its time opens again
  startDate: (id: number, dateId: number) =>
    axios.post<CourseDates>(`${apiBase()}/api/courses/${id}/dates/${dateId}/start`, {}, cfg),
  // "Open access" with one click (UCD-615 Stage 3): the approved date in its
  // time opens; for an admin without one, a date of two hours from now is
  // made and opens (201, with `date`)
  openAccess: (id: number) =>
    axios.post<CourseDates & { date?: CourseDate }>(`${apiBase()}/api/courses/${id}/access`, {}, cfg),
  // close the course now: its running dates close and keep their time
  closeAccess: (id: number) =>
    axios.delete<CourseDates>(`${apiBase()}/api/courses/${id}/access`, cfg),

  // the palette (P3): what this course shows its members
  palette: (id: number) =>
    axios.get<{ palette: PaletteItem[] }>(`${apiBase()}/api/courses/${id}/palette`, cfg),
  availablePresets: (id: number) =>
    axios.get<{ presets: PresetStyle[] }>(`${apiBase()}/api/courses/${id}/available-presets`, cfg),
  addPaletteItem: (id: number, body: {
    source_type: 'preset' | 'custom'
    preset_name?: string
    prompt_id?: number
    label?: string
  }) =>
    axios.post<{ item: PaletteItem }>(`${apiBase()}/api/courses/${id}/palette`, body, cfg),
  updatePaletteItem: (id: number, itemId: number,
                      patch: Partial<Pick<PaletteItem, 'label' | 'position' | 'enabled'>>) =>
    axios.patch<{ item: PaletteItem }>(`${apiBase()}/api/courses/${id}/palette/${itemId}`, patch, cfg),
  removePaletteItem: (id: number, itemId: number) =>
    axios.delete(`${apiBase()}/api/courses/${id}/palette/${itemId}`, cfg),

  // deletion (course leader, two-step)
  deletionImpact: (id: number) =>
    axios.get<{ impact: DeletionImpact }>(`${apiBase()}/api/courses/${id}/deletion-impact`, cfg),
  remove: (id: number, confirm: boolean) =>
    axios.delete(`${apiBase()}/api/courses/${id}`, { ...cfg, data: { confirm } }),
}


// ---- in-app beta feedback (option A) ---------------------------------------
export type FeedbackCategory = 'bug' | 'usage' | 'idea'
export type FeedbackStatus = 'open' | 'triaged' | 'issue_created' | 'resolved'

export interface FeedbackContext {
  path?: string
  view_type?: string
  safety_level?: string | null
  active_models?: string[]
  last_run_id?: string | null
  viewport?: string
  locale?: string
  user_agent?: string
  timestamp?: string
}

export interface FeedbackReport {
  id: number
  user_id: number | null
  user_display_name: string | null
  user_identifier: string | null
  course_id: number | null
  course_name: string | null
  category: FeedbackCategory
  message: string
  has_screenshot: boolean
  screenshot_url: string | null
  context: FeedbackContext
  status: FeedbackStatus
  github_issue_url: string | null
  admin_note: string
  created_at: string | null
}

export interface FeedbackListResponse {
  reports: FeedbackReport[]
  counts: Record<FeedbackStatus, number>
}

export const feedbackApi = {
  submit: (payload: {
    category: FeedbackCategory
    message: string
    context?: FeedbackContext
    screenshot?: File | null
  }) => {
    if (payload.screenshot) {
      const form = new FormData()
      form.append('category', payload.category)
      form.append('message', payload.message)
      if (payload.context) form.append('context', JSON.stringify(payload.context))
      form.append('screenshot', payload.screenshot)
      return axios.post<{ report: FeedbackReport }>(`${apiBase()}/api/lab/feedback`, form, cfg)
    }
    return axios.post<{ report: FeedbackReport }>(
      `${apiBase()}/api/lab/feedback`,
      {
        category: payload.category,
        message: payload.message,
        context: payload.context ?? {},
      },
      cfg,
    )
  },
  list: (params?: { status?: FeedbackStatus; category?: FeedbackCategory }) => {
    const q = new URLSearchParams()
    if (params?.status) q.set('status', params.status)
    if (params?.category) q.set('category', params.category)
    const qs = q.toString()
    return axios.get<FeedbackListResponse>(`${apiBase()}/api/lab/feedback${qs ? `?${qs}` : ''}`, cfg)
  },
  update: (
    id: number,
    patch: { status?: FeedbackStatus; github_issue_url?: string | null; admin_note?: string | null },
  ) =>
    axios.patch<{ report: FeedbackReport }>(`${apiBase()}/api/lab/feedback/${id}`, patch, cfg),
  screenshotUrl: (id: number) => `${apiBase()}/api/lab/feedback/${id}/screenshot`,
}
