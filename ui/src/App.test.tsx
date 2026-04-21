import { render, screen } from '@testing-library/react'
import App from './App'

describe('App graph shell', () => {
  it('renders inspector, diagnostics, and graph sections', () => {
    render(<App />)
    expect(screen.getByRole('heading', { name: 'Node Inspector' })).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'Diagnostics' })).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'Call Graph' })).toBeInTheDocument()
    expect(screen.getByPlaceholderText('Search function qualname')).toBeInTheDocument()
  })
})
