import { render, screen } from '@testing-library/react'
import { DiagnosticsPanel } from './DiagnosticsPanel'

describe('DiagnosticsPanel', () => {
  it('renders syntax and external call diagnostics', () => {
    render(
      <DiagnosticsPanel
        diagnostics={{
          syntax_errors: [
            {
              path: '/tmp/demo/broken.py',
              message: 'invalid syntax (line 8, column 5)',
            },
          ],
          external_calls: [
            {
              context: 'sample.analyze:2',
              detail: 'unresolved import call `requests.get`',
            },
          ],
        }}
      />,
    )

    expect(screen.getByText('Syntax errors (1)')).toBeInTheDocument()
    expect(screen.getByText('/tmp/demo/broken.py')).toBeInTheDocument()
    expect(screen.getByText('External calls (1)')).toBeInTheDocument()
    expect(screen.getByText('sample.analyze:2')).toBeInTheDocument()
  })
})
