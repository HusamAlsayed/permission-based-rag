import { userEvent } from '@testing-library/user-event'
import type { App } from 'vue'
import { createMemoryHistory } from 'vue-router'

import { createRagApp } from '@/app/create-app'

let mounted: { app: App; container: HTMLElement } | undefined

export const TEST_TOKEN = 'test-token'

export interface RenderOptions {
  /** Signs in with these roles. Leave out for a signed-out visitor. */
  roles?: string[]
  expiresInMs?: number
}

/** Mounts the real app, with its real router, stores and API client, at `path`. */
export async function renderApp(
  path: string,
  { roles, expiresInMs = 3_600_000 }: RenderOptions = {},
) {
  if (roles) {
    sessionStorage.setItem(
      'rag.session',
      JSON.stringify({
        accessToken: TEST_TOKEN,
        expiresAt: new Date(Date.now() + expiresInMs).toISOString(),
        roles,
        email: 'alex@example.com',
      }),
    )
  }
  const { app, router, session } = createRagApp({
    history: createMemoryHistory(),
    apiBaseUrl: window.location.origin,
  })
  const container = document.body.appendChild(document.createElement('div'))
  mounted = { app, container }
  await router.push(path)
  app.mount(container)
  return { router, session, user: userEvent.setup() }
}

export function unmountApp(): void {
  mounted?.app.unmount()
  mounted?.container.remove()
  mounted = undefined
}
