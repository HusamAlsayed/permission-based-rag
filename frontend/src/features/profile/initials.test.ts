import { expect, it } from 'vitest'

import { initials } from './initials'

it.each([
  ['Alex Johnson', 'AJ'],
  ['  alex   van  johnson ', 'AJ'],
  ['Alex', 'AL'],
  ['alex.johnson', 'AJ'],
  ['E\u0301lodie', 'E\u0301L'],
  ['李小龙', '李小'],
  ['X', 'X'],
  ['', '?'],
])('shortens %j to %j', (name, expected) => {
  expect(initials(name)).toBe(expected)
})
