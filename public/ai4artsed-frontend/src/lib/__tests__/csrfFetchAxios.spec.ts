import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import axios, { type InternalAxiosRequestConfig } from 'axios'
import {
  CSRF_HEADER, apiBase, forgetCsrfToken, installCsrfAxios, installCsrfFetch, needsCsrf,
} from '@/services/labApi'

// The session's token against cross-site requests (services/labApi.ts,
// UCD-591 F2.1): which requests carry it, and how fetch and axios attach it,
// ask for it, and send a request refused for an old token once more.

function tokens(...answers: Array<string | null>) {
  return vi.spyOn(axios, 'get').mockImplementation(async () => {
    const token = answers.length > 1 ? answers.shift()! : answers[0]!
    if (token === null) throw Object.assign(new Error('401'), { response: { status: 401 } })
    return { data: { csrf_token: token } }
  })
}

function refusal(): Response {
  return new Response(JSON.stringify({ error: 'csrf_token_invalid' }), { status: 403 })
}

function sentToken(init: RequestInit | undefined): string | null {
  return new Headers(init?.headers).get(CSRF_HEADER)
}

beforeEach(() => forgetCsrfToken())
afterEach(() => vi.restoreAllMocks())

describe('the requests that carry the token', () => {
  it('are the changing methods to this origin or to apiBase()', () => {
    expect(needsCsrf('POST', '/api/settings/')).toBe(true)
    expect(needsCsrf('put', '/api/courses/1')).toBe(true)
    expect(needsCsrf('PATCH', `${apiBase()}/api/admin/users/3`)).toBe(true)
    expect(needsCsrf('DELETE', '/api/favorites/run_1')).toBe(true)
    expect(needsCsrf('POST', '/api/auth/password')).toBe(true)
  })

  it('leave out reading methods, other origins, and the requests of the sign-in', () => {
    expect(needsCsrf('GET', '/api/settings/')).toBe(false)
    expect(needsCsrf(undefined, '/api/settings/')).toBe(false)
    expect(needsCsrf('HEAD', '/api/settings/')).toBe(false)
    expect(needsCsrf('POST', 'https://elsewhere.example/api/settings/')).toBe(false)
    expect(needsCsrf('POST', '/api/auth/csrf')).toBe(false)
    expect(needsCsrf('POST', '/api/auth/login')).toBe(false)
    expect(needsCsrf('POST', `${apiBase()}/api/auth/participant-login`)).toBe(false)
    expect(needsCsrf('POST', '/api/auth/password-link')).toBe(false)
    expect(needsCsrf('POST', '/api/auth/password-link/set')).toBe(false)
  })
})

