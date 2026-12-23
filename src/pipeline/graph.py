"""상시 작동 에이전트 그래프.

docs/개인생산성-시스템.md의 "구조" 그림을 노드와 에지로 옮긴 것이다.
규칙(rules)과 발동 조건(when)은 같은 문서의 "Always On Agent by Claude" 본문에서 가져왔다.
"""

from pipeline.messages import (
    Approval,
    Event,
    EventBatch,
    MemoryFile,
    Message,
    RunRequest,
    Timer,
    ToolCall,
    Verdict,
)
from pipeline.schema import Edge, EdgeKind, Graph, Node, NodeKind

NODES = (
    Node(
        id="external",
        name="외부 이벤트",
        name_en="External Events",
        kind=NodeKind.OUTSIDE,
        summary="웹훅, 백그라운드 작업",
        emits=(Event,),
    ),
    Node(
        id="inbox",
        name="이벤트 수신함",
        name_en="Event Inbox",
        kind=NodeKind.STORE,
        summary="이벤트를 저장하고 중복을 거른다",
        accepts=(Event,),
        emits=(EventBatch,),
        state=("이벤트 행과 처리 상태(대기, 완료)",),
        rules=(
            "모든 실행은 여기 쌓인 이벤트에서 시작한다. 출처가 에이전트를 직접 부르지 않는다.",
            "출처의 고유 식별자가 같은 이벤트는 한 번만 저장한다.",
            "기록하면 바로 응답한다. 프롬프트 인젝션 같은 깊은 검증은 실행 중에 한다.",
        ),
    ),
    # 다음 두 가지는 그래프 모양을 바꾸지 않는 예외 처리라서 rules에 넣지 않았다. 워커를 구현할 때 따른다.
    # - 실행 중에 온 이벤트: 실행이 끝날 때까지 미룬다.
    # - 승인을 기다리는 세션에 온 이벤트: 사용자 메시지면 승인 요청을 취소하고 처리한다. 타이머와 웹훅은 기다린다.
    Node(
        id="worker",
        name="워커",
        name_en="Worker",
        kind=NodeKind.SERVICE,
        summary="대기 이벤트를 모아 실행을 시작한다",
        accepts=(EventBatch,),
        emits=(RunRequest, Approval),
        rules=(
            "수신함 하나에 활성 워커는 하나만 둔다.",
            "깨어나면 가장 먼저 수신함에서 최신 이벤트를 가져온다.",
            "실행이 끝난 뒤에 이벤트를 완료로 표시한다. 도중에 죽으면 새 워커가 같은 이벤트를 다시 가져간다.",
        ),
    ),
    Node(
        id="run",
        name="에이전트 실행",
        name_en="Agent Run / Session",
        kind=NodeKind.AGENT,
        summary="컨텍스트를 불러와 추론하고 도구를 호출한다",
        accepts=(RunRequest, Verdict, MemoryFile),
        emits=(ToolCall, MemoryFile, Timer, Message),
        state=("세션: 메시지와 도구 호출 기록",),
        rules=(
            "세 가지 중 하나로 끝난다. 메시지를 보내거나, 보낼 것이 없거나, 승인을 요청한다.",
            "도구 호출이 보류되면 세션을 저장하고 실행을 끝낸다. 답이 오면 새 실행이 그 세션을 재개한다.",
            "세션이 길어지면 압축하거나 새로 연다. 남겨야 할 내용은 그 전에 메모리에 쓴다.",
        ),
    ),
    Node(
        id="permissions",
        name="권한",
        name_en="Permissions",
        kind=NodeKind.GATE,
        summary="도구 호출을 진행, 차단, 보류로 가른다",
        accepts=(ToolCall, Approval),
        emits=(Verdict,),
        state=("자격 증명 저장소", "보류된 호출에 대한 사용자의 결정"),
        rules=(
            "자격 증명은 에이전트 환경 밖의 프록시가 요청에 넣는다. 에이전트는 값을 보지 못한다.",
            "위험한 호출은 분류기가 차단한다(자동 모드).",
            "가장 중요한 결정은 보류하고 사용자에게 승인을 받는다(지연된 도구 호출).",
            "보류했던 호출이 다시 오면 받아 둔 사용자의 결정대로 판정한다.",
        ),
    ),
    Node(
        id="memory",
        name="메모리",
        name_en="Memory",
        kind=NodeKind.STORE,
        summary="실행 사이에 이어갈 내용을 파일로 남긴다",
        accepts=(MemoryFile,),
        emits=(MemoryFile,),
        state=("사용자 지침", "사용자 메모", "과거 메시지", "작업 진행 상황"),
        rules=(
            "다시 조회할 수 없는 정보만 저장한다. 다른 시스템에 있는 정보는 포인터만 남긴다.",
            "실행을 시작할 때는 지침 전문과 인덱스만 읽고, 나머지는 필요할 때 읽는다.",
            "워커가 죽어도 남는 저장소에 둔다.",
        ),
    ),
    Node(
        id="timers",
        name="타이머 & 스케줄러",
        name_en="Timers",
        kind=NodeKind.SERVICE,
        summary="기한이 된 타이머를 이벤트로 바꾼다",
        accepts=(Timer,),
        emits=(Event,),
        state=("타이머 행: 기한, 반복 주기, 처리 상태",),
        rules=(
            "실행을 직접 시작하지 않는다. 수신함에 이벤트를 넣고 워커를 깨운다.",
            "기한이 되면 후속 조치는 완료로 표시하고, 일정은 다음 발생 시각으로 옮긴다.",
            "수신함과 다른 저장소에 둔다. 수신함에는 당장 처리할 이벤트만 있어야 한다.",
        ),
    ),
    Node(
        id="outbox",
        name="발신함",
        name_en="Outbox",
        kind=NodeKind.STORE,
        summary="보낼 메시지를 저장한다",
        accepts=(Message,),
        emits=(Message,),
        state=("메시지 행과 발송 상태",),
        rules=(
            "발송 속도를 조절하거나 오류에서 복구해야 할 때 필요하다. 그전에는 전송 도구 하나로 충분하다.",
        ),
    ),
    Node(
        id="dispatcher",
        name="디스패처",
        name_en="Dispatcher",
        kind=NodeKind.SERVICE,
        summary="전달할 메시지를 고르고 속도를 조절해 보낸다",
        accepts=(Message,),
        emits=(Message,),
        rules=("처음에는 조용하게 시작한다. 알림 빈도는 평가(evals)로 맞춘다.",),
    ),
    Node(
        id="user",
        name="사용자",
        name_en="User",
        kind=NodeKind.OUTSIDE,
        summary="결과를 받고, 답장하거나 승인한다",
        accepts=(Message,),
        emits=(Event,),
    ),
)

