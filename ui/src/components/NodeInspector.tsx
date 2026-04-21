import type { Edge } from 'reactflow'
import type { FlowEdgeData, FlowNodeData } from '../lib/transform'
import type { ResolutionKind } from '../types'

interface NodeInspectorProps {
  selectedNode: FlowNodeData | null
  outgoingEdges: Array<Edge<FlowEdgeData>>
}

const RESOLUTIONS: ResolutionKind[] = ['project', 'stdlib', 'builtin', 'external']

export function NodeInspector({ selectedNode, outgoingEdges }: NodeInspectorProps) {
  const buckets = RESOLUTIONS.reduce<Record<ResolutionKind, number>>(
    (acc, resolution) => {
      acc[resolution] = outgoingEdges.filter((edge) => edge.data?.resolution === resolution).length
      return acc
    },
    { project: 0, stdlib: 0, builtin: 0, external: 0 },
  )

  return (
    <aside className="inspector">
      <h2>Node Inspector</h2>
      {!selectedNode ? (
        <p className="inspector__hint">Select a node in the graph to inspect it.</p>
      ) : (
        <>
          <div className="inspector__card">
            <div className="inspector__kind">{selectedNode.kind}</div>
            <h3>{selectedNode.label}</h3>
            <p className="inspector__qualname">{selectedNode.qualname}</p>
            <p>
              <strong>File:</strong> {selectedNode.file}
            </p>
            <p>
              <strong>Lines:</strong> {selectedNode.lineno}
              {selectedNode.endLineno ? `-${selectedNode.endLineno}` : ''}
            </p>
            <p>
              <strong>Children:</strong> {selectedNode.childrenCount}
            </p>
          </div>
          <div className="inspector__buckets">
            <h4>Outgoing calls</h4>
            <ul>
              <li>Project: {buckets.project}</li>
              <li>Stdlib: {buckets.stdlib}</li>
              <li>Builtins: {buckets.builtin}</li>
              <li>External: {buckets.external}</li>
            </ul>
          </div>
          <div className="inspector__source">
            <h4>Source</h4>
            <pre>{selectedNode.source || '// Source unavailable'}</pre>
          </div>
        </>
      )}
    </aside>
  )
}
