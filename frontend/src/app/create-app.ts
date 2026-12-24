/** Composition root: the one place where the app's parts are created and connected. */
import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { createPinia } from 'pinia'
import { createApp, watch } from 'vue'
import type { RouterHistory } from 'vue-router'

import { apiKey, createApi } from '@/api/client'
import { ApiError } from '@/api/errors'
import { useSessionStore } from '@/features/auth/session'

import App from './App.vue'
import { createAppRouter, loginLocation } from './router'

export interface AppOptions {
  history: RouterHistory
  apiBaseUrl: string
}

export function createRagApp({ history, apiBaseUrl }: AppOptions) {
  const pinia = createPinia()
  const session = useSessionStore(pinia)
  session.restore()

  const api = createApi({
    baseUrl: apiBaseUrl,
    getAccessToken: () => session.accessToken,
    onTokenRejected: session.rejectToken,
  })
  const queryClient = createQueryClient()
  const router = createAppRouter(history, session)

  // The single reaction to every way a session ends: sign-out, expiry, rejected token.
  watch(
    () => session.isActive,
    (isActive) => {
      if (isActive) return
      // Cached results are limited to what this user may see; the next one may see less.
      queryClient.clear()
      const route = router.currentRoute.value
      if (route.meta.access === 'public') return
      void router.replace(
        session.endReason === 'expired' ? loginLocation(route.fullPath) : loginLocation(),
      )
    },
  )

  const app = createApp(App)
    .use(pinia)
    .use(VueQueryPlugin, { queryClient })
    .use(router)
    .provide(apiKey, api)
  return { app, router, session }
}

function createQueryClient(): QueryClient {
  return new QueryClient({
    defaultOptions: {
      queries: {
        refetchOnWindowFocus: false,
        // Only failures that may pass by themselves are worth repeating.
        retry: (failures, error) =>
          failures < 2 &&
          error instanceof ApiError &&
          (error.status === 'NETWORK' || error.status === 'UNAVAILABLE'),
      },
    },
  })
}
