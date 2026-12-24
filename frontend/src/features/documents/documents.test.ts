import { screen } from '@testing-library/dom'
import { describe, expect, it } from 'vitest'

import { renderApp } from '@/test/render-app'
import { apiError, json, mockApi } from '@/test/server'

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
  it('starts from what the search showed, and replaces the document', async () => {
    mockApi('post', '/v1/search', () =>
      json({
        results: [
          {
            score: 0.9,
            doc_id: 'eng-1',
            title: 'Playbook',
            category: 'engineering',
            tags: ['api', 'rollout'],
            chunk_index: 0,
            text: 'Old text',
          },
        ],
      }),
    )
    const updates = mockApi('put', '/v1/documents/eng-1', () =>
      json({ doc_id: 'eng-1', chunks_indexed: 1 }),
    )
    const { user } = await renderApp('/search?q=api', { roles: ['engineering'] })
    await user.click(await screen.findByRole('link', { name: 'Replace or delete Playbook' }))

    expect(await screen.findByLabelText('Title')).toHaveValue('Playbook')
    expect(screen.getByLabelText('Tags (optional)')).toHaveValue('api, rollout')
    await user.click(screen.getByRole('checkbox', { name: 'engineering' }))
    await user.type(screen.getByLabelText('Text'), 'New text')
    await user.click(screen.getByRole('button', { name: 'Replace document' }))

    expect(await screen.findByText(/The document is replaced/)).toBeVisible()
    expect(updates[0]?.body).toMatchObject({ allowed_roles: ['engineering'], content: 'New text' })
  })

  it('deletes only after confirmation', async () => {
    const deletions = mockApi(
      'delete',
      '/v1/documents/eng-1',
      () => new Response(null, { status: 204 }),
    )
    const { user } = await renderApp('/documents/eng-1/edit', { roles: ['engineering'] })

    await user.click(await screen.findByRole('button', { name: 'Delete document' }))
    await user.click(screen.getByRole('button', { name: 'Keep document' }))
    expect(deletions).toHaveLength(0)

    await user.click(screen.getByRole('button', { name: 'Delete document' }))
    await user.click(screen.getByRole('button', { name: 'Delete for everyone' }))
    expect(await screen.findByText(/The document is deleted/)).toBeVisible()
    expect(deletions).toHaveLength(1)
  })

  it('says when the document is missing or belongs to someone else', async () => {
    mockApi('delete', '/v1/documents/hr-1', () =>
      apiError(404, 'NOT_FOUND', "document 'hr-1' does not exist or is not yours to change"),
    )
    const { user } = await renderApp('/documents/hr-1/edit', { roles: ['engineering'] })
    await user.click(await screen.findByRole('button', { name: 'Delete document' }))
    await user.click(screen.getByRole('button', { name: 'Delete for everyone' }))

    expect(await screen.findByRole('alert')).toHaveTextContent('not yours to change')
  })
})
