import { screen, waitFor } from '@testing-library/dom'
import { delay } from 'msw'
import { describe, expect, it } from 'vitest'

import { renderApp, TEST_TOKEN } from '@/test/render-app'
import { apiError, json, mockApi } from '@/test/server'

const answer = {
  answer: 'Start with an **RFC**.',
  citations: [
    {
      doc_id: 'eng-1',
      title: 'Engineering playbook',
      chunk_index: 2,
      cited_text: 'Announce deprecations early.',
    },
  ],
  truncated: false,
}

async function ask(respond: () => Response | Promise<Response>) {
  const requests = mockApi('post', '/v1/answers', respond)
  const view = await renderApp('/ask', { roles: ['support'] })
  await view.user.type(screen.getByLabelText('Question or request'), 'How do we roll out?')
  await view.user.click(screen.getByRole('button', { name: 'Ask' }))
  return { ...view, requests }
}

describe('asking a question', () => {
  it('shows the answer with the quotes it is based on', async () => {
    const { requests } = await ask(() => json(answer))

    expect(await screen.findByText('RFC')).toBeVisible()
    expect(screen.getByRole('heading', { name: 'Engineering playbook' })).toBeVisible()
    expect(screen.getByText('Announce deprecations early.')).toBeVisible()
    expect(requests).toEqual([
      {
        path: '/v1/answers',
        body: { question: 'How do we roll out?', category: null },
        authorization: `Bearer ${TEST_TOKEN}`,
      },
    ])
  })

  it('says when an answer is cut off', async () => {
    await ask(() => json({ ...answer, truncated: true }))
    expect(await screen.findByText(/reached the length limit/)).toBeVisible()
  })

  it('can be cancelled, without an error', async () => {
    const { user } = await ask(async () => {
      await delay('infinite')
      return json(answer)
    })
    await user.click(await screen.findByRole('button', { name: 'Cancel' }))

    expect(await screen.findByRole('button', { name: 'Ask' })).toBeVisible()
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })

  it('keeps the question when the language model is unavailable', async () => {
    await ask(() => apiError(503, 'UNAVAILABLE', 'the language model is temporarily unavailable'))

    expect(await screen.findByRole('alert')).toHaveTextContent('temporarily unavailable')
    expect(screen.getByLabelText('Question or request')).toHaveValue('How do we roll out?')
  })

  it('keeps the answer while the user visits another page', async () => {
    const { router } = await ask(() => json(answer))
    await screen.findByText('RFC')

    await router.push('/search')
    await waitFor(() => {
      expect(screen.queryByText('RFC')).not.toBeInTheDocument()
    })
    await router.push('/ask')

    expect(await screen.findByText('RFC')).toBeVisible()
  })
})
