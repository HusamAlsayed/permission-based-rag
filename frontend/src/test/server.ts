import { http, HttpResponse } from 'msw'
import { setupServer } from 'msw/node'

import type { ApiErrorStatus, FieldViolation } from '@/api/errors'

/**
 * The fake API. Requests a test did not set up are refused and logged as errors, except for
 * those that every page makes to show who is signed in.
 */
export const server = setupServer(
  http.get('*/v1/auth/profile', () =>
    HttpResponse.json({ email: 'alex@example.com', full_name: 'Alex Johnson', roles: [] }),
  ),
  http.get('*/v1/auth/profile/photo', () => HttpResponse.json({ photo: null })),
)

type Method = 'get' | 'post' | 'put' | 'delete'

export interface RecordedRequest {
  path: string
  body: unknown
  authorization: string | null
}

/** Answers `method path` with `respond` and returns the requests it received. */
export function mockApi(
  method: Method,
  path: string,
  respond: () => Response | Promise<Response>,
): RecordedRequest[] {
  const requests: RecordedRequest[] = []
  server.use(
    http[method](`*${path}`, async ({ request }) => {
      const text = await request.text()
      requests.push({
        path: new URL(request.url).pathname,
        body: text === '' ? null : (JSON.parse(text) as unknown),
        authorization: request.headers.get('Authorization'),
      })
      return respond()
    }),
  )
  return requests
}

export const json = (body: object, status = 200): Response =>
  HttpResponse.json({ ...body }, { status })

export const apiError = (
  code: number,
  status: ApiErrorStatus,
  message: string,
  fieldViolations: FieldViolation[] = [],
): Response => json({ error: { code, status, message, field_violations: fieldViolations } }, code)
