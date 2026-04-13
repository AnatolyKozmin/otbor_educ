import WebApp from '@twa-dev/sdk'

const initData = () => WebApp.initData || ''

async function apiFetch(path: string, options: RequestInit = {}) {
  const headers = new Headers(options.headers)
  const id = initData()
  if (id) {
    headers.set('X-Telegram-Init-Data', id)
  }
  const res = await fetch(path, { ...options, headers })
  if (!res.ok) {
    let detail = res.statusText
    try {
      const j = await res.json()
      if (j.detail) detail = typeof j.detail === 'string' ? j.detail : JSON.stringify(j.detail)
    } catch {
      /* ignore */
    }
    throw new Error(detail)
  }
  return res.json() as Promise<unknown>
}

export type EventItem = {
  id: number
  title: string
  description: string
  starts_at: string
  location: string
  max_participants: number | null
  registered_count: number
  me_registered: boolean
}

export async function fetchEvents(): Promise<{ events: EventItem[] }> {
  return apiFetch('/api/events') as Promise<{ events: EventItem[] }>
}

export async function registerEvent(eventId: number): Promise<void> {
  await apiFetch(`/api/events/${eventId}/register`, { method: 'POST' })
}

export async function unregisterEvent(eventId: number): Promise<void> {
  await apiFetch(`/api/events/${eventId}/register`, { method: 'DELETE' })
}
