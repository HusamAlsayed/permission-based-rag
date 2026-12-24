import type { components } from './schema'

export type FieldViolation = components['schemas']['FieldViolationBody']
type ErrorResponse = components['schemas']['ErrorResponse']

/** The API's own codes, plus the two failures that never carry an ErrorResponse. */
export type ApiErrorStatus = components['schemas']['ErrorCode'] | 'NETWORK' | 'UNKNOWN'

export class ApiError extends Error {
  override readonly name = 'ApiError'
  readonly status: ApiErrorStatus
  readonly fieldViolations: readonly FieldViolation[]

  constructor(
    status: ApiErrorStatus,
    message: string,
    options: { fieldViolations?: readonly FieldViolation[]; cause?: unknown } = {},
  ) {
    super(message, { cause: options.cause })
    this.status = status
    this.fieldViolations = options.fieldViolations ?? []
  }
}

/** Proxies and gateways answer with HTML or nothing, so the body's type is not a given. */
export function toApiError(httpStatus: number, body: unknown): ApiError {
  if (isErrorResponse(body)) {
    const { status, message, field_violations } = body.error
    return new ApiError(status, message, { fieldViolations: field_violations })
  }
  const status = httpStatus >= 502 && httpStatus <= 504 ? 'UNAVAILABLE' : 'UNKNOWN'
  return new ApiError(status, `unexpected response with status ${httpStatus}`)
}

/** What to tell a person about a failure. */
export function describeError(error: unknown): string {
  if (!(error instanceof ApiError)) return 'Something went wrong. Reload the page and try again.'
  switch (error.status) {
    case 'NETWORK':
      return 'Could not reach the server. Check your connection and try again.'
    case 'UNAVAILABLE':
      return 'The service is temporarily unavailable. Try again in a moment.'
    case 'INTERNAL':
    case 'UNKNOWN':
      return 'The server ran into a problem. Try again, and tell an administrator if it continues.'
    default:
      return toSentence(error.message)
  }
}

export function toSentence(text: string): string {
  const capitalized = text.charAt(0).toUpperCase() + text.slice(1)
  return /[.!?]$/.test(capitalized) ? capitalized : `${capitalized}.`
}

function isErrorResponse(body: unknown): body is ErrorResponse {
  if (typeof body !== 'object' || body === null || !('error' in body)) return false
  const { error } = body
  return (
    typeof error === 'object' &&
    error !== null &&
    'status' in error &&
    typeof error.status === 'string' &&
    'message' in error &&
    typeof error.message === 'string' &&
    'field_violations' in error &&
    Array.isArray(error.field_violations)
  )
}
