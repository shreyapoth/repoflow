import type { GraphModel } from './transform'
import { filterGraphModel } from './filters'

const model: GraphModel = {
  nodes: [
    {
      id: 'node:a',
      position: { x: 0, y: 0 },
      data: {
        label: 'analyze',
        qualname: 'pkg.analyze',
        kind: 'function',
        file: '/tmp/a.py',
        lineno: 1,
        endLineno: 2,
        source: '',
        isEntry: true,
        childrenCount: 1,
      },
      type: 'default',
    },
    {
      id: 'node:b',
      position: { x: 10, y: 10 },
      data: {
        label: 'helper',
        qualname: 'pkg.helper',
        kind: 'function',
        file: '/tmp/b.py',
        lineno: 3,
        endLineno: 4,
        source: '',
        isEntry: false,
        childrenCount: 0,
      },
      type: 'default',
    },
  ],
  edges: [
    {
      id: 'edge:1',
      source: 'node:a',
      target: 'node:b',
      type: 'smoothstep',
      data: { resolution: 'project', lineno: 2 },
    },
  ],
}

describe('filterGraphModel', () => {
  it('filters by query', () => {
    const out = filterGraphModel(model, {
      query: 'helper',
      resolutions: { project: true, stdlib: true, builtin: true, external: true },
    })
    expect(out.nodes.map((n) => n.id)).toEqual(['node:b'])
  })

  it('filters edges by resolution toggles', () => {
    const out = filterGraphModel(model, {
      query: '',
      resolutions: { project: false, stdlib: true, builtin: true, external: true },
    })
    expect(out.edges).toHaveLength(0)
  })
})
