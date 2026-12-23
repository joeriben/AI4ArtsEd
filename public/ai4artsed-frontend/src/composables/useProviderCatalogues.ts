/**
 * What each provider lists for the key on this installation, live
 * (GET /api/settings/provider-models/<provider>): the entries under the fields
 * of the settings that name a language model. An entry is the path as the provider
 * publishes it. One request per provider, so each list stands as soon as its
 * provider has answered. Shared by the role fields and the model matrix.
 */
import { ref } from 'vue'

export interface ListedModel {
  /** The path as the provider publishes it, verbatim. */
  id: string
  /** False where the catalogue describes no text model (embedding, OCR, speech). */
  text: boolean
}

export interface ProviderCatalogue {
  /** Null while the answer is out, and where none arrived. */
  models: ListedModel[] | null
  /** Why none arrived. */
  error: string
}

const catalogues = ref<Record<string, ProviderCatalogue>>({})
let asking: Promise<unknown> = Promise.resolve()

async function ask(provider: string): Promise<ProviderCatalogue> {
  try {
    const response = await fetch(`/api/settings/provider-models/${provider}`, { credentials: 'include' })
    const data = await response.json().catch(() => null)
    if (!response.ok || !Array.isArray(data?.models)) {
      return { models: null, error: data?.error || `HTTP ${response.status}` }
    }
    return { models: data.models, error: '' }
  } catch (e) {
    return { models: null, error: (e as Error).message || String(e) }
  }
}

export function useProviderCatalogues() {
  /** Asks the lists of these providers; a provider left out has none any more. */
  async function load(providers: string[]) {
    catalogues.value = Object.fromEntries(
      providers.map(p => [p, catalogues.value[p] ?? { models: null, error: '' }]))
    asking = Promise.all(providers.map(async (p) => {
      const answer = await ask(p)
      catalogues.value = { ...catalogues.value, [p]: answer }
    }))
    await asking
  }

  /** Resolves once every list asked for has answered, and after `ms` at the
   *  latest: a provider that hangs holds no save up. */
  function arrived(ms: number): Promise<unknown> {
    return Promise.race([asking, new Promise(resolve => setTimeout(resolve, ms))])
  }

  /** The provider's own spelling of a path its list holds, '' where the list
   *  does not hold it, null where there is no list to look in. */
  function listed(provider: string, path: string): string | null {
    const models = catalogues.value[provider]?.models
    if (!models) return null
    const wanted = path.trim().toLowerCase()
    return models.find(m => m.id.toLowerCase() === wanted)?.id ?? ''
  }

  /** The entries a language role can take, by name. Not among them: a path that
   *  begins with the provider's own name ('openrouter/auto'), a choice among
   *  models, which a matrix cell would read as the platform id of 'auto'. */
  function textModels(provider: string): string[] {
    return (catalogues.value[provider]?.models ?? [])
      .filter(m => m.text && !m.id.startsWith(`${provider}/`)).map(m => m.id).sort((a, b) => a.localeCompare(b))
  }

  return { catalogues, load, arrived, listed, textModels }
}
