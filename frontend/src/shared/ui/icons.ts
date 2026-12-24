/** Outlines on a 24 by 24 grid. */
export const ICONS = {
  ask: 'M4 5h16v11H10l-4 4v-4H4zM8 9h8M8 12.5h5',
  search: 'M10.5 4a6.5 6.5 0 1 0 0 13 6.5 6.5 0 0 0 0-13ZM15.5 15.5 21 21',
  documents: 'M4 5h16v14H4zM4 10h16M4 14.5h16M10 10v9',
  add: 'M6 3h8l4 4v14H6zM14 3v4h4M12 11v6M9 14h6',
  invite:
    'M10 4a4 4 0 1 0 0 8 4 4 0 0 0 0-8ZM3 20c.6-3.4 3.4-5 7-5 1.5 0 2.9.3 4 .9M18 14v6M15 17h6',
} as const

export type IconName = keyof typeof ICONS
