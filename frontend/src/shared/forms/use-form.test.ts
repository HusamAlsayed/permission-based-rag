import { describe, expect, it, vi } from 'vitest'
import { z } from 'zod'

import { ApiError } from '@/api/errors'

import { useForm } from './use-form'

function setup(submit = vi.fn<(values: { name: string; tags: string[] }) => Promise<void>>()) {
  const form = useForm({
    initial: () => ({ name: '', tags: '' }),
    schema: z.object({
      name: z.string().trim().min(1, 'Enter a name.'),
      tags: z.string().transform((text) => text.split(',')),
    }),
    submit,
  })
  return { form, submit }
}

describe('useForm', () => {
  it('does not submit invalid input', async () => {
    const { form, submit } = setup()
    await form.submit()

    expect(submit).not.toHaveBeenCalled()
    expect(form.errors.value).toEqual({ name: 'Enter a name.' })
  })

  it('submits what the schema returns', async () => {
    const { form, submit } = setup()
    Object.assign(form.values, { name: ' Alex ', tags: 'a,b' })
    await form.submit()

    expect(submit).toHaveBeenCalledExactlyOnceWith({ name: 'Alex', tags: ['a', 'b'] })
  })

  it('ignores a second submit while the first is running', async () => {
    let finish = () => {}
    const promise = new Promise<void>((resolve) => (finish = resolve))
    const { form, submit } = setup(vi.fn(() => promise))
    form.values.name = 'Alex'

    const first = form.submit()
    await form.submit()
    expect(form.isSubmitting.value).toBe(true)
    finish()
    await first

    expect(submit).toHaveBeenCalledOnce()
    expect(form.isSubmitting.value).toBe(false)
  })

  it('places API violations next to their fields, and the rest above the form', async () => {
    const { form } = setup(
      vi.fn(() =>
        Promise.reject(
          new ApiError('INVALID_ARGUMENT', 'request validation failed', {
            fieldViolations: [
              { field: 'tags[1]', description: 'must be shorter' },
              { field: 'other', description: 'is odd' },
            ],
          }),
        ),
      ),
    )
    form.values.name = 'Alex'
    await form.submit()

    expect(form.errors.value).toEqual({ tags: 'Must be shorter.' })
    expect(form.formError.value).toBe('other: Is odd.')
  })
})
