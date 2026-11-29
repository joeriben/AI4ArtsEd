/**
 * The time of a course's date in the reader's language (2026-11-21): the
 * course page (views/educator/CourseEditor.vue) and the dashboard
 * (views/educator/EducatorDashboard.vue) write a date, and the span in which
 * two dates overlap, the same way.
 *
 * Every moment is written in the reader's time zone, and since 2026-11-22 the
 * zone is named with it: a course leader and the admin can sit in different
 * zones, and each reads the same date at a different hour.
 */

/** The short name of the reader's time zone at that moment ("MEZ", "GMT+1");
 *  empty where the browser names none. Winter and summer time can differ
 *  within one span. */
export function zoneText(iso: string, locale: string): string {
  try {
    const part = new Intl.DateTimeFormat(locale, { timeZoneName: 'short' })
      .formatToParts(new Date(iso))
      .find((p) => p.type === 'timeZoneName')
    return part?.value ?? ''
  } catch {
    return ''
  }
}

function zoned(text: string, iso: string, locale: string): string {
  const zone = zoneText(iso, locale)
  return zone ? `${text} ${zone}` : text
}

/** Day, month, year, hour and minute; with the time zone unless `zone` is false. */
export function momentText(iso: string, locale: string, zone = true): string {
  const text = new Date(iso).toLocaleString(locale, {
    day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit',
  })
  return zone ? zoned(text, iso, locale) : text
}

/** Hour and minute. */
export function timeText(iso: string, locale: string): string {
  return new Date(iso).toLocaleTimeString(locale, { hour: '2-digit', minute: '2-digit' })
}

function sameDay(a: Date, b: Date): boolean {
  return a.getFullYear() === b.getFullYear() && a.getMonth() === b.getMonth() && a.getDate() === b.getDate()
}

/** The start and the end of a span as text: the start with its day, the end
 *  with its day only where it ends on another day. With `timesOnly`, a span
 *  within one day is written as two times; that is the overlap of a date the
 *  reader has in front of them. The time zone stands after the end, and after
 *  the start as well where the start lies in another one. */
export function spanText(from: string, to: string, locale: string, timesOnly = false): { from: string; to: string } {
  let start: string
  let end: string
  if (sameDay(new Date(from), new Date(to))) {
    start = timesOnly ? timeText(from, locale) : momentText(from, locale, false)
    end = timeText(to, locale)
  } else {
    start = momentText(from, locale, false)
    end = momentText(to, locale, false)
  }
  const zoneTo = zoneText(to, locale)
  if (zoneText(from, locale) !== zoneTo) start = zoned(start, from, locale)
  return { from: start, to: zoneTo ? `${end} ${zoneTo}` : end }
}
