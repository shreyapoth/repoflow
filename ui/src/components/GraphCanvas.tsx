import { useCallback, useEffect } from 'react'
import ReactFlow, {
  Background,
  BackgroundVariant,
  Controls,
  ReactFlowProvider,
  useReactFlow,
  type Edge,
  type Node,
} from 'reactflow'
import type { FlowEdgeData, FlowNodeData } from '../lib/transform'

interface GraphCanvasProps {
  nodes: Array<Node<FlowNodeData>>
  edges: Array<Edge<FlowEdgeData>>
  selectedNodeId: string | null
  onSelectNode: (nodeId: string | null) => void
  fitViewNonce?: number
}

function GraphCanvasInner({
  nodes,
  edges,
  selectedNodeId,
  onSelectNode,
  fitViewNonce = 0,
}: GraphCanvasProps) {
  const { fitView } = useReactFlow()

  useEffect(() => {
    if (nodes.length === 0) {
      return
    }
    void fitView({ padding: 0.25, duration: 350 })
  }, [fitView, nodes])

  useEffect(() => {
    if (nodes.length === 0) {
      return
    }
    void fitView({ padding: 0.25, duration: 250 })
  }, [fitView, fitViewNonce, nodes.length])

  const onFitView = useCallback(() => {
    void fitView({ padding: 0.25, duration: 250 })
  }, [fitView])

  return (
    <section className="graph-panel">
      <div className="graph-panel__header">
        <h2>Call Graph</h2>
        <button type="button" onClick={onFitView}>
          Fit view
        </button>
      </div>
      <div className="graph-panel__canvas" data-testid="graph-canvas">
        <ReactFlow
          nodes={nodes.map((node) => ({
            ...node,
            selected: node.id === selectedNodeId,
            style: {
              border: node.data.isEntry ? '1px solid #f6d365' : '1px solid #2b426f',
              background: node.data.isEntry ? 'rgba(88, 60, 12, 0.82)' : 'rgba(14, 24, 42, 0.92)',
              color: '#e5efff',
              borderRadius: '12px',
              padding: '4px',
              boxShadow: node.data.isEntry
                ? '0 0 22px rgba(246, 211, 101, 0.36)'
                : '0 0 16px rgba(78, 124, 206, 0.16)',
            },
          }))}
          edges={edges}
          fitView
          minZoom={0.2}
          maxZoom={1.6}
          onNodeClick={(_event, node) => onSelectNode(node.id)}
          onPaneClick={() => onSelectNode(null)}
          defaultEdgeOptions={{ type: 'smoothstep' }}
        >
          <Background color="#22314d" gap={24} variant={BackgroundVariant.Dots} />
          <Controls showInteractive={false} />
        </ReactFlow>
      </div>
    </section>
  )
}

export function GraphCanvas(props: GraphCanvasProps) {
  return (
    <ReactFlowProvider>
      <GraphCanvasInner {...props} />
    </ReactFlowProvider>
  )
}
