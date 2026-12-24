import createClient from 'openapi-fetch'
import { inject, type InjectionKey } from 'vue'

import { ApiError, toApiError } from './errors'
import type { components, paths } from './schema'

type Schemas = components['schemas']
export type Answer = Schemas['AnswerResponse']
export type AnswerRequest = Schemas['AnswerRequest']
export type Citation = Schemas['CitationBody']
export type CreateDocumentRequest = Schemas['CreateDocumentRequest']
export type IndexedDocument = Schemas['DocumentResponse']
export type Invitation = Schemas['InviteResponse']
export type InviteRequest = Schemas['InviteRequest']
export type LoginRequest = Schemas['LoginRequest']
export type LoginResult = Schemas['LoginResponse']
export type Photo = Schemas['PhotoResponse']
export type Profile = Schemas['ProfileResponse']
export type ReplacePhotoRequest = Schemas['ReplacePhotoRequest']
export type ResetPasswordRequest = Schemas['ResetPasswordRequest']
export type SearchRequest = Schemas['SearchRequest']
export type SearchResult = Schemas['SearchResult']
export type UpdateDocumentRequest = Schemas['UpdateDocumentRequest']

export interface ApiOptions {
  baseUrl: string
  getAccessToken: () => string | null
  /** Called with the token the API refused. A wrong password at login does not count. */
  onTokenRejected: (token: string) => void
}

interface FetchResult<T> {
  data?: T
  error?: unknown
  response: Response
}

export type Api = ReturnType<typeof createApi>

/** Every endpoint as a function that returns the body or throws an ApiError. */
export function createApi({ baseUrl, getAccessToken, onTokenRejected }: ApiOptions) {
  const http = createClient<paths>({ baseUrl })

  async function send<T>(
    call: (headers: Record<string, string>) => Promise<FetchResult<T>>,
    { authenticated = true } = {},
  ): Promise<T> {
    const token = authenticated ? getAccessToken() : null
    let result: FetchResult<T>
    try {
      result = await call(token === null ? {} : { Authorization: `Bearer ${token}` })
    } catch (cause) {
      if (cause instanceof Error && cause.name === 'AbortError') throw cause
      throw new ApiError('NETWORK', 'network request failed', { cause })
    }
    // `error` is undefined for an empty error body, so only the status can be trusted.
    if (!result.response.ok) {
      if (result.response.status === 401 && token !== null) onTokenRejected(token)
      throw toApiError(result.response.status, result.error)
    }
    return result.data as T
  }

  return {
    login: (body: LoginRequest) =>
      send((headers) => http.POST('/v1/auth/login', { body, headers }), { authenticated: false }),

    resetPassword: (body: ResetPasswordRequest) =>
      send((headers) => http.POST('/v1/auth/reset-password', { body, headers }), {
        authenticated: false,
      }),

    inviteUser: (body: InviteRequest) =>
      send((headers) => http.POST('/v1/auth/invitations', { body, headers })),

    getProfile: (signal: AbortSignal) =>
      send((headers) => http.GET('/v1/auth/profile', { headers, signal })),

    getPhoto: (signal: AbortSignal) =>
      send((headers) => http.GET('/v1/auth/profile/photo', { headers, signal })),

    replacePhoto: (body: ReplacePhotoRequest) =>
      send((headers) => http.PUT('/v1/auth/profile/photo', { body, headers })),

    deletePhoto: async (): Promise<void> => {
      await send((headers) => http.DELETE('/v1/auth/profile/photo', { headers }))
    },

    search: (body: SearchRequest, signal: AbortSignal) =>
      send((headers) => http.POST('/v1/search', { body, headers, signal })),

    createAnswer: (body: AnswerRequest, signal: AbortSignal) =>
      send((headers) => http.POST('/v1/answers', { body, headers, signal })),

    createDocument: (body: CreateDocumentRequest) =>
      send((headers) => http.POST('/v1/documents', { body, headers })),

    updateDocument: (docId: string, body: UpdateDocumentRequest) =>
      send((headers) =>
        http.PUT('/v1/documents/{doc_id}', { params: { path: { doc_id: docId } }, body, headers }),
      ),

    deleteDocument: async (docId: string): Promise<void> => {
      await send((headers) =>
        http.DELETE('/v1/documents/{doc_id}', { params: { path: { doc_id: docId } }, headers }),
      )
    },
  }
}

export const apiKey: InjectionKey<Api> = Symbol('api')

export function useApi(): Api {
  const api = inject(apiKey)
  if (!api) throw new Error('no API client was provided; see src/app/create-app.ts')
  return api
}
