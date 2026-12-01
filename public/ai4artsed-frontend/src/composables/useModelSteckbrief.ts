import { readonly, ref } from 'vue'

/**
 * Which model profile stands open, app-wide. ONE dialog for the whole
 * platform (`components/ModelSteckbrief.vue`, mounted once in `App.vue`);
 * every place that names a model opens it through `openModelSteckbrief`:
 * the button at the foot of a model's hover card (`InfoCardFacts`), the
 * small trigger beside a model select (`ModelInfoTrigger`), and the
 * provenance card under a result (`ModelProvenanceCard`).
 *
 * `modelKey` is any id the models layer resolves
 * (`useModelRegister.resolveVariantKey`); `roleId` the technical role the model
 * takes where it was opened (`profiles.roles`), shown first where given.
 */
export interface SteckbriefRequest {
  modelKey: string
  roleId?: string | null
  /** The configured coding model, for an output config that writes code
   *  (`@active_coding_model` in `profiles.aliases`). */
  activeCodingModel?: string | null
}

const current = ref<SteckbriefRequest | null>(null)

export function openModelSteckbrief(request: SteckbriefRequest): void {
  if (!request.modelKey) return
  current.value = { ...request }
}

export function closeModelSteckbrief(): void {
  current.value = null
}

export function useModelSteckbrief() {
  return {
    current: readonly(current),
    openModelSteckbrief,
    closeModelSteckbrief,
  }
}
