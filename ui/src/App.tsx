import { useMemo, useState } from 'react'
import { DiagnosticsPanel } from './components/DiagnosticsPanel'
import { GraphCanvas } from './components/GraphCanvas'
import { NodeInspector } from './components/NodeInspector'
import { Toolbar } from './components/Toolbar'
import { sampleAnalysis } from './fixtures/sampleAnalysis'
import { filterGraphModel } from './lib/filters'
import { toGraphModel } from './lib/transform'
import type { AnalysisDocument, ResolutionKind } from './types'

function App() {
  const [document, setDocument] = useState<AnalysisDocument>(sampleAnalysis)
  const [loadedFileName, setLoadedFileName] = useState<string | null>(null)
  const [loadError, setLoadError] = useState<string | null>(null)
  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(sampleAnalysis.entry.node_id)
  const [query, setQuery] = useState('')
  const [fitViewNonce, setFitViewNonce] = useState(0)
  const [resolutions, setResolutions] = useState<Record<ResolutionKind, boolean>>({
    project: true,
    stdlib: true,
    builtin: true,
    external: true,
  })

  const graphModel = useMemo(() => toGraphModel(document), [document])
  const filteredModel = useMemo(
    () => filterGraphModel(graphModel, { query, resolutions }),
    [graphModel, query, resolutions],
  )

  const selectedNode = useMemo(
    () => filteredModel.nodes.find((node) => node.id === selectedNodeId)?.data ?? null,
    [filteredModel.nodes, selectedNodeId],
  )
  const outgoingEdges = useMemo(
    () => filteredModel.edges.filter((edge) => edge.source === selectedNodeId),
    [filteredModel.edges, selectedNodeId],
  )

  return (
    <main className="layout">
      <section className="left-column">
        <NodeInspector selectedNode={selectedNode} outgoingEdges={outgoingEdges} />
        <DiagnosticsPanel diagnostics={document.diagnostics} />
      </section>
      <section className="right-column">
        <Toolbar
          query={query}
          onQueryChange={setQuery}
          resolutions={resolutions}
          onToggleResolution={(resolution) =>
            setResolutions((prev) => ({ ...prev, [resolution]: !prev[resolution] }))
          }
          onReset={() => {
            setQuery('')
            setResolutions({ project: true, stdlib: true, builtin: true, external: true })
            setFitViewNonce((x) => x + 1)
          }}
          onFit={() => setFitViewNonce((x) => x + 1)}
          onLoadDocument={(next, fileName) => {
            setDocument(next)
            setLoadedFileName(fileName)
            setLoadError(null)
            setSelectedNodeId(next.entry.node_id)
            setQuery('')
            setFitViewNonce((x) => x + 1)
          }}
          onLoadError={(message) => setLoadError(message)}
          loadedFileName={loadedFileName}
        />
        {loadError ? <p className="toolbar__error">Failed to load file: {loadError}</p> : null}
        <GraphCanvas
          nodes={filteredModel.nodes}
          edges={filteredModel.edges}
          selectedNodeId={selectedNodeId}
          onSelectNode={setSelectedNodeId}
          fitViewNonce={fitViewNonce}
        />
      </section>
    </main>
  )
}

export default App
