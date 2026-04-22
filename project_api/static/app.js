const $ = (id) => document.getElementById(id);

const api = (path) => fetch(path).then((r) => r.json());

/** Last path segment of a POSIX-ish path. */
function basenamePath(p) {
  if (!p) return "";
  const s = String(p).replace(/\\/g, "/");
  const i = s.lastIndexOf("/");
  return i >= 0 ? s.slice(i + 1) : s;
}

/** Last segment of a dotted qualname (function / class short name). */
function functionNameFromQual(qual) {
  if (!qual) return "?";
  const q = String(qual);
  if (q.startsWith("external:")) {
    const rest = q.slice("external:".length);
    const parts = rest.split(".");
    return parts[parts.length - 1] || rest;
  }
  const parts = q.split(".");
  return parts[parts.length - 1] || q;
}

/**
 * Second line under the function name: file basename for the focused file, or a best-effort
 * module path for outbound targets (dotted qual → path-like hint).
 */
function fileLineForNode(qual, kind, focusedRelativeFile) {
  if (kind === "inFile") return basenamePath(focusedRelativeFile);
  const q = String(qual);
  if (q.startsWith("external:")) {
    const rest = q.slice("external:".length);
    const parts = rest.split(".");
    if (parts.length >= 2) return `${parts.slice(0, -1).join(".")} (ext)`;
    return "external";
  }
  const parts = q.split(".");
  if (parts.length < 2) return "";
  return `${parts.slice(0, -1).join("/")}.py`;
}

function approxTextWidth(s, fontSize) {
  return String(s).length * (fontSize * 0.58);
}

/** Distance from center to border of axis-aligned rect (half-sizes hw, hh) along ray toward (qx, qy). */
function distToRectEdge(px, py, hw, hh, qx, qy) {
  if (hw <= 0 || hh <= 0) return 14;
  const dx = qx - px;
  const dy = qy - py;
  if (dx === 0 && dy === 0) return Math.min(hw, hh);
  const { x: ux, y: uy } = norm(dx, dy);
  const ax = Math.abs(ux);
  const ay = Math.abs(uy);
  // Avoid hw/0 or hh/0 when the ray is axis-aligned (vertical or horizontal exit).
  if (ax < 1e-12) return hh / ay;
  if (ay < 1e-12) return hw / ax;
  return Math.min(hw / ax, hh / ay);
}

function makeNodeBox(line1, line2, opts = {}) {
  const fs1 = opts.fs1 ?? 11;
  const fs2 = opts.fs2 ?? 9.5;
  const padX = opts.padX ?? 10;
  const padY = opts.padY ?? 8;
  const gap = opts.gap ?? 3;
  const w1 = approxTextWidth(line1, fs1);
  const w2 = line2 ? approxTextWidth(line2, fs2) : 0;
  const innerW = Math.max(w1, w2);
  const w = Math.max(52, innerW + padX * 2);
  const h = line2 ? fs1 + gap + fs2 + padY * 2 : fs1 + padY * 2;
  return { line1, line2, w, h, fs1, fs2, padX, padY, gap, hw: w / 2, hh: h / 2 };
}

/**
 * Merge key: collapse methods onto their parent class when the "class" segment looks like
 * a private/nested class (e.g. ``_DefinitionCollector``), so many ``*.visit`` / ``*.index``
 * nodes become one ``…._DefinitionCollector`` node.
 */
function mergeKey(qual) {
  const parts = String(qual).split(".");
  if (parts.length < 2) return qual;
  const parent = parts[parts.length - 2];
  if (parent.startsWith("_") && parts.length >= 3) {
    return parts.slice(0, -1).join(".");
  }
  return qual;
}

/** Pick one canonical qualname per merge group (stable). */
function buildCanonicalMap(quals) {
  const groups = new Map();
  for (const q of quals) {
    const k = mergeKey(q);
    if (!groups.has(k)) groups.set(k, []);
    groups.get(k).push(q);
  }
  const canon = new Map();
  for (const [k, arr] of groups) {
    arr.sort();
    const rep = arr[0];
    for (const q of arr) canon.set(q, rep);
  }
  return { canon, groups };
}

function resolveCanon(canonMap, q) {
  return canonMap.get(q) ?? q;
}

function norm(dx, dy) {
  const len = Math.hypot(dx, dy) || 1;
  return { x: dx / len, y: dy / len };
}

