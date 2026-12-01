/**
 * The model this installation runs a role on (useModelRegister.configuredModel),
 * and the alias `@active_coding_model` reading it where the caller names no
 * coding model of its own.
 */
import { describe, it, expect, vi, afterEach, beforeEach } from 'vitest'

const PROFILES = {
  roles: ['code_media_generation'],
  place_roles: {},
  families: {
    fam: { maker: 'Maker', country: 'US', modality: 'language', disclosed: false, consent: 'unknown',
           license: '', sources: [], variants: ['coder-a', 'coder-b'] },
  },
  variants: {
    'coder-a': { name: 'Coder A', family_id: 'fam', note_key: 'coder_a_note' },
    'coder-b': { name: 'Coder B', family_id: 'fam', note_key: null },
  },
  aliases: { p5js_code: '@active_coding_model' },
}

/** Stands in for `useI18n().t`: answers the key it is asked for. */
const t = (key: string) => `t:${key}`

const CONFIGURED = { together: 'p/talker', contesting: 'p/persona', coding: 'p/coder-a', help: '' }

beforeEach(() => {
  vi.stubGlobal('fetch', vi.fn(() => Promise.resolve({
    ok: true, json: async () => ({ models: {}, lineups: {}, profiles: PROFILES, configured: CONFIGURED }),
  })))
})

afterEach(() => {
  vi.unstubAllGlobals()
  vi.resetModules()
})

describe('configuredModel', () => {
  it('answers each slot, and nothing while the register has not arrived', async () => {
    const { configuredModel, registerLoaded } = await import('../useModelRegister')
    expect(configuredModel('together')).toBe('')
    await registerLoaded()
    expect(configuredModel('together')).toBe('p/talker')
    expect(configuredModel('contesting')).toBe('p/persona')
    expect(configuredModel('coding')).toBe('p/coder-a')
    expect(configuredModel('help')).toBe('')
  })

  it('lets the coding alias fall back to the configured coding model', async () => {
    const { resolveVariantKey, profileFor, registerLoaded } = await import('../useModelRegister')
    await registerLoaded()
    expect(resolveVariantKey('p5js_code')).toBe('coder-a')
    expect(profileFor('p5js_code', t)?.name).toBe('Coder A')
  })

  it('reads every sentence through vue-i18n keys', async () => {
    const { profileFor, roleFor, registerLoaded } = await import('../useModelRegister')
    await registerLoaded()
    const a = profileFor('coder-a', t)
    expect(a?.variantNote).toBe('t:docs.modelVariants.coder_a_note')
    expect(a?.family?.title).toBe('t:docs.modelFamilies.fam_name')
    expect(a?.family?.makerPurpose).toBe('t:docs.modelFamilies.fam_purpose')
    expect(a?.family?.sourcesShort).toBe('t:docs.modelFamilies.fam_sources')
    expect(profileFor('coder-b', t)?.variantNote).toBeUndefined()
    expect(roleFor('code_media_generation', t)).toEqual({
      id: 'code_media_generation',
      label: 't:docs.modelRoles.code_media_generation_name',
      whatHappens: 't:docs.modelRoles.code_media_generation_process',
      whatDiffers: 't:docs.modelRoles.code_media_generation_differences',
    })
    expect(roleFor('unknown_role', t)).toBeNull()
  })

  it('keeps a coding model the caller names over the configured one', async () => {
    const { resolveVariantKey, registerLoaded } = await import('../useModelRegister')
    await registerLoaded()
    expect(resolveVariantKey('p5js_code', 'p/coder-b')).toBe('coder-b')
  })
})
