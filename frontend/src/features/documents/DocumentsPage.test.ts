import { screen, waitFor } from '@testing-library/dom'
import { beforeEach, describe, expect, it } from 'vitest'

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

const mockWriters = (...writers: { user_id: string; full_name: string | null }[]) =>
  mockApi('get', '/v1/writers', () => json({ writers }))

beforeEach(() => {
  mockWriters({ user_id: 'alice', full_name: 'Alice Adams' })
})

describe('the list of documents', () => {
  it('shows the documents the API returns', async () => {
    const requests = mockApi('get', '/v1/documents', () => page([playbook, handbook]))
    await renderApp('/documents', { roles: ['support'] })

    const row = await screen.findByRole('row', { name: /Engineering playbook/ })
    expect(row).not.toHaveTextContent('eng-1')
    expect(row).toHaveTextContent('api, rollout')
    await waitFor(() => {
      expect(row).toHaveTextContent('Alice Adams')
    })
    expect(row).toHaveTextContent('2026')
    expect(screen.getByRole('row', { name: /Support handbook/ })).toHaveTextContent('Unknown')
    expect(screen.getByText('2 documents')).toBeVisible()
    expect(requests.map((request) => request.path)).toEqual(['/v1/documents'])
  })

  it('filters by title, tags and writer, and keeps the filters in the URL', async () => {
    const requests = mockApi('get', '/v1/documents', () => page([playbook]))
    const { router, user } = await renderApp('/documents', { roles: ['support'] })

    await user.type(screen.getByLabelText('Title contains'), ' play ')
    await user.type(screen.getByLabelText('Tags'), 'API{Enter}rollout')
    await screen.findByRole('option', { name: 'Alice Adams' })
    await user.selectOptions(screen.getByLabelText('Writer'), 'Alice Adams')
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

    await user.click(await screen.findByRole('link', { name: 'Only documents by Alice Adams' }))
    await waitFor(() => {
      expect(screen.getByLabelText('Writer')).toHaveValue('alice')
    })
    expect(screen.getByRole('button', { name: 'Remove tag api' })).toBeVisible()
    await waitFor(() => {
      expect(requests.at(-1)?.path).toBe('/v1/documents?writer=alice&tags=api')
    })

    await user.click(screen.getByRole('link', { name: 'Clear filters' }))
    await waitFor(() => {
      expect(screen.getByLabelText('Writer')).toHaveValue('')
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
    await waitFor(() => {
      expect(screen.getByRole('status')).toHaveFocus()
    })
  })

  it('does not take the focus from someone who types while more loads', async () => {
    let finish: (response: Response) => void = () => undefined
    const last = new Promise<Response>((resolve) => (finish = resolve))
    const lists = [page([playbook], 'token-2'), last]
    mockApi('get', '/v1/documents', () => lists.shift() ?? Response.error())
    const { user } = await renderApp('/documents', { roles: ['support'] })
    await user.click(await screen.findByRole('button', { name: 'Show more' }))
    await user.type(screen.getByLabelText('Title contains'), 'pl')
    finish(page([handbook]))
    await screen.findByText('2 documents')
    await user.keyboard('ay')

    expect(screen.getByLabelText('Title contains')).toHaveValue('play')
  })

  it('refreshes after a deletion before it shows more', async () => {
    let finishRefresh: (response: Response) => void = () => undefined
    const refreshed = new Promise<Response>((resolve) => (finishRefresh = resolve))
    const lists = [page([playbook, handbook], 'token-2'), refreshed]
    const requests = mockApi('get', '/v1/documents', () => lists.shift() ?? Response.error())
    mockApi('get', '/v1/documents/eng-1', () => json({ document: playbook, content: 'Text' }))
    mockApi('delete', '/v1/documents/eng-1', () => new Response(null, { status: 204 }))
    const { user } = await renderApp('/documents', { roles: ['engineering'] })
    await user.click(await screen.findByRole('link', { name: 'Engineering playbook' }))
    await screen.findByRole('heading', { level: 1, name: 'Engineering playbook' })
    await user.click(screen.getByRole('button', { name: 'Actions for Engineering playbook' }))
    await user.click(screen.getByRole('menuitem', { name: 'Delete' }))
    await user.click(screen.getByRole('button', { name: 'Delete for everyone' }))
    await user.click(await screen.findByRole('link', { name: 'All documents' }))

    await user.click(await screen.findByRole('button', { name: 'Show more' }))
    finishRefresh(page([handbook], 'token-2'))

    await waitFor(() => {
      expect(screen.queryByText('Engineering playbook')).not.toBeInTheDocument()
    })
    expect(rowNames()).toEqual([expect.stringContaining('Support handbook')])
    expect(requests.map((request) => request.path)).toEqual(['/v1/documents', '/v1/documents'])
  })

  it('keeps the rows while a new filter loads', async () => {
    let finish: (response: Response) => void = () => undefined
    const filtered = new Promise<Response>((resolve) => (finish = resolve))
    const lists = [page([playbook], 'token-2'), filtered]
    mockApi('get', '/v1/documents', () => lists.shift() ?? Response.error())
    const { router } = await renderApp('/documents', { roles: ['support'] })
    await screen.findByText('Engineering playbook')

    await router.push('/documents?search=support')
    expect(await screen.findByText('Loading…')).toBeVisible()
    expect(screen.getByText('Engineering playbook')).toBeVisible()
    expect(screen.queryByRole('button', { name: 'Show more' })).not.toBeInTheDocument()

    finish(page([handbook]))
    expect(await screen.findByText('Support handbook')).toBeVisible()
    expect(screen.queryByText('Engineering playbook')).not.toBeInTheDocument()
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
    await waitFor(() => {
      expect(screen.getByRole('status')).toHaveFocus()
    })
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
    ['engineering', ['Edit Engineering playbook']],
    ['admin', ['Edit Engineering playbook', 'Edit Support handbook']],
  ])('offers %s to change only what they may', async (role, expected) => {
    mockApi('get', '/v1/documents', () => page([playbook, handbook]))
    await renderApp('/documents', { roles: [role] })
    await screen.findByText('Engineering playbook')
    expect(
      screen
        .queryAllByRole('link', { name: /^Edit / })
        .map((link) => link.getAttribute('aria-label')),
    ).toEqual(expected)
  })

  it('deletes a document from its row and refreshes the list', async () => {
    const lists = [page([playbook, handbook]), page([handbook])]
    mockApi('get', '/v1/documents', () => lists.shift() ?? Response.error())
    const deletions = mockApi(
      'delete',
      '/v1/documents/eng-1',
      () => new Response(null, { status: 204 }),
    )
    const { user } = await renderApp('/documents', { roles: ['admin'] })
    await user.click(await screen.findByRole('button', { name: 'Delete Engineering playbook' }))
    expect(deletions).toHaveLength(0)
    await user.click(screen.getByRole('button', { name: 'Delete for everyone' }))

    expect(await screen.findByText('1 document')).toHaveFocus()
    expect(rowNames()).toEqual([expect.stringContaining('Support handbook')])
    expect(screen.getByText(/“Engineering playbook” is deleted/)).toBeVisible()
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  })

  it.each([
    ['support', 0],
    ['engineering', 1],
  ])('offers %s %i ways to add a document', async (role, count) => {
    mockApi('get', '/v1/documents', () => page([playbook]))
    await renderApp('/documents', { roles: [role] })
    await screen.findByText('Engineering playbook')
    expect(screen.queryAllByRole('link', { name: 'Add document' })).toHaveLength(count)
  })

  it('tells apart writers with the same name, and shows the id of one without', async () => {
    mockWriters(
      { user_id: '190e5001-b1aa', full_name: 'Sam Lee' },
      { user_id: '5b0c7c1e-93f2', full_name: 'Sam Lee' },
      { user_id: 'cli-user', full_name: null },
    )
    mockApi('get', '/v1/documents', () => page([playbook]))
    await renderApp('/documents', { roles: ['support'] })

    await screen.findByRole('option', { name: 'cli-user' })
    expect(screen.getAllByRole('option').map((option) => option.textContent)).toEqual([
      'Anyone',
      'Sam Lee (190e5001)',
      'Sam Lee (5b0c7c1e)',
      'cli-user',
    ])
  })

  it('still lists and filters documents when the names cannot be loaded', async () => {
    mockApi('get', '/v1/writers', () => apiError(500, 'INTERNAL', 'internal error'))
    mockApi('get', '/v1/documents', () => page([playbook]))
    await renderApp('/documents?writer=alice', { roles: ['support'] })

    expect(await screen.findByRole('link', { name: 'Only documents by alice' })).toBeVisible()
    expect(screen.getByLabelText('Writer')).toHaveValue('alice')
  })
})
