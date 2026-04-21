import type { AnalysisDocument } from '../types'
import { toGraphModel } from './transform'

const doc: AnalysisDocument = {
  schema_version: '1',
  project_root: '/tmp/proj',
  entry: {
    name: 'pkg.run',
    node_id: 'node:a',
    ambiguous_matches: [],
  },
  depth_limit: null,
  nodes: {
    'node:a': {
      kind: 'function',
      qualname: 'pkg.run',
      file: '/tmp/proj/pkg.py',
      lineno: 1,
      end_lineno: 2,
      source: 'def run(): pass',
    },
    'node:b': {
      kind: 'function',
      qualname: 'pkg.step',
      file: '/tmp/proj/pkg.py',
      lineno: 4,
      end_lineno: 5,
      source: 'def step(): pass',
    },
  },
  edges: [
    {
      id: 'edge:1',
      kind: 'call',
      from: 'node:a',
      to: 'node:b',
      resolution: 'project',
      lineno: 2,
    },
    {
      id: 'edge:2',
      kind: 'call',
      from: 'node:a',
      to: 'builtin:len',
      resolution: 'builtin',
      lineno: 2,
    },
  ],
  diagnostics: {
    syntax_errors: [],
    external_calls: [],
  },
}

describe('toGraphModel', () => {
  it('maps nodes with entry highlighting and child counts', () => {
    const model = toGraphModel(doc)
    expect(model.nodes).toHaveLength(2)
    const entry = model.nodes.find((n) => n.id === 'node:a')
    const child = model.nodes.find((n) => n.id === 'node:b')
    expect(entry?.data.isEntry).toBe(true)
    expect(entry?.data.childrenCount).toBe(1)
    expect(child?.data.childrenCount).toBe(0)
  })

  it('maps only project-target edges to flow edges', () => {
    const model = toGraphModel(doc)
    expect(model.edges).toHaveLength(1)
    expect(model.edges[0].id).toBe('edge:1')
    expect(model.edges[0].data?.resolution).toBe('project')
  })

  it('assigns deeper y position to descendants', () => {
    const model = toGraphModel(doc)
    const entry = model.nodes.find((n) => n.id === 'node:a')
    const child = model.nodes.find((n) => n.id === 'node:b')
    expect(entry).toBeDefined()
    expect(child).toBeDefined()
    expect((child?.position.y ?? 0) > (entry?.position.y ?? 0)).toBe(true)
  })
})
