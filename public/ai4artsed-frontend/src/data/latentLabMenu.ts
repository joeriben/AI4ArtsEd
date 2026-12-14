/**
 * The Latent Lab column: its categories and the instruments under each, in
 * the order the column renders them. Read by views/latent_lab.vue, which draws
 * the column, and by components/docs/DocGuideLatentLab.vue, which lists the
 * same instruments in the documentation. One list, so the two cannot drift.
 */
type Translate = (key: string) => string

export type GroupId =
  | 'overview'
  | 'compare'
  | 'interception'
  | 'image'
  | 'textlab'
  | 'crossmodal'
  | 'lora'

/**
 * The twenty-two instruments, under the category each belongs to. The ids are
 * the ones the lab files already switch on, so their v-if chains are untouched;
 * `reenactment` is the one entry whose instrument was a page of its own.
 *
 * Compare stands first because it is the way in that asks least of a visitor,
 * and LoRA Training last because it asks most: it takes the graphics card for
 * one to three hours and nothing else can generate while it runs.
 */
/**
 * The four media marks. Every instrument carries one or two of
 * them, in ONE slot ahead of its label: which media that instrument takes in
 * or puts out (image, text, voice, audio). The overview carries HOME_ICON
 * below instead: it stands over the instruments and touches no medium.
 *
 * The picture file is the one the Canvas palette already hangs on its image
 * node (types/canvas.ts), so the column and the workspace say picture with the
 * same mark instead of two.
 */
// Three of the four are COMPOSED files, not plain downloads, and their names
// say so: Material Symbols' voice mark carries no frame at all, its audio mark
// is the one wide rectangle among four squares, and its picture mark is drawn
// on a 720 grid where the rest are 840, so it stood visibly smaller than its
// neighbours. All three now use the square frame that text already has, with
// only their contents scaled into it, which keeps every stroke in the family
// identical. The mouth in the voice mark is drawn; the set has none.
export const TEXT_ICON = 'font_download_120dp_E3E3E3_FILL0_wght400_GRAD0_opsz48.svg'
export const IMAGE_ICON = 'media-mark-image.svg'
export const VOICE_ICON = 'media-mark-voice.svg'
export const AUDIO_ICON = 'media-mark-audio.svg'

/**
 * The overview's mark: the house App.vue draws in the header for `/`, inside
 * the square frame the four media marks share, composed the way they are (see
 * the file's own comment). The way back to the map of the whole lab carries the
 * platform's own Home mark. Without a mark the entry stood in the column with
 * nothing in the slot the other rows fill, at the very top edge of the rail,
 * and visitors did not find it (2026-12-08).
 */
export const HOME_ICON = 'mark-home.svg'

