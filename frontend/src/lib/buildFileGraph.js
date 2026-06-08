/**
 * Layout `file_graph_v1` JSON into React Flow nodes/edges.
 */

function basenamePath(p) {
  if (!p) return "";
  const s = String(p).replace(/\\/g, "/");
  const i = s.lastIndexOf("/");
  return i >= 0 ? s.slice(i + 1) : s;
}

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
  return { w, h, hw: w / 2, hh: h / 2 };
}

function mergeKey(qual) {
  const parts = String(qual).split(".");
  if (parts.length < 2) return qual;
  const parent = parts[parts.length - 2];
  if (parent.startsWith("_") && parts.length >= 3) {
    return parts.slice(0, -1).join(".");
  }
  return qual;
}

function buildCanonicalMap(quals) {
  const groups = new Map();
  for (const q of quals) {
    const k = mergeKey(q);
    if (!groups.has(k)) groups.set(k, []);
    groups.get(k).push(q);
  }
  const canon = new Map();
  for (const [, arr] of groups) {
    arr.sort();
    const rep = arr[0];
    for (const q of arr) canon.set(q, rep);
  }
  return { canon, groups };
}

function resolveCanon(canonMap, q) {
  return canonMap.get(q) ?? q;
}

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

function outboundEdgeVisible(e, filters) {
  const res = e.resolution || "";
  if (res === "project") return filters.includeProject;
  if (res === "external") return filters.includeExternal;
  if (res === "builtin") return filters.includeBuiltin;
  if (res === "stdlib") return filters.includeStdlib;
  return false;
}

