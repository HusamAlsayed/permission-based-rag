/**
 * Mirrors `permissions.roles` in the repository's config.yaml, because the API does not
 * expose it. permissions.test.ts fails when the two differ.
 *
 * This only decides what the UI offers. The API makes every actual permission decision.
 */
export const ROLES = {
  admin: { actions: ['documents.read', 'documents.write'], allDocuments: true },
  engineering: { actions: ['documents.read', 'documents.write'], allDocuments: false },
  hr: { actions: ['documents.read', 'documents.write'], allDocuments: false },
  finance: { actions: ['documents.read', 'documents.write'], allDocuments: false },
  support: { actions: ['documents.read'], allDocuments: false },
  contractor: { actions: ['documents.read'], allDocuments: false },
} as const satisfies Record<string, RolePolicy>

export type DocumentAction = 'documents.read' | 'documents.write'
export type Permission = DocumentAction | 'users.invite'

interface RolePolicy {
  actions: readonly DocumentAction[]
  allDocuments: boolean
}

export const ROLE_NAMES: readonly string[] = Object.keys(ROLES)

const policies: ReadonlyMap<string, RolePolicy> = new Map(Object.entries(ROLES))

export function hasPermission(roles: readonly string[], permission: Permission): boolean {
  if (permission === 'users.invite') return roles.includes('admin')
  return roles.some((role) => policies.get(role)?.actions.includes(permission))
}

/** Whether someone with `roles` could change a document shared with `allowedRoles`. */
export function canChangeDocument(
  roles: readonly string[],
  allowedRoles: readonly string[],
): boolean {
  return roles.some((role) => {
    const policy = policies.get(role)
    if (!policy?.actions.includes('documents.write')) return false
    return policy.allDocuments || allowedRoles.includes(role)
  })
}
