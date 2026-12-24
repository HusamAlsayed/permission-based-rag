import { screen } from '@testing-library/dom'
import { userEvent } from '@testing-library/user-event'
import { afterEach, describe, expect, it } from 'vitest'
import { type App, createApp, h, nextTick, ref } from 'vue'

import BaseSelect from './BaseSelect.vue'

let app: App | undefined

afterEach(() => {
  app?.unmount()
  document.body.replaceChildren()
})

describe('BaseSelect', () => {
  it('keeps the type of the values, and shows a value whose option arrives later', async () => {
    const chosen = ref(20)
    const limits = ref([5, 10])
    app = createApp(() =>
      h(
        BaseSelect<number>,
        {
          'aria-label': 'Results',
          modelValue: chosen.value,
          'onUpdate:modelValue': (next: number) => (chosen.value = next),
        },
        () => limits.value.map((limit) => h('option', { key: limit, value: limit }, limit)),
      ),
    )
    app.mount(document.body.appendChild(document.createElement('div')))
    const select = screen.getByLabelText('Results')

    limits.value = [5, 10, 20]
    await nextTick()
    expect(select).toHaveDisplayValue('20')

    await userEvent.selectOptions(select, '10')
    expect(chosen.value).toBe(10)
  })
})
