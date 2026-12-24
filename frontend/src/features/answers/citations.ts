import type { Citation } from '@/api/client'

export interface Source {
  docId: string
  title: string
  quotes: string[]
}

/** One entry per document, in order of first use, without repeated quotes. */
export function groupBySource(citations: readonly Citation[]): Source[] {
  const sources = new Map<string, Source>()
  for (const { doc_id: docId, title, cited_text } of citations) {
    const source = sources.get(docId) ?? { docId, title, quotes: [] }
    const quote = cited_text.trim()
    if (!source.quotes.includes(quote)) source.quotes.push(quote)
    sources.set(docId, source)
  }
  return [...sources.values()]
}
