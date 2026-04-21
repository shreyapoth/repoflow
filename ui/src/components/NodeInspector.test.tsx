import { render, screen } from '@testing-library/react'
import type { Edge } from 'reactflow'
import { NodeInspector } from './NodeInspector'
import type { FlowEdgeData, FlowNodeData } from '../lib/transform'

const node: FlowNodeData = {
  label: 'analyze',
  qualname: 'sample.analyze',
  kind: 'function',
  file: '/tmp/sample.py',
  lineno: 1,
  endLineno: 2,
  source: 'def analyze(): pass',
  isEntry: true,
  childrenCount: 3,
}

const edges: Array<Edge<FlowEdgeData>> = [
  {
    id: '1',
    source: 'node:a',
    target: 'node:b',
    data: { resolution: 'project', lineno: 1 },
  },
  {
    id: '2',
    source: 'node:a',
    target: 'node:c',
    data: { resolution: 'builtin', lineno: 1 },
  },
]

describe('NodeInspector', () => {
  it('shows selected node details and grouped counts', () => {
    render(<NodeInspector selectedNode={node} outgoingEdges={edges} />)
    expect(screen.getByText('sample.analyze')).toBeInTheDocument()
    expect(screen.getByText('Project: 1')).toBeInTheDocument()
    expect(screen.getByText('Builtins: 1')).toBeInTheDocument()
  })
})