export const GROUPS: { id: GroupId; items: { id: string; i18n?: string; root?: string; icons?: string[] }[] }[] = [
  {
    // Not a category and deliberately without a title in the column: one entry
    // that is about all twenty-two of the others — where in a run each of them
    // reaches in. A heading over it would have to name a category for a single
    // item, and would put the overview on the same level as the five labs.
    id: 'overview',
    items: [{ id: 'overview', i18n: 'latentLab.flowLogic.tab', icons: [HOME_ICON] }],
  },
  {
    // Labels here are flat strings under `compare.tabs`, not the `.label` /
    // `.short` pair the labs use — hence the per-item key on every entry.
    //
    // Cultural (Un)Known came over from the Image Lab, where it was called
    // Default Census. Guidance and Temperature is gone with its file: that
    // surface had failed and was removed. It was the surface Randomness had
    // become and it lasted a day.
    //
    // Within each category below, the instruments follow the order of an
    // inference run rather than an arbitrary list. The marks do NOT set it:
    // a mark says which media an entry touches, and nothing about where it
    // stands.
    id: 'compare',
    items: [
      // The order, with the category's name: Stereotype Analysis first, and
      // Mean Images third, in from the Diffusion Lab.
      { id: 'census', i18n: 'compare.tabs.census', icons: [IMAGE_ICON] },
      { id: 'model', i18n: 'compare.tabs.model', icons: [IMAGE_ICON] },
      // Its name and the line under it stay where the instrument was built,
      // under `latentLab.imageLab.tabs`. It carries that root instead of a key
      // of its own, so the move costs it neither.
      { id: 'mean', root: 'latentLab.imageLab.tabs', icons: [IMAGE_ICON] },
      { id: 'language', i18n: 'compare.tabs.language', icons: [IMAGE_ICON] },
      // Ein Bild geht hinein, Text kommt heraus. Zuvor stand dafuer das
      // Sprachsymbol allein, weil das Instrument keine Bilder macht; jetzt
      // stehen beide Marken in der Richtung des Laufs: Bild, dann Text.
      { id: 'vlm-analysis', i18n: 'compare.tabs.vlm-analysis', icons: [IMAGE_ICON, TEXT_ICON] },
      // In from the Transformers Lab on 2026-11-06, on the same root rule as
      // Mean Images. Bias Research 1 and 2 carry one name with a number: both
      // ask a model what it brings with it, the first by having it answer
      // questions that cannot be decided, the second by swapping a pronoun.
      { id: 'bias', root: 'latentLab.textLab.tabs', icons: [TEXT_ICON] },
      { id: 'coref', root: 'latentLab.textLab.tabs', icons: [TEXT_ICON] },
      { id: 'voice', i18n: 'compare.tabs.voice', icons: [VOICE_ICON] },
    ],
  },
  {
    // Eight from 2026-08-23, when Default Census went to Comparison and was
    // renamed there, and seven since 2026-09-19, when the Decomposition left
    // the platform. Its keys under `latentLab.imageLab.tabs.census` are read
    // by nobody now and are left standing: they are a name in ten languages,
    // and deleting them is a decision about the name, not about this list.
    // Mean Images went the same way, into Cultural Knowledge &
    // Stereotypes. Its name under `latentLab.imageLab.tabs.mean` stays
    // here and is read from there, so the move costs it neither its name nor
    // the line under it.
    id: 'image',
    items: [
      { id: 'fusion', icons: [IMAGE_ICON] }, { id: 'workbench', icons: [IMAGE_ICON] },
      { id: 'probing', icons: [IMAGE_ICON] }, { id: 'algebra', icons: [IMAGE_ICON] },
      { id: 'archaeology', icons: [IMAGE_ICON] },
      { id: 'attention', icons: [IMAGE_ICON] },
      { id: 'composable', icons: [IMAGE_ICON] },
    ],
  },
  {
    id: 'textlab',
    // The order follows the run: System Prompts and the Tokenizer act on what
    // goes INTO the model; Representation Engineering reads what is already
    // learned inside it.
    items: [
      { id: 'systemprompt', icons: [TEXT_ICON] },
      // System Prompts with the two axes exchanged (2026-10-27): one system
      // prompt, and the models that answer under it. It stands directly under
      // the instrument it was copied from, and it carries the name of the
      // Model Comparison above, which puts image models side by side as this
      // one puts language models (`compare.tabs.model`, translated in every
      // language).
      { id: 'systemprompt-models', i18n: 'compare.tabs.model', icons: [TEXT_ICON] },
      // Text geht hinein, Text kommt heraus - und nichts davon laeuft auf der
      // Grafikkarte: die Zerlegung liest eine Vokabeldatei (2026-08-26).
      { id: 'tokens', icons: [TEXT_ICON] },
      { id: 'repeng', icons: [TEXT_ICON] },
    ],
  },
  {
    id: 'crossmodal',
    items: [
      // Ein Prompt geht hinein, Klang kommt heraus.
      { id: 'synth', icons: [TEXT_ICON, AUDIO_ICON] },
      { id: 'reenactment', i18n: 'coverBand.modeTitle', icons: [AUDIO_ICON, TEXT_ICON] },
      { id: 'mmaudio', icons: [IMAGE_ICON, AUDIO_ICON] },
      { id: 'guidance', icons: [IMAGE_ICON, AUDIO_ICON] },
    ],
  },
  {
    // The platform's own central operation, put up as a repeatable series: one
    // line, one perspective, and the models that write it apart from one
    // another. In SHAPE it is a comparison, and it stood directly after Compare
    // for that reason until 2026-09-06. It stands here now, last before the
    // training, because it asks more of a visitor than the labs do: what it
    // varies is the step every other instrument runs through unseen, so it
    // presupposes them.
    id: 'interception',
    items: [
      // The picture beside a row is one image model's reading of the text,
      // not what is being examined — so this one carries the language mark
      // alone, like the VLM analysis above.
      { id: 'interception-models', icons: [TEXT_ICON] },
      // The same operation with the two axes exchanged: one template, and the
      // perspectives that write it apart from one another. It stands second
      // because the first is the one that shows WHAT the operation is.
      { id: 'interception-template', icons: [TEXT_ICON, IMAGE_ICON] },
      // The same operation asked about what a checklist calls beautiful and
      // ugly: one template, a checklist of properties set one by one, and a row
      // for every setting the series walks through, with the row it came from
      // above them. It stands third because it presupposes what the two before
      // it show.
      { id: 'interception-poles', icons: [TEXT_ICON, IMAGE_ICON] },
    ],
  },
  {
    id: 'lora',
    // Training first: it makes what the second instrument compares. Explorer
    // then puts a finished adapter through the four states of the protocol.
    items: [
      { id: 'lora', icons: [IMAGE_ICON] },
      { id: 'reach', icons: [IMAGE_ICON] },
    ],
  },
]

/**
 * Where a category's item labels live, for the categories that keep them in the
 * `.label` / `.short` shape. Compare does not: its five labels are flat strings,
 * so its items carry their own key and this table has no row for them.
 */
export const I18N_ROOT: Partial<Record<GroupId, string>> = {
  interception: 'latentLab.interception.tabs',
  image: 'latentLab.imageLab.tabs',
  textlab: 'latentLab.textLab.tabs',
  crossmodal: 'latentLab.crossmodal.tabs',
  lora: 'latentLab.loraLab.tabs',
}

export function labelFor(t: Translate, groupId: GroupId, item: { id: string; i18n?: string; root?: string }): string {
  if (item.i18n) return t(item.i18n)
  const root = item.root ?? I18N_ROOT[groupId]
  return root ? t(`${root}.${item.id}.label`) : item.id
}

export function shortFor(t: Translate, groupId: GroupId, item: { id: string; i18n?: string; root?: string }): string {
  if (item.i18n) return ''
  const root = item.root ?? I18N_ROOT[groupId]
  if (!root) return ''
  const key = `${root}.${item.id}.short`
  const text = t(key)
  return text === key ? '' : text
}
