import { expect, it } from 'vitest'

import { groupBySource } from './citations'

it('groups quotes by document, in order of first use, without repeats', () => {
  const quote = (doc_id: string, cited_text: string) => ({
    doc_id,
    title: `Title ${doc_id}`,
    chunk_index: 0,
    cited_text,
  })
  expect(
    groupBySource([quote('b', 'one '), quote('a', 'two'), quote('b', 'three'), quote('b', 'one')]),
  ).toEqual([
    { docId: 'b', title: 'Title b', quotes: ['one', 'three'] },
    { docId: 'a', title: 'Title a', quotes: ['two'] },
  ])
})
