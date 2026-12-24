import type { LocationQuery, LocationQueryRaw } from 'vue-router'

import type { SearchRequest } from '@/api/client'

/** The largest must not exceed retrieval.max_limit in config.yaml; a test checks that. */
export const RESULT_LIMITS = [5, 10, 20] as const
export const DEFAULT_LIMIT = 5

export type SearchParams = Required<{ [K in keyof SearchRequest]: NonNullable<SearchRequest[K]> }>

/** The search lives in the URL, so it survives a reload and can be shared. */
export function parseSearch(query: LocationQuery): SearchParams {
  const limit = Number(query.limit)
  return {
    query: text(query.q).trim(),
    category: text(query.category).trim().toLowerCase(),
    limit: RESULT_LIMITS.find((allowed) => allowed === limit) ?? DEFAULT_LIMIT,
  }
}

export function searchToQuery({ query, category, limit }: SearchParams): LocationQueryRaw {
  return {
    q: query,
    ...(category && { category }),
    ...(limit !== DEFAULT_LIMIT && { limit }),
  }
}

function text(value: LocationQuery[string] | undefined): string {
  return typeof value === 'string' ? value : ''
}
