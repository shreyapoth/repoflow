import type { Edge, Node } from 'reactflow'
import type { FlowEdgeData, FlowNodeData, GraphModel } from './transform'
import type { ResolutionKind } from '../types'

export type ResolutionFilters = Record<ResolutionKind, boolean>

export interface GraphFilters {
  query: string
  resolutions: ResolutionFilters
}

export function filterGraphModel(model: GraphModel, filters: GraphFilters): GraphModel {
  const normalized = filters.query.trim().toLowerCase()
  const allowed = new Set(
    (Object.entries(filters.resolutions) as Array<[ResolutionKind, boolean]>)
      .filter(([, on]) => on)
      .map(([resolution]) => resolution),
  )

  const baseNodes =
    normalized.length === 0
      ? model.nodes
      : model.nodes.filter((node) => {
          const haystack = `${node.data.qualname} ${node.data.label}`.toLowerCase()
          return haystack.includes(normalized)
        })

  const visibleNodeIds = new Set(baseNodes.map((node) => node.id))
  const edges = model.edges.filter(
    (edge) =>
      allowed.has(edge.data?.resolution ?? 'external') &&
      visibleNodeIds.has(edge.source) &&
      visibleNodeIds.has(edge.target),
  )

  const connected = new Set<string>()
  for (const edge of edges) {
    connected.add(edge.source)
    connected.add(edge.target)
  }
  const nodes =
    normalized.length === 0
      ? baseNodes
      : baseNodes.filter((node) => connected.has(node.id) || node.data.qualname.includes(normalized))

  return {
    nodes: nodes as Array<Node<FlowNodeData>>,
    edges: edges as Array<Edge<FlowEdgeData>>,
  }
}
