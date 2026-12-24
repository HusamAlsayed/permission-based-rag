import { describe, expect, it } from 'vitest'

import { parseSearch, searchToQuery } from './search-query'

describe('search in the URL', () => {
  it('leaves out defaults', () => {
    expect(searchToQuery({ query: 'api', category: '', limit: 5 })).toEqual({ q: 'api' })
  })

  it('reads back what it wrote', () => {
    const search = { query: 'api', category: 'engineering', limit: 20 }
    expect(parseSearch({ q: 'api', category: 'engineering', limit: '20' })).toEqual(search)
    expect(searchToQuery(search)).toEqual({ q: 'api', category: 'engineering', limit: 20 })
  })

  it.each(['7', '-1', 'many', '1000'])('replaces the unsupported limit %s', (limit) => {
    expect(parseSearch({ q: 'api', limit })).toEqual({ query: 'api', category: '', limit: 5 })
  })
})
