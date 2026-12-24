import { screen, waitFor, within } from '@testing-library/dom'
import { describe, expect, it } from 'vitest'

import { renderApp } from '@/test/render-app'
import { apiError, json, mockApi } from '@/test/server'

const PHOTO = 'data:image/webp;base64,UklGRg=='
const PROFILE = { email: 'alex@example.com', full_name: 'Sam Lee', roles: ['support'] }
const PNG = new File(['pixels'], 'me.png', { type: 'image/png' })

const sidebar = () => within(screen.getByRole('banner'))
const photos = () => Array.from(document.querySelectorAll('img'), (img) => img.src)
const picker = () => screen.findByLabelText('Photo file')
const noContent = () => new Response(null, { status: 204 })

async function open(photo: string | null) {
  mockApi('get', '/v1/auth/profile', () => json(PROFILE))
  mockApi('get', '/v1/auth/profile/photo', () => json({ photo }))
  return renderApp('/profile', { roles: ['support'] })
}

describe('the avatar', () => {
  it('shows the initials of the name without a photo', async () => {
    await open(null)
    expect(await sidebar().findByText('SL')).toBeVisible()
    expect(photos()).toEqual([])
  })

  it('shows the photo on every page', async () => {
    mockApi('get', '/v1/auth/profile/photo', () => json({ photo: PHOTO }))
    await renderApp('/ask', { roles: ['support'] })
    await waitFor(() => {
      expect(photos()).toEqual([PHOTO])
    })
  })

  it('falls back to the email when the API has no answer', async () => {
    mockApi('get', '/v1/auth/profile', () => apiError(404, 'NOT_FOUND', 'no account'))
    mockApi('get', '/v1/auth/profile/photo', () => apiError(500, 'INTERNAL', 'internal error'))
    await renderApp('/ask', { roles: ['support'] })
    expect(await sidebar().findByText('AL')).toBeVisible()
  })
})

describe('changing the photo', () => {
  it('uploads the chosen file and shows it everywhere at once', async () => {
    const requests = mockApi('put', '/v1/auth/profile/photo', () => json({ photo: PHOTO }))
    const { user } = await open(null)
    await user.upload(await picker(), PNG)

    expect(await screen.findByRole('button', { name: 'Change photo' })).toBeVisible()
    expect(await screen.findByRole('status')).toHaveTextContent('Your photo is saved.')
    expect(photos()).toEqual([PHOTO, PHOTO])
    expect(requests.map(({ body }) => body)).toEqual([{ image: btoa('pixels') }])
  })

  it('goes back to the initials when it is removed', async () => {
    const requests = mockApi('delete', '/v1/auth/profile/photo', noContent)
    const { user } = await open(PHOTO)
    await user.click(await screen.findByRole('button', { name: 'Remove photo' }))

    const add = await screen.findByRole('button', { name: 'Add photo' })
    await waitFor(() => {
      expect(add).toHaveFocus()
    })
    expect(screen.getByRole('status')).toHaveTextContent('Your photo is removed.')
    expect(photos()).toEqual([])
    expect(requests).toHaveLength(1)
  })

  it.each([
    [new File(['x'], 'me.gif', { type: 'image/gif' }), 'Choose a JPEG, PNG or WebP image.'],
    [
      new File([new Uint8Array(10_000_001)], 'me.png', { type: 'image/png' }),
      'Choose an image of at most 10 MB.',
    ],
  ])('checks the file before sending it: $name', async (file, message) => {
    const requests = mockApi('put', '/v1/auth/profile/photo', () => json({ photo: PHOTO }))
    await open(null)
    // Browsers let people pick other files in spite of `accept`; user-event would not.
    const input = await picker()
    Object.defineProperty(input, 'files', { value: [file] })
    input.dispatchEvent(new Event('change'))

    expect(await screen.findByRole('alert')).toHaveTextContent(message)
    expect(requests).toEqual([])
  })

  it('explains why the API refused the file and keeps the current photo', async () => {
    mockApi('put', '/v1/auth/profile/photo', () =>
      apiError(400, 'INVALID_ARGUMENT', 'request validation failed', [
        { field: 'image', description: 'has too many pixels; use a smaller image' },
      ]),
    )
    const { user } = await open(PHOTO)
    await screen.findByRole('button', { name: 'Remove photo' })
    await user.upload(await picker(), PNG)

    expect(await screen.findByRole('alert')).toHaveTextContent('Has too many pixels')
    expect(photos()).toEqual([PHOTO, PHOTO])
  })
})
