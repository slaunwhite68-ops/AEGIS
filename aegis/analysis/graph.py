"""Cryptographic dependency graph.

Nodes = stored assets. Edges = stored relationships, directed from the dependant to what it depends on
(config -> certificate -> algorithm; application -> package; host -> library). Every edge keeps its evidence
ID and confidence (confirmed / inferred / unknown); queries can be restricted to confirmed edges so that a
reported impact never silently rests on an inference.
"""
import json

import networkx as nx

from ..core.models import SEVERITY_ORDER


def build_graph(store, include_demo=True):
    G = nx.DiGraph()
    q = "" if include_demo else " WHERE is_demo=0"
    for a in store.query("SELECT id, kind, name, is_demo FROM assets" + q):  # nosec B608 - interpolated part is a hardcoded constant (table name or `is_demo` filter), never user input
        G.add_node(a["id"], kind=a["kind"], name=a["name"], is_demo=bool(a["is_demo"]), findings=[], worst=None)
    for r in store.query("SELECT * FROM relationships" + q):  # nosec B608 - interpolated part is a hardcoded constant (table name or `is_demo` filter), never user input
        if r["src"] not in G:
            G.add_node(r["src"], kind="unknown", name=r["src"], is_demo=bool(r["is_demo"]), findings=[], worst=None)
        if r["dst"] not in G:
            G.add_node(r["dst"], kind="unknown", name=r["dst"], is_demo=bool(r["is_demo"]), findings=[], worst=None)
        G.add_edge(r["src"], r["dst"], rel=r["rel_type"], confidence=r["confidence"], evidence=r["evidence_id"],
                   rationale=r["rationale"])
    for f in store.query("SELECT id, asset_id, severity, rule_id, verification FROM findings"
                         " WHERE verification NOT IN ('verified_fixed','false_positive')"):
        if f["asset_id"] in G:
            n = G.nodes[f["asset_id"]]
            n["findings"].append(f)
            if n["worst"] is None or SEVERITY_ORDER[f["severity"]] < SEVERITY_ORDER[n["worst"]]:
                n["worst"] = f["severity"]
    return G


def _view(G, confirmed_only):
    if not confirmed_only:
        return G
    return G.edge_subgraph([(u, v) for u, v, d in G.edges(data=True) if d["confidence"] == "confirmed"]).copy()


def impact_of(G, node, confirmed_only=False):
    """Everything that (transitively) depends on `node`, with the weakest confidence on each path."""
    H = _view(G, confirmed_only)
    if node not in H:
        return {}
    out = {}
    order = {"confirmed": 2, "inferred": 1, "unknown": 0}
    frontier = [(node, "confirmed")]
    while frontier:
        cur, conf = frontier.pop()
        for pred in H.predecessors(cur):
            c = H.edges[pred, cur]["confidence"]
            path_conf = c if order[c] < order[conf] else conf
            if pred not in out or order[path_conf] > order[out[pred]]:
                out[pred] = path_conf
                frontier.append((pred, path_conf))
    return out


def weakness_origins(G):
    """Nodes carrying open findings, with their dependants (blast radius) split by confidence."""
    rows = []
    for n, d in G.nodes(data=True):
        if not d["findings"]:
            continue
        imp = impact_of(G, n)
        rows.append(dict(node=n, name=d["name"], kind=d["kind"], worst=d["worst"],
                         findings=[f["id"] for f in d["findings"]],
                         dependants_confirmed=sum(1 for v in imp.values() if v == "confirmed"),
                         dependants_inferred=sum(1 for v in imp.values() if v == "inferred"),
                         dependants_unknown=sum(1 for v in imp.values() if v == "unknown"),
                         applications=[G.nodes[k]["name"] for k in imp if G.nodes[k]["kind"] == "application"]))
    rows.sort(key=lambda r: (SEVERITY_ORDER.get(r["worst"], 9), -(r["dependants_confirmed"] + r["dependants_inferred"])))
    return rows


def migration_blockers(G):
    """Assets whose PQC migration is blocked by something they depend on (library/package without PQC)."""
    blockers = [n for n, d in G.nodes(data=True) if any(f["rule_id"] == "AEG-PQC-LIB" for f in d["findings"])]
    out = []
    for b in blockers:
        for dep, conf in impact_of(G, b).items():
            out.append(dict(blocked=dep, blocked_name=G.nodes[dep]["name"], blocker=b, blocker_name=G.nodes[b]["name"],
                            confidence=conf))
    return out


def layout(G, seed=7, mode="layered"):
    """Layered layout: dependants on the left, their dependencies to the right (longest path to a sink).
    Falls back to a spring layout if the graph has a cycle."""
    if len(G) == 0:
        return {}
    if mode == "layered" and nx.is_directed_acyclic_graph(G):
        depth = {}
        for n in reversed(list(nx.topological_sort(G))):
            depth[n] = 1 + max((depth[s] for s in G.successors(n)), default=-1)
        top = max(depth.values())
        cols = {}
        for n, d in depth.items():
            cols.setdefault(top - d, []).append(n)
        pos = {}
        for c, ns in cols.items():
            ns.sort(key=lambda n: (G.nodes[n]["kind"], G.nodes[n]["name"]))
            for i, n in enumerate(ns):
                pos[n] = (c / max(1, top), (i - (len(ns) - 1) / 2) / max(8, len(ns)) * 1.6)
        return pos
    return nx.spring_layout(G, seed=seed, k=1.2 / max(1, len(G) ** 0.5), iterations=150)


def to_json(G):
    return dict(nodes=[dict(id=n, **{k: v for k, v in d.items() if k != "findings"}, findings=[f["id"] for f in d["findings"]])
                       for n, d in G.nodes(data=True)],
                edges=[dict(src=u, dst=v, **d) for u, v, d in G.edges(data=True)])
