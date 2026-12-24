import MarkdownIt from 'markdown-it'

/**
 * Documents are untrusted, since anyone with write access can add them, and so are the answers
 * generated from them. Raw HTML is escaped, and markdown-it refuses javascript: and similar links.
 * Images are off, because merely showing one sends a request, and its URL could carry
 * document text to another site.
 */
const markdown = new MarkdownIt({ html: false, linkify: false }).disable('image')

markdown.renderer.rules.link_open = (tokens, index, options, _env, renderer) => {
  tokens[index]?.attrSet('target', '_blank')
  tokens[index]?.attrSet('rel', 'noopener noreferrer')
  return renderer.renderToken(tokens, index, options)
}

export function renderMarkdown(text: string, { keepLineBreaks = false } = {}): string {
  return markdown.set({ breaks: keepLineBreaks }).render(text)
}
