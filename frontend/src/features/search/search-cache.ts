import type { QueryClient } from '@tanstack/vue-query'

import type { SearchResult } from '@/api/client'

import type { SearchParams } from './search-query'

const ROOT_KEY = 'search'

export const searchKey = (params: SearchParams) => [ROOT_KEY, params] as const

/** Call after a document changed. */
export const invalidateSearches = (client: QueryClient) =>
  client.invalidateQueries({ queryKey: [ROOT_KEY] })

/** What recent searches revealed about a document. The API has no way to fetch one by id. */
export function findSearchedDocument(client: QueryClient, docId: string): SearchResult | undefined {
  return client
    .getQueriesData<SearchResult[]>({ queryKey: [ROOT_KEY] })
    .flatMap(([, results]) => results ?? [])
    .find((result) => result.doc_id === docId)
}
