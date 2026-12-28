/**
 * The quick guide, page by page, and which page belongs to an address.
 *
 * Texts, figures and register come generated from docs/ssot
 * (`generated/ssot_places_ui.json`, devserver/scripts/build_from_ssot.py), the
 * same source the printed guide is set from
 * (docs/handbuch_lehrkraefte/build_kurzanleitung_pdf.py). They are never
 * written here.
 */
import ssotUi from '../generated/ssot_places_ui.json'

export interface BiText {
  de: string
  en: string
}

export interface GuideBlock {
  chapter_key: string
  kicker_top: BiText
  kicker_sub: BiText
  title: BiText | null
  subtitle: BiText
  figure: { file: string; alt: BiText; caption: BiText }
  navigation: BiText
  intro: BiText
  steps: { label: BiText; text: BiText }[]
  further_reading: BiText
  /** On the page about the platform as a whole. */
  project_context?: BiText
  funding_notice?: BiText
}

export const helpInstruments = ssotUi.instruments
export type HelpInstrument = (typeof helpInstruments)[number]

/** The chapters of the guide, as its cover lists them. */
export const guideRegister: { chapter_key: string; title: BiText }[] = ssotUi.register

export interface GuidePage {
  /** `entry`, the id of a mode, or the id of a group of the Latent Lab. */
  id: string
  chapter: string
  guide: GuideBlock
  /** The instruments of a group; empty on every other page. */
  instruments: HelpInstrument[]
}

/** Every page, in the order of the printed guide. */
export const guidePages: GuidePage[] = [
  { id: 'entry', chapter: ssotUi.entry.chapter_key, guide: ssotUi.entry as GuideBlock, instruments: [] },
  ...ssotUi.work_areas.flatMap((area) => {
    const page: GuidePage = {
      id: area.id, chapter: area.chapter_key, guide: area as GuideBlock, instruments: [],
    }
    if (area.area !== 'latent_lab') return [page]
    return [
      page,
      ...ssotUi.groups.map((group) => ({
        id: group.id,
        chapter: group.chapter_key,
        guide: group as GuideBlock,
        instruments: helpInstruments.filter((item) => item.group_index === group.index),
      })),
    ]
  }),
]

export function pagesOfChapter(chapter: string): GuidePage[] {
  return guidePages.filter((page) => page.chapter === chapter)
}

/** The generated texts exist in German and English; every other language of
 *  the platform reads the English one. */
export function guideLanguage(locale: string): 'de' | 'en' {
  return locale === 'de' ? 'de' : 'en'
}

export function pickText(text: BiText | null | undefined, locale: string): string {
  if (!text) return ''
  return text[guideLanguage(locale)] || text.en || text.de || ''
}

export interface PlaceGuide {
  /** What the place is called. */
  title: BiText | null
  page: GuidePage
  /** Set where the address is one instrument of the Latent Lab: its page is
   *  the one of its group. */
  instrument: HelpInstrument | null
}

/** The page of an address; null where the guide has none (the settings, the
 *  course pages). */
export function guideFor(path: string): PlaceGuide | null {
  const place = path.replace(/\/+$/, '') || '/'
  const byId = (id: string): GuidePage => guidePages.find((page) => page.id === id)!
  if (place === '/') {
    const page = byId('entry')
    return { title: page.guide.title, page, instrument: null }
  }
  const instrument = helpInstruments.find((item) => item.route === place)
  if (instrument) {
    return { title: instrument.title, page: byId(instrument.group_id), instrument }
  }
  const area = ssotUi.work_areas.find(
    (item) => item.route === place || (item.aliases as string[]).includes(place),
  )
  if (!area) return null
  return { title: area.title, page: byId(area.id), instrument: null }
}
