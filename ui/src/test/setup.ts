import '@testing-library/jest-dom/vitest'

class ResizeObserverMock {
  observe() {}
  unobserve() {}
  disconnect() {}
}

// React Flow relies on ResizeObserver in browser environments.
// jsdom does not provide it by default.
globalThis.ResizeObserver = ResizeObserverMock as typeof ResizeObserver
