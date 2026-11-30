/**
 * Two causes a language model comparison ended on without naming them
 * (platform test 2026-09-27): both came out as "Something went wrong".
 *
 *   - a cloud provider refusing for the moment → the streaming client's
 *     "API Error: 429"
 *   - the repetition guard stopping a local model → "finish_reason=repetition"
 *
 * The strings are the ones the backend logged for those runs, shortened and
 * with the model names replaced, behind the prefixes the pipeline executor
 * puts in front of them (schemas/engine/pipeline_executor.py, "Step … failed:"
 * and "Backend error:").
 */
import { describe, it, expect } from 'vitest'
import { setActivePinia, createPinia } from 'pinia'
import { classifyError, failureKey } from '../useGenerationStream'

setActivePinia(createPinia())

const RATE_LIMITED =
  'Step step_1_manipulate failed: Backend error: API Error: 429\n' +
  '{"error":{"message":"litellm.RateLimitError: RateLimitError: OpenrouterException - ' +
  '{\\"error\\":{\\"message\\":\\"Provider returned error\\",\\"code\\":429,\\"metadata\\":' +
  '{\\"raw\\":\\"a-provider/a-model is temporarily rate-limited upstream. ' +
  'Please retry shortly\\"}}}","type":"throttling_error","param":null,"code":"429"}}'

const REPEATED =
  'Step step_1_manipulate failed: Backend error: LLM returned no answer for a-local-model: ' +
  '18269 chars of thinking and no content (finish_reason=repetition)'

describe('causes a language model run ends on', () => {
  it('reads a provider rate limit as rate_limited', () => {
    expect(classifyError(RATE_LIMITED)).toBe('rate_limited')
    expect(failureKey('error', RATE_LIMITED)).toBe('generationError.causeRateLimited')
  })

  it('reads a stop by the repetition guard as repetition', () => {
    expect(classifyError(REPEATED)).toBe('repetition')
    expect(failureKey('error', REPEATED)).toBe('generationError.causeRepetition')
  })

  it('leaves the platform refusing a second run on the same device as busy', () => {
    expect(classifyError('Your previous generation is still running')).toBe('busy')
  })
})

/**
 * #178 B12: the interception's failures as the Flow page receives them
 * ("Interception failed: …", schema_pipeline_routes.py): a cloud provider with
 * no key on this installation (openai_style_stream.py, backend_router.py), and
 * a local model that did not answer (LocalModelError, llm_client.py).
 */
describe('causes an interception ends on', () => {
  it('reads a missing provider key as no_key', () => {
    for (const message of [
      'Interception failed: mistral API Key not configured',
      "Backend error: Mistral API key not found. Set MISTRAL_API_KEY or create 'mistral.key' in devserver root.",
    ]) {
      expect(classifyError(message)).toBe('no_key')
      expect(failureKey('error', message)).toBe('generationError.causeNoKey')
    }
  })

  it('reads a local model that did not answer as local_failed, whatever its cause', () => {
    const message =
      'Interception failed: local model qwen3.5:9b did not answer: ComfyUI not reachable'
    expect(classifyError(message)).toBe('local_failed')
    expect(failureKey('error', message)).toBe('generationError.causeLocalModel')
  })
})
