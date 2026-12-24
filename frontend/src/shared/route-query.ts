import type { LocationQuery } from 'vue-router'

type QueryValue = LocationQuery[string] | undefined

/** People edit URLs, so a parameter may be missing or repeated where one value is expected. */
export const queryString = (value: QueryValue): string => (typeof value === 'string' ? value : '')

export const queryStrings = (value: QueryValue): string[] =>
  [value].flat().filter((item) => typeof item === 'string')
