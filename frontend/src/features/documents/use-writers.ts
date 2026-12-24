import { useQuery } from '@tanstack/vue-query'
import { computed } from 'vue'

import { useApi } from '@/api/client'

import { writersKey } from './documents-cache'

/** The people who wrote the documents the user may read. */
export function useWriters() {
  const api = useApi()
  const { data, isPending } = useQuery({
    queryKey: writersKey,
    queryFn: async ({ signal }) => (await api.listWriters(signal)).writers,
  })

  const names = computed(() => {
    const writers = data.value ?? []
    return new Map(
      writers.map(({ user_id, full_name }) => {
        if (full_name === null) return [user_id, user_id]
        const isShared = writers.filter((other) => other.full_name === full_name).length > 1
        return [user_id, isShared ? `${full_name} (${user_id.slice(0, 8)})` : full_name]
      }),
    )
  })

  /** Falls back to the id: names are a convenience, and must not keep documents from showing. */
  function writerName(userId: string): string {
    return names.value.get(userId) ?? (isPending.value ? '…' : userId)
  }
  return { names, writerName }
}
