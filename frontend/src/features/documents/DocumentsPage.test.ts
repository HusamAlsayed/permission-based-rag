import { screen, waitFor } from '@testing-library/dom'
import { describe, expect, it } from 'vitest'

import type { DocumentSummary } from '@/api/client'
import { renderApp } from '@/test/render-app'
import { apiError, json, mockApi } from '@/test/server'

const playbook: DocumentSummary = {
  doc_id: 'eng-1',
  title: 'Engineering playbook',
  category: 'engineering',
  tags: ['api', 'rollout'],
  allowed_roles: ['engineering', 'support'],
  writer: 'alice',
  updated_at: '2026-12-24T12:00:00Z',
}
const handbook: DocumentSummary = {
  ...playbook,
  doc_id: 'sup-1',
  title: 'Support handbook',
  allowed_roles: ['support'],
  writer: null,
}
const page = (documents: DocumentSummary[], next_page_token: string | null = null) =>
  json({ documents, next_page_token })

const rowNames = () => screen.getAllByRole('rowheader').map((cell) => cell.textContent)

describe('the list of documents', () => {
  it('shows the documents the API returns', async () => {
    const requests = mockApi('get', '/v1/documents', () => page([playbook, handbook]))
    await renderApp('/documents', { roles: ['support'] })

    const row = await screen.findByRole('row', { name: /Engineering playbook/ })
    expect(row).toHaveTextContent('eng-1')
    expect(row).toHaveTextContent('api, rollout')
    expect(row).toHaveTextContent('alice')
    expect(row).toHaveTextContent('2026')
    expect(screen.getByRole('row', { name: /Support handbook/ })).toHaveTextContent('Unknown')
    expect(screen.getByText('2 documents')).toBeVisible()
    expect(requests.map((request) => request.path)).toEqual(['/v1/documents'])
  })

  it('filters by title, tags and writer, and keeps the filters in the URL', async () => {
    const requests = mockApi('get', '/v1/documents', () => page([playbook]))
    const { router, user } = await renderApp('/documents', { roles: ['support'] })

    await user.type(screen.getByLabelText('Title contains'), ' play ')
    await user.type(screen.getByLabelText('Tags'), 'API, rollout')
    await user.type(screen.getByLabelText('Writer ID'), 'alice')
    await user.click(screen.getByRole('button', { name: 'Filter' }))

    await waitFor(() => {
      expect(requests.at(-1)?.path).toBe(
        '/v1/documents?search=play&writer=alice&tags=api&tags=rollout',
      )
    })
    expect(router.currentRoute.value.query).toEqual({
      search: 'play',
      writer: 'alice',
      tags: ['api', 'rollout'],
    })
  })

  it('filters by the writer of a listed document, then clears the filter', async () => {
    const requests = mockApi('get', '/v1/documents', () => page([playbook]))
    const { user } = await renderApp('/documents?tags=api', { roles: ['support'] })

    await user.click(await screen.findByRole('link', { name: 'Only documents by alice' }))
    await waitFor(() => {
      expect(screen.getByLabelText('Writer ID')).toHaveValue('alice')
    })
    expect(screen.getByLabelText('Tags')).toHaveValue('api')
    await waitFor(() => {
      expect(requests.at(-1)?.path).toBe('/v1/documents?writer=alice&tags=api')
    })

    await user.click(screen.getByRole('link', { name: 'Clear filters' }))
    await waitFor(() => {
      expect(screen.getByLabelText('Writer ID')).toHaveValue('')
    })
    expect(screen.queryByRole('link', { name: 'Clear filters' })).not.toBeInTheDocument()
  })

  it('adds the next page below the first', async () => {
    const pages = [page([playbook], 'token-2'), page([handbook])]
    const requests = mockApi('get', '/v1/documents', () => pages.shift() ?? Response.error())
    const { user } = await renderApp('/documents?tags=api', { roles: ['support'] })

    expect(await screen.findByText('First 1 document')).toBeVisible()
    await user.click(screen.getByRole('button', { name: 'Show more' }))

    expect(await screen.findByText('2 documents')).toBeVisible()
    expect(rowNames()).toEqual([
      expect.stringContaining('Engineering playbook'),
      expect.stringContaining('Support handbook'),
    ])
    expect(requests.at(-1)?.path).toBe('/v1/documents?tags=api&page_token=token-2')
    expect(screen.queryByRole('button', { name: 'Show more' })).not.toBeInTheDocument()
  })

  it('keeps the list when the next page fails, and tries that page again', async () => {
    const pages = [
      page([playbook], 'token-2'),
      apiError(500, 'INTERNAL', 'internal error'),
      page([handbook]),
    ]
    mockApi('get', '/v1/documents', () => pages.shift() ?? Response.error())
    const { user } = await renderApp('/documents', { roles: ['support'] })
    await user.click(await screen.findByRole('button', { name: 'Show more' }))

    expect(await screen.findByRole('alert')).toBeVisible()
    expect(rowNames()).toHaveLength(1)
    await user.click(screen.getByRole('button', { name: 'Try again' }))

    expect(await screen.findByText('2 documents')).toBeVisible()
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })

  it('offers to try again after a failure', async () => {
    const responses = [apiError(500, 'INTERNAL', 'internal error'), page([playbook])]
    mockApi('get', '/v1/documents', () => responses.shift() ?? Response.error())
    const { user } = await renderApp('/documents', { roles: ['support'] })

    await user.click(await screen.findByRole('button', { name: 'Try again' }))
    expect(await screen.findByText('Engineering playbook')).toBeVisible()
  })

  it.each([
    ['/documents', 'There are no documents for your roles yet.'],
    ['/documents?search=nothing', 'No document matches these filters.'],
  ])('explains an empty list at %s', async (path, message) => {
    mockApi('get', '/v1/documents', () => page([]))
    await renderApp(path, { roles: ['support'] })
    expect(await screen.findByText(message)).toBeVisible()
    expect(screen.queryByRole('table')).not.toBeInTheDocument()
  })

  it.each([
    ['support', []],
    ['engineering', ['Edit or delete Engineering playbook']],
    ['admin', ['Edit or delete Engineering playbook', 'Edit or delete Support handbook']],
  ])('offers %s to change only what they may', async (role, expected) => {
    mockApi('get', '/v1/documents', () => page([playbook, handbook]))
    await renderApp('/documents', { roles: [role] })
    await screen.findByText('Engineering playbook')
    expect(
      screen
        .queryAllByRole('link', { name: /Edit or delete/ })
        .map((link) => link.getAttribute('aria-label')),
    ).toEqual(expected)
  })
})
