# yc-claw Agent Map

로컬 폴더를 맥락의 원천으로 삼는 개인 에이전트(yc-claw) 프로젝트. 이 파일이 에이전트 작업의 시작점이고, `CLAUDE.md`는 이 파일을 가리키는 심링크다.

- 시작점 문서: `yc-claw.md` (목표와 Phase)
- 매니페스토 초안: `ycclaw-manifesto.md`

## 폴더 구조

| 경로 | 역할 |
| --- | --- |
| `docs/` | 기획, 매니페스토, 리서치 메모, 설계 노트처럼 개발 코드가 아닌 문서 |
| `src/` | 개발 코드 전부 (에이전트 루프, 도구, 스크립트, 실험 코드) |
| `.maek-assets/` | Maek Note가 문서에 붙인 이미지 자산 |
| `AGENTS.md` | 이 파일. 구조와 작업 규칙 |

## 배치 규칙

- 새 문서는 `docs/`에, 새 코드는 `src/`에 만든다. 루트에는 `AGENTS.md`, `CLAUDE.md`, `README.md`, 설정 파일(`.gitignore`, 패키지 설정)만 둔다.
- 2026-12-19 구조를 잡을 때 루트에 있던 파일(`yc-claw.md`, `ycclaw-manifesto.md`, `개인생산성-시스템.md`, `coding_agent_from_scratch.py`)은 아직 옮기지 않았다. 옮길 때는 문서 간 상대 링크와 `.maek-assets/` 이미지 경로를 함께 고친다.

## Git

- 이 폴더가 하나의 repo다. 원격: github.com/yyoonchul/yc-claw (public).
- 공개 repo이므로 API 키, `.env`, 개인 기록(데일리 노트 원문, 재정·건강 정보)을 커밋하지 않는다.
