import { screen } from '@testing-library/dom'
import { beforeEach, describe, expect, it } from 'vitest'

import { renderApp } from '@/test/render-app'
import { apiError, json, mockApi } from '@/test/server'

beforeEach(() => {
  mockApi('get', '/v1/writers', () =>
    json({ writers: [{ user_id: 'alice', full_name: 'Alice Adams' }] }),
  )
})

describe('adding a document', () => {
  async function fillIn(roles: string[], share: string) {
    const view = await renderApp('/documents/new', { roles })
    await view.user.type(screen.getByLabelText('Title'), 'Playbook')
    await view.user.type(screen.getByLabelText('Category'), 'Engineering')
    await view.user.type(screen.getByLabelText('Tags (optional)'), 'api, rollout')
    await view.user.click(screen.getByRole('checkbox', { name: share }))
    await view.user.type(screen.getByLabelText('Text'), 'Use peer reviews.')
    return view
  }

  it('sends it and shows the generated ID', async () => {
    const requests = mockApi('post', '/v1/documents', () =>
      json({ doc_id: 'generated-id', chunks_indexed: 1 }, 201),
    )
    const { user } = await fillIn(['engineering'], 'engineering')
    await user.click(screen.getByRole('button', { name: 'Add document' }))

    expect(await screen.findByText('generated-id')).toBeVisible()
    expect(screen.getByLabelText('Title')).toHaveValue('')
    expect(requests[0]?.body).toEqual({
      doc_id: null,
      title: 'Playbook',
      category: 'engineering',
      tags: ['api', 'rollout'],
      allowed_roles: ['engineering'],
      content: 'Use peer reviews.',
    })
  })

  it('keeps the input when the ID is taken', async () => {
    mockApi('post', '/v1/documents', () =>
      apiError(409, 'ALREADY_EXISTS', "document 'eng-1' already exists"),
    )
    const { user } = await fillIn(['engineering'], 'engineering')
    await user.type(screen.getByLabelText('Document ID (optional)'), 'eng-1')
    await user.click(screen.getByRole('button', { name: 'Add document' }))

    expect(await screen.findByRole('alert')).toHaveTextContent("Document 'eng-1' already exists.")
    expect(screen.getByLabelText('Title')).toHaveValue('Playbook')
  })

  it('warns authors who are about to lock themselves out', async () => {
    await fillIn(['engineering'], 'hr')
    expect(screen.getByText(/won't be able to change or delete/)).toBeVisible()
  })

  it('requires at least one role', async () => {
    const { user } = await renderApp('/documents/new', { roles: ['engineering'] })
    await user.click(screen.getByRole('button', { name: 'Add document' }))
    expect(await screen.findByText('Choose at least one role.')).toBeVisible()
  })
})

describe('changing a document', () => {
  const stored = {
    document: {
      doc_id: 'eng-1',
      title: 'Playbook',
      category: 'engineering',
      tags: ['api', 'rollout'],
      allowed_roles: ['engineering', 'support'],
      writer: 'alice',
      updated_at: '2026-12-24T19:30:00Z',
    },
    content: 'Old text',
  }

  it('starts from the stored document and saves the changes', async () => {
    const reads = mockApi('get', '/v1/documents/eng-1', () => json(stored))
    const updates = mockApi('put', '/v1/documents/eng-1', () =>
      json({ doc_id: 'eng-1', chunks_indexed: 1 }),
    )
    const { user } = await renderApp('/documents/eng-1/edit', { roles: ['engineering'] })

    const text = await screen.findByLabelText('Text')
    expect(text).toHaveValue('Old text')
    expect(screen.getByLabelText('Title')).toHaveValue('Playbook')
    expect(screen.getByRole('checkbox', { name: 'support' })).toBeChecked()
    expect(screen.getByRole('checkbox', { name: 'hr' })).not.toBeChecked()
    await user.clear(text)
    await user.type(text, 'New text')
    await user.click(screen.getByRole('button', { name: 'Save changes' }))

    expect(await screen.findByText(/The changes are saved/)).toBeVisible()
    expect(reads).toHaveLength(1)
    expect(updates.map((request) => request.body)).toEqual([
      {
        title: 'Playbook',
        category: 'engineering',
        tags: ['api', 'rollout'],
        allowed_roles: ['engineering', 'support'],
        content: 'New text',
      },
    ])
  })

  it('loads the document again each time it is opened', async () => {
    const versions = [stored, { ...stored, content: 'Text by a colleague' }]
    mockApi('get', '/v1/documents/eng-1', () => json(versions.shift() ?? stored))
    mockApi('get', '/v1/documents', () => json({ documents: [], next_page_token: null }))
    const { router } = await renderApp('/documents/eng-1/edit', { roles: ['engineering'] })
    expect(await screen.findByLabelText('Text')).toHaveValue('Old text')

    await router.push('/documents')
    await screen.findByText(/There are no documents/)
    await router.push('/documents/eng-1/edit')

    expect(await screen.findByLabelText('Text')).toHaveValue('Text by a colleague')
  })

  it('keeps unsaved text when the connection returns', async () => {
    const reads = mockApi('get', '/v1/documents/eng-1', () => json(stored))
    const { user } = await renderApp('/documents/eng-1/edit', { roles: ['engineering'] })
    await user.type(await screen.findByLabelText('Text'), ' and more')
    window.dispatchEvent(new Event('offline'))
    window.dispatchEvent(new Event('online'))
    await new Promise((resolve) => setTimeout(resolve, 50))

    expect(reads).toHaveLength(1)
    expect(screen.getByLabelText('Text')).toHaveValue('Old text and more')
  })

  it('explains when the text of an old document is not available', async () => {
    mockApi('get', '/v1/documents/eng-1', () => json({ ...stored, content: null }))
    await renderApp('/documents/eng-1/edit', { roles: ['engineering'] })

    expect(await screen.findByText(/was not kept when it was added/)).toBeVisible()
    expect(screen.getByLabelText('Text')).toHaveValue('')
    expect(screen.getByLabelText('Title')).toHaveValue('Playbook')
  })

  it('deletes only after confirmation', async () => {
    mockApi('get', '/v1/documents/eng-1', () => json(stored))
    const deletions = mockApi(
      'delete',
      '/v1/documents/eng-1',
      () => new Response(null, { status: 204 }),
    )
    const { user } = await renderApp('/documents/eng-1', { roles: ['engineering'] })

    await user.click(await screen.findByRole('button', { name: 'Actions for Playbook' }))
    await user.click(screen.getByRole('menuitem', { name: 'Delete' }))
    await user.click(screen.getByRole('button', { name: 'Keep document' }))
    expect(deletions).toHaveLength(0)

    await user.click(screen.getByRole('button', { name: 'Actions for Playbook' }))
    await user.click(screen.getByRole('menuitem', { name: 'Delete' }))
    await user.click(screen.getByRole('button', { name: 'Delete for everyone' }))
    expect(await screen.findByText(/The document is deleted/)).toBeVisible()
    expect(deletions).toHaveLength(1)
  })

  it('offers no changes to someone who can only read the document', async () => {
    mockApi('get', '/v1/documents/eng-1', () => json(stored))
    await renderApp('/documents/eng-1/edit', { roles: ['hr', 'support'] })

    expect(await screen.findByText(/none of your roles may change it/)).toBeVisible()
    expect(screen.queryByRole('button', { name: /Save|Delete/ })).not.toBeInTheDocument()
  })

  it('shows why deleting failed', async () => {
    mockApi('get', '/v1/documents/eng-1', () => json(stored))
    mockApi('delete', '/v1/documents/eng-1', () =>
      apiError(404, 'NOT_FOUND', "document 'eng-1' does not exist or is not yours to change"),
    )
    const { user } = await renderApp('/documents/eng-1', { roles: ['engineering'] })
    await user.click(await screen.findByRole('button', { name: 'Actions for Playbook' }))
    await user.click(screen.getByRole('menuitem', { name: 'Delete' }))
    await user.click(screen.getByRole('button', { name: 'Delete for everyone' }))

    expect(await screen.findByRole('alert')).toHaveTextContent('not yours to change')
  })

  it('lets the user take off a role that no longer exists', async () => {
    const document = { ...stored.document, allowed_roles: ['engineering', 'legal'] }
    mockApi('get', '/v1/documents/eng-1', () => json({ ...stored, document }))
    const updates = mockApi('put', '/v1/documents/eng-1', () =>
      json({ doc_id: 'eng-1', chunks_indexed: 1 }),
    )
    const { user } = await renderApp('/documents/eng-1/edit', { roles: ['engineering'] })
    await user.click(await screen.findByRole('checkbox', { name: 'legal' }))
    await user.click(screen.getByRole('button', { name: 'Save changes' }))

    await screen.findByText(/The changes are saved/)
    expect(updates[0]?.body).toMatchObject({ allowed_roles: ['engineering'] })
  })

  it('says when the document does not exist', async () => {
    mockApi('get', '/v1/documents/gone', () =>
      apiError(404, 'NOT_FOUND', "document 'gone' does not exist"),
    )
    await renderApp('/documents/gone/edit', { roles: ['engineering'] })

    expect(await screen.findByRole('alert')).toHaveTextContent("Document 'gone' does not exist.")
    expect(screen.queryByLabelText('Title')).not.toBeInTheDocument()
  })
})

describe('reading a document', () => {
  const stored = {
    document: {
      doc_id: 'eng-1',
      title: 'Playbook',
      category: 'engineering',
      tags: ['api'],
      allowed_roles: ['engineering', 'support'],
      writer: 'alice',
      updated_at: '2026-12-24T12:00:00Z',
    },
    content: '# Reviews\n\nUse **peer** reviews.',
  }

  it.each([
    ['support', 0],
    ['engineering', 1],
  ])('shows the text to %s, with %i menu of actions', async (role, count) => {
    mockApi('get', '/v1/documents/eng-1', () => json(stored))
    await renderApp('/documents/eng-1', { roles: [role] })

    expect(await screen.findByRole('heading', { name: 'Playbook' })).toBeVisible()
    expect(screen.getByRole('heading', { name: 'Reviews' })).toBeVisible()
    expect(await screen.findByText('Alice Adams')).toBeVisible()
    expect(screen.queryAllByRole('button', { name: 'Actions for Playbook' })).toHaveLength(count)
  })

  it('opens the editor from the menu', async () => {
    mockApi('get', '/v1/documents/eng-1', () => json(stored))
    const { router, user } = await renderApp('/documents/eng-1', { roles: ['engineering'] })
    await user.click(await screen.findByRole('button', { name: 'Actions for Playbook' }))
    await user.click(screen.getByRole('menuitem', { name: 'Edit' }))

    expect(await screen.findByLabelText('Title')).toHaveValue('Playbook')
    expect(router.currentRoute.value.fullPath).toBe('/documents/eng-1/edit')
  })

  it('explains when the text of an old document is not available', async () => {
    mockApi('get', '/v1/documents/eng-1', () => json({ ...stored, content: null }))
    await renderApp('/documents/eng-1', { roles: ['support'] })
    expect(await screen.findByText(/was not kept when it was added/)).toBeVisible()
  })

  it('says when the document does not exist', async () => {
    mockApi('get', '/v1/documents/gone', () =>
      apiError(404, 'NOT_FOUND', "document 'gone' does not exist"),
    )
    await renderApp('/documents/gone', { roles: ['support'] })
    expect(await screen.findByRole('alert')).toHaveTextContent("Document 'gone' does not exist.")
  })
})
