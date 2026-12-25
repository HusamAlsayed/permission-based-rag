/** Validation shared by several forms. Limits match app/api/schemas; the API has the last word. */
import { z } from 'zod'

const labelText = z.string().trim().toLowerCase().max(64, 'Use at most 64 characters.')

export const requiredLabel = labelText.min(1, 'Enter a category.')

/** An empty input means "no category", which the API expects as null. */
export const optionalLabel = labelText.transform((value) => (value === '' ? null : value))

export const email = z
  .string()
  .trim()
  .toLowerCase()
  .max(320, 'Use at most 320 characters.')
  .regex(/^[^@\s]+@[^@\s]+\.[^@\s]+$/, 'Enter an email address like name@example.com.')

export const fullName = z
  .string()
  .trim()
  .min(1, 'Enter a name.')
  .max(200, 'Use at most 200 characters.')
  .regex(/^[^\x00-\x1f\x7f]*$/, 'Use letters, spaces and punctuation only.')

export const newPassword = z
  .string()
  .min(8, 'Use at least 8 characters.')
  .max(128, 'Use at most 128 characters.')

export const queryText = (emptyMessage: string) =>
  z.string().trim().min(1, emptyMessage).max(4000, 'Use at most 4,000 characters.')

export const documentId = z
  .string()
  .trim()
  .regex(/^[A-Za-z0-9._-]{1,128}$/, 'Use letters, digits, dots, hyphens and underscores only.')

export const tags = z
  .array(z.string())
  .refine((all) => all.length <= 50, 'Use at most 50 tags.')
  .refine((all) => all.every((tag) => tag.length <= 64), 'Keep each tag to 64 characters.')

/** "api, Rollout ,api" -> ["api", "rollout"] */
export const tagList = z
  .string()
  .transform((text) => [
    ...new Set(
      text
        .split(',')
        .map((tag) => tag.trim().toLowerCase())
        .filter(Boolean),
    ),
  ])
  .pipe(tags)
