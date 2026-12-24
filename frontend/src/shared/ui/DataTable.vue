<script setup lang="ts" generic="Row, Key extends string">
import type { TableColumn } from './data-table'

/**
 * A table of `rows`. Cells show the column's `text`, or whatever the slot named after the
 * column's key renders: <template #title="{ row }">. Loading and empty states are up to the page.
 */
const { label, columns, rows, rowKey } = defineProps<{
  /** Names the table for screen readers. */
  label: string
  columns: readonly TableColumn<Row>[]
  rows: readonly Row[]
  rowKey: (row: Row) => string
}>()
defineSlots<Partial<Record<Key, (props: { row: Row }) => unknown>>>()
</script>

<template>
  <!-- Focusable, so that a table wider than the screen can be scrolled with the keyboard. -->
  <div class="scroller" role="region" :aria-label="label" tabindex="0">
    <table :aria-label="label">
      <thead>
        <tr>
          <th v-for="column in columns" :key="column.key" scope="col">{{ column.label }}</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="row in rows" :key="rowKey(row)">
          <component
            :is="column.isRowHeader ? 'th' : 'td'"
            v-for="column in columns"
            :key="column.key"
            :scope="column.isRowHeader ? 'row' : undefined"
          >
            <slot :name="column.key as Key" :row="row">{{ column.text?.(row) }}</slot>
          </component>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<style scoped>
.scroller {
  overflow-x: auto;
  border-radius: var(--radius-large);
  background: var(--color-surface);
  box-shadow: var(--shadow);
}

table {
  width: 100%;
  border-collapse: collapse;
}

th,
td {
  padding: var(--space-3) var(--space-4);
  text-align: start;
  vertical-align: top;
}

thead th {
  color: var(--color-ink-soft);
  font-size: var(--text-small);
  font-weight: 600;
  white-space: nowrap;
}

tbody th {
  font-weight: 600;
}

tbody tr {
  border-top: 1px solid var(--color-line);
}

tbody tr:hover {
  background: var(--color-hover);
}
</style>
