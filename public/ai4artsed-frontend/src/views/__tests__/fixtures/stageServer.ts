/**
 * The server's side of a Together stage in a test: the route
 * `/api/resona/journal/<id>/board` (routes/resona_routes.py) keeps what is put
 * and answers it, one stage per conversation.
 */
export interface StageServer {
  /** The answer to a request for a stage, or null for any other request. */
  answer: (url: string, init?: RequestInit) => Response | null
  kept: Map<string, { board: unknown; revision: number }>
  puts: Array<{ journalId: string; body: Record<string, unknown> }>
}

export function stageServer(): StageServer {
  const kept = new Map<string, { board: unknown; revision: number }>()
  const puts: Array<{ journalId: string; body: Record<string, unknown> }> = []
  const json = (data: unknown) =>
    new Response(JSON.stringify(data), { status: 200, headers: { 'Content-Type': 'application/json' } })
  return {
    kept,
    puts,
    answer(url, init) {
      const m = String(url).match(/\/api\/resona\/journal\/([^/?]+)\/board/)
      if (!m) return null
      const journalId = decodeURIComponent(m[1]!)
      if ((init?.method ?? 'GET').toUpperCase() === 'PUT') {
        const body = JSON.parse(String(init?.body)) as Record<string, unknown>
        puts.push({ journalId, body })
        const revision = (kept.get(journalId)?.revision ?? 0) + 1
        kept.set(journalId, { board: body.board, revision })
        return json({ revision, owner: `stage-${journalId}` })
      }
      const now = kept.get(journalId)
      return json({ board: now?.board ?? null, revision: now?.revision ?? 0, held: false, owner: `stage-${journalId}` })
    },
  }
}
