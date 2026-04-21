import { useState, type ChangeEvent, type DragEvent } from 'react'
import { parseAnalysisDocument } from '../lib/parseDocument'
import type { AnalysisDocument, ResolutionKind } from '../types'

interface ToolbarProps {
  query: string
  onQueryChange: (value: string) => void
  resolutions: Record<ResolutionKind, boolean>
  onToggleResolution: (resolution: ResolutionKind) => void
  onReset: () => void
  onFit: () => void
  onLoadDocument: (document: AnalysisDocument, fileName: string) => void
  onLoadError: (message: string) => void
  loadedFileName: string | null
}

const RESOLUTIONS: ResolutionKind[] = ['project', 'stdlib', 'builtin', 'external']

export function Toolbar({
  query,
  onQueryChange,
  resolutions,
  onToggleResolution,
  onReset,
  onFit,
  onLoadDocument,
  onLoadError,
  loadedFileName,
}: ToolbarProps) {
  const [isDragging, setIsDragging] = useState(false)

  const readFile = async (file: File) => {
    try {
      const text = await file.text()
      const raw = JSON.parse(text)
      const parsed = parseAnalysisDocument(raw)
      onLoadDocument(parsed, file.name)
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to parse JSON file'
      onLoadError(message)
    }
  }

  const onFileChange = async (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0]
    if (!file) {
      return
    }
    await readFile(file)
    event.target.value = ''
  }

  const onDrop = async (event: DragEvent<HTMLDivElement>) => {
    event.preventDefault()
    setIsDragging(false)
    const file = event.dataTransfer.files?.[0]
    if (!file) {
      return
    }
    await readFile(file)
  }

  return (
    <header className="toolbar">
      <label className="toolbar__file" title="Pick a repoflow JSON file">
        Load JSON file
        <input type="file" accept="application/json" onChange={onFileChange} />
      </label>
      <div
        className={`toolbar__dropzone${isDragging ? ' toolbar__dropzone--active' : ''}`}
        onDragEnter={() => setIsDragging(true)}
        onDragOver={(event) => {
          event.preventDefault()
          setIsDragging(true)
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={onDrop}
      >
        {loadedFileName ? `Loaded: ${loadedFileName}` : 'Drop a .json file here'}
      </div>
      <input
        className="toolbar__search"
        value={query}
        onChange={(event) => onQueryChange(event.target.value)}
        placeholder="Search function qualname"
      />
      <div className="toolbar__filters">
        {RESOLUTIONS.map((resolution) => (
          <label key={resolution}>
            <input
              type="checkbox"
              checked={resolutions[resolution]}
              onChange={() => onToggleResolution(resolution)}
            />
            {resolution}
          </label>
        ))}
      </div>
      <button type="button" onClick={onReset}>
        Reset
      </button>
      <button type="button" onClick={onFit}>
        Fit view
      </button>
    </header>
  )
}
