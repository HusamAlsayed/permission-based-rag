/**
 * The token travels in the URL fragment. Browsers never send that part to a server, so the
 * token stays out of access logs.
 */
import type { RouteLocationRaw } from 'vue-router'

export function invitationLocation(token: string): RouteLocationRaw {
  return { name: 'accept-invitation', hash: `#${new URLSearchParams({ token })}` }
}

export function invitationTokenFrom(hash: string): string | null {
  return new URLSearchParams(hash.replace(/^#/, '')).get('token') || null
}
