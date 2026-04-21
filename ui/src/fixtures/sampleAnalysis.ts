import type { AnalysisDocument } from '../types'

export const sampleAnalysis: AnalysisDocument = {
  schema_version: '1',
  project_root: '/tmp/demo',
  entry: {
    name: 'sample.analyze',
    node_id: 'node:analyze',
    ambiguous_matches: [],
  },
  depth_limit: null,
  nodes: {
    'node:analyze': {
      kind: 'function',
      qualname: 'sample.analyze',
      file: '/tmp/demo/sample.py',
      lineno: 1,
      end_lineno: 3,
      source: 'def analyze():\n    return build_analysis()',
    },
    'node:build': {
      kind: 'function',
      qualname: 'sample.build_analysis',
      file: '/tmp/demo/sample.py',
      lineno: 5,
      end_lineno: 8,
      source: 'def build_analysis():\n    return helper()',
    },
    'node:helper': {
      kind: 'function',
      qualname: 'sample.helper',
      file: '/tmp/demo/sample.py',
      lineno: 10,
      end_lineno: 11,
      source: 'def helper():\n    return 1',
    },
  },
  edges: [
    {
      id: 'edge:1',
      kind: 'call',
      from: 'node:analyze',
      to: 'node:build',
      resolution: 'project',
      lineno: 2,
    },
    {
      id: 'edge:2',
      kind: 'call',
      from: 'node:build',
      to: 'node:helper',
      resolution: 'project',
      lineno: 6,
    },
    {
      id: 'edge:3',
      kind: 'call',
      from: 'node:analyze',
      to: 'builtin:print',
      resolution: 'builtin',
      lineno: 2,
    },
  ],
  diagnostics: {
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
  },
}
