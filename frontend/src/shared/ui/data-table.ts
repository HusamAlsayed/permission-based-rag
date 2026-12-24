export interface TableColumn<Row, Key extends string = string> {
  /** Also the name of the slot that can render the column's cells. */
  key: Key
  label: string
  /** The cell's text, for columns without a slot. */
  text?: (row: Row) => string
  /** Marks the column that names the row, so screen readers announce it with every cell. */
  isRowHeader?: boolean
}
