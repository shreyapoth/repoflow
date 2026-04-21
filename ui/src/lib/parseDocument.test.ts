import { parseAnalysisDocument } from './parseDocument'

const validDocument = {
  schema_version: '1',
  project_root: '/tmp/proj',
  entry: {
    name: 'pkg.mod.run',
    node_id: 'node:abc',
    ambiguous_matches: [],
  },
  depth_limit: null,
  nodes: {
    'node:abc': {
      kind: 'function',
      qualname: 'pkg.mod.run',
      file: '/tmp/proj/pkg/mod.py',
      lineno: 1,
      end_lineno: 3,
      source: 'def run():\n  pass',
    },
  },
  edges: [
    {
      id: 'edge:1',
      kind: 'call',
      from: 'node:abc',
      to: 'builtin:print',
      resolution: 'builtin',
      lineno: 2,
    },
  ],
  diagnostics: {
    syntax_errors: [],
    external_calls: [],
  },
} as const

describe('parseAnalysisDocument', () => {
  it('accepts a valid v1 payload', () => {
    const parsed = parseAnalysisDocument(validDocument)
    expect(parsed.schema_version).toBe('1')
    expect(parsed.entry.name).toBe('pkg.mod.run')
  })

  it('rejects wrong schema version', () => {
    expect(() =>
      parseAnalysisDocument({
        ...validDocument,
        schema_version: '2',
      }),
    ).toThrow('schema_version')
  })

  it('rejects malformed diagnostics', () => {
    expect(() =>
      parseAnalysisDocument({
        ...validDocument,
        diagnostics: {
          syntax_errors: [{ path: '/a.py' }],
          external_calls: [],
        },
      }),
    ).toThrow('syntax error diagnostic')
  })
})
