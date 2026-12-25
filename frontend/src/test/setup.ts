import '@testing-library/jest-dom/vitest'

import { afterAll, afterEach, beforeAll, vi } from 'vitest'

import { unmountApp } from './render-app'
import { server } from './server'

beforeAll(() => {
  // jsdom has no layout, so it does not implement scrolling.
  vi.stubGlobal('scrollTo', () => undefined)
  Element.prototype.scrollIntoView = () => undefined
  // Nor does it implement modal dialogs.
  HTMLDialogElement.prototype.showModal = function () {
    this.open = true
  }
  HTMLDialogElement.prototype.close = function () {
    this.open = false
    this.dispatchEvent(new Event('close'))
  }
  server.listen({ onUnhandledFrame: 'error' })
})
afterEach(() => {
  unmountApp()
  server.resetHandlers()
  sessionStorage.clear()
  vi.useRealTimers()
})
afterAll(() => {
  server.close()
})
