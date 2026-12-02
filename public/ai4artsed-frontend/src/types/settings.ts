/**
 * TypeScript interfaces for LLM Model Matrix settings
 *
 * Structure:
 * - Vision models are ALWAYS local
 * - LLM models can be local or cloud (provider-dependent)
 * - Matrix is split into 3 lookup tables: vision_preset, llm_presets, local_preset
 *   (one local preset for every card since UCD-613, #177)
 */

/** Model field identifiers - the ten model roles the settings surfaces configure */
export type ModelField =
  | 'STAGE1_TEXT_MODEL'
  | 'STAGE2_INTERCEPTION_MODEL'
  | 'STAGE2_OPTIMIZATION_MODEL'
  | 'STAGE3_MODEL'
  | 'CHAT_HELPER_MODEL'
  | 'PERSONA_MODEL'
  | 'RESONA_MODEL'
  | 'IMAGE_ANALYSIS_MODEL'
  | 'CODING_MODEL'
  | 'KNOWLEDGE_PROCESSING_MODEL'

/** Vision model fields (always local) */
export type VisionModelField = 'IMAGE_ANALYSIS_MODEL'

/** LLM model fields (can be local or cloud) */
export type LLMModelField = Exclude<ModelField, VisionModelField>

/** Row definition for matrix display */
export interface MatrixRow {
  field: ModelField
  label: string
}

/** Vision preset - the local vision models */
export interface VisionPreset {
  IMAGE_ANALYSIS_MODEL: string
}

/** LLM preset for cloud providers */
export interface CloudLLMPreset {
  label: string
  EXTERNAL_LLM_PROVIDER: string
  DSGVO_CONFORMITY: boolean
  models: Partial<Record<LLMModelField, string>>
}

/** LLM preset of the Local column */
export interface LocalLLMPreset {
  label: string
  EXTERNAL_LLM_PROVIDER: 'none'
  DSGVO_CONFORMITY: true
  models: Partial<Record<LLMModelField, string>>
}

/** New matrix structure with separated lookup tables */
export interface HardwareMatrix {
  /** Vision models (always local) */
  vision_preset: VisionPreset
  /** Cloud LLM presets by provider */
  llm_presets: Record<string, CloudLLMPreset>
  /** The one local LLM preset */
  local_preset: LocalLLMPreset
}

