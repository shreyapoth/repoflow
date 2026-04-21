export type ResolutionKind = 'project' | 'stdlib' | 'builtin' | 'external'

export interface EntryInfo {
  name: string
  node_id: string | null
  ambiguous_matches: string[]
}

export interface NodeRecord {
  kind: string
  qualname: string
  file: string
  lineno: number
  end_lineno: number | null
  source: string
}

export interface EdgeRecord {
  id: string
  kind: 'call'
  from: string
  to: string
  resolution: ResolutionKind
  lineno: number | null
}

export interface SyntaxErrorDiagnostic {
  path: string
  message: string
}

export interface ExternalCallDiagnostic {
  context: string
  detail: string
}

export interface Diagnostics {
  syntax_errors: SyntaxErrorDiagnostic[]
  external_calls: ExternalCallDiagnostic[]
}

export interface AnalysisDocument {
  schema_version: '1'
  project_root: string
  entry: EntryInfo
  depth_limit: number | null
  nodes: Record<string, NodeRecord>
  edges: EdgeRecord[]
  diagnostics: Diagnostics
}
