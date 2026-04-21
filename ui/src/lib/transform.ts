import type { Edge, Node } from 'reactflow'
import type { AnalysisDocument, ResolutionKind } from '../types'

export interface FlowNodeData {
  label: string
  qualname: string
  kind: string
  file: string
  lineno: number
  endLineno: number | null
  source: string
  isEntry: boolean
  childrenCount: number
}

export interface FlowEdgeData {
  resolution: ResolutionKind
  lineno: number | null
}

export interface GraphModel {
  nodes: Array<Node<FlowNodeData>>
  edges: Array<Edge<FlowEdgeData>>
}

const X_GAP = 280
const Y_GAP = 120

export function toGraphModel(document: AnalysisDocument): GraphModel {
  const projectEdges = document.edges.filter((edge) => edge.to in document.nodes)
  const outgoingCount: Record<string, number> = {}
  for (const edge of projectEdges) {
    outgoingCount[edge.from] = (outgoingCount[edge.from] ?? 0) + 1
  }

  const depth = computeDepthMap(document)
  const rows = new Map<number, string[]>()
  for (const nodeId of Object.keys(document.nodes).sort()) {
    const d = depth.get(nodeId) ?? 0
    rows.set(d, [...(rows.get(d) ?? []), nodeId])
  }

  const positions = new Map<string, { x: number; y: number }>()
  for (const [rowDepth, ids] of [...rows.entries()].sort((a, b) => a[0] - b[0])) {
    ids.sort((a, b) => document.nodes[a].qualname.localeCompare(document.nodes[b].qualname))
    ids.forEach((id, column) => {
      positions.set(id, { x: column * X_GAP, y: rowDepth * Y_GAP })
    })
  }

  const nodes: Array<Node<FlowNodeData>> = Object.entries(document.nodes)
    .sort((a, b) => a[1].qualname.localeCompare(b[1].qualname))
    .map(([id, node]) => ({
      id,
      position: positions.get(id) ?? { x: 0, y: 0 },
      data: {
        label: shortName(node.qualname),
        qualname: node.qualname,
        kind: node.kind,
        file: node.file,
        lineno: node.lineno,
        endLineno: node.end_lineno,
        source: node.source,
        isEntry: document.entry.node_id === id,
        childrenCount: outgoingCount[id] ?? 0,
      },
      type: 'default',
    }))

  const edges: Array<Edge<FlowEdgeData>> = projectEdges.map((edge) => ({
    id: edge.id,
    source: edge.from,
    target: edge.to,
    animated: edge.resolution !== 'project',
    type: 'smoothstep',
    data: {
      resolution: edge.resolution,
      lineno: edge.lineno,
    },
  }))

  return { nodes, edges }
}

function computeDepthMap(document: AnalysisDocument): Map<string, number> {
  const depth = new Map<string, number>()
  const start = document.entry.node_id
  if (!start || !(start in document.nodes)) {
    return depth
  }

  depth.set(start, 0)
  const queue = [start]
  while (queue.length > 0) {
    const current = queue.shift()!
    const nextDepth = (depth.get(current) ?? 0) + 1
    for (const edge of document.edges) {
      if (edge.from !== current || !(edge.to in document.nodes) || depth.has(edge.to)) {
        continue
      }
      depth.set(edge.to, nextDepth)
      queue.push(edge.to)
    }
  }
  return depth
}

function shortName(qualname: string): string {
  const parts = qualname.split('.')
  return parts.at(-1) ?? qualname
}
