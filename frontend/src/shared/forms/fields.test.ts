import { describe, expect, it } from 'vitest'

import { optionalLabel, tagList } from './fields'

describe('tagList', () => {
  it('splits, normalizes and removes repeated tags', () => {
    expect(tagList.parse(' api, Rollout ,,API')).toEqual(['api', 'rollout'])
    expect(tagList.parse('')).toEqual([])
  })

  it('enforces the limits of the API', () => {
    const tags = (count: number) => Array.from({ length: count }, (_, i) => `t${i}`).join()
    expect(tagList.safeParse(tags(50)).success).toBe(true)
    expect(tagList.safeParse(tags(51)).success).toBe(false)
    expect(tagList.safeParse('x'.repeat(65)).success).toBe(false)
  })
})

describe('optionalLabel', () => {
  it('turns an empty input into null', () => {
    expect(optionalLabel.parse('  ')).toBeNull()
    expect(optionalLabel.parse(' Engineering ')).toBe('engineering')
  })
})
