import { describe, expect, it } from 'vitest'

import { renderMarkdown } from './markdown'

function render(text: string): HTMLElement {
  const element = document.createElement('div')
  element.innerHTML = renderMarkdown(text)
  return element
}

describe('renderMarkdown', () => {
  it('renders formatting', () => {
    expect(render('- **one**\n- two').querySelectorAll('li')).toHaveLength(2)
  })

  it('keeps single line breaks only when asked', () => {
    expect(renderMarkdown('one\ntwo', { keepLineBreaks: true })).toContain('<br>')
    expect(renderMarkdown('one\ntwo')).not.toContain('<br>')
  })

  it('shows raw HTML as text', () => {
    const element = render('<script>alert(1)</script> <img src=x onerror=alert(1)>')
    expect(element.querySelector('script, img')).toBeNull()
    expect(element).toHaveTextContent('<script>alert(1)</script>')
  })

  it.each([
    '![x](https://evil.example/?q=secret)',
    '![x][ref]\n\n[ref]: https://evil.example/?q=secret',
  ])('never loads images: %s', (text) => {
    expect(render(text).querySelector('img')).toBeNull()
  })

  it('refuses script links', () => {
    expect(render('[x](javascript:alert(1))').querySelector('a')).toBeNull()
  })

  it('opens links in a new tab without access to this one', () => {
    const link = render('[docs](https://example.com)').querySelector('a')
    expect(link).toHaveAttribute('target', '_blank')
    expect(link).toHaveAttribute('rel', 'noopener noreferrer')
  })
})