/** Evenly space nodes along [leftMargin, width - rightMargin]. */
function layoutRow(keysIterable, y, width, leftMargin, rightMargin) {
  const sorted = [...keysIterable].sort();
  const map = new Map();
  const n = sorted.length;
  const inner = Math.max(40, width - leftMargin - rightMargin);
  sorted.forEach((k, i) => {
    const x = n === 1 ? leftMargin + inner / 2 : leftMargin + (i / (n - 1)) * inner;
    map.set(k, { x, y });
  });
  return map;
}

function _include(id) {
  const el = document.getElementById(id);
  return el ? el.checked : true;
}

/** Normalize resolution; infer from ``to`` (``stdlib:…``) or bare qualnames (project) when missing. */
function edgeResolutionBucket(e) {
  let res = typeof e.resolution === "string" ? e.resolution.trim().toLowerCase() : "";
  if (res) return res;
  const to = typeof e.to === "string" ? e.to : "";
  const idx = to.indexOf(":");
  if (idx > 0) return to.slice(0, idx).trim().toLowerCase();
  if (to) return "project";
  return "";
}

function outboundEdgeVisible(e) {
  const res = edgeResolutionBucket(e);
  if (res === "project") return _include("includeProject");
  if (res === "external") return _include("includeExternal");
  if (res === "builtin") return _include("includeBuiltin");
  if (res === "stdlib") return _include("includeStdlib");
  // Unexpected bucket or empty after inference: match "external" (catch‑all for odd targets).
  return _include("includeExternal");
}

