import { describe, expect, it } from 'vitest'

import { filtersToQuery, hasFilters, parseFilters } from './documents-query'

describe('document filters in the URL', () => {
  it('leaves out empty filters', () => {
    const none = { search: '', writer: '', tags: [] }
    expect(filtersToQuery(none)).toEqual({})
    expect(parseFilters({})).toEqual(none)
    expect(hasFilters(none)).toBe(false)
  })

  it('reads back what it wrote', () => {
    const filters = { search: 'playbook', writer: 'alice', tags: ['api', 'rollout'] }
    const query = { search: 'playbook', writer: 'alice', tags: ['api', 'rollout'] }
    expect(filtersToQuery(filters)).toEqual(query)
    expect(parseFilters(query)).toEqual(filters)
    expect(hasFilters(filters)).toBe(true)
  })

  it('accepts a single tag, and cleans up tags typed into the URL', () => {
    expect(parseFilters({ tags: 'api' }).tags).toEqual(['api'])
    expect(parseFilters({ tags: [' API ', 'api', '', null] }).tags).toEqual(['api'])
  })
})
