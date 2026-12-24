import { screen, within } from '@testing-library/dom'
import { afterEach, describe, expect, it } from 'vitest'
import { type App, createApp, h } from 'vue'

import type { TableColumn } from './data-table'
import DataTable from './DataTable.vue'

interface Person {
  id: string
  name: string
  age: number
}

const people: Person[] = [
  { id: 'a', name: 'Alice', age: 41 },
  { id: 'b', name: 'Bob', age: 29 },
]
const columns: TableColumn<Person, 'name' | 'age'>[] = [
  { key: 'name', label: 'Name', text: (person) => person.name, isRowHeader: true },
  { key: 'age', label: 'Age', text: (person) => String(person.age) },
]

let app: App | undefined

function renderTable(rows: Person[], slots = {}): void {
  app = createApp(() =>
    h(
      DataTable<Person, 'name' | 'age'>,
      { label: 'People', columns, rows, rowKey: (person: Person) => person.id },
      slots,
    ),
  )
  app.mount(document.body.appendChild(document.createElement('div')))
}

afterEach(() => {
  app?.unmount()
  document.body.replaceChildren()
})

describe('DataTable', () => {
  it('shows a header per column and a named row per item', () => {
    renderTable(people)
    const table = within(screen.getByRole('table', { name: 'People' }))

    expect(table.getAllByRole('columnheader').map((cell) => cell.textContent)).toEqual([
      'Name',
      'Age',
    ])
    expect(table.getAllByRole('rowheader').map((cell) => cell.textContent)).toEqual([
      'Alice',
      'Bob',
    ])
    expect(table.getAllByRole('cell').map((cell) => cell.textContent)).toEqual(['41', '29'])
  })

  it('lets a slot render the cells of its column', () => {
    renderTable(people, { age: ({ row }: { row: Person }) => h('b', `${row.age} years`) })

    expect(screen.getByText('41 years')).toBeVisible()
    expect(screen.getByRole('rowheader', { name: 'Alice' })).toBeVisible()
  })

  it('keeps the header when there are no rows', () => {
    renderTable([])
    expect(screen.getAllByRole('row')).toHaveLength(1)
  })
})
