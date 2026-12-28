/**
 * Pinia auth store for the Lab user/course system (Phase 0).
 *
 * Mirrors the existing store style (defineStore setup-form, refs, computed) and
 * reuses cookie-based sessions. In dev the frontend is cross-origin
 * (5173 -> 17802), so the auth calls use `withCredentials` + the one
 * `apiBase()` of services/labApi.ts, as the rest of the app does.
 *
 * `activeCourseId` is set by the server: a participant is pinned to one course
 * for the session; a leader or an admin chooses one in the sign-in field of
 * the header (components/SignInField.vue, `chooseCourse`), or none for their
 * own use, and the server holds the choice. It is mirrored to localStorage so
 * a reload keeps the scope until the server has answered.
 */
import { ref, computed, watch } from 'vue'
import { defineStore } from 'pinia'
import { useSafetyLevelStore } from './safetyLevel'
import { clearCrossmodalPicture } from '@/composables/useCrossmodalPicture'
import axios from 'axios'
import { apiBase, forgetCsrfToken, type TogetherProfile } from '@/services/labApi'
import { isSignInRequired } from '@/lib/signInLapse'
import type { BandPart } from '@/lib/printBand'

export type Role = 'admin' | 'educator' | 'participant'

export interface AuthUser {
  id: number
  role: Role
  display_name: string
  identifier: string
  locale: string
  is_active: boolean
}

const ACTIVE_COURSE_KEY = 'ai4artsed.activeCourseId'

/** The course the session works in, as /api/auth/me names it. */
export interface ActiveCourse {
  id: number
  name: string
  together_profile?: TogetherProfile
}

/** The form of the visible AI sign (devserver/my_app/services/ai_sign): a
 *  chip in the picture, or a band below it. */
export type AiSignForm = 'chip' | 'band'

/** What the band under a printed picture says, or null for no band
 *  (devserver/my_app/lab/print_band.py). */
export type PrintBand = BandPart[] | null

/** How far the model chip of the Flow goes: the largest picture and video, and
 *  whether the length of a video or sound may be chosen
 *  (devserver/my_app/lab/output_limits.py). */
export interface OutputLimits {
  image: '1k' | '1.5k' | '2k'
  video: '480p' | '720p'
  seconds: boolean
}

/** When an account with a password agreed to which version of the conditions
 *  of use (devserver/my_app/lab/terms.py), as /api/auth/me names it. */
export interface TermsAgreement {
  version: string
  language: string
  accepted_at: string | null
}

/** What a sign-in with a password needs besides the password: the agreement
 *  to the version of the conditions the server named, in the language the
 *  text stood in on the page. */
export interface TermsConsent {
  version: string
  language: string
}

/** An answer of /api/auth/me: the account, and for a place its course and number. */
type MeAnswer = { user: AuthUser | null; [k: string]: any }

/** Whether two answers name the same thing. An answer that names what the
 *  page already holds changes nothing: every watcher of the account or the
 *  course would otherwise run on each check, and the instruments that keep
 *  their results per account and course would drop them every 30 seconds. */
function same(a: unknown, b: unknown): boolean {
  return JSON.stringify(a) === JSON.stringify(b)
}

/** Whether a body is an answer of /api/auth/me: an object with a `user`. */
function isMeAnswer(data: unknown): data is MeAnswer {
  return typeof data === 'object' && data !== null && 'user' in data
}

/** Read the persisted active-course id from localStorage (null = presets only). */
function loadActiveCourseId(): number | null {
  try {
    const raw = localStorage.getItem(ACTIVE_COURSE_KEY)
    if (raw === null || raw === '' || raw === 'null') return null
    const n = Number(raw)
    return Number.isFinite(n) ? n : null
  } catch {
    return null
  }
}

/** Work a page still has to send under the session that stands: the Flow
 *  board's last change (composables/useFlowBoardStore.ts). Sent and answered
 *  before a sign-out and before a change of course, which would put it under
 *  no session, or under another course. */
const beforeChange = new Set<() => Promise<unknown>>()

/** Register work that goes out before the session changes; returns its removal. */
export function beforeSessionChange(send: () => Promise<unknown>): () => void {
  beforeChange.add(send)
  return () => {
    beforeChange.delete(send)
  }
}

