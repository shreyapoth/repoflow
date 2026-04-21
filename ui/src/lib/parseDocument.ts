import type { AnalysisDocument, ResolutionKind } from '../types'

const RESOLUTIONS: ResolutionKind[] = ['project', 'stdlib', 'builtin', 'external']

const isObject = (value: unknown): value is Record<string, unknown> =>
  typeof value === 'object' && value !== null

const isStringArray = (value: unknown): value is string[] =>
  Array.isArray(value) && value.every((item) => typeof item === 'string')

export function parseAnalysisDocument(value: unknown): AnalysisDocument {
  if (!isObject(value)) {
    throw new Error('Invalid analysis document: expected object')
  }

  if (value.schema_version !== '1') {
    throw new Error('Invalid analysis document: schema_version must be "1"')
  }

  if (typeof value.project_root !== 'string') {
    throw new Error('Invalid analysis document: project_root must be a string')
  }

  const { entry, diagnostics, nodes, edges, depth_limit: depthLimit } = value

  if (!isObject(entry)) {
    throw new Error('Invalid analysis document: entry must be an object')
  }
  if (typeof entry.name !== 'string') {
    throw new Error('Invalid analysis document: entry.name must be a string')
  }
  if (entry.node_id !== null && typeof entry.node_id !== 'string') {
    throw new Error('Invalid analysis document: entry.node_id must be string|null')
  }
  if (!isStringArray(entry.ambiguous_matches)) {
    throw new Error('Invalid analysis document: entry.ambiguous_matches must be string[]')
  }

  if (depthLimit !== null && typeof depthLimit !== 'number') {
    throw new Error('Invalid analysis document: depth_limit must be number|null')
  }

  if (!isObject(nodes)) {
    throw new Error('Invalid analysis document: nodes must be an object')
  }
  for (const node of Object.values(nodes)) {
    if (!isObject(node)) {
      throw new Error('Invalid analysis document: each node must be an object')
    }
    if (
      typeof node.kind !== 'string' ||
      typeof node.qualname !== 'string' ||
      typeof node.file !== 'string' ||
      typeof node.lineno !== 'number' ||
      (node.end_lineno !== null && typeof node.end_lineno !== 'number') ||
      typeof node.source !== 'string'
    ) {
      throw new Error('Invalid analysis document: malformed node record')
    }
  }

  if (!Array.isArray(edges)) {
    throw new Error('Invalid analysis document: edges must be an array')
  }
  for (const edge of edges) {
    if (!isObject(edge)) {
      throw new Error('Invalid analysis document: each edge must be an object')
    }
    if (
      typeof edge.id !== 'string' ||
      edge.kind !== 'call' ||
      typeof edge.from !== 'string' ||
      typeof edge.to !== 'string' ||
      !RESOLUTIONS.includes(edge.resolution as ResolutionKind) ||
      (edge.lineno !== null && typeof edge.lineno !== 'number')
    ) {
      throw new Error('Invalid analysis document: malformed edge record')
    }
  }

  if (!isObject(diagnostics)) {
    throw new Error('Invalid analysis document: diagnostics must be an object')
  }
  if (!Array.isArray(diagnostics.syntax_errors) || !Array.isArray(diagnostics.external_calls)) {
    throw new Error('Invalid analysis document: malformed diagnostics')
  }
  for (const item of diagnostics.syntax_errors) {
    if (!isObject(item) || typeof item.path !== 'string' || typeof item.message !== 'string') {
      throw new Error('Invalid analysis document: malformed syntax error diagnostic')
    }
  }
  for (const item of diagnostics.external_calls) {
    if (!isObject(item) || typeof item.context !== 'string' || typeof item.detail !== 'string') {
      throw new Error('Invalid analysis document: malformed external call diagnostic')
    }
  }

  return value as unknown as AnalysisDocument
}
