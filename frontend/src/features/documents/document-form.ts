import { z } from 'zod'

import { documentId, requiredLabel, tagList } from '@/shared/forms/fields'

/** What the inputs hold. */
export interface DocumentInput {
  title: string
  category: string
  tags: string
  allowed_roles: string[]
  content: string
}

export const emptyDocument = (): DocumentInput => ({
  title: '',
  category: '',
  tags: '',
  allowed_roles: [],
  content: '',
})

export const documentSchema = z.object({
  title: z.string().trim().min(1, 'Enter a title.').max(300, 'Use at most 300 characters.'),
  category: requiredLabel,
  tags: tagList,
  allowed_roles: z.array(z.string()).min(1, 'Choose at least one role.'),
  content: z
    .string()
    .trim()
    .min(1, 'Enter the text of the document.')
    .max(500_000, 'Use at most 500,000 characters.'),
})

/** An empty id lets the API generate one, which it expects as null. */
export const newDocumentSchema = documentSchema.extend({
  doc_id: z
    .literal('')
    .transform(() => null)
    .or(documentId),
})
