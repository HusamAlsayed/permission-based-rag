/** Two characters that stand for a person: "Alex van Johnson" gives "AJ", "Alex" gives "AL". */
export function initials(name: string): string {
  const words = name.split(/[\s._-]+/).filter((word) => word !== '')
  const first = words[0]
  if (first === undefined) return '?'
  const last = words.length > 1 ? words[words.length - 1] : undefined
  const characters = last === undefined ? take(first, 2) : take(first, 1) + take(last, 1)
  return characters.toLocaleUpperCase()
}

/** By what a reader sees as a character: an accent can be a code point of its own. */
function take(word: string, count: number): string {
  const segments = new Intl.Segmenter().segment(word)
  return Array.from(segments, ({ segment }) => segment)
    .slice(0, count)
    .join('')
}
