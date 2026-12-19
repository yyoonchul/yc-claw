# yc-claw Agent Map

로컬 폴더를 맥락의 원천으로 삼는 개인 에이전트(yc-claw) 프로젝트. 이 파일이 에이전트 작업의 시작점이고, `CLAUDE.md`는 이 파일을 가리키는 심링크다.

- 시작점 문서: `docs/yc-claw.md` (목표와 Phase)
- 매니페스토 초안: `docs/ycclaw-manifesto.md`
- 리서치 메모: `docs/개인생산성-시스템.md` (메모리, LLM 위키, 하트비트, 상시 작동 에이전트)

## 폴더 구조

| 경로 | 역할 |
| --- | --- |
| `docs/` | 기획, 매니페스토, 리서치 메모, 설계 노트, 참고용 코드 스크래치처럼 실제 개발 코드가 아닌 것 |
| `docs/.maek-assets/` | Maek Note가 문서에 붙인 이미지 자산. 문서가 상대 경로로 참조하므로 `docs/` 안에 둔다 |
| `docs/coding_agent_from_scratch.py` | 최소 코딩 에이전트 루프 예제. 레퍼런스용이며 실행 코드가 아니다 |
| `src/` | 실제 개발 코드 전부 (에이전트 루프, 도구, 스크립트) |
| `AGENTS.md` | 이 파일. 구조와 작업 규칙 |

## 배치 규칙

- 새 문서와 참고용 코드 조각은 `docs/`에, 실제로 돌릴 코드는 `src/`에 만든다. 루트에는 `AGENTS.md`, `CLAUDE.md`, `README.md`, 설정 파일(`.gitignore`, 패키지 설정)만 둔다.
- 문서를 옮기거나 이름을 바꿀 때는 문서 간 상대 링크와 `.maek-assets/` 이미지 경로를 함께 고친다.

## Git

- 이 폴더가 하나의 repo다. 원격: github.com/yyoonchul/yc-claw (public).
- 공개 repo이므로 API 키, `.env`, 개인 기록(데일리 노트 원문, 재정·건강 정보)을 커밋하지 않는다.
