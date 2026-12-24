/** Outlines on a 24 by 24 grid. */
export const ICONS = {
  ask: 'M4 5h16v11H10l-4 4v-4H4zM8 9h8M8 12.5h5',
  search: 'M10.5 4a6.5 6.5 0 1 0 0 13 6.5 6.5 0 0 0 0-13ZM15.5 15.5 21 21',
  documents: 'M4 5h16v14H4zM4 10h16M4 14.5h16M10 10v9',
  edit: 'M4 20l1-4L16 5l3 3L8 19zM13.5 7.5l3 3',
  delete: 'M4 7h16M9 7V4h6v3M6.5 7l1 13h9l1-13M10 11v5M14 11v5',
  filter: 'M4 5h16l-6 7.5V19l-4-2v-4.5z',
  more: 'M12 4a1 1 0 1 0 0 2 1 1 0 0 0 0-2ZM12 11a1 1 0 1 0 0 2 1 1 0 0 0 0-2ZM12 18a1 1 0 1 0 0 2 1 1 0 0 0 0-2Z',
  chevron: 'M6 9.5l6 6 6-6',
  close: 'M6 6l12 12M18 6 6 18',
  plus: 'M12 5v14M5 12h14',
  invite:
    'M10 4a4 4 0 1 0 0 8 4 4 0 0 0 0-8ZM3 20c.6-3.4 3.4-5 7-5 1.5 0 2.9.3 4 .9M18 14v6M15 17h6',
} as const

export type IconName = keyof typeof ICONS
