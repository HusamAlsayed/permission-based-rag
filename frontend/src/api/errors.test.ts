import { describe, expect, it } from 'vitest'

import { ApiError, describeError, toApiError } from './errors'

describe('toApiError', () => {
  it('keeps the status, message and field violations of an API error', () => {
    const violation = { field: 'tags[1]', description: 'Input should be a valid string' }
    const error = toApiError(400, {
      error: {
        code: 400,
        status: 'INVALID_ARGUMENT',
        message: 'request validation failed',
        field_violations: [violation],
      },
    })
    expect(error).toMatchObject({
      status: 'INVALID_ARGUMENT',
      message: 'request validation failed',
      fieldViolations: [violation],
    })
  })

  it.each([
    ['an HTML page from a gateway', 502, '<html></html>', 'UNAVAILABLE'],
    ['an empty body', 500, undefined, 'UNKNOWN'],
    ['JSON of another shape', 400, { error: 'nope' }, 'UNKNOWN'],
  ])('copes with %s', (_name, httpStatus, body, status) => {
    expect(toApiError(httpStatus, body).status).toBe(status)
  })
})

describe('describeError', () => {
  it('shows what the API says about mistakes the user can fix', () => {
    expect(describeError(new ApiError('ALREADY_EXISTS', "document 'a' already exists"))).toBe(
      "Document 'a' already exists.",
    )
  })

  it('does not show internals of unexpected errors', () => {
    expect(describeError(new TypeError('x is undefined'))).not.toContain('undefined')
    expect(describeError(new ApiError('INTERNAL', 'internal error'))).toMatch(/administrator/)
  })
})