function slugify(value) {
  return (
    String(value ?? "n")
      .trim()
      .toLowerCase()
      .replace(/['"]/g, "")
      .replace(/[^a-z0-9]+/g, "-")
      .replace(/^-+|-+$/g, "") || "n"
  );
}

const ROLE_META = {
  function: { label: "function", glyph: "●", width: 268, height: 124 },
  /** In-file callable nodes (this file’s function/lambda graph slice). */
  internal: { label: "internal", glyph: "●", width: 268, height: 124 },
  root: { label: "root", glyph: "◉", width: 276, height: 128 },
  external: { label: "external", glyph: "↗", width: 252, height: 116 },
};

/** When `to_kind` is present on outbound edges, label outbound card like in-project defs. */
function extMetaForDefKind(k) {
  switch (k) {
    case "class":
      return { label: "class", glyph: "◆", width: 252, height: 116 };
    case "function":
      return { label: "function", glyph: "●", width: 252, height: 116 };
    case "lambda":
      return { label: "lambda", glyph: "λ", width: 252, height: 116 };
    case "module":
      return { label: "module", glyph: "▣", width: 252, height: 116 };
    default:
      return ROLE_META.external;
  }
}

function extNodeRoleForDefKind(k) {
  if (!k) {
    return "helper";
  }
  switch (k) {
    case "class":
      return "class";
    case "function":
    case "lambda":
      return "function";
    case "module":
      return "entrypoint";
    default:
      return "helper";
  }
}

/**
 * @param {string} targetKey - mergeKey(`to` label) for this outbound card
 * @param {string} [resolution] - from outbound edge, when available
 * @returns {"builtin" | "stdlib" | "synthetic-external" | "project" | "unknown"}
 */
function classifySyntheticTarget(targetKey, resolution) {
  const s = String(targetKey);
  if (s.startsWith("builtin:")) {
    return "builtin";
  }
  if (s.startsWith("stdlib:")) {
    return "stdlib";
  }
  if (s.startsWith("external:")) {
    return "synthetic-external";
  }
  const res = String(resolution || "");
  if (res === "builtin") {
    return "builtin";
  }
  if (res === "stdlib") {
    return "stdlib";
  }
  if (res === "external") {
    return "synthetic-external";
  }
  if (res === "project") {
    return "project";
  }
  return "unknown";
}

function extMetaForSyntheticClass(classification) {
  switch (classification) {
    case "builtin":
      return { label: "builtin", glyph: "●", width: 252, height: 116 };
    case "stdlib":
      return { label: "stdlib", glyph: "●", width: 252, height: 116 };
    case "project":
      return { label: "project", glyph: "●", width: 252, height: 116 };
    case "synthetic-external":
    case "unknown":
    default:
      return ROLE_META.external;
  }
}

function extNodeRoleForSyntheticClass(classification) {
  switch (classification) {
    case "builtin":
      return "builtin";
    case "stdlib":
      return "stdlib";
    case "project":
      return "function";
    case "synthetic-external":
    case "unknown":
    default:
      return "helper";
  }
}

/**
 * @param {object} doc - file_graph_v1
 * @param {object} options
 * @param {boolean} [options.showOutbound]
 * @param {boolean} [options.includeProject]
 * @param {boolean} [options.includeExternal]
 * @param {boolean} [options.includeBuiltin]
 * @param {boolean} [options.includeStdlib]
 */
export function buildFileGraph(doc, options = {}) {
  const showOutbound = options.showOutbound !== false;
  const filters = {
    includeProject: options.includeProject !== false,
    includeExternal: options.includeExternal !== false,
    includeBuiltin: options.includeBuiltin !== false,
    includeStdlib: options.includeStdlib !== false,
  };

  if (!doc || doc.schema_version !== "file_graph_v1") {
    return { nodes: [], edges: [], hint: "No file_graph_v1 data." };
  }

  const funcs = doc.functions || [];
  const internal = doc.internal_edges || [];
  const outbound = doc.outbound_edges || [];
  const inFile = new Set(funcs.map((f) => f.qualname));

  if (inFile.size === 0) {
    return { nodes: [], edges: [], hint: "No functions in this file." };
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
      if (!outboundEdgeVisible(e, filters)) continue;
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

  const extKindByKey = new Map();
  for (const e of outbound) {
    if (e == null || typeof e.to_kind !== "string" || !e.to_kind.trim()) {
      continue;
    }
    const key = mergeKey(e.to);
    if (!extKindByKey.has(key)) {
      extKindByKey.set(key, e.to_kind);
    }
  }

  const extResolutionByKey = new Map();
  for (const e of outbound) {
    if (e == null) {
      continue;
    }
    const key = mergeKey(e.to);
    if (!extResolutionByKey.has(key)) {
      extResolutionByKey.set(key, e.resolution || "");
    }
  }

  const hasInboundInternal = new Set();
  for (const e of internalMerged) {
    hasInboundInternal.add(e.to);
  }
  const mergedListSorted = [...mergedFile].sort();
  const rootNodes = mergedListSorted.filter((q) => !hasInboundInternal.has(q));
  const mainNodes = mergedListSorted.filter((q) => hasInboundInternal.has(q));
  const twoTierLayout = rootNodes.length > 0 && mainNodes.length > 0;

  const focusedFile = doc.file || "";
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

  const MARGIN = 80;
  /** layoutRow() spreads centers across `width`; stride must be ≥ card width or nodes overlap. */
  const GAP_PAD = 36;
  const fileCardW = Math.max(ROLE_META.root.width, ROLE_META.function.width);
  const fileGap = Math.max(fileCardW + GAP_PAD, maxFileW + 56);
  const extGap = Math.max(ROLE_META.external.width + GAP_PAD, maxExtW + 44);
  const rowTopY = 92;
  const rowMainY = 268;
  const rowSingleY = 140;
  const nFileRow = twoTierLayout ? Math.max(rootNodes.length, mainNodes.length) : mergedFile.size;
  const width = Math.max(
    920,
    nFileRow * fileGap + MARGIN * 2,
    extMergedList.length * extGap + MARGIN * 2,
  );

  const filePos = new Map();
  if (twoTierLayout) {
    layoutRow(rootNodes, rowTopY, width, MARGIN, MARGIN).forEach((v, k) => filePos.set(k, v));
    layoutRow(mainNodes, rowMainY, width, MARGIN, MARGIN).forEach((v, k) => filePos.set(k, v));
  } else {
    layoutRow(mergedFile, rowSingleY, width, MARGIN, MARGIN).forEach((v, k) => filePos.set(k, v));
  }

  const maxFileHalfH = Math.max(28, ...[...fileBoxes.values()].map((b) => b.hh));
  const fileRowBottomY = twoTierLayout ? rowMainY + maxFileHalfH : rowSingleY + maxFileHalfH;
  const extRowGap = 168;
  const EXT_Y = fileRowBottomY + extRowGap;

  /** Centers for external nodes (same keys as vanilla UI). */
  const extPos = layoutRow(extMergedList, EXT_Y, width, MARGIN, MARGIN);

  const qualToFunc = new Map(funcs.map((f) => [f.qualname, f]));
  const rawAdj = doc.adjacency && typeof doc.adjacency === "object" ? doc.adjacency : {};

  function mergedAdjacencyFor(canonicalQual) {
    const raws = allFileQuals.filter((qual) => resolveCanon(canonMap, qual) === canonicalQual);
    const acc = { internal: [], outbound: [], inbound: [] };
    for (const rq of raws) {
      const block = rawAdj[rq];
      if (!block) continue;
      acc.internal.push(...(block.internal ?? []));
      acc.outbound.push(...(block.outbound ?? []));
      acc.inbound.push(...(block.inbound ?? []));
    }
    return acc;
  }

  const nodes = [];
  const edges = [];
  const edgeSeen = new Set();

  for (const q of mergedFile) {
    const p = filePos.get(q);
    const box = fileBoxes.get(q);
    if (!p || !box) continue;
    const groupSize = groups.get(mergeKey(q))?.length ?? 1;
    const mergedQuals = groups.get(mergeKey(q)) ?? [q];
    const fn = functionNameFromQual(q);
    const label = groupSize > 1 ? `${fn} (+${groupSize - 1})` : fn;
    const summary = fileLineForNode(q, "inFile", focusedFile);
    const isRootTier = twoTierLayout ? rootNodes.includes(q) : false;
    const role =
      twoTierLayout && isRootTier && hasInboundInternal.size
        ? "root"
        : "internal";
    const meta = role === "root" ? ROLE_META.root : ROLE_META.internal;
    const w = meta.width;
    const h = meta.height;
    const internalCallees = internalMerged.filter((e) => e.from === q).map((e) => functionNameFromQual(e.to));
    const outboundLabels = showOutbound
      ? [
          ...new Set(
            outbound
              .filter((e) => resolveCanon(canonMap, e.from) === q && outboundEdgeVisible(e, filters))
              .map((e) => functionNameFromQual(e.to)),
          ),
        ]
      : [];
    const callLabels = [...internalCallees, ...outboundLabels];
    const childCount = callLabels.length;

    nodes.push({
      id: q,
      type: "analysisNode",
      position: { x: p.x - w / 2, y: p.y - h / 2 },
      sourcePosition: "bottom",
      targetPosition: "top",
      data: {
        label,
        summary: `${summary} · ${doc.file || ""}`,
        kind: "function",
        role,
        roleLabel: meta.label,
        roleGlyph: meta.glyph,
        depth: isRootTier ? 0 : 1,
        childCount,
        calls: callLabels,
        projectCalls: [],
        stdlibCalls: [],
        externalCalls: [],
        builtinCalls: [],
        decorators: [],
        collapsedMembers: groupSize > 1 ? mergedQuals : [],
        collapsedCount: groupSize > 1 ? groupSize - 1 : 0,
        collapseReason: "",
        qualname: q,
        lineno: qualToFunc.get(mergedQuals[0])?.lineno,
        adjacency: mergedAdjacencyFor(q),
        canToggleExpand: false,
        expanded: false,
        recursive: false,
        truncated: false,
        hiddenChildCount: 0,
        raw: { qualname: q, mergedQuals, file: doc.file },
      },
      style: { width: w, height: h },
    });
  }

  for (const t of extMergedList) {
    const p = extPos.get(t);
    const box = extBoxes.get(t);
    if (!p || !box) continue;
    const defKind = extKindByKey.get(t) ?? null;
    const resolution = extResolutionByKey.get(t) ?? "";
    let meta;
    let nodeRole;
    let kindField;
    let rawExtra = { externalTarget: t, defKind: defKind ?? null, resolution };
    if (defKind) {
      meta = extMetaForDefKind(defKind);
      nodeRole = extNodeRoleForDefKind(defKind);
      kindField = defKind;
    } else {
      const syn = classifySyntheticTarget(t, resolution);
      meta = extMetaForSyntheticClass(syn);
      nodeRole = extNodeRoleForSyntheticClass(syn);
      kindField =
        syn === "builtin" || syn === "stdlib"
          ? syn
          : syn === "project"
            ? "project"
            : "external";
      rawExtra = { ...rawExtra, syntheticClass: syn };
    }
    const w = meta.width;
    const h = meta.height;
    const label = functionNameFromQual(t);
    const summary = fileLineForNode(t, "outbound", focusedFile);

    nodes.push({
      id: `ext:${t}`,
      type: "analysisNode",
      position: { x: p.x - w / 2, y: p.y - h / 2 },
      sourcePosition: "bottom",
      targetPosition: "top",
      data: {
        label,
        summary,
        kind: kindField,
        role: nodeRole,
        roleLabel: meta.label,
        roleGlyph: meta.glyph,
        depth: 2,
        childCount: 0,
        calls: [],
        qualname: t,
        canToggleExpand: false,
        expanded: false,
        raw: rawExtra,
      },
      style: { width: w, height: h },
    });
  }

  let eidx = 0;
  function addEdge(source, target, kind) {
    const sig = `${source}=>${target}=>${kind}`;
    if (edgeSeen.has(sig)) return;
    edgeSeen.add(sig);
    edges.push({
      id: `e-${slugify(source)}-${slugify(target)}-${eidx++}`,
      source,
      target,
      type: "bezier",
      data: { kind },
    });
  }

  for (const e of internalMerged) {
    if (mergedFile.has(e.from) && mergedFile.has(e.to)) {
      addEdge(e.from, e.to, "internal");
    }
  }

  if (showOutbound) {
    for (const e of outbound) {
      if (!inFile.has(e.from)) continue;
      if (!outboundEdgeVisible(e, filters)) continue;
      const fromM = resolveCanon(canonMap, e.from);
      const toK = mergeKey(e.to);
      if (mergedFile.has(e.to)) continue;
      if (!mergedFile.has(fromM) || !extMergedList.includes(toK)) continue;
      addEdge(fromM, `ext:${toK}`, "outbound");
    }
  }

  const mergedCount = mergedFile.size;
  const rawCount = inFile.size;
  const obTotal = outbound.length;
  const obShown = showOutbound ? outbound.filter((e) => outboundEdgeVisible(e, filters)).length : 0;
  const hint = `${mergedCount} node${mergedCount === 1 ? "" : "s"} (${rawCount} defs, merged where applicable) · ${internalMerged.length} internal edges${
    showOutbound ? ` · ${obShown}/${obTotal} outbound edges match filters` : ""
  }`;

  return { nodes, edges, hint };
}
