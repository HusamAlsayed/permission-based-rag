import { screen } from '@testing-library/dom'
import { describe, expect, it } from 'vitest'

import { renderApp } from '@/test/render-app'
import { apiError, json, mockApi } from '@/test/server'

const TOKEN = 'a-Token_with-urlsafe_characters'

describe('inviting someone', () => {
  it('gives the administrator a link that opens the password page', async () => {
    const requests = mockApi('post', '/v1/auth/invitations', () =>
      json({
        email: 'sam@example.com',
        position: 'hr',
        invitation_token: TOKEN,
        expires_at: '2026-12-31T12:00:00Z',
      }),
    )
    const { router, user } = await renderApp('/invitations/new', { roles: ['admin'] })
    await user.type(await screen.findByLabelText('Email'), 'sam@example.com')
    await user.type(screen.getByLabelText('Full name'), 'Sam Lee')
    await user.selectOptions(screen.getByLabelText('Role'), 'hr')
    await user.click(screen.getByRole('button', { name: 'Create invitation link' }))

    const field = await screen.findByLabelText<HTMLInputElement>('Invitation link')
    expect(requests[0]?.body).toEqual({
      email: 'sam@example.com',
      full_name: 'Sam Lee',
      position: 'hr',
    })
    const link = new URL(field.value)
    expect(link.origin).toBe(window.location.origin)
    // In the fragment, the token never reaches a server log.
    expect(link.pathname + link.search).not.toContain(TOKEN)

    await user.click(screen.getByRole('button', { name: 'Copy link' }))
    expect(await screen.findByText('Copied')).toBeVisible()
    expect(await navigator.clipboard.readText()).toBe(field.value)

    await router.push(link.pathname + link.hash)
    expect(await screen.findByLabelText('New password')).toBeVisible()
  })
})

describe('accepting an invitation', () => {
  const open = () => renderApp(`/accept-invitation#token=${TOKEN}`)

  it('sets the password', async () => {
    const requests = mockApi('post', '/v1/auth/reset-password', () =>
      json({ status: 'password_set' }),
    )
    const { user } = await open()
    await user.type(await screen.findByLabelText('New password'), 'correct horse')
    await user.type(screen.getByLabelText('Repeat password'), 'correct horse{Enter}')

    expect(await screen.findByRole('link', { name: 'Sign in' })).toBeVisible()
    expect(requests[0]?.body).toEqual({ invitation_token: TOKEN, password: 'correct horse' })
  })

  it('checks both passwords before using up the invitation', async () => {
    const { user } = await open()
    await user.type(await screen.findByLabelText('New password'), 'correct horse')
    await user.type(screen.getByLabelText('Repeat password'), 'correct house{Enter}')
    expect(await screen.findByText('The passwords are different.')).toBeVisible()
  })

  it('explains a used or expired link', async () => {
    mockApi('post', '/v1/auth/reset-password', () =>
      apiError(401, 'UNAUTHENTICATED', 'invalid or expired invitation token'),
    )
    const { user } = await open()
    await user.type(await screen.findByLabelText('New password'), 'correct horse')
    await user.type(screen.getByLabelText('Repeat password'), 'correct horse{Enter}')
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Invalid or expired invitation token.',
    )
  })

  it('explains a link without a token', async () => {
    await renderApp('/accept-invitation')
    expect(await screen.findByRole('alert')).toHaveTextContent('incomplete')
  })
})
