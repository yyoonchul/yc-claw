"""pipeline/graph.py의 그래프를 단일 HTML 대시보드로 만든다.

실행: python3 src/build_dashboard.py
결과: src/dashboard/index.html (브라우저로 바로 연다)
"""

import inspect
import json
from dataclasses import MISSING, fields
from pathlib import Path

from pipeline.graph import GRAPH
from pipeline.schema import Edge, Graph, Node

DASHBOARD = Path(__file__).parent / "dashboard"


def node_view(node: Node) -> dict:
    return {
        "id": node.id,
        "name": node.name,
        "nameEn": node.name_en,
        "kind": node.kind.name,
        "kindLabel": node.kind.value,
        "summary": node.summary,
        "accepts": [message.__name__ for message in node.accepts],
        "emits": [message.__name__ for message in node.emits],
        "state": node.state,
        "rules": node.rules,
    }


def edge_view(edge: Edge) -> dict:
    return {
        "id": edge.id,
        "source": edge.source,
        "target": edge.target,
        "message": edge.message.__name__,
        "kind": edge.kind.name,
        "kindLabel": edge.kind.value,
        "label": edge.label,
        "when": edge.when,
        "note": edge.note,
    }


def message_view(message: type) -> dict:
    return {
        "name": message.__name__,
        "doc": inspect.getdoc(message),
        "fields": [
            {
                "name": f.name,
                "type": f.type,
                "doc": f.doc or "",
                "optional": f.default is not MISSING,
            }
            for f in fields(message)
        ],
    }


def graph_view(graph: Graph) -> dict:
    messages = dict.fromkeys(edge.message for edge in graph.edges)
    return {
        "title": graph.title,
        "entry": graph.entry,
        "nodes": [node_view(node) for node in graph.nodes],
        "edges": [edge_view(edge) for edge in graph.edges],
        "messages": [message_view(message) for message in messages],
    }


def main() -> None:
    # "</script>"가 데이터에 섞여도 script 태그가 닫히지 않게 한다.
    data = json.dumps(graph_view(GRAPH), ensure_ascii=False).replace("</", "<\\/")
    template = (DASHBOARD / "template.html").read_text(encoding="utf-8")
    output = DASHBOARD / "index.html"
    output.write_text(template.replace("__GRAPH__", data), encoding="utf-8")
    print(output)


if __name__ == "__main__":
    main()
