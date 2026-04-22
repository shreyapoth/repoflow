function formatAdjList(rows, kind) {
  if (!Array.isArray(rows) || rows.length === 0) {
    return [];
  }
  if (kind === "inbound") {
    return rows.map((row) => `${row.from} (${row.resolution ?? "?"})`);
  }
  return rows.map((row) => `${row.to} (${row.resolution ?? "?"})`);
}

export function ControlDrawer({
  open,
  activeTab,
  onTabChange,
  onOpenChange,
  projectRoot,
  setProjectRoot,
  pyFiles,
  selectedRelFile,
  setSelectedRelFile,
  fileGraphDoc,
  selectedNode,
  loadingFiles,
  loadingGraph,
  error,
  showOutbound,
  setShowOutbound,
  includeStdlib,
  setIncludeStdlib,
  includeExternal,
  setIncludeExternal,
  includeBuiltin,
  setIncludeBuiltin,
  includeProject,
  setIncludeProject,
  onLoadFileList,
  onLoadFileGraph,
  onInvalidate,
}) {
  const node = selectedNode?.data ?? null;
  const adj = node?.adjacency;
  const inbound = adj?.inbound ? formatAdjList(adj.inbound, "inbound") : [];
  const internal = adj?.internal ? formatAdjList(adj.internal, "internal") : [];
  const outboundAdj = adj?.outbound ? formatAdjList(adj.outbound, "outbound") : [];
  const hasGraph = Boolean(fileGraphDoc?.schema_version === "file_graph_v1");

  const drawerTitle = activeTab === "node" ? "Node inspector" : "Project";

  return (
    <>
      {!open ? (
        <button className="drawer-toggle" type="button" onClick={() => onOpenChange(true)} aria-label="Open controls">
          <span aria-hidden="true">☰</span>
        </button>
      ) : null}

      <aside className={`control-drawer ${open ? "control-drawer-open" : "control-drawer-closed"}`}>
        <div className="drawer-surface">
          <div className="drawer-head">
            <div>
              <p className="drawer-kicker">Repoflow</p>
              <h2>{drawerTitle}</h2>
            </div>
            <button className="icon-button" type="button" onClick={() => onOpenChange(false)} aria-label="Close controls">
              ×
            </button>
          </div>

          <div className="drawer-tabs" role="tablist" aria-label="Workspace tabs">
            <button
              type="button"
              className={`drawer-tab ${activeTab === "project" ? "drawer-tab-active" : ""}`}
              onClick={() => onTabChange("project")}
              role="tab"
              aria-selected={activeTab === "project"}
            >
              Project
            </button>
            <button
              type="button"
              className={`drawer-tab ${activeTab === "node" ? "drawer-tab-active" : ""}`}
              onClick={() => onTabChange("node")}
              role="tab"
              aria-selected={activeTab === "node"}
            >
              Node
            </button>
          </div>

          <div className="drawer-body">
            {activeTab === "project" ? (
              <div className="drawer-panel" role="tabpanel">
                <form
                  className="drawer-form"
                  onSubmit={(e) => {
                    e.preventDefault();
                    onLoadFileList();
                  }}
                >
                  <label className="field-label" htmlFor="project-root">
                    Project root
                  </label>
                  <div className="path-row path-row-drawer">
                    <input
                      id="project-root"
                      className="path-input"
                      type="text"
                      value={projectRoot}
                      onChange={(event) => setProjectRoot(event.target.value)}
                      placeholder="/path/to/repo"
                      spellCheck={false}
                      autoComplete="off"
                    />
                    <button className="primary-button compact" type="submit" disabled={loadingFiles}>
                      {loadingFiles ? "…" : "List"}
                    </button>
                  </div>
                </form>

                <div className="drawer-meta">
                  <div className="drawer-meta-chip">
                    <span>Python files</span>
                    <strong>{pyFiles.length}</strong>
                  </div>
                  <button className="drawer-link" type="button" onClick={onInvalidate}>
                    Clear analysis cache
                  </button>
                </div>

                <section className="drawer-section">
                  <div className="drawer-section-head">
                    <h3>Choose file</h3>
                    <span>{pyFiles.length}</span>
                  </div>
                  <div className="drawer-list drawer-list-scroll">
                    {pyFiles.length > 0 ? (
                      pyFiles.map((rel) => (
                        <button
                          type="button"
                          key={rel}
                          className={`drawer-item ${selectedRelFile === rel ? "drawer-item-active" : ""}`}
                          onClick={() => {
                            setSelectedRelFile(rel);
                          }}
                        >
                          {rel}
                        </button>
                      ))
                    ) : (
                      <p className="drawer-empty-line">List files from a project root first.</p>
                    )}
                  </div>
                </section>

                <button
                  className="primary-button full-width"
                  type="button"
                  disabled={loadingGraph || !selectedRelFile}
                  onClick={onLoadFileGraph}
                >
                  {loadingGraph ? "Loading graph…" : "Load file graph"}
                </button>

                <section className="drawer-section">
                  <div className="drawer-section-head">
                    <h3>Outbound</h3>
                  </div>
                  <label className="flow-toggle">
                    <input type="checkbox" checked={showOutbound} onChange={(e) => setShowOutbound(e.target.checked)} />
                    <span>Show outbound edges</span>
                  </label>
                  <div className="flow-toggle-list" role="group" aria-label="Resolution filters">
                    <label className="flow-toggle">
                      <input
                        type="checkbox"
                        checked={includeProject}
                        disabled={!showOutbound}
                        onChange={(e) => setIncludeProject(e.target.checked)}
                      />
                      <span>Project</span>
                    </label>
                    <label className="flow-toggle">
                      <input
                        type="checkbox"
                        checked={includeExternal}
                        disabled={!showOutbound}
                        onChange={(e) => setIncludeExternal(e.target.checked)}
                      />
                      <span>External</span>
                    </label>
                    <label className="flow-toggle">
                      <input
                        type="checkbox"
                        checked={includeBuiltin}
                        disabled={!showOutbound}
                        onChange={(e) => setIncludeBuiltin(e.target.checked)}
                      />
                      <span>Builtin</span>
                    </label>
                    <label className="flow-toggle">
                      <input
                        type="checkbox"
                        checked={includeStdlib}
                        disabled={!showOutbound}
                        onChange={(e) => setIncludeStdlib(e.target.checked)}
                      />
                      <span>Stdlib</span>
                    </label>
                  </div>
                </section>

                {hasGraph ? (
                  <p className="drawer-empty-line">
                    File <code>{fileGraphDoc.file}</code>
                  </p>
                ) : null}
              </div>
            ) : null}

            {activeTab === "node" ? (
              <div className="drawer-panel" role="tabpanel">
                {node ? (
                  <>
                    <div className="details-overview">
                      <p className="details-overview-kicker">Symbol</p>
                      <h3 className="drawer-node-title">{node.qualname || node.label || "—"}</h3>
                      <p className="details-overview-text">{node.summary || ""}</p>
                    </div>

                    <div className="details-stats">
                      <div className="details-stat">
                        <span>Line</span>
                        <strong>{node.lineno ?? "—"}</strong>
                      </div>
                      <div className="details-stat">
                        <span>Role</span>
                        <strong>{node.roleLabel || node.role}</strong>
                      </div>
                    </div>

                    <section className="drawer-section">
                      <div className="drawer-section-head">
                        <h3>Internal callees</h3>
                        <span>{internal.length}</span>
                      </div>
                      {internal.length > 0 ? (
                        <div className="tag-list">
                          {internal.map((t) => (
                            <span key={t} className="tag-pill">
                              {t}
                            </span>
                          ))}
                        </div>
                      ) : (
                        <p className="drawer-empty-line">None listed.</p>
                      )}
                    </section>

                    <section className="drawer-section">
                      <div className="drawer-section-head">
                        <h3>Outbound</h3>
                        <span>{outboundAdj.length}</span>
                      </div>
                      {outboundAdj.length > 0 ? (
                        <div className="tag-list">
                          {outboundAdj.map((t) => (
                            <span key={t} className="tag-pill">
                              {t}
                            </span>
                          ))}
                        </div>
                      ) : (
                        <p className="drawer-empty-line">None listed.</p>
                      )}
                    </section>

                    <section className="drawer-section">
                      <div className="drawer-section-head">
                        <h3>Inbound</h3>
                        <span>{inbound.length}</span>
                      </div>
                      {inbound.length > 0 ? (
                        <div className="tag-list">
                          {inbound.map((t) => (
                            <span key={t} className="tag-pill">
                              {t}
                            </span>
                          ))}
                        </div>
                      ) : (
                        <p className="drawer-empty-line">None listed.</p>
                      )}
                    </section>
                  </>
                ) : (
                  <div className="drawer-empty-state">
                    <p className="drawer-empty-copy">Load a file graph and click a node on the canvas.</p>
                  </div>
                )}
              </div>
            ) : null}
          </div>

          <div className="drawer-footer">
            <div className="drawer-status">
              {error ? <span className="status-pill status-pill-error">{error}</span> : null}
              {loadingFiles ? <span className="status-pill status-pill-loading">Listing files…</span> : null}
              {loadingGraph ? <span className="status-pill status-pill-loading">Loading graph…</span> : null}
              {!loadingGraph && hasGraph ? <span className="status-pill status-pill-success">Graph ready</span> : null}
            </div>
          </div>
        </div>
      </aside>
    </>
  );
}
