import { screen } from '@testing-library/dom'
import { userEvent } from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { type App, createApp, h, ref } from 'vue'

import TagInput from './TagInput.vue'

const tags = ref<string[]>([])
const onSubmit = vi.fn((event: Event) => {
  event.preventDefault()
})
let app: App
let user: ReturnType<typeof userEvent.setup>

beforeEach(() => {
  tags.value = []
  onSubmit.mockClear()
  user = userEvent.setup()
  app = createApp(() =>
    h('form', { onSubmit }, [
      h(TagInput, {
        'aria-label': 'Tags',
        modelValue: tags.value,
        'onUpdate:modelValue': (next: string[]) => (tags.value = next),
      }),
      h('button', { type: 'submit' }, 'Go'),
    ]),
  )
  app.mount(document.body.appendChild(document.createElement('div')))
})
afterEach(() => {
  app.unmount()
  document.body.replaceChildren()
})

const input = () => screen.getByLabelText('Tags')

describe('TagInput', () => {
  it('adds a tag with Enter, and submits only when nothing is typed', async () => {
    await user.type(input(), 'API{Enter}')
    await user.type(input(), ' rollout {Enter}')
    expect(tags.value).toEqual(['api', 'rollout'])
    expect(input()).toHaveValue('')
    expect(onSubmit).not.toHaveBeenCalled()

    await user.type(input(), '{Enter}')
    expect(onSubmit).toHaveBeenCalledOnce()
  })

  it('separates tags at commas, also in pasted text, and ignores repeats', async () => {
    await user.type(input(), 'api,')
    expect(tags.value).toEqual(['api'])
    await user.paste('rollout, api, partners')
    await user.keyboard('{Enter}')
    expect(tags.value).toEqual(['api', 'rollout', 'partners'])
  })

  it('removes a tag with its button, and the last one with Backspace', async () => {
    tags.value = ['api', 'rollout', 'partners']
    await user.click(await screen.findByRole('button', { name: 'Remove tag api' }))
    expect(tags.value).toEqual(['rollout', 'partners'])
    expect(input()).toHaveFocus()
    await user.keyboard('{Backspace}')
    expect(tags.value).toEqual(['rollout'])
  })

  it('keeps text that was typed but not confirmed', async () => {
    await user.type(input(), 'api')
    await user.click(screen.getByRole('button', { name: 'Go' }))
    expect(tags.value).toEqual(['api'])
  })
})
