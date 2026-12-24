const mediumDate = new Intl.DateTimeFormat(undefined, { dateStyle: 'medium' })

export const formatDate = (timestamp: string): string => mediumDate.format(new Date(timestamp))
