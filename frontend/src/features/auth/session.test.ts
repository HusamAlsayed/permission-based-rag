import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import type { LoginResult } from '@/api/client'

import { useSessionStore } from './session'

const HOUR = 3_600_000

function login(token = 'token', expiresInMs = HOUR): LoginResult {
  return {
    access_token: token,
    token_type: 'Bearer',
    expires_at: new Date(Date.now() + expiresInMs).toISOString(),
    roles: ['engineering'],
  }
}

beforeEach(() => {
  vi.useFakeTimers()
  setActivePinia(createPinia())
})

describe('session', () => {
  it('survives a reload', () => {
    useSessionStore().start(login(), 'alex@example.com')

    setActivePinia(createPinia())
    const reloaded = useSessionStore()
    reloaded.restore()

    expect(reloaded.accessToken).toBe('token')
    expect(reloaded.email).toBe('alex@example.com')
    expect(reloaded.can('documents.write')).toBe(true)
  })

  it('ends by itself when the token expires', () => {
    const session = useSessionStore()
    session.start(login(), 'alex@example.com')

    vi.advanceTimersByTime(HOUR - 1)
    expect(session.isActive).toBe(true)
    vi.advanceTimersByTime(1)

    expect(session.isActive).toBe(false)
    expect(session.endReason).toBe('expired')
    expect(sessionStorage).toHaveLength(0)
  })

  it('is not ended by the timer of an earlier session', () => {
    const session = useSessionStore()
    session.start(login('first', HOUR), 'alex@example.com')
    session.start(login('second', 2 * HOUR), 'alex@example.com')

    vi.advanceTimersByTime(HOUR)

    expect(session.accessToken).toBe('second')
  })

  it('ignores a rejected token that is no longer in use', () => {
    const session = useSessionStore()
    session.start(login('new'), 'alex@example.com')

    session.rejectToken('old')
    expect(session.isActive).toBe(true)
    session.rejectToken('new')
    expect(session.isActive).toBe(false)
  })

  it.each(['not json', '{"accessToken":"token"}'])('discards unusable stored data: %s', (raw) => {
    sessionStorage.setItem('rag.session', raw)
    const session = useSessionStore()
    session.restore()

    expect(session.isActive).toBe(false)
    expect(sessionStorage).toHaveLength(0)
  })
})