function renderGraph(data) {
  const svg = $("graphSvg");
  const hint = $("graphHint");
  const showOutbound = $("showOutbound").checked;

  if (!data || data.schema_version !== "file_graph_v1") {
    hint.textContent = "No file_graph_v1 data.";
    svg.innerHTML = "";
    return;
  }

  const funcs = data.functions || [];
  const internal = data.internal_edges || [];
  const outbound = data.outbound_edges || [];

  const inFile = new Set(funcs.map((f) => f.qualname));
  if (inFile.size === 0) {
    hint.textContent = "No functions in this file.";
    svg.innerHTML = "";
    return;
  }

  const allFileQuals = [...inFile];
  const { canon: canonMap, groups } = buildCanonicalMap(allFileQuals);
  const mergedFile = new Set(allFileQuals.map((q) => resolveCanon(canonMap, q)));

  function mergeEdge(e) {
    return {
      from: resolveCanon(canonMap, e.from),
      to: resolveCanon(canonMap, e.to),
      resolution: e.resolution,
      lineno: e.lineno,
    };
  }

  const internalMerged = [];
  const seenInt = new Set();
  for (const e of internal) {
    const m = mergeEdge(e);
    if (m.from === m.to) continue;
    const sig = `${m.from}|${m.to}|${m.resolution}`;
    if (seenInt.has(sig)) continue;
    seenInt.add(sig);
    internalMerged.push(m);
  }

  const externalTargets = [];
  const seenExt = new Set();
  if (showOutbound) {
    for (const e of outbound) {
      if (!inFile.has(e.from)) continue;
      if (!outboundEdgeVisible(e)) continue;
      const to = e.to;
      if (mergedFile.has(to)) continue;
      const key = to;
      if (seenExt.has(key)) continue;
      seenExt.add(key);
      externalTargets.push(to);
    }
  }

  const extMergedList = [];
  const extSeen = new Set();
  for (const raw of externalTargets) {
    const key = mergeKey(raw);
    if (extSeen.has(key)) continue;
    extSeen.add(key);
    extMergedList.push(key);
  }

  /** In-file callee targets: anything that is the `to` of an internal edge has a caller in this file. */
  const hasInboundInternal = new Set();
  for (const e of internalMerged) {
    hasInboundInternal.add(e.to);
  }
  const mergedListSorted = [...mergedFile].sort();
  const rootNodes = mergedListSorted.filter((q) => !hasInboundInternal.has(q));
  const mainNodes = mergedListSorted.filter((q) => hasInboundInternal.has(q));
  const twoTierLayout = rootNodes.length > 0 && mainNodes.length > 0;

  const focusedFile = data.file || "";
  const fileBoxes = new Map();
  let maxFileW = 120;
  for (const q of mergedFile) {
    const groupSize = groups.get(mergeKey(q))?.length ?? 1;
    let fn = functionNameFromQual(q);
    if (groupSize > 1) fn = `${fn} (+${groupSize - 1})`;
    const fileLine = fileLineForNode(q, "inFile", focusedFile);
    const box = makeNodeBox(fn, fileLine);
    fileBoxes.set(q, box);
    maxFileW = Math.max(maxFileW, box.w);
  }

  const extBoxes = new Map();
  let maxExtW = 100;
  for (const t of extMergedList) {
    const fn = functionNameFromQual(t);
    const fileLine = fileLineForNode(t, "outbound", focusedFile);
    const box = makeNodeBox(fn, fileLine, { fs1: 10.5, fs2: 9 });
    extBoxes.set(t, box);
    maxExtW = Math.max(maxExtW, box.w);
  }

  const NS = "http://www.w3.org/2000/svg";
  const MARGIN = 80;
  const fileGap = Math.max(210, maxFileW + 56);
  const extGap = Math.max(150, maxExtW + 44);
  const rowTopY = 92;
  const rowMainY = 268;
  const rowSingleY = 140;
  const nFileRow = twoTierLayout ? Math.max(rootNodes.length, mainNodes.length) : mergedFile.size;
  const width = Math.max(
    920,
    nFileRow * fileGap + MARGIN * 2,
    extMergedList.length * extGap + MARGIN * 2
  );

  const filePos = new Map();
  if (twoTierLayout) {
    layoutRow(rootNodes, rowTopY, width, MARGIN, MARGIN).forEach((v, k) => filePos.set(k, v));
    layoutRow(mainNodes, rowMainY, width, MARGIN, MARGIN).forEach((v, k) => filePos.set(k, v));
  } else {
    layoutRow(mergedFile, rowSingleY, width, MARGIN, MARGIN).forEach((v, k) => filePos.set(k, v));
  }

  const fileHalfHeights = [...fileBoxes.values()].map((b) => b.hh).filter((x) => Number.isFinite(x));
  const maxFileHalfH = fileHalfHeights.length ? Math.max(28, ...fileHalfHeights) : 28;
  const fileRowBottomY = twoTierLayout ? rowMainY + maxFileHalfH : rowSingleY + maxFileHalfH;
  const extRowGap = 168;
  const EXT_Y = fileRowBottomY + extRowGap;
  /** Bottom row positions (must exist before drawing outbound edges or external nodes). */
  const extPos = layoutRow(extMergedList, EXT_Y, width, MARGIN, MARGIN);
  const extHalfHeights = [...extBoxes.values()].map((b) => b.hh).filter((x) => Number.isFinite(x));
  const extHalfH = extMergedList.length && extHalfHeights.length ? Math.max(22, ...extHalfHeights) : 0;
  let height =
    showOutbound && extMergedList.length ? EXT_Y + extHalfH + 72 : fileRowBottomY + 96;
  let widthClamped = width;
  if (!Number.isFinite(height) || height <= 0) height = 420;
  if (!Number.isFinite(widthClamped) || widthClamped <= 0) widthClamped = 920;
  svg.setAttribute("width", widthClamped);
  svg.setAttribute("height", height);
  svg.setAttribute("viewBox", `0 0 ${widthClamped} ${height}`);
  svg.innerHTML = "";

  const defs = document.createElementNS(NS, "defs");
  defs.innerHTML = `
    <marker id="arrow-int" markerWidth="10" markerHeight="10" refX="9" refY="3" orient="auto" markerUnits="strokeWidth">
      <path d="M0,0 L0,6 L9,3 z" fill="#5b9cff" />
    </marker>
    <marker id="arrow-out" markerWidth="8" markerHeight="8" refX="8" refY="2.5" orient="auto" markerUnits="strokeWidth">
      <path d="M0,0 L0,5 L8,2.5 z" fill="#9aa0a8" />
    </marker>
  `;
  svg.appendChild(defs);

  const EDGE_PAD = 2;

  function edgePoint(px, py, padFrom, qx, qy, padTo) {
    const { x: ux, y: uy } = norm(qx - px, qy - py);
    return {
      x1: px + ux * padFrom,
      y1: py + uy * padFrom,
      x2: qx - ux * padTo,
      y2: qy - uy * padTo,
    };
  }

  for (const e of internalMerged) {
    const p1 = filePos.get(e.from);
    const p2 = filePos.get(e.to);
    if (!p1 || !p2) continue;
    const b1 = fileBoxes.get(e.from);
    const b2 = fileBoxes.get(e.to);
    const d1 = b1 ? distToRectEdge(p1.x, p1.y, b1.hw, b1.hh, p2.x, p2.y) + EDGE_PAD : 30;
    const d2 = b2 ? distToRectEdge(p2.x, p2.y, b2.hw, b2.hh, p1.x, p1.y) + EDGE_PAD : 30;
    if (Math.abs(p1.y - p2.y) < 5 && Math.abs(p1.x - p2.x) > 15) {
      const midX = (p1.x + p2.x) / 2;
      const dip = p1.y + 82;
      const { x: ux, y: uy } = norm(p2.x - p1.x, p2.y - p1.y);
      const sx = p1.x + ux * d1;
      const sy = p1.y + uy * d1;
      const ex = p2.x - ux * d2;
      const ey = p2.y - uy * d2;
      const path = document.createElementNS(NS, "path");
      const d = `M ${sx} ${sy} Q ${midX} ${dip} ${ex} ${ey}`;
      path.setAttribute("d", d);
      path.setAttribute("fill", "none");
      path.setAttribute("stroke", "#5b9cff");
      path.setAttribute("stroke-width", "2");
      path.setAttribute("marker-end", "url(#arrow-int)");
      svg.appendChild(path);
    } else {
      const L = edgePoint(p1.x, p1.y, d1, p2.x, p2.y, d2);
      const line = document.createElementNS(NS, "line");
      line.setAttribute("x1", L.x1);
      line.setAttribute("y1", L.y1);
      line.setAttribute("x2", L.x2);
      line.setAttribute("y2", L.y2);
      line.setAttribute("stroke", "#5b9cff");
      line.setAttribute("stroke-width", "2");
      line.setAttribute("marker-end", "url(#arrow-int)");
      svg.appendChild(line);
    }
  }

  if (showOutbound) {
    for (const e of outbound) {
      if (!inFile.has(e.from)) continue;
      if (!outboundEdgeVisible(e)) continue;
      const fromM = resolveCanon(canonMap, e.from);
      const toK = mergeKey(e.to);
      const p1 = filePos.get(fromM);
      const p2 = extPos.get(toK);
      if (!p1 || !p2) continue;
      const b1 = fileBoxes.get(fromM);
      const b2 = extBoxes.get(toK);
      const d1 = b1 ? distToRectEdge(p1.x, p1.y, b1.hw, b1.hh, p2.x, p2.y) + EDGE_PAD : 30;
      const d2 = b2 ? distToRectEdge(p2.x, p2.y, b2.hw, b2.hh, p1.x, p1.y) + EDGE_PAD : 22;
      const L = edgePoint(p1.x, p1.y, d1, p2.x, p2.y, d2);
      const line = document.createElementNS(NS, "line");
      line.setAttribute("x1", L.x1);
      line.setAttribute("y1", L.y1);
      line.setAttribute("x2", L.x2);
      line.setAttribute("y2", L.y2);
      line.setAttribute("stroke", "#7a828d");
      line.setAttribute("stroke-width", "1.5");
      line.setAttribute("stroke-dasharray", "6 4");
      line.setAttribute("marker-end", "url(#arrow-out)");
      svg.appendChild(line);
    }
  }

  function appendTwoLineNode(g, p, box, stroke, fill, titleText) {
    const { w, h, hw, hh, line1, line2, fs1, fs2, gap } = box;
    const rect = document.createElementNS(NS, "rect");
    rect.setAttribute("x", p.x - hw);
    rect.setAttribute("y", p.y - hh);
    rect.setAttribute("width", w);
    rect.setAttribute("height", h);
    rect.setAttribute("rx", "10");
    rect.setAttribute("ry", "10");
    rect.setAttribute("fill", fill);
    rect.setAttribute("stroke", stroke);
    rect.setAttribute("stroke-width", "1.75");
    g.appendChild(rect);
    const l1 = line1.length > 42 ? `${line1.slice(0, 40)}…` : line1;
    const l2 = line2 && (line2.length > 48 ? `${line2.slice(0, 46)}…` : line2);
    const block = line2 ? fs1 + gap + fs2 : fs1;
    const y1 = p.y - block / 2 + fs1 * 0.35;
    const text = document.createElementNS(NS, "text");
    text.setAttribute("x", p.x);
    text.setAttribute("y", y1);
    text.setAttribute("text-anchor", "middle");
    text.setAttribute("fill", "#e8eaed");
    text.setAttribute("font-size", String(fs1));
    text.setAttribute("font-weight", "600");
    text.textContent = l1;
    g.appendChild(text);
    if (l2) {
      const t2 = document.createElementNS(NS, "text");
      t2.setAttribute("x", p.x);
      t2.setAttribute("y", y1 + gap + fs2 * 0.92);
      t2.setAttribute("text-anchor", "middle");
      t2.setAttribute("fill", "#9aa0a8");
      t2.setAttribute("font-size", String(fs2));
      t2.textContent = l2;
      g.appendChild(t2);
    }
    const title = document.createElementNS(NS, "title");
    title.textContent = titleText;
    g.appendChild(title);
  }

  for (const q of mergedFile) {
    const p = filePos.get(q);
    const box = fileBoxes.get(q);
    if (!p || !box) continue;
    const g = document.createElementNS(NS, "g");
    appendTwoLineNode(g, p, box, "#5b9cff", "#1a2332", q);
    svg.appendChild(g);
  }

  for (const t of extMergedList) {
    const p = extPos.get(t);
    const box = extBoxes.get(t);
    if (!p || !box) continue;
    const g = document.createElementNS(NS, "g");
    appendTwoLineNode(g, p, box, "#7a828d", "#1e2229", t);
    svg.appendChild(g);
  }

  const mergedCount = mergedFile.size;
  const rawCount = inFile.size;
  const obTotal = outbound.length;
  const obShown = showOutbound ? outbound.filter(outboundEdgeVisible).length : 0;
  hint.textContent = `${mergedCount} shown node${mergedCount === 1 ? "" : "s"} (${rawCount} defs, merged by class where applicable) · ${internalMerged.length} internal edges${
    showOutbound ? ` · ${obShown}/${obTotal} outbound edges shown (resolution filters)` : ""
  }`;
}