describe('installCsrfFetch', () => {
  it('asks for the token once and sends it with every changing request', async () => {
    const asked = tokens('t1')
    const native = vi.fn(async (_input: RequestInfo | URL, _init?: RequestInit) => new Response('{}'))
    const target = { fetch: native as unknown as typeof fetch }
    installCsrfFetch(target)
    await target.fetch('/api/favorites', { method: 'POST', body: '{}' })
    await target.fetch('/api/favorites/run_1', { method: 'DELETE' })
    expect(asked).toHaveBeenCalledTimes(1)
    expect(sentToken(native.mock.calls[0]![1])).toBe('t1')
    expect(sentToken(native.mock.calls[1]![1])).toBe('t1')
  })

  it('keeps the headers of the caller', async () => {
    tokens('t1')
    const native = vi.fn(async (_input: RequestInfo | URL, _init?: RequestInit) => new Response('{}'))
    const target = { fetch: native as unknown as typeof fetch }
    installCsrfFetch(target)
    await target.fetch('/api/favorites', {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}',
    })
    const headers = new Headers(native.mock.calls[0]![1]?.headers)
    expect(headers.get('Content-Type')).toBe('application/json')
    expect(headers.get(CSRF_HEADER)).toBe('t1')
  })

  it('sends a held token in the same call, for keepalive while the page closes', async () => {
    tokens('t1')
    const native = vi.fn(async (_input: RequestInfo | URL, _init?: RequestInit) => new Response('{}'))
    const target = { fetch: native as unknown as typeof fetch }
    installCsrfFetch(target)
    await target.fetch('/api/favorites', { method: 'POST' })
    native.mockClear()
    const pending = target.fetch('/api/parrot/discard/rec_1', { method: 'POST', keepalive: true })
    expect(native).toHaveBeenCalledTimes(1)
    expect(native.mock.calls[0]![1]?.keepalive).toBe(true)
    expect(sentToken(native.mock.calls[0]![1])).toBe('t1')
    await pending
  })

  it('leaves reading requests and other origins alone', async () => {
    const asked = tokens('t1')
    const native = vi.fn(async (_input: RequestInfo | URL, _init?: RequestInit) => new Response('{}'))
    const target = { fetch: native as unknown as typeof fetch }
    installCsrfFetch(target)
    await target.fetch('/api/favorites')
    await target.fetch('https://elsewhere.example/api/favorites', { method: 'POST' })
    expect(asked).not.toHaveBeenCalled()
    expect(native.mock.calls[0]![1]).toBeUndefined()
    expect(sentToken(native.mock.calls[1]![1])).toBeNull()
  })

  it('asks again once and sends the request once more when the token was refused', async () => {
    const asked = tokens('old', 'new')
    const answers = [refusal(), new Response('{}', { status: 200 })]
    const native = vi.fn(async (_input: RequestInfo | URL, _init?: RequestInit) => answers.shift()!)
    const target = { fetch: native as unknown as typeof fetch }
    installCsrfFetch(target)
    const response = await target.fetch('/api/courses', { method: 'POST', body: '{}' })
    expect(response.status).toBe(200)
    expect(asked).toHaveBeenCalledTimes(2)
    expect(native).toHaveBeenCalledTimes(2)
    expect(sentToken(native.mock.calls[0]![1])).toBe('old')
    expect(sentToken(native.mock.calls[1]![1])).toBe('new')
  })

  it('hands a second refusal to the caller', async () => {
    tokens('old', 'new')
    const native = vi.fn(async (_input: RequestInfo | URL, _init?: RequestInit) => refusal())
    const target = { fetch: native as unknown as typeof fetch }
    installCsrfFetch(target)
    const response = await target.fetch('/api/courses', { method: 'POST', body: '{}' })
    expect(response.status).toBe(403)
    expect(await response.json()).toEqual({ error: 'csrf_token_invalid' })
    expect(native).toHaveBeenCalledTimes(2)
  })

  it('sends the request without a token where the session has none to give', async () => {
    tokens(null)
    const native = vi.fn(async (_input: RequestInfo | URL, _init?: RequestInit) => new Response('{}'))
    const target = { fetch: native as unknown as typeof fetch }
    installCsrfFetch(target)
    await target.fetch('/api/auth/logout', { method: 'POST' })
    expect(native).toHaveBeenCalledTimes(1)
    expect(sentToken(native.mock.calls[0]![1])).toBeNull()
  })
})

describe('installCsrfAxios', () => {
  function client(answer: (config: InternalAxiosRequestConfig) => number) {
    const sent: Array<string | null> = []
    const instance = axios.create({
      baseURL: '/',
      adapter: async (config) => {
        sent.push((config.headers.get(CSRF_HEADER) as string | undefined) ?? null)
        const status = answer(config)
        const data = status === 403 ? { error: 'csrf_token_invalid' } : {}
        const response = { status, statusText: '', data, headers: {}, config }
        if (status >= 400) {
          throw Object.assign(new Error(`Request failed with status code ${status}`), { config, response })
        }
        return response
      },
    })
    installCsrfAxios(instance)
    return { instance, sent }
  }

  it('sends the token with changing requests and not with reading ones', async () => {
    const asked = tokens('t1')
    const { instance, sent } = client(() => 200)
    await instance.get('/api/settings/')
    await instance.post('/api/settings/', {})
    await instance.delete(`${apiBase()}/api/favorites/run_1`)
    await instance.post('/api/auth/login', {})
    expect(sent).toEqual([null, 't1', 't1', null])
    expect(asked).toHaveBeenCalledTimes(1)
  })

  it('asks again once and sends the request once more when the token was refused', async () => {
    tokens('old', 'new')
    let calls = 0
    const { instance, sent } = client(() => (++calls === 1 ? 403 : 200))
    const response = await instance.post('/api/interception-prompts', {})
    expect(response.status).toBe(200)
    expect(sent).toEqual(['old', 'new'])
  })

  it('hands a second refusal to the caller', async () => {
    tokens('old', 'new')
    const { instance, sent } = client(() => 403)
    await expect(instance.post('/api/loras/register', {}))
      .rejects.toMatchObject({ response: { status: 403, data: { error: 'csrf_token_invalid' } } })
    expect(sent).toEqual(['old', 'new'])
  })
})
