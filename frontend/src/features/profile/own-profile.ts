import { queryOptions, useQuery } from '@tanstack/vue-query'
import { computed } from 'vue'

import { useApi, type Api } from '@/api/client'
import { useSessionStore } from '@/features/auth/session'

import { initials } from './initials'

/** `email` keeps a reply that arrives after signing out away from the next user. */
export const photoQuery = (api: Api, email: string) =>
  queryOptions({
    queryKey: ['own-photo', email],
    queryFn: ({ signal }) => api.getPhoto(signal),
  })

/** How the signed-in user is shown. Without an answer from the API, their email has to do. */
export function useOwnAvatar() {
  const api = useApi()
  const session = useSessionStore()
  const { data: profile } = useQuery({
    queryKey: ['own-name', session.email],
    queryFn: ({ signal }) => api.getProfile(signal),
  })
  const { data: photo } = useQuery(photoQuery(api, session.email))

  return {
    photo: computed(() => photo.value?.photo ?? null),
    initials: computed(() =>
      initials(profile.value?.full_name ?? session.email.split('@', 1)[0] ?? ''),
    ),
  }
}
