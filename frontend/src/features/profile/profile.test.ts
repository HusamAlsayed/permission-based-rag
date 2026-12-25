import { screen, waitFor } from '@testing-library/dom'
import { describe, expect, it, vi } from 'vitest'

import { renderApp } from '@/test/render-app'
import { apiError, json, mockApi } from '@/test/server'

const PROFILE = { email: 'alex@example.com', full_name: 'Alex Johnson', roles: ['support'] }

async function open() {
  mockApi('get', '/v1/auth/profile', () => json(PROFILE))
  const app = await renderApp('/profile', { roles: ['support'] })
  const name = await screen.findByLabelText<HTMLInputElement>('Full name')
  const save = () => app.user.click(screen.getByRole('button', { name: 'Save changes' }))
  return { ...app, name, save }
}

const mockUpdate = (full_name = PROFILE.full_name) =>
  mockApi('put', '/v1/auth/profile', () => json({ ...PROFILE, full_name }))

describe('editing the profile', () => {
  it('is reachable from every page and saves the name without touching the password', async () => {
    mockApi('get', '/v1/auth/profile', () => json(PROFILE))
    const requests = mockUpdate('Sam Lee')
    const { user } = await renderApp('/ask', { roles: ['support'] })
    await user.click(await screen.findByRole('link', { name: 'Your profile' }))

    const name = await screen.findByLabelText('Full name')
    expect(name).toHaveValue('Alex Johnson')
    await user.clear(name)
    await user.type(name, ' Sam Lee ')
    // As a password manager would, without being asked.
    await user.type(screen.getByLabelText('Current password'), 'correct horse')
    await user.click(screen.getByRole('button', { name: 'Save changes' }))

    expect(await screen.findByText('Your name is saved.')).toBeVisible()
    expect(requests.map(({ body }) => body)).toEqual([{ full_name: 'Sam Lee' }])
    expect(name).toHaveValue('Sam Lee')

    await user.type(name, '!')
    expect(screen.queryByText('Your name is saved.')).not.toBeInTheDocument()
  })

  it('shows the email but does not let it be edited', async () => {
    const { user } = await open()
    const email = screen.getByLabelText('Email')
    await user.type(email, 'x')
    expect(email).toHaveValue('alex@example.com')
  })

  it('changes the password and empties the fields', async () => {
    const requests = mockUpdate()
    const { user, save } = await open()
    await user.type(screen.getByLabelText('Current password'), 'correct horse')
    await user.type(screen.getByLabelText('New password'), 'battery staple')
    await user.type(screen.getByLabelText('Repeat new password'), 'battery staple')
    await save()

    expect(
      await screen.findByText('Your new password is saved. Use it the next time you sign in.'),
    ).toBeVisible()
    expect(requests[0]?.body).toEqual({
      full_name: 'Alex Johnson',
      current_password: 'correct horse',
      new_password: 'battery staple',
    })
    for (const label of ['Current password', 'New password', 'Repeat new password']) {
      expect(screen.getByLabelText(label)).toHaveValue('')
    }
  })

  it.each([
    [{ 'Full name': ' ' }, 'Enter a name.'],
    [{ 'Full name': 'x'.repeat(201) }, 'Use at most 200 characters.'],
    [{ 'New password': 'short' }, 'Use at least 8 characters.'],
    [{ 'New password': 'battery staple' }, 'Enter your current password.'],
    [{ 'New password': 'battery staple' }, 'The passwords are different.'],
    [{ 'Repeat new password': 'battery staple' }, 'Enter a new password.'],
  ])('checks %j before sending anything', async (input, message) => {
    const requests = mockUpdate()
    const { user, save } = await open()
    for (const [label, text] of Object.entries(input)) {
      await user.clear(screen.getByLabelText(label))
      await user.type(screen.getByLabelText(label), text)
    }
    await save()

    expect(await screen.findByText(message)).toBeVisible()
    expect(requests).toEqual([])
  })

  it('shows a wrong current password next to its field and stays signed in', async () => {
    mockApi('put', '/v1/auth/profile', () =>
      apiError(400, 'INVALID_ARGUMENT', 'request validation failed', [
        { field: 'current_password', description: 'does not match your password' },
      ]),
    )
    const { user, session, save } = await open()
    await user.type(screen.getByLabelText('Current password'), 'wrong horse')
    await user.type(screen.getByLabelText('New password'), 'battery staple')
    await user.type(screen.getByLabelText('Repeat new password'), 'battery staple')
    await save()

    expect(await screen.findByText('Does not match your password.')).toBeVisible()
    expect(screen.getByLabelText('Current password')).toBeInvalid()
    expect(session.isActive).toBe(true)
  })

  it('does not claim success when a second save fails', async () => {
    mockUpdate()
    const { save } = await open()
    await save()
    await screen.findByText('Your name is saved.')

    mockApi('put', '/v1/auth/profile', () => apiError(500, 'INTERNAL', 'internal error'))
    await save()
    expect(await screen.findByRole('alert')).toBeVisible()
    expect(screen.queryByText('Your name is saved.')).not.toBeInTheDocument()
  })

  it('scrolls to the outcome, which can be below the screen', async () => {
    const scroll = vi.spyOn(Element.prototype, 'scrollIntoView')
    mockUpdate()
    const { save } = await open()
    await save()
    const success = await screen.findByText('Your name is saved.')
    await waitFor(() => {
      expect(scroll).toHaveBeenCalledOnce()
    })
    expect(scroll.mock.contexts[0]).toContainElement(success)

    mockApi('put', '/v1/auth/profile', () => apiError(500, 'INTERNAL', 'internal error'))
    await save()
    const error = await screen.findByRole('alert')
    await waitFor(() => {
      expect(scroll).toHaveBeenCalledTimes(2)
    })
    expect(scroll.mock.contexts[1]).toContainElement(error)
  })

  it('keeps what is typed while a save is under way', async () => {
    let reply: (response: Response) => void = () => undefined
    const response = new Promise<Response>((resolve) => (reply = resolve))
    const requests = mockApi('put', '/v1/auth/profile', () => response)
    const { user, name, save } = await open()
    await user.type(name, ' ')
    await save()
    await user.type(screen.getByLabelText('New password'), 'battery')
    reply(json(PROFILE))

    await screen.findByRole('button', { name: 'Save changes' })
    expect(requests).toHaveLength(1)
    expect(name).toHaveValue('Alex Johnson')
    expect(screen.getByLabelText('New password')).toHaveValue('battery')
  })

  it('explains a token without an account', async () => {
    mockApi('get', '/v1/auth/profile', () =>
      apiError(404, 'NOT_FOUND', 'there is no account for this access token; sign in again'),
    )
    await renderApp('/profile', { roles: ['admin'] })
    expect(await screen.findByRole('alert')).toHaveTextContent('There is no account')
  })
})
