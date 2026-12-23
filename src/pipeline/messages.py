"""에지를 타고 흐르는 메시지 타입. 노드끼리는 이 타입으로만 주고받는다."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal


@dataclass(frozen=True)
class Event:
    """에이전트를 깨우는 일 한 건. 출처가 달라도 모두 이 모양으로 수신함에 들어간다."""

    source: Literal["webhook", "background_job", "user_message", "approval", "timer"]
    source_id: str = field(doc="출처가 준 고유 식별자. 중복을 거르는 기준")
    body: str = field(doc="에이전트에게 전달할 내용")
    session_id: str | None = field(default=None, doc="이어갈 세션. 없으면 새 세션을 연다")
    approval: Approval | None = field(default=None, doc="승인 응답일 때 사용자의 결정")


@dataclass(frozen=True)
class EventBatch:
    """워커가 한 번에 가져가는 대기 이벤트 묶음."""

    events: tuple[Event, ...]


@dataclass(frozen=True)
class RunRequest:
    """실행 한 번을 시작하라는 요청."""

    session_id: str | None = field(doc="재개할 세션. 없으면 새 세션을 연다")
    events: tuple[Event, ...] = field(doc="이 실행을 일으킨 이벤트")


@dataclass(frozen=True)
class ToolCall:
    """에이전트가 하려는 행동 하나. 판정을 받기 전에는 실행되지 않는다."""

    call_id: str
    tool: str
    args: dict[str, object]


@dataclass(frozen=True)
class Verdict:
    """도구 호출 하나에 대한 판정."""

    call_id: str
    decision: Literal["allow", "block", "defer"] = field(doc="진행, 차단, 승인 대기")
    reason: str = field(doc="차단되면 에이전트가 이 이유를 보고 더 안전한 방법을 찾는다")


@dataclass(frozen=True)
class Approval:
    """보류된 도구 호출 하나에 대한 사용자의 결정."""

    call_id: str = field(doc="보류된 호출의 식별자")
    decision: Literal["allow", "block"] = field(doc="승인, 거절")


@dataclass(frozen=True)
class MemoryFile:
    """메모리 파일 하나. 읽을 때와 쓸 때의 모양이 같다."""

    section: Literal["instructions", "notes", "past_messages", "progress"] = field(
        doc="사용자 지침, 사용자 메모, 과거 메시지, 작업 진행 상황"
    )
    path: str
    content: str


@dataclass(frozen=True)
class Timer:
    """나중에 에이전트를 깨울 약속."""

    due_at: datetime
    body: str = field(doc="깨어났을 때 할 일")
    recurrence: str | None = field(
        default=None, doc="반복 주기. 있으면 일정(schedule), 없으면 한 번짜리 후속 조치(follow-up)"
    )


@dataclass(frozen=True)
class Message:
    """사용자에게 보낼 메시지."""

    kind: Literal["result", "approval_request"]
    body: str
    session_id: str = field(doc="답장이 오면 이어갈 세션")
    call_id: str | None = field(default=None, doc="승인 요청일 때 승인받을 호출")
