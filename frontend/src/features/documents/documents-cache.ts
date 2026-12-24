import type { QueryClient } from '@tanstack/vue-query'

import { invalidateSearches } from '@/features/search/search-cache'

import type { DocumentFilters } from './documents-query'

const LIST_KEY = 'documents'

export const documentsKey = (filters: DocumentFilters) => [LIST_KEY, filters] as const
export const writersKey = ['writers'] as const
export const documentKey = (docId: string) => ['document', docId] as const

/** Call after a document was added, changed or deleted: lists and searches may show it. */
export async function invalidateDocuments(client: QueryClient): Promise<void> {
  await Promise.all([
    client.invalidateQueries({ queryKey: [LIST_KEY] }),
    client.invalidateQueries({ queryKey: writersKey }),
    invalidateSearches(client),
  ])
}
