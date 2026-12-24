import { screen } from '@testing-library/dom'
import { userEvent } from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { type App, createApp, h } from 'vue'

import KebabMenu from './KebabMenu.vue'

const onSelect = vi.fn()
let app: App
let user: ReturnType<typeof userEvent.setup>

beforeEach(() => {
  onSelect.mockReset()
  user = userEvent.setup()
  app = createApp(() => [
    h(KebabMenu<'rename' | 'delete'>, {
      label: 'Actions',
      items: [
        { key: 'rename', label: 'Rename', icon: 'edit' },
        { key: 'delete', label: 'Delete', icon: 'delete', isDanger: true },
      ],
      onSelect,
    }),
    h('p', 'Elsewhere'),
  ])
  app.mount(document.body.appendChild(document.createElement('div')))
})
afterEach(() => {
  app.unmount()
  document.body.replaceChildren()
})

const button = () => screen.getByRole('button', { name: 'Actions' })
const item = (name: string) => screen.getByRole('menuitem', { name })

describe('KebabMenu', () => {
  it('opens, reports the chosen action, and closes', async () => {
    expect(screen.queryByRole('menu')).not.toBeInTheDocument()
    await user.click(button())
    expect(button()).toHaveAttribute('aria-expanded', 'true')
    await user.click(item('Delete'))

    expect(onSelect.mock.calls).toEqual([['delete']])
    expect(screen.queryByRole('menu')).not.toBeInTheDocument()
    expect(button()).toHaveFocus()
  })

  it('works with the keyboard', async () => {
    button().focus()
    await user.keyboard('{Enter}')
    expect(item('Rename')).toHaveFocus()
    await user.keyboard('{ArrowDown}')
    expect(item('Delete')).toHaveFocus()
    await user.keyboard('{ArrowDown}')
    expect(item('Rename')).toHaveFocus()
    await user.keyboard('{ArrowUp}{Enter}')
    expect(onSelect.mock.calls).toEqual([['delete']])
  })

  it('closes with Escape, the button, or a click elsewhere, without an action', async () => {
    await user.click(button())
    await user.keyboard('{Escape}')
    expect(screen.queryByRole('menu')).not.toBeInTheDocument()
    expect(button()).toHaveFocus()

    await user.click(button())
    await user.click(button())
    expect(screen.queryByRole('menu')).not.toBeInTheDocument()

    await user.click(button())
    await user.click(screen.getByText('Elsewhere'))
    expect(screen.queryByRole('menu')).not.toBeInTheDocument()
    expect(onSelect).not.toHaveBeenCalled()
  })
})
