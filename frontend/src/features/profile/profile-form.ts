import { z } from 'zod'

import type { UpdateProfileRequest } from '@/api/client'
import { fullName, newPassword } from '@/shared/forms/fields'

/**
 * The password changes only if a new one is entered. A current password alone is ignored,
 * because browsers fill it in by themselves.
 */
export const profileSchema = z
  .object({
    full_name: fullName,
    current_password: z.string(),
    new_password: z.union([z.literal(''), newPassword]),
    confirmation: z.string(),
  })
  .check(({ value, issues }) => {
    const { current_password, new_password, confirmation } = value
    const reject = (field: keyof typeof value, message: string) =>
      issues.push({ code: 'custom', path: [field], message, input: value[field] })

    if (new_password === '' && confirmation === '') return
    if (new_password === '') reject('new_password', 'Enter a new password.')
    else if (new_password !== confirmation) reject('confirmation', 'The passwords are different.')
    if (current_password === '') reject('current_password', 'Enter your current password.')
  })
  .transform(({ full_name, current_password, new_password }): UpdateProfileRequest =>
    new_password === '' ? { full_name } : { full_name, current_password, new_password },
  )
