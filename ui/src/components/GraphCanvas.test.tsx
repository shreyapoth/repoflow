import { render, screen } from '@testing-library/react'
import { GraphCanvas } from './GraphCanvas'
import type { FlowEdgeData, FlowNodeData } from '../lib/transform'
import type { Edge, Node } from 'reactflow'

describe('GraphCanvas', () => {
  it('renders graph canvas and fit-view control', () => {
    const nodes: Array<Node<FlowNodeData>> = [
      {
        id: 'node:a',
        position: { x: 0, y: 0 },
        data: {
          label: 'analyze',
          qualname: 'sample.analyze',
          kind: 'function',
          file: '/tmp/a.py',
          lineno: 1,
          endLineno: 2,
          source: '',
          isEntry: true,
          childrenCount: 0,
        },
        type: 'default',
      },
    ]
    const edges: Array<Edge<FlowEdgeData>> = []

    render(
      <GraphCanvas
        nodes={nodes}
        edges={edges}
        selectedNodeId={null}
        onSelectNode={() => {}}
      />,
    )

    expect(screen.getByTestId('graph-canvas')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Fit view' })).toBeInTheDocument()
  })
})
