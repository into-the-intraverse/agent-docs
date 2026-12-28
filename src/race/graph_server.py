"""Read-only MCP access to a research graph: python graph_server.py <folder that holds rg.py and graph.db>."""
import sys
from pathlib import Path

from fastmcp import FastMCP

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
from rg import Graph  # noqa: E402

server = FastMCP("graph")


@server.tool
def search(text: str, type: str | None = None, status: str | None = None, limit: int = 20) -> list[dict]:
    """Full-text search across the graph. Any of the words may match, best match first (lower score = better)."""
    with Graph() as graph:
        return graph.search(text, node_type=type, status=status, limit=limit)


@server.tool
def get(id: str) -> dict:
    """Full node (body, outcome, tags, metadata.sources) plus its incoming and outgoing edges."""
    with Graph() as graph:
        return graph.get_with_neighbors(id)


@server.tool
def neighbors(id: str, depth: int = 1, kind: str | None = None) -> dict:
    """Walk around a node to the given depth, optionally along one edge kind."""
    with Graph() as graph:
        return graph.neighbors(id, depth=depth, kind=kind)


@server.tool
def path(from_id: str, to_id: str, kind: str | None = None) -> dict:
    """Shortest chain of edges between two nodes."""
    with Graph() as graph:
        return {"path": graph.path(from_id, to_id, kind=kind)}


server.run(show_banner=False)