EDGES = (
    Edge(
        "external", "inbox", Event, EdgeKind.FLOW,
        label="이벤트 도착",
        when="웹훅이 오거나 백그라운드 작업이 끝났을 때",
    ),
    Edge(
        "inbox", "worker", EventBatch, EdgeKind.FLOW,
        label="묶어서 수집",
        when="워커가 깨어나 대기 중인 이벤트를 가져갈 때",
    ),
    Edge(
        "worker", "run", RunRequest, EdgeKind.FLOW,
        label="세션 시작",
        when="묶음을 가져온 뒤. 이전 작업을 잇는 이벤트면 기존 세션을 재개한다",
    ),
    Edge(
        "run", "outbox", Message, EdgeKind.FLOW,
        label="결과 저장",
        when="실행이 끝날 때 보낼 결과나 승인 요청이 있는 경우만",
    ),
    Edge(
        "outbox", "dispatcher", Message, EdgeKind.FLOW,
        label="대기분 수집",
        when="디스패처가 대기 중인 메시지를 가져갈 때",
    ),
    Edge(
        "dispatcher", "user", Message, EdgeKind.FLOW,
        label="발송",
        when="디스패처가 지금 전달하기로 정했을 때",
    ),
    Edge(
        "run", "permissions", ToolCall, EdgeKind.IN_RUN,
        label="검토 요청",
        when="에이전트가 도구를 호출할 때마다",
    ),
    Edge(
        "permissions", "run", Verdict, EdgeKind.IN_RUN,
        label="판정",
        when="도구 호출 하나마다 한 번",
    ),
    Edge(
        "memory", "run", MemoryFile, EdgeKind.IN_RUN,
        label="읽기",
        when="실행을 시작할 때, 그리고 실행 중 세부 내용이 필요할 때",
    ),
    Edge(
        "run", "memory", MemoryFile, EdgeKind.IN_RUN,
        label="업데이트",
        when="다음 실행에 넘겨야 할 내용을 새로 알게 됐을 때",
    ),
    Edge(
        "run", "timers", Timer, EdgeKind.WAKE,
        label="새 타이머 설정",
        when="나중에 다시 확인할 일이 생겼을 때",
        note="원본 그림에서는 메모리 → 타이머다. 메모리는 스스로 움직이지 않는 저장소이고, "
        "본문도 실행이 타이머를 설정한다고 설명하므로 출발점을 에이전트 실행으로 고쳤다.",
    ),
    Edge(
        "timers", "inbox", Event, EdgeKind.WAKE,
        label="기한 도래",
        when="스케줄러가 기한이 된 타이머를 찾았을 때",
    ),
    Edge(
        "user", "inbox", Event, EdgeKind.WAKE,
        label="답장 / 승인 응답",
        when="사용자가 메시지에 답장하거나 승인 요청에 응답할 때",
    ),
    Edge(
        "worker", "permissions", Approval, EdgeKind.WAKE,
        label="승인 전달",
        when="승인 응답을 가져왔을 때. 세션을 재개하기 전에 먼저 넘긴다",
        note="원본 그림에는 없다. 세션을 재개하면 보류했던 호출이 다시 권한 검사를 받으므로, "
        "그 전에 사용자의 결정이 권한에 있어야 한다.",
    ),
)

GRAPH = Graph(title="상시 작동 에이전트", entry="inbox", nodes=NODES, edges=EDGES)
