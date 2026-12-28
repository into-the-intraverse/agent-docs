"""Load one batch of nodes and edges into the research graph in ./.rg: all of it or nothing.

Runs as a script inside the graph's folder. The graph's own code does the writing; its command line
takes one node per call, which is too slow for a whole document set.
"""
import json
import sys
from pathlib import Path


def problems(batch: dict, graph) -> list[str]:
    found, refs = [], set()
    for number, node in enumerate(batch.get("nodes", [])):
        name = node.get("ref") or f"node number {number}"
        if not all(node.get(k) for k in ("ref", "type", "title", "sources")):
            found.append(f"{name}: needs ref, type, title and sources")
        if name in refs:
            found.append(f"{name}: ref used twice")
        refs.add(name)
        found += [f"{name}: no such source file: {s}" for s in node.get("sources", []) if not Path(s).is_file()]
    for edge in batch.get("edges", []):
        if not edge.get("kind"):
            found.append(f"edge without kind: {edge}")
        found += [f"edge to unknown node: {edge.get(end)}" for end in ("from", "to")
                  if edge.get(end) not in refs and graph.get_node(str(edge.get(end))) is None]
    return found


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.path.insert(0, str(Path(".rg").resolve()))
    from rg import Graph
    batch = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    with Graph() as graph:
        found = problems(batch, graph)
        if found:
            print(json.dumps({"loaded": False, "problems": found}, ensure_ascii=False, indent=1))
            return 1
        ids, existed = {}, []
        for node in batch.get("nodes", []):
            row = graph.add_node(node["type"], node["title"], node.get("body"), node.get("outcome"),
                                 node.get("status", "open"), node.get("confidence"), node.get("tags"),
                                 {"sources": node["sources"]})
            ids[node["ref"]] = row["id"]
            if row["already_exists"]:
                existed.append(node["ref"])
        for edge in batch.get("edges", []):
            graph.add_edge(ids.get(edge["from"], edge["from"]), ids.get(edge["to"], edge["to"]),
                           edge["kind"], edge.get("note"))
    print(json.dumps({"loaded": True, "ids": ids, "already_existed": existed}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
