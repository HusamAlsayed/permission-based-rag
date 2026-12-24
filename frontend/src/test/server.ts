import { http, HttpResponse } from 'msw'
import { setupServer } from 'msw/node'

import type { ApiErrorStatus, FieldViolation } from '@/api/errors'

/** The fake API. Requests a test did not set up are refused and logged as errors. */
export const server = setupServer()

type Method = 'get' | 'post' | 'put' | 'delete'

export interface RecordedRequest {
  /** With the query string, if there is one. */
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
      const { pathname, search } = new URL(request.url)
      requests.push({
        path: pathname + search,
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
