import { useEffect, useMemo, useRef, useState } from "react";
import { ControlDrawer } from "./components/ControlDrawer.jsx";
import { GraphCanvas } from "./components/GraphCanvas.jsx";
import { SearchPalette } from "./components/SearchPalette.jsx";
import { buildFileGraph } from "./lib/buildFileGraph.js";
import { downloadGraphPng, downloadGraphSvg } from "./lib/exportGraph.js";

/** Empty = same origin (e.g. Vite proxy to project_api) or set VITE_API_URL=http://127.0.0.1:8788 */
const API_URL = import.meta.env.VITE_API_URL ?? "";

export default function App() {
  const [projectRoot, setProjectRoot] = useState("");
  const [pyFiles, setPyFiles] = useState([]);
  const [selectedRelFile, setSelectedRelFile] = useState("");
  const [fileGraphDoc, setFileGraphDoc] = useState(null);
  const [includeStdlib, setIncludeStdlib] = useState(true);
  const [includeExternal, setIncludeExternal] = useState(true);
  const [includeBuiltin, setIncludeBuiltin] = useState(true);
  const [includeProject, setIncludeProject] = useState(true);
  const [showOutbound, setShowOutbound] = useState(true);
  const [selectedNodeId, setSelectedNodeId] = useState("");
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [drawerTab, setDrawerTab] = useState("project");
  const [loadingFiles, setLoadingFiles] = useState(false);
  const [loadingGraph, setLoadingGraph] = useState(false);
  const [error, setError] = useState("");
  const [statusMessage, setStatusMessage] = useState("");
  const [paletteOpen, setPaletteOpen] = useState(false);
  const [paletteQuery, setPaletteQuery] = useState("");
  const [exportMenuOpen, setExportMenuOpen] = useState(false);
  const exportMenuRef = useRef(null);

  const graphBundle = useMemo(() => {
    if (!fileGraphDoc || typeof fileGraphDoc !== "object") {
      return { nodes: [], edges: [], hint: "" };
    }
    return buildFileGraph(fileGraphDoc, {
      showOutbound,
      includeStdlib,
      includeExternal,
      includeBuiltin,
      includeProject,
    });
  }, [fileGraphDoc, showOutbound, includeStdlib, includeExternal, includeBuiltin, includeProject]);

  const graph = { nodes: graphBundle.nodes, edges: graphBundle.edges };
  const graphHint = graphBundle.hint || "";

  const selectedNode = useMemo(
    () => graph.nodes.find((node) => node.id === selectedNodeId) ?? null,
    [graph.nodes, selectedNodeId],
  );

  const graphTitle = String(selectedRelFile || projectRoot || "graph");
  const hasGraph = graph.nodes.length > 0;

  const searchResults = useMemo(() => {
    const query = paletteQuery.trim().toLowerCase();
    if (!query) {
      return [];
    }

    const tokens = query.split(/\s+/).filter(Boolean);
    const results = [];
    const seen = new Set();

    const addResult = (result, haystack) => {
      const text = String(haystack ?? "").toLowerCase();
      if (!tokens.every((token) => text.includes(token))) {
        return;
      }
      if (seen.has(result.id)) {
        return;
      }

      let score = 3;
      if (text === query) {
        score = 0;
      } else if (text.startsWith(query)) {
        score = 1;
      } else if (text.includes(query)) {
        score = 2;
      }

      seen.add(result.id);
      results.push({ ...result, score });
    };

    for (const node of graph.nodes) {
      const label = String(node.data?.label ?? "");
      const qual = String(node.data?.qualname ?? "");
      const summary = String(node.data?.summary ?? "");
      const haystack = [label, qual, summary].filter(Boolean).join(" ");

      addResult(
        {
          id: `symbol:${node.id}`,
          type: "symbol",
          title: label || qual || "Untitled",
          subtitle: summary || qual,
          nodeId: node.id,
        },
        haystack,
      );
    }

    for (const f of pyFiles) {
      const haystack = f;
      addResult(
        {
          id: `file:${f}`,
          type: "file",
          title: f.split("/").pop() || f,
          subtitle: f,
          filePath: f,
        },
        haystack,
      );
    }

    return results
      .sort((left, right) => left.score - right.score || left.type.localeCompare(right.type) || left.title.localeCompare(right.title))
      .slice(0, 12);
  }, [graph.nodes, paletteQuery, pyFiles]);

  useEffect(() => {
    if (graph.nodes.length === 0) {
      setSelectedNodeId("");
      return;
    }

    setSelectedNodeId((current) => {
      if (current && graph.nodes.some((node) => node.id === current)) {
        return current;
      }
      const rootish = graph.nodes.find((n) => n.data?.depth === 0) ?? graph.nodes[0];
      return rootish?.id ?? "";
    });
  }, [graph.nodes]);

  useEffect(() => {
    const onKeyDown = (event) => {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        setPaletteOpen((current) => !current);
      }

      if ((event.ctrlKey || event.metaKey) && !event.shiftKey && event.key.toLowerCase() === "m") {
        event.preventDefault();
        setExportMenuOpen((current) => !current);
      }

      if (event.key === "Escape") {
        setPaletteOpen(false);
        setExportMenuOpen(false);
      }
    };

    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);

  useEffect(() => {
    if (!exportMenuOpen) {
      return undefined;
    }

    const onPointerDown = (event) => {
      if (exportMenuRef.current && !exportMenuRef.current.contains(event.target)) {
        setExportMenuOpen(false);
      }
    };

    window.addEventListener("pointerdown", onPointerDown);
    return () => window.removeEventListener("pointerdown", onPointerDown);
  }, [exportMenuOpen]);

  async function loadFileList() {
    const root = String(projectRoot ?? "").trim();
    if (!root) {
      setError("Enter a project root path first.");
      return;
    }

    setLoadingFiles(true);
    setError("");
    setPyFiles([]);
    setSelectedRelFile("");
    setFileGraphDoc(null);

    try {
      const response = await fetch(`${API_URL}/files?root=${encodeURIComponent(root)}`);
      if (!response.ok) {
        let message = `Request failed (${response.status})`;
        try {
          const payload = await response.json();
          message = payload.error || message;
        } catch {
          message = response.statusText || message;
        }
        throw new Error(message);
      }
      const data = await response.json();
      const files = Array.isArray(data.files) ? data.files : [];
      setPyFiles(files);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to list files.");
    } finally {
      setLoadingFiles(false);
    }
  }

  async function loadFileGraphFor(relPath) {
    const root = String(projectRoot ?? "").trim();
    const file = String(relPath ?? "").trim();
    if (!root || !file) {
      setError("Need project root and a Python file.");
      return;
    }

    setLoadingGraph(true);
    setError("");
    setStatusMessage("");
    setFileGraphDoc(null);

    try {
      const response = await fetch(
        `${API_URL}/file-graph?root=${encodeURIComponent(root)}&file=${encodeURIComponent(file)}`,
      );
      if (!response.ok) {
        let message = `Request failed (${response.status})`;
        try {
          const payload = await response.json();
          message = payload.error || message;
        } catch {
          message = response.statusText || message;
        }
        throw new Error(message);
      }
      const data = await response.json();
      setFileGraphDoc(data);
      setDrawerTab("project");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load graph.");
    } finally {
      setLoadingGraph(false);
    }
  }

  async function handleInvalidate() {
    const root = String(projectRoot ?? "").trim();
    if (!root) {
      setError("Enter project root first.");
      return;
    }
    setError("");
    try {
      const response = await fetch(`${API_URL}/invalidate?root=${encodeURIComponent(root)}`);
      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.error || "Invalidate failed.");
      }
      setStatusMessage(`Cache cleared for ${data.root ?? root}.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Invalidate failed.");
    }
  }

  function handleSelectNode(nodeId) {
    setSelectedNodeId(nodeId);
    setDrawerTab("node");
    if (!drawerOpen) {
      setDrawerOpen(true);
    }
  }

  function handleExportSvg() {
    downloadGraphSvg(graph, selectedNodeId, graphTitle);
  }

  async function handleExportPng() {
    await downloadGraphPng(graph, selectedNodeId, graphTitle);
  }

  async function handlePickSearchResult(result) {
    setPaletteOpen(false);
    setPaletteQuery("");

    if (result?.type === "file" && result.filePath) {
      setSelectedRelFile(result.filePath);
      await loadFileGraphFor(result.filePath);
      return;
    }

    if ((result?.type === "symbol" || result?.type === "phrase") && result.nodeId) {
      handleSelectNode(result.nodeId);
    }
  }

  return (
    <main className="app-shell">
      <div className="app-backdrop" aria-hidden="true" />

      <div className="app-toolbar app-toolbar-right" aria-label="Workspace actions">
        <button
          className="top-icon-button"
          type="button"
          onClick={() => setPaletteOpen(true)}
          aria-label="Open search palette"
          title="Search (Cmd/Ctrl+K)"
        >
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <circle cx="11" cy="11" r="6.5" fill="none" stroke="currentColor" strokeWidth="1.8" />
            <path d="M16 16l4.5 4.5" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
          </svg>
        </button>
        <div ref={exportMenuRef} className="export-menu-anchor">
          <button
            className="top-icon-button"
            type="button"
            onClick={() => setExportMenuOpen((current) => !current)}
            disabled={!hasGraph}
            aria-label="Export graph"
            aria-expanded={exportMenuOpen}
            aria-haspopup="menu"
            title="Export (Cmd/Ctrl+M)"
          >
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <path
                d="M7.25 4.75h6.75L18 8.75v10.5H7.25z"
                fill="none"
                stroke="currentColor"
                strokeWidth="1.8"
                strokeLinejoin="round"
              />
              <path d="M12 6.5v8.5" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
              <path d="M9.25 11.75L12 14.5l2.75-2.75" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
          </button>
          {exportMenuOpen ? (
            <div className="export-menu" role="menu" aria-label="Export options">
              <button
                className="export-menu-item"
                type="button"
                role="menuitem"
                onClick={() => {
                  setExportMenuOpen(false);
                  handleExportSvg();
                }}
              >
                <span>SVG</span>
                <small>Vector export</small>
              </button>
              <button
                className="export-menu-item"
                type="button"
                role="menuitem"
                onClick={() => {
                  setExportMenuOpen(false);
                  handleExportPng();
                }}
              >
                <span>PNG</span>
                <small>Image export</small>
              </button>
            </div>
          ) : null}
        </div>
      </div>

      {graphHint || statusMessage ? (
        <div className="app-graph-hint" title={graphHint || statusMessage}>
          {statusMessage || graphHint}
        </div>
      ) : null}

      <GraphCanvas
        nodes={graph.nodes}
        edges={graph.edges}
        selectedNodeId={selectedNodeId}
        onNodeSelect={handleSelectNode}
        onNodeToggleExpand={() => {}}
        isLoading={loadingGraph}
      />

      <ControlDrawer
        open={drawerOpen}
        activeTab={drawerTab}
        onTabChange={setDrawerTab}
        onOpenChange={setDrawerOpen}
        projectRoot={projectRoot}
        setProjectRoot={setProjectRoot}
        pyFiles={pyFiles}
        selectedRelFile={selectedRelFile}
        setSelectedRelFile={setSelectedRelFile}
        fileGraphDoc={fileGraphDoc}
        selectedNode={selectedNode}
        loadingFiles={loadingFiles}
        loadingGraph={loadingGraph}
        error={error}
        showOutbound={showOutbound}
        setShowOutbound={setShowOutbound}
        includeStdlib={includeStdlib}
        setIncludeStdlib={setIncludeStdlib}
        includeExternal={includeExternal}
        setIncludeExternal={setIncludeExternal}
        includeBuiltin={includeBuiltin}
        setIncludeBuiltin={setIncludeBuiltin}
        includeProject={includeProject}
        setIncludeProject={setIncludeProject}
        onLoadFileList={loadFileList}
        onLoadFileGraph={() => loadFileGraphFor(selectedRelFile)}
        onInvalidate={handleInvalidate}
      />

      <SearchPalette
        open={paletteOpen}
        query={paletteQuery}
        results={searchResults}
        onQueryChange={setPaletteQuery}
        onClose={() => setPaletteOpen(false)}
        onPick={handlePickSearchResult}
      />
    </main>
  );
}
