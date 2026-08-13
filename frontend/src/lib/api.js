// Thin client for the Factory Manuals RAG API.
//
// In dev we talk to the backend DIRECTLY (CORS-enabled) instead of via the Vite
// proxy — the dev proxy buffers Server-Sent Events, which stalls token streaming.
// In a production build, calls are same-origin (`/api`). Override with VITE_API_BASE.
const BASE =
  import.meta.env.VITE_API_BASE ||
  (import.meta.env.DEV ? 'http://localhost:8000/api' : '/api')

export async function getHealth() {
  const res = await fetch(`${BASE}/health`)
  if (!res.ok) throw new Error(`Health check failed (${res.status})`)
  return res.json()
}

export async function listDocuments() {
  const res = await fetch(`${BASE}/documents`)
  if (!res.ok) throw new Error(`Could not load documents (${res.status})`)
  return res.json()
}

export async function uploadDocument(file) {
  const form = new FormData()
  form.append('file', file)
  const res = await fetch(`${BASE}/documents/upload`, { method: 'POST', body: form })
  const data = await res.json().catch(() => ({}))
  if (!res.ok) throw new Error(data.detail || `Upload failed (${res.status})`)
  return data
}

export async function deleteDocument(source) {
  const res = await fetch(`${BASE}/documents/${encodeURIComponent(source)}`, {
    method: 'DELETE',
  })
  if (!res.ok) {
    const data = await res.json().catch(() => ({}))
    throw new Error(data.detail || `Delete failed (${res.status})`)
  }
  return res.json()
}

// --- Semantic layer -------------------------------------------------------- //

export async function listMachines() {
  const res = await fetch(`${BASE}/semantic/machines`)
  if (!res.ok) throw new Error(`Could not load machines (${res.status})`)
  return res.json()
}

/** Ask the backend to structure free text into a proposed parameter table. */
export async function extractTable({ machineCode, text, name = null }) {
  const res = await fetch(`${BASE}/semantic/extract`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ machine_code: machineCode, text, name }),
  })
  const data = await res.json().catch(() => ({}))
  if (!res.ok) throw new Error(data.detail || `Extract failed (${res.status})`)
  return data
}

/** Persist a parameter table into the semantic layer. */
export async function saveParameterTable(table) {
  const res = await fetch(`${BASE}/semantic/parameters`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(table),
  })
  const data = await res.json().catch(() => ({}))
  if (!res.ok) throw new Error(data.detail || `Save failed (${res.status})`)
  return data
}

/**
 * Stream a chat answer over SSE. We use fetch (not EventSource) because the
 * request is a POST with a JSON body.
 *
 * callbacks: { onSources(list), onToken(text), onError(err), onDone(), signal }
 */
export async function streamChat({ question, history = [], topK = null, machine = null }, callbacks = {}) {
  const { onSources, onToken, onError, onDone, signal } = callbacks
  let ended = false
  const finish = () => {
    if (!ended) {
      ended = true
      onDone?.()
    }
  }

  try {
    const res = await fetch(`${BASE}/chat/stream`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question, history, top_k: topK, machine }),
      signal,
    })

    if (!res.ok || !res.body) {
      onError?.(new Error(`Request failed (${res.status})`))
      return finish()
    }

    const reader = res.body.getReader()
    const decoder = new TextDecoder()
    let buffer = ''

    for (;;) {
      const { done, value } = await reader.read()
      if (done) break
      buffer += decoder.decode(value, { stream: true })

      // SSE events are separated by a blank line. Handle CRLF, LF and CR.
      const chunks = buffer.split(/\r\n\r\n|\n\n|\r\r/)
      buffer = chunks.pop() ?? ''
      for (const chunk of chunks) {
        const evt = parseEvent(chunk)
        if (!evt) continue
        dispatch(evt, { onSources, onToken, onError })
      }
    }
  } catch (err) {
    if (err?.name !== 'AbortError') onError?.(err)
  } finally {
    finish()
  }
}

function dispatch(evt, { onSources, onToken, onError }) {
  try {
    if (evt.event === 'sources') onSources?.(JSON.parse(evt.data))
    else if (evt.event === 'token') onToken?.(JSON.parse(evt.data).text)
    else if (evt.event === 'error') onError?.(new Error(JSON.parse(evt.data).message))
    // 'done' is handled by stream completion in the finally block.
  } catch {
    /* ignore malformed event */
  }
}

function parseEvent(block) {
  let event = 'message'
  const data = []
  for (const line of block.split(/\r\n|\n|\r/)) {
    if (line.startsWith('event:')) event = line.slice(6).trim()
    else if (line.startsWith('data:')) data.push(line.slice(5).replace(/^ /, ''))
  }
  if (!data.length) return null
  return { event, data: data.join('\n') }
}