async function sendWhatIsOut(): Promise<void> {
  await Promise.allSettled([...beforeChange].map((send) => send()))
}

export const useLabAuthStore = defineStore('labAuth', () => {
  const user = ref<AuthUser | null>(null)
  const loading = ref(false)
  const error = ref<string | null>(null)
  /** Seconds until the next code may be tried, with `too_many_attempts`. */
  const retryAfter = ref<number | null>(null)
  /** The number of the place this device entered with; null for everyone else. */
  const place = ref<number | null>(null)
  /** The place whose sign-in the server ended while this page stood open
   *  (`checkPlaceSession`); components/PlaceSignInEnded.vue says so until
   *  the row is closed. */
  const endedPlace = ref<number | null>(null)
  /** The course the session works in, with its name, as the server answered;
   *  null for a leader's own use and for no sign-in. */
  const course = ref<ActiveCourse | null>(null)
  /** The account's latest agreement to the conditions of use; null for a place
   *  and for no sign-in (components/LeaderSettings.vue shows it). */
  const terms = ref<TermsAgreement | null>(null)
  /** The version of the conditions the server asks this account to agree to
   *  before it signs in (`login`, 409 `terms_required`); null otherwise. The
   *  login page shows the conditions while it is set. */
  const termsRequired = ref<string | null>(null)
  /** The token of a link the sign-in made (409 `password_change_required`):
   *  the password was chosen by the admin before 2026-11-20, and the account
   *  sets its own with the link (views/PasswordLinkView.vue). The login page
   *  leads there and clears it. */
  const passwordChange = ref<string | null>(null)
  /** A course leader's password, as /api/auth/me names it: when it was last
   *  set or changed (null for one from before 2026-11-20), and the length a
   *  new one needs; null for every other session
   *  (components/LeaderSettings.vue shows it). */
  const password = ref<{ changed_at: string | null; minimum: number } | null>(null)
  /** The form of the visible AI sign that holds for what this session makes
   *  and takes home (lib/aiSign.ts), or null where there is none: in a course
   *  its leader's setting, in a leader's own use the account's. */
  const aiSign = ref<AiSignForm | null>(null)
  /** The setting of this account itself, which an admin at work in somebody
   *  else's course does not see in `aiSign`. */
  const ownAiSign = ref<AiSignForm | null>(null)
  /** What the band under a printed picture says (lib/printMedia.ts), and the
   *  setting of this account itself; whose setting holds is as for `aiSign`. */
  const printBand = ref<PrintBand>(null)
  const ownPrintBand = ref<PrintBand>(null)
  /** How far the model chip of the Flow goes, and the setting of this account
   *  itself; whose setting holds is as for `aiSign`. Null without a sign-in. */
  const outputLimits = ref<OutputLimits | null>(null)
  const ownOutputLimits = ref<OutputLimits | null>(null)
  /** Counts the sign-ins that ended while the page stood open, as the server
   *  answered a check (`fetchMe`); a sign-out on this page is not one. App.vue
   *  sends a page that needs a sign-in to the sign-in page when it changes. */
  const sessionLost = ref(0)
  /** The course of this device's place is closed now, and the server keeps
   *  the place for it (/api/auth/me answers `course_closed`, UCD-615 Stage 3,
   *  2026-12-02). The sign-in is gone for as long, and `checkPlaceSession`
   *  asks on: once the course opens, the server answers with the place again
   *  and the page holds it, without its code. The login page says why it
   *  stands. */
  const courseClosed = ref(false)

  // What `checkPlaceSession` weighs an answer against, kept out of the view.
  // `sessions` counts every change of the session on this page: an answer to a
  // question sent before one belongs to the session before it.
  let sessions = 0
  /** The end of this device's sign-in is known; nothing more is asked. */
  let placeEnded = false
  /** The account whose place `endedPlace` names. */
  let endedAccount: number | null = null
  /** The last answer could not read the session; the next check asks for it. */
  let sessionUnknown = false
  /** Sign-ins and sign-outs under way; nothing is asked meanwhile. */
  let signing = 0
  /** The questions to /api/auth/me that are out. */
  const questions = new Set<AbortController>()
  let placeCheck: Promise<void> | null = null
  let leaderCheck: Promise<void> | null = null
  let signInCheck: Promise<void> | null = null
  /** The choice of course that is out (`chooseCourse`); a sign-out waits for it. */
  let choiceOut: Promise<string | null> | null = null
  /** The setting of the AI sign that is out (`chooseAiSign`), done either way:
   *  a sign-out and a choice of course wait for it, for its cookie. */
  let signOut: Promise<void> | null = null

  // v2: explicit active-course selection (decision 1). Since 2026-11-14 the
  // server holds it (`chooseCourse`); this is its mirror on the page.
  const activeCourseId = ref<number | null>(loadActiveCourseId())

  const isAuthenticated = computed(() => user.value !== null)
  const role = computed<Role | null>(() => user.value?.role ?? null)
  const isAdmin = computed(() => role.value === 'admin')
  const isEducator = computed(() => role.value === 'educator' || role.value === 'admin')
  const isParticipant = computed(() => role.value === 'participant')

  /** True when no course is active -> resolver uses PRESET styles only (P3). */

  // Persist the active-course selection across reloads.
  watch(activeCourseId, (id) => {
    try {
      if (id === null) localStorage.removeItem(ACTIVE_COURSE_KEY)
      else localStorage.setItem(ACTIVE_COURSE_KEY, String(id))
    } catch {
      /* localStorage unavailable (private mode) — selection is in-memory only. */
    }
  })

  /**
   * A participant's material goes when the participant does.
   *
   * The Crossmodal Lab's two picture instruments share ONE uploaded photograph
   * for the length of the tab (composables/useCrossmodalPicture.ts), which is
   * what lets the same picture be read twice. A workshop machine is handed on
   * between participants, and nothing put that picture away: the next
   * participant found the last one's photograph standing in the field, with
   * ImageBind Guidance's trigger live on it (2026-09-05). A change of course is
   * a change of group even where the sign-in did not change.
   */
  watch(activeCourseId, () => {
    clearCrossmodalPicture()
  })

  /** Explicitly pick the active course, or null for "no course / presets only". */
  function setActiveCourse(id: number | null): void {
    activeCourseId.value = id
  }

  /** One question to /api/auth/me: its answer; `unknown` where the answer
   *  does not read the session (the request failed, the body is no answer of
   *  /api/auth/me, or the server could not check the place session and says
   *  `unverified`); `stale` where a sign-in or a sign-out on this page came
   *  between. While one is under way nothing is asked. */
  async function askMe(): Promise<MeAnswer | 'unknown' | 'stale'> {
    if (signing > 0) return 'stale'
    const asked = sessions
    const question = new AbortController()
    questions.add(question)
    let data: unknown
    try {
      ({ data } = await axios.get(`${apiBase()}/api/auth/me`, {
        withCredentials: true,
        signal: question.signal,
      }))
    } catch {
      data = undefined
    } finally {
      questions.delete(question)
    }
    if (asked !== sessions) return 'stale'
    return isMeAnswer(data) && !data.unverified ? data : 'unknown'
  }

  /** Call once on app init to restore a server session.
   *  P1: /api/auth/me now also returns the session's course_id (a participant's
   *  fixed binding, or the educator's chosen active course). A participant is
   *  server-pinned to exactly one course, so we honour the server value.
   *  An answer that could not read the session changes nothing, and the next
   *  check asks again; one to a question sent before a sign-in or a sign-out
   *  on this page is dropped (2026-09-24). */
  async function fetchMe(): Promise<void> {
    const data = await askMe()
    if (data === 'stale') return
    if (data === 'unknown') {
      sessionUnknown = true
      return
    }
    take(data)
  }

  /** The page takes over what an answer of /api/auth/me says. */
  function take(data: MeAnswer): void {
    sessions++
    sessionUnknown = false
    const was = user.value
    if (!same(user.value, data.user)) user.value = data.user
    place.value = data.user?.role === 'participant' ? (data.place ?? null) : null
    const agreed: TermsAgreement | null = data.user ? (data.terms ?? null) : null
    if (!same(terms.value, agreed)) terms.value = agreed
    const held = data.user ? (data.password ?? null) : null
    if (!same(password.value, held)) password.value = held
    aiSign.value = data.ai_sign ?? null
    ownAiSign.value = data.own_ai_sign ?? null
    printBand.value = data.print_band ?? null
    ownPrintBand.value = data.own_print_band ?? null
    outputLimits.value = data.output_limits ?? null
    ownOutputLimits.value = data.own_output_limits ?? null
    courseClosed.value = !data.user && data.course_closed === true
    if (was !== null && !data.user) sessionLost.value++
    if (!data.user) {
      // No session, no course. A place session ends on the server when its
      // course closes or its code is replaced; the course it was bound to
      // must not stay behind in this browser as the active scope.
      activeCourseId.value = null
      course.value = null
    } else {
      // The row of an ended place goes when the server answers with that
      // place again (its code entered in another tab). Another account in this
      // browser leaves it standing until it is acted on
      // (components/PlaceSignInEnded.vue).
      const placeBack = endedPlace.value === null
        || (data.user.role === 'participant' && data.user.id === endedAccount
          && (data.place ?? null) === endedPlace.value)
      if (placeBack) {
        placeEnded = false
        endedPlace.value = null
        endedAccount = null
      }
      // The server holds the course of every session: a place's fixed
      // binding, or the course a leader chose (2026-11-14), null for a
      // leader's own use. A choice the server has ended (the course is gone,
      // the account no longer leads it) ends here as well, and so does one
      // made in another tab; the safety gate follows the course.
      if (typeof data.course_id !== 'undefined' && data.course_id !== activeCourseId.value) {
        activeCourseId.value = data.course_id
        void useSafetyLevelStore().fetchLevel()
      }
      const named: ActiveCourse | null = data.course ?? null
      if (!same(course.value, named)) course.value = named
    }
  }

  /** Whether the server still holds the course this page shows for a leader
   *  or an admin (2026-11-14). Flask writes the session cookie again with
   *  every answer, from the session its request carried: a request sent
   *  before a choice of course and answered after it puts the session before
   *  back into this browser. The page learns it here and shows what the
   *  server holds. Asked by the same interval as the place check
   *  (composables/usePlaceSessionCheck.ts); with `again`, one question goes
   *  out even while another is out, as there. */
  function checkLeaderSession(again = false): Promise<void> {
    if (!isEducator.value) return Promise.resolve()
    if (leaderCheck !== null && !again) return leaderCheck
    const check: Promise<void> = fetchMe().finally(() => {
      if (leaderCheck === check) leaderCheck = null
    })
    leaderCheck = check
    return check
  }

  /** Whether the server still holds this device's place (2026-09-24). The
   *  server ends the sign-in when the place's code is replaced or its access
   *  ended, when the course closes (no approved date runs, it is archived or
   *  deleted), and when the account is no longer an active participant
   *  (lab/auth_service.py); a sign-in or a sign-out in another tab of this
   *  browser ends it for this page as well. The page learns it here. It only
   *  records the end: the page stays as it is, and
   *  components/PlaceSignInEnded.vue says so.
   *
   *  A page that knows no place and could not read its session asks for the
   *  session here, and so does one whose course is closed (`courseClosed`)
   *  until the course opens again. One question is out at a time; with `again`, as the
   *  interval asks, one goes out even while another is out, so that a
   *  question that never comes back holds none after it. */
  function checkPlaceSession(again = false): Promise<void> {
    if (placeEnded) return Promise.resolve()
    const knows = isParticipant.value && place.value !== null
    // A participant without a place number is asked for its session as well;
    // checkLeaderSession asks for leaders and admins.
    if (!knows && !sessionUnknown && !isParticipant.value && !courseClosed.value) {
      return Promise.resolve()
    }
    if (placeCheck !== null && !again) return placeCheck
    const check: Promise<void> = (knows ? askPlace() : fetchMe()).finally(() => {
      if (placeCheck === check) placeCheck = null
    })
    placeCheck = check
    return check
  }

  /** The sign-in holds while the server answers with the same account at the
   *  same place: every place has an account of its own, and every course
   *  numbers its places from 1. A course that is closed now ends no place:
   *  the sign-in waits for it (`courseClosed`). */
  async function askPlace(): Promise<void> {
    const was = user.value
    const at = place.value
    const data = await askMe()
    if (data === 'stale' || data === 'unknown') return
    if (data.user?.role === 'participant' && data.user.id === was?.id && data.place === at) {
      // The leader switches the AI sign while the course is at work.
      aiSign.value = data.ai_sign ?? null
      printBand.value = data.print_band ?? null
      outputLimits.value = data.output_limits ?? null
      return
    }
    if (!data.user && data.course_closed === true) {
      take(data)
      return
    }
    placeEnded = true
    endedAccount = was?.id ?? null
    endedPlace.value = at
  }

  /** A request of this page was answered 401 `sign_in_required`
   *  (lib/signInLapse.ts): the server is asked who is signed in. Where nobody
   *  is, `sessionLost` counts up and App.vue sends the page to the sign-in.
   *  One question at a time; a page that knows no sign-in asks nothing. */
  function checkSignIn(): Promise<void> {
    if (user.value === null) return Promise.resolve()
    if (signInCheck !== null) return signInCheck
    const check: Promise<void> = fetchMe().finally(() => {
      if (signInCheck === check) signInCheck = null
    })
    signInCheck = check
    return check
  }

  /** Whether the last answer could not read the session (`askMe`): the
   *  router asks once more before it sends a page to the sign-in. */
  function sessionUnreadable(): boolean {
    return sessionUnknown
  }

  /** "Close" on the row: the row goes, and the page stays as it is. Where
   *  another account holds this browser now, its own place is checked from
   *  here on; the ended account is asked nothing more. */
  function dismissEndedPlace(): void {
    endedPlace.value = null
    if (user.value !== null && user.value.id !== endedAccount) {
      placeEnded = false
      endedAccount = null
    }
  }

  /** Before a sign-in or a sign-out goes out, the questions still out are
   *  called off, and what they bring belongs to the session before. Flask
   *  sets the cookie of a permanent session again with every answer, from
   *  the session the request carried: an answer that came in after the
   *  sign-in or the sign-out would put the session before back into this
   *  browser. */
  function beginSigning(): void {
    signing++
    sessions++
    forgetCsrfToken()
    for (const question of questions) question.abort()
  }

  /** A sign-in or a sign-out on this page has come back: a new session, at `at`. */
  function newSession(at: number | null): void {
    sessions++
    sessionUnknown = false
    placeEnded = false
    endedAccount = null
    endedPlace.value = null
    courseClosed.value = false
    place.value = at
  }

  /** A sign-in with a password. The server signs an account in only with its
   *  agreement to the conditions of use (devserver/my_app/lab/terms.py): where
   *  it has not agreed to the version that stands, the answer is 409
   *  `terms_required` with the version, and `termsRequired` holds it until the
   *  sign-in is asked again with `consent`. */
  async function login(identifier: string, password: string, consent?: TermsConsent): Promise<boolean> {
    loading.value = true
    error.value = null
    retryAfter.value = null
    passwordChange.value = null
    beginSigning()
    try {
      const body: Record<string, string> = { identifier, password }
      if (consent) {
        body.accept_terms = consent.version
        body.language = consent.language
      }
      const { data } = await axios.post(
        `${apiBase()}/api/auth/login`,
        body,
        { withCredentials: true },
      )
      user.value = data.user
      termsRequired.value = null
      newSession(null)
      // The server drops the course of whatever session this browser held,
      // a place session included (auth_service.login_user), and with it that
      // course's safety level; the scope and the gate here follow it. A
      // leader chooses a course afterwards (Entscheid 1), in the sign-in
      // field of the header.
      setActiveCourse(null)
      course.value = null
      aiSign.value = ownAiSign.value = data.ai_sign ?? null
      printBand.value = ownPrintBand.value = data.print_band ?? null
      outputLimits.value = ownOutputLimits.value = data.output_limits ?? null
      await useSafetyLevelStore().fetchLevel()
      return true
    } catch (e: any) {
      const answer = e?.response?.data
      if (e?.response?.status === 409 && answer?.error === 'terms_required'
          && typeof answer.terms_version === 'string') {
        // The password holds; the conditions come first.
        termsRequired.value = answer.terms_version
      } else if (e?.response?.status === 409 && answer?.error === 'password_change_required'
          && typeof answer.token === 'string') {
        // The password holds and was chosen by the admin: the account sets
        // its own first (devserver/my_app/routes/auth_routes.py, `login`).
        passwordChange.value = answer.token
      } else {
        error.value = answer?.error ?? 'Login failed'
        // The address has spent its budget of wrong passwords
        // (devserver/my_app/lab/login_attempts.py); the wait is the server's.
        if (typeof answer?.retry_after === 'number') retryAfter.value = answer.retry_after
      }
      // A refused sign-in leaves the session as it was, on the server and
      // here; where no answer came, the next check reads it again.
      sessionUnknown = true
      return false
    } finally {
      loading.value = false
      signing--
    }
  }

  /** Participant entry (2026-09-23): a device enters with the code of one of
   *  its course's places. On success the server pins the session to that one
   *  course; we mirror it into activeCourseId so the whole app is scoped to that
   *  course. A refused code leaves the server's reason in `error`
   *  (`invalid_code`, `access_closed`, `too_many_attempts` with the wait in
   *  `retryAfter`), which the login view puts into words. */
  async function participantLogin(code: string): Promise<boolean> {
    loading.value = true
    error.value = null
    retryAfter.value = null
    beginSigning()
    try {
      const { data } = await axios.post(
        `${apiBase()}/api/auth/participant-login`,
        { code },
        { withCredentials: true },
      )
      user.value = data.user
      newSession(data.place ?? null)
      if (data.course?.id != null) activeCourseId.value = data.course.id
      course.value = data.course?.id != null
        ? {
            id: data.course.id,
            name: data.course.name,
            together_profile: data.course.together_profile ?? 'workshop',
          }
        : null
      aiSign.value = data.ai_sign ?? null
      ownAiSign.value = null
      printBand.value = data.print_band ?? null
      ownPrintBand.value = null
      outputLimits.value = data.output_limits ?? null
      ownOutputLimits.value = null
      // The server has just pinned the session to this course, and the course
      // may enforce a stricter safety level than the installation. The gating
      // store read the level at app boot, before any of this — without a
      // refetch the interface would keep offering what the course forbids.
      await useSafetyLevelStore().fetchLevel()
      return true
    } catch (e: any) {
      error.value = e?.response?.data?.error ?? e?.message ?? 'Sign-in failed'
      // `too_many_attempts` (429) carries the seconds until the next attempt.
      const wait = Number(e?.response?.data?.retry_after ?? e?.response?.headers?.['retry-after'])
      retryAfter.value = Number.isFinite(wait) && wait > 0 ? Math.ceil(wait) : null
      // As with a refused leader sign-in: the session stays as it was.
      sessionUnknown = true
      return false
    } finally {
      loading.value = false
      signing--
    }
  }

  async function logout(): Promise<void> {
    // A choice of course still out goes first: its answer carries the cookie
    // of the signed-in session and would put it back after the sign-out.
    if (choiceOut !== null) await choiceOut
    if (signOut !== null) await signOut
    if (beforeChange.size) await sendWhatIsOut()
    beginSigning()
    try {
      await axios.post(`${apiBase()}/api/auth/logout`, {}, { withCredentials: true })
    } catch {
      /* ignore — clear client state regardless */
    } finally {
      signing--
    }
    user.value = null
    terms.value = null
    aiSign.value = ownAiSign.value = null
    printBand.value = ownPrintBand.value = null
    outputLimits.value = ownOutputLimits.value = null
    newSession(null)
    // What this participant brought with them goes with them — see the watch
    // above; said here as well, because a sign-out with no course active
    // changes nothing for that watch to answer.
    clearCrossmodalPicture()
    // Forget the active course on logout — the next user picks their own.
    setActiveCourse(null)
    course.value = null
    // The course binding is gone; the gate must follow it back up.
    await useSafetyLevelStore().fetchLevel()
  }

  /** The course a leader or an admin works in, or null for their own use
   *  ("Eigene Nutzung"), chosen in the sign-in field of the header
   *  (components/SignInField.vue). The server holds the choice
   *  (POST /api/auth/active-course) and answers as /api/auth/me does; the
   *  scope here and the safety gate follow its answer. Questions to
   *  /api/auth/me still out are called off first, as for a sign-in: an answer
   *  to one would bring the course before back.
   *
   *  Returns null when the course is chosen, else the cause as the server or
   *  the network gave it; a refused choice changes nothing here, and the
   *  next check reads the session again. */
  function chooseCourse(id: number | null): Promise<string | null> {
    const out = sendChoice(id)
    choiceOut = out
    void out.finally(() => {
      if (choiceOut === out) choiceOut = null
    })
    return out
  }

  async function sendChoice(id: number | null): Promise<string | null> {
    if (signOut !== null) await signOut
    if (beforeChange.size) await sendWhatIsOut()
    beginSigning()
    const mine = sessions
    // The gate's refusal (lib/signInLapse.ts) comes while nothing may be
    // asked; the session is read once the choice is done.
    let refused = false
    try {
      const answer = await axios.post(
        `${apiBase()}/api/auth/active-course`,
        { course_id: id },
        { withCredentials: true },
      )
      const data: unknown = answer.data
      if (mine !== sessions) {
        // A sign-out on this page came between; the page keeps to it.
        sessionUnknown = true
        return 'signed out'
      }
      if (!isMeAnswer(data) || !data.user) {
        sessionUnknown = true
        return `HTTP ${answer.status} ${String(answer.headers?.['content-type'] ?? '')}`.trim()
      }
      user.value = data.user
      newSession(null)
      activeCourseId.value = data.course_id ?? null
      course.value = data.course ?? null
      aiSign.value = data.ai_sign ?? null
      ownAiSign.value = data.own_ai_sign ?? null
      printBand.value = data.print_band ?? null
      ownPrintBand.value = data.own_print_band ?? null
      outputLimits.value = data.output_limits ?? null
      ownOutputLimits.value = data.own_output_limits ?? null
      // A course can only tighten the installation's level, and the own use
      // runs at that level: the gate follows either way.
      await useSafetyLevelStore().fetchLevel()
      return null
    } catch (e: any) {
      sessionUnknown = true
      refused = isSignInRequired(e?.response?.status, e?.response?.data)
      return String(e?.response?.data?.error ?? e?.message ?? e)
    } finally {
      signing--
      if (refused) void fetchMe()
    }
  }

  /** How what this account and its courses make carries the visible AI sign;
   *  null switches it off (POST /api/auth/ai-sign). Throws where the server
   *  or the network refuses it; the setting then stands as it did. */
  function chooseAiSign(form: AiSignForm | null): Promise<void> {
    return changeSetting('ai-sign', { form })
  }

  /** What the band under a printed picture says for this account and its
   *  courses; null switches it off (POST /api/auth/print-band). Throws as
   *  `chooseAiSign` does. */
  function choosePrintBand(parts: PrintBand): Promise<void> {
    return changeSetting('print-band', { parts })
  }

  /** How far the model chip of the Flow goes for this account and its courses
   *  (POST /api/auth/output-limits). Throws as `chooseAiSign` does. */
  function chooseOutputLimits(limits: OutputLimits): Promise<void> {
    return changeSetting('output-limits', { limits })
  }

  function changeSetting(route: string, body: object): Promise<void> {
    const out = sendSetting(route, body)
    const done = out.catch(() => undefined).finally(() => {
      if (signOut === done) signOut = null
    })
    signOut = done
    return out
  }

  async function sendSetting(route: string, body: object): Promise<void> {
    if (choiceOut !== null) await choiceOut
    beginSigning()
    const mine = sessions
    let refused = false
    try {
      const answer = await axios.post(
        `${apiBase()}/api/auth/${route}`, body, { withCredentials: true },
      )
      if (!isMeAnswer(answer.data)) {
        throw new Error(`HTTP ${answer.status} ${String(answer.headers?.['content-type'] ?? '')}`.trim())
      }
      if (mine === sessions) take(answer.data)
    } catch (e: any) {
      sessionUnknown = true
      refused = isSignInRequired(e?.response?.status, e?.response?.data)
      throw e
    } finally {
      signing--
      if (refused) void fetchMe()
    }
  }

  return {
    user, loading, error, retryAfter, place, endedPlace, courseClosed,
    activeCourseId, course, terms, termsRequired, passwordChange, password, sessionLost,
    aiSign, ownAiSign, chooseAiSign, printBand, ownPrintBand, choosePrintBand,
    outputLimits, ownOutputLimits, chooseOutputLimits,
    isAuthenticated, role, isAdmin, isEducator, isParticipant,
    setActiveCourse,
    fetchMe, login, participantLogin, logout, chooseCourse, checkPlaceSession, checkLeaderSession,
    checkSignIn, sessionUnreadable, dismissEndedPlace,
  }
})
