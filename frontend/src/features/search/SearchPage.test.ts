import { screen, waitFor } from '@testing-library/dom'
import { describe, expect, it } from 'vitest'

import { renderApp } from '@/test/render-app'
import { apiError, json, mockApi } from '@/test/server'

const result = {
  score: 0.9234,
  doc_id: 'eng-1',
  title: 'Engineering playbook',
  category: 'engineering',
  tags: ['api'],
  chunk_index: 2,
  text: 'Announce deprecations early.',
}

describe('searching', () => {
  it('puts the search in the URL and lists the passages', async () => {
    const requests = mockApi('post', '/v1/search', () => json({ results: [result] }))
    const { router, user } = await renderApp('/search', { roles: ['support'] })
    expect(requests).toHaveLength(0)

    await user.type(screen.getByLabelText('Search for'), 'deprecation')
    await user.type(screen.getByLabelText('Category (optional)'), 'Engineering')
    await user.selectOptions(screen.getByLabelText('Results'), '10')
    await user.click(screen.getByRole('button', { name: 'Search' }))

    expect(await screen.findByText('Announce deprecations early.')).toBeVisible()
    expect(screen.getByText('Passage 3')).toBeVisible()
    expect(router.currentRoute.value.query).toEqual({
      q: 'deprecation',
      category: 'engineering',
      limit: '10',
    })
    expect(requests.map((request) => request.body)).toEqual([
      { query: 'deprecation', category: 'engineering', limit: 10 },
    ])
  })

  it('follows the back button', async () => {
    mockApi('post', '/v1/search', () => json({ results: [] }))
    const { router } = await renderApp('/search?q=first', { roles: ['support'] })
    await router.push('/search?q=second')
    router.back()

    await waitFor(() => {
      expect(screen.getByLabelText('Search for')).toHaveValue('first')
    })
  })

  it('offers to try again after a failure', async () => {
    const responses = [apiError(500, 'INTERNAL', 'internal error'), json({ results: [result] })]
    mockApi('post', '/v1/search', () => responses.shift() ?? Response.error())
    const { user } = await renderApp('/search?q=api', { roles: ['support'] })

    await user.click(await screen.findByRole('button', { name: 'Try again' }))

    expect(await screen.findByText('Engineering playbook')).toBeVisible()
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })

  it.each([
    ['support', 0],
    ['engineering', 1],
  ])('offers %s %i links to change a document', async (role, count) => {
    mockApi('post', '/v1/search', () => json({ results: [result] }))
    await renderApp('/search?q=api', { roles: [role] })
    await screen.findByText('Engineering playbook')
    expect(screen.queryAllByRole('link', { name: /Replace or delete/ })).toHaveLength(count)
  })
})
