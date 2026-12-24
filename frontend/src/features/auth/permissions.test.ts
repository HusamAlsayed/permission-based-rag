import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'

import { describe, expect, it } from 'vitest'
import { parse } from 'yaml'
import { z } from 'zod'

import { RESULT_LIMITS } from '@/features/search/search-query'

import { canChangeDocument, hasPermission, ROLES } from './permissions'

const backendConfig = z
  .object({
    retrieval: z.object({ max_limit: z.number() }),
    permissions: z.object({
      roles: z.record(
        z.string(),
        z.object({ actions: z.array(z.string()), all_documents: z.boolean().default(false) }),
      ),
    }),
  })
  .parse(parse(readFileSync(resolve(import.meta.dirname, '../../../../config.yaml'), 'utf8')))

describe('settings copied from config.yaml', () => {
  it('has the same roles, actions and document access', () => {
    const expected = Object.fromEntries(
      Object.entries(backendConfig.permissions.roles).map(([name, role]) => [
        name,
        { actions: role.actions, allDocuments: role.all_documents },
      ]),
    )
    expect(ROLES).toEqual(expected)
  })

  it('offers no more search results than the API allows', () => {
    expect(Math.max(...RESULT_LIMITS)).toBeLessThanOrEqual(backendConfig.retrieval.max_limit)
  })
})

describe('hasPermission', () => {
  it.each([
    [['support'], 'documents.read', true],
    [['support'], 'documents.write', false],
    [['support', 'hr'], 'documents.write', true],
    [['engineering'], 'users.invite', false],
    [['admin'], 'users.invite', true],
    [['unheard-of'], 'documents.read', false],
    [['constructor'], 'documents.read', false],
    [[], 'documents.read', false],
  ] as const)('%j may %s: %s', (roles, permission, expected) => {
    expect(hasPermission(roles, permission)).toBe(expected)
  })
})

describe('canChangeDocument', () => {
  it('needs a role that can write and is listed on the document', () => {
    expect(canChangeDocument(['engineering'], ['engineering', 'hr'])).toBe(true)
    expect(canChangeDocument(['engineering'], ['hr'])).toBe(false)
  })

  it('does not combine reading through one role with writing through another', () => {
    expect(canChangeDocument(['engineering', 'support'], ['support'])).toBe(false)
  })

  it('always allows administrators', () => {
    expect(canChangeDocument(['admin'], ['hr'])).toBe(true)
  })
})
