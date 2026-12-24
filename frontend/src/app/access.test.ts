import { screen, waitFor, within } from '@testing-library/dom'
import { describe, expect, it, vi } from 'vitest'

import { renderApp } from '@/test/render-app'
import { apiError, json, mockApi } from '@/test/server'

const heading = (name: string) => screen.findByRole('heading', { level: 1, name })
const menu = () =>
  within(screen.getByRole('navigation', { name: 'Main' }))
    .getAllByRole('link')
    .map((link) => link.textContent.trim())

const tokenFor = (...roles: string[]) =>
  json({
    access_token: 'fresh-token',
    token_type: 'Bearer',
    expires_at: new Date(Date.now() + 3_600_000).toISOString(),
    roles,
  })

describe('signing in', () => {
  it('returns to the page that asked for it', async () => {
    const requests = mockApi('post', '/v1/auth/login', () => tokenFor('engineering'))
    const { router, user } = await renderApp('/documents/new')

    await heading('Sign in')
    await user.type(screen.getByLabelText('Email'), 'Alex@Example.com')
    await user.type(screen.getByLabelText('Password'), 'correct horse')
    await user.click(screen.getByRole('button', { name: 'Sign in' }))

    await heading('Add a document')
    expect(router.currentRoute.value.fullPath).toBe('/documents/new')
    expect(requests).toEqual([
      {
        path: '/v1/auth/login',
        body: { email: 'alex@example.com', password: 'correct horse' },
        authorization: null,
      },
    ])
  })

  it('explains a wrong password and stays on the page', async () => {
    mockApi('post', '/v1/auth/login', () =>
      apiError(401, 'UNAUTHENTICATED', 'invalid email or password'),
    )
    const { user } = await renderApp('/login')
    await user.type(await screen.findByLabelText('Email'), 'alex@example.com')
    await user.type(screen.getByLabelText('Password'), 'wrong{Enter}')

    expect(await screen.findByRole('alert')).toHaveTextContent('Invalid email or password.')
    expect(screen.queryByText(/session has expired/)).not.toBeInTheDocument()
  })

  it('moves the focus to the first invalid field', async () => {
    const { user } = await renderApp('/login')
    await user.click(await screen.findByRole('button', { name: 'Sign in' }))

    const field = screen.getByLabelText('Email')
    await waitFor(() => {
      expect(field).toHaveFocus()
    })
    expect(field).toHaveAccessibleDescription(/Enter an email address/)
  })

  it.each(['https://evil.example', '//evil.example', '/\\evil.example'])(
    'does not follow the foreign redirect %s',
    async (redirect) => {
      mockApi('post', '/v1/auth/login', () => tokenFor('support'))
      const { router, user } = await renderApp(`/login?redirect=${encodeURIComponent(redirect)}`)
      await user.type(await screen.findByLabelText('Email'), 'alex@example.com')
      await user.type(screen.getByLabelText('Password'), 'correct horse{Enter}')

      await heading('Ask your documents')
      expect(router.currentRoute.value.fullPath).toBe('/ask')
    },
  )
})

describe('permissions', () => {
  it.each([
    [['support'], ['Ask', 'Search', 'Documents']],
    [['hr'], ['Ask', 'Search', 'Documents', 'Add document']],
    [['admin'], ['Ask', 'Search', 'Documents', 'Add document', 'Invite']],
  ])('%j sees the menu %j', async (roles, expected) => {
    await renderApp('/ask', { roles })
    expect(menu()).toEqual(expected)
  })

  it('blocks pages the user has no permission for', async () => {
    await renderApp('/invitations/new', { roles: ['engineering'] })
    await heading("You don't have access to this page")
  })
})

describe('the end of a session', () => {
  it('asks to sign in again when the API rejects the token, then returns', async () => {
    mockApi('post', '/v1/search', () =>
      apiError(401, 'UNAUTHENTICATED', 'invalid or expired access token'),
    )
    const { router } = await renderApp('/search?q=rollout', { roles: ['support'] })

    await heading('Sign in')
    expect(screen.getByText(/session has expired/)).toBeVisible()
    expect(router.currentRoute.value.query.redirect).toBe('/search?q=rollout')
    expect(sessionStorage.getItem('rag.session')).toBeNull()
  })

  it('notices on navigation that the token expired while timers were paused', async () => {
    const { router } = await renderApp('/ask', { roles: ['support'] })
    vi.spyOn(Date, 'now').mockReturnValue(Date.now() + 7_200_000)
    await router.push('/search')
    await heading('Sign in')
  })

  it('does not show results of the previous user to the next', async () => {
    const result = {
      score: 0.9,
      doc_id: 'hr-1',
      title: 'Salary bands',
      category: 'hr',
      tags: [],
      chunk_index: 0,
      text: 'Confidential',
    }
    const responses = [json({ results: [result] }), json({ results: [] })]
    mockApi('post', '/v1/search', () => responses.shift() ?? Response.error())
    mockApi('post', '/v1/auth/login', () => tokenFor('support'))

    const { router, user } = await renderApp('/search?q=salary', { roles: ['hr'] })
    await screen.findByText('Salary bands')
    await user.click(screen.getByRole('button', { name: 'Sign out' }))

    await user.type(await screen.findByLabelText('Email'), 'sam@example.com')
    await user.type(screen.getByLabelText('Password'), 'correct horse{Enter}')
    await heading('Ask your documents')
    await router.push('/search?q=salary')

    expect(await screen.findByText(/Nothing found/)).toBeVisible()
    expect(screen.queryByText('Salary bands')).not.toBeInTheDocument()
  })
})
