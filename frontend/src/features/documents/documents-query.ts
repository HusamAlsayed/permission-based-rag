import type { LocationQuery, LocationQueryRaw } from 'vue-router'

import { queryString, queryStrings } from '@/shared/route-query'

export interface DocumentFilters {
  /** Text in the title. */
  search: string
  /** User id of the creator. */
  writer: string
  /** A document must have all of them. */
  tags: string[]
}

/** The filters live in the URL, so they survive a reload and can be shared. */
export function parseFilters(query: LocationQuery): DocumentFilters {
  const tags = queryStrings(query.tags).map((tag) => tag.trim().toLowerCase())
  return {
    search: queryString(query.search).trim(),
    writer: queryString(query.writer).trim(),
    tags: [...new Set(tags.filter(Boolean))],
  }
}

export function filtersToQuery({ search, writer, tags }: DocumentFilters): LocationQueryRaw {
  return {
    ...(search && { search }),
    ...(writer && { writer }),
    ...(tags.length > 0 && { tags }),
  }
}

export const hasFilters = ({ search, writer, tags }: DocumentFilters): boolean =>
  search !== '' || writer !== '' || tags.length > 0
