import type { QueryClient } from '@tanstack/vue-query'

import type { SearchParams } from './search-query'

const ROOT_KEY = 'search'

export const searchKey = (params: SearchParams) => [ROOT_KEY, params] as const

/** Call after a document changed. */
export const invalidateSearches = (client: QueryClient) =>
  client.invalidateQueries({ queryKey: [ROOT_KEY] })
