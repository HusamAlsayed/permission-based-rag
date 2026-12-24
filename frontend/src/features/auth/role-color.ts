/** Gives each role a colour of its own, the same everywhere. Decoration only: names carry it. */
const HUES: ReadonlyMap<string, number> = new Map([
  ['admin', 300],
  ['engineering', 250],
  ['hr', 0],
  ['finance', 155],
  ['support', 85],
  ['contractor', 45],
])

export const roleHue = (role: string): number => HUES.get(role) ?? 270
