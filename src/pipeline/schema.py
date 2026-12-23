"""파이프라인 그래프의 문법: 노드, 에지, 그리고 그래프가 지켜야 할 규칙.

Graph는 만들어지는 순간 규칙을 모두 검사한다. 규칙을 어긴 그래프는 ValueError가 나서
존재할 수 없으므로, Graph를 받는 코드는 다시 검사할 필요가 없다.
"""

from collections import Counter
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from enum import Enum
from graphlib import CycleError, TopologicalSorter


class NodeKind(Enum):
    OUTSIDE = "외부"  # 시스템 밖. 우리가 실행하지 않는다
    STORE = "저장소"  # 영속 상태. 스스로 움직이지 않고, 누군가 넣거나 꺼내야 한다
    SERVICE = "서비스"  # 스스로 깨어나 일하는 백그라운드 프로세스
    AGENT = "에이전트"  # 모델이 추론하고 판단하는 곳
    GATE = "관문"  # 실행 중인 행동을 검사해 통과 여부를 정하는 곳


class EdgeKind(Enum):
    FLOW = "본 흐름"  # 이벤트가 들어와 메시지로 나갈 때까지 한 방향으로 흐른다
    IN_RUN = "실행 중 왕복"  # 한 번의 실행 안에서 일어난다. 몇 번이든 오갈 수 있다
    WAKE = "다음 실행 깨우기"  # 지금 실행은 끝나고, 나중에 새 이벤트로 돌아온다


@dataclass(frozen=True)
class Node:
    id: str
    name: str
    name_en: str
    kind: NodeKind
    summary: str
    accepts: tuple[type, ...] = ()  # 받을 수 있는 메시지 타입
    emits: tuple[type, ...] = ()  # 내보낼 수 있는 메시지 타입
    state: tuple[str, ...] = ()  # 실행이 끝나도 남아야 하는 것
    rules: tuple[str, ...] = ()  # 구현이 지켜야 할 규칙


@dataclass(frozen=True)
class Edge:
    """데이터가 흐르는 방향으로 그린다.

    저장소에서 나가는 에지는 받는 쪽이 꺼내 가는 것이고, 나머지는 보내는 쪽이 밀어 넣는 것이다.
    """

    source: str
    target: str
    message: type
    kind: EdgeKind
    label: str
    when: str  # 이 에지가 발동하는 조건
    note: str = ""

    @property
    def id(self) -> str:
        return f"{self.source}->{self.target}:{self.message.__name__}"


@dataclass(frozen=True)
class Graph:
    title: str
    entry: str  # 모든 실행이 시작되는 노드
    nodes: tuple[Node, ...]
    edges: tuple[Edge, ...]

    def __post_init__(self) -> None:
        # 참조가 깨져 있으면 타입과 순환 검사는 의미가 없으므로 먼저 끊는다.
        for check in (self._broken_references, self._broken_wiring, self._broken_cycles):
            if errors := list(check()):
                raise ValueError("잘못된 그래프\n- " + "\n- ".join(errors))

    def node(self, node_id: str) -> Node:
        return next(n for n in self.nodes if n.id == node_id)

    def _broken_references(self) -> Iterator[str]:
        ids = {n.id for n in self.nodes}
        for repeated in _repeated(n.id for n in self.nodes):
            yield f"노드 id가 겹친다: {repeated}"
        for repeated in _repeated(e.id for e in self.edges):
            yield f"에지가 겹친다: {repeated}"
        if self.entry not in ids:
            yield f"entry가 없는 노드를 가리킨다: {self.entry}"
        for edge in self.edges:
            for end in (edge.source, edge.target):
                if end not in ids:
                    yield f"{edge.id}: 없는 노드 {end}"

    def _broken_wiring(self) -> Iterator[str]:
        for edge in self.edges:
            source, target = self.node(edge.source), self.node(edge.target)
            name = edge.message.__name__
            if edge.message not in source.emits:
                yield f"{edge.id}: {source.id}는 {name}을(를) 내보내지 않는다"
            if edge.message not in target.accepts:
                yield f"{edge.id}: {target.id}는 {name}을(를) 받지 않는다"
            if source.kind is NodeKind.STORE and target.kind is NodeKind.STORE:
                yield f"{edge.id}: 저장소끼리는 직접 주고받을 수 없다"
        for node in self.nodes:
            sent = {e.message for e in self.edges if e.source == node.id}
            received = {e.message for e in self.edges if e.target == node.id}
            for message in node.emits:
                if message not in sent:
                    yield f"{node.id}: 내보내는 {message.__name__}을(를) 받는 곳이 없다"
            for message in node.accepts:
                if message not in received:
                    yield f"{node.id}: 받는 {message.__name__}을(를) 보내는 곳이 없다"

    def _broken_cycles(self) -> Iterator[str]:
        if cycle := _find_cycle(e for e in self.edges if e.kind is EdgeKind.FLOW):
            yield f"본 흐름이 되돌아온다: {' → '.join(cycle)}"
        # 새 실행은 entry를 거쳐야만 시작된다. 그래서 entry를 빼면 실행 밖의 순환이 모두 끊겨야 한다.
        if cycle := _find_cycle(
            e
            for e in self.edges
            if e.kind is not EdgeKind.IN_RUN and self.entry not in (e.source, e.target)
        ):
            yield f"{self.entry}를 거치지 않는 순환이 있다: {' → '.join(cycle)}"


def _repeated(values: Iterable[str]) -> list[str]:
    return [value for value, count in Counter(values).items() if count > 1]


def _find_cycle(edges: Iterable[Edge]) -> list[str] | None:
    sorter: TopologicalSorter[str] = TopologicalSorter()
    for edge in edges:
        sorter.add(edge.target, edge.source)
    try:
        sorter.prepare()
    except CycleError as error:
        return error.args[1]
    return None