function rerenderFromStoredJson() {
  try {
    const raw = $("out").textContent;
    if (raw && raw !== "{}") renderGraph(JSON.parse(raw));
  } catch {
    /* ignore */
  }
}

function syncOutboundFilterControls() {
  const on = $("showOutbound").checked;
  $("includeProject").disabled = !on;
  $("includeExternal").disabled = !on;
  $("includeBuiltin").disabled = !on;
  $("includeStdlib").disabled = !on;
}

$("showOutbound").addEventListener("change", () => {
  syncOutboundFilterControls();
  rerenderFromStoredJson();
});
$("includeProject").addEventListener("change", rerenderFromStoredJson);
$("includeExternal").addEventListener("change", rerenderFromStoredJson);
$("includeBuiltin").addEventListener("change", rerenderFromStoredJson);
$("includeStdlib").addEventListener("change", rerenderFromStoredJson);

$("loadFiles").addEventListener("click", async () => {
  const root = $("root").value.trim();
  if (!root) {
    alert("Set project root first.");
    return;
  }
  const data = await api(`/files?root=${encodeURIComponent(root)}`);
  const sel = $("filePick");
  sel.innerHTML = "";
  const opt0 = document.createElement("option");
  opt0.value = "";
  opt0.textContent = "— choose —";
  sel.appendChild(opt0);
  for (const f of data.files || []) {
    const o = document.createElement("option");
    o.value = f;
    o.textContent = f;
    sel.appendChild(o);
  }
});

$("filePick").addEventListener("change", () => {
  const v = $("filePick").value;
  if (v) $("file").value = v;
});

$("go").addEventListener("click", async () => {
  const root = $("root").value.trim();
  const file = $("file").value.trim();
  if (!root || !file) {
    alert("Need root and file.");
    return;
  }
  const data = await api(
    `/file-graph?root=${encodeURIComponent(root)}&file=${encodeURIComponent(file)}`
  );
  $("out").textContent = JSON.stringify(data, null, 2);
  syncOutboundFilterControls();
  renderGraph(data);
});

$("invalidate").addEventListener("click", async () => {
  const root = $("root").value.trim();
  if (!root) {
    alert("Set project root first.");
    return;
  }
  const data = await api(`/invalidate?root=${encodeURIComponent(root)}`);
  $("out").textContent = JSON.stringify(data, null, 2);
});

syncOutboundFilterControls();
