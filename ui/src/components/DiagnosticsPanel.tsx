import type { Diagnostics } from '../types'

interface DiagnosticsPanelProps {
  diagnostics: Diagnostics
}

export function DiagnosticsPanel({ diagnostics }: DiagnosticsPanelProps) {
  return (
    <section className="diagnostics">
      <h3>Diagnostics</h3>
      <div className="diagnostics__group">
        <h4>Syntax errors ({diagnostics.syntax_errors.length})</h4>
        {diagnostics.syntax_errors.length === 0 ? (
          <p className="diagnostics__empty">No syntax errors.</p>
        ) : (
          <ul>
            {diagnostics.syntax_errors.map((item) => (
              <li key={`${item.path}:${item.message}`}>
                <code>{item.path}</code>
                <p>{item.message}</p>
              </li>
            ))}
          </ul>
        )}
      </div>
      <div className="diagnostics__group">
        <h4>External calls ({diagnostics.external_calls.length})</h4>
        {diagnostics.external_calls.length === 0 ? (
          <p className="diagnostics__empty">No external call diagnostics.</p>
        ) : (
          <ul>
            {diagnostics.external_calls.map((item) => (
              <li key={`${item.context}:${item.detail}`}>
                <code>{item.context}</code>
                <p>{item.detail}</p>
              </li>
            ))}
          </ul>
        )}
      </div>
    </section>
  )
}
