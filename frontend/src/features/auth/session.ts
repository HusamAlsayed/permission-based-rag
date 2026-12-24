import { defineStore } from 'pinia'
import { computed, ref, shallowRef } from 'vue'
import { z } from 'zod'

import type { LoginResult } from '@/api/client'

import { hasPermission, type Permission } from './permissions'

const STORAGE_KEY = 'rag.session'

const sessionSchema = z.object({
  accessToken: z.string().min(1),
  expiresAt: z.iso.datetime({ offset: true }),
  roles: z.array(z.string()),
  email: z.string(),
})
type Session = z.infer<typeof sessionSchema>

export type SessionEndReason = 'signed-out' | 'expired'

/**
 * The signed-in user. Kept in sessionStorage: it survives a reload, but not the tab, and
 * other tabs cannot read it.
 */
export const useSessionStore = defineStore('session', () => {
  const session = shallowRef<Session | null>(null)
  const endReason = ref<SessionEndReason | null>(null)
  let expiryTimer: ReturnType<typeof setTimeout> | undefined

  const isActive = computed(() => session.value !== null)
  const accessToken = computed(() => session.value?.accessToken ?? null)
  const roles = computed(() => session.value?.roles ?? [])
  const email = computed(() => session.value?.email ?? '')

  function start(login: LoginResult, userEmail: string): void {
    activate({
      accessToken: login.access_token,
      expiresAt: login.expires_at,
      roles: login.roles,
      email: userEmail,
    })
    sessionStorage.setItem(STORAGE_KEY, JSON.stringify(session.value))
  }

  function restore(): void {
    const stored = readStored()
    if (stored) activate(stored)
    endIfExpired()
  }

  function end(reason: SessionEndReason): void {
    clearTimeout(expiryTimer)
    sessionStorage.removeItem(STORAGE_KEY)
    endReason.value = reason
    session.value = null
  }

  /** Timers stall while a computer sleeps, so navigation checks the clock as well. */
  function endIfExpired(): void {
    if (session.value && remainingMs(session.value) <= 0) end('expired')
  }

  /** A late reply to an old token must not end a session that has started since. */
  function rejectToken(token: string): void {
    if (token === accessToken.value) end('expired')
  }

  function can(permission: Permission): boolean {
    return hasPermission(roles.value, permission)
  }

  function activate(next: Session): void {
    clearTimeout(expiryTimer)
    session.value = next
    endReason.value = null
    expiryTimer = setTimeout(endIfExpired, Math.max(remainingMs(next), 0))
  }

  return {
    isActive,
    accessToken,
    roles,
    email,
    endReason,
    start,
    restore,
    end,
    endIfExpired,
    rejectToken,
    can,
  }
})

function remainingMs(session: Session): number {
  return Date.parse(session.expiresAt) - Date.now()
}

function readStored(): Session | null {
  const raw = sessionStorage.getItem(STORAGE_KEY)
  if (raw === null) return null
  try {
    return sessionSchema.parse(JSON.parse(raw))
  } catch {
    sessionStorage.removeItem(STORAGE_KEY)
    return null
  }
}
