# Claude Code 실전 워크플로우

AI 에이전트를 **명확한 경계·승인 게이트·검증 규칙을 가진 협업 시스템**으로 설계해
실제 업무·프로젝트에 적용했다. 대표 사례 2가지.

---

## 1. 사내 프로젝트 개선 파이프라인 — 코드 리뷰 자동화 루프

코드 리뷰부터 팀 알림, 다시 작업 착수까지를 **하나의 닫힌 루프**로 잇되, 되돌리기
어려운 지점엔 사람 승인을 강제했다. 일회성 점검이 아니라 지속 개선 사이클이 된다.

```mermaid
graph LR
    A[프로젝트] --> B[① 문제점 분석]
    B -.승인.-> C[② 이슈 발행]
    C --> D[③ 카카오워크 알림]
    D --> E[④ 이슈→task 정리]
    E -.승인.-> F[⑤ 작업 착수]
    F --> A
    style B fill:#2563eb,color:#fff
    style C fill:#2563eb,color:#fff
    style D fill:#16a34a,color:#fff
    style E fill:#2563eb,color:#fff
    style F fill:#7c3aed,color:#fff
```

- **① 분석** — `project-review` 스킬이 quality/security/bug/build 4영역 점검. 모든
  지적은 `파일:라인` 근거를 가진다(추측 배제).
- **② 발행** — 초안을 요약 제시하고 **승인 후에만** GitLab REST API로 이슈 발행.
- **③ 알림** — GitLab 웹훅 → 카카오워크 채널 자동 메시지(실제 구축·동작 확인).
- **④ 되먹임** — `review-import-issues` 스킬이 발행된 이슈를 조회, severity 순으로
  task 정리.
- **⑤ 착수** — **승인 후** 첫 task부터 작업 → 개선 반영 → 다시 ①로 순환.

> **핵심 역량**: 닫힌 루프 설계 · 오케스트레이션 · End-to-End 도구 통합 · 되돌리기
> 어려운 작업의 승인 게이트

---

## 2. KTX-BE 프로젝트 — 인간·AI 협업 규율

동시성 처리를 부하 테스트로 증명하는 백엔드 프로젝트. AI 협업을 **검증 가능한
규율**로 `CLAUDE.md`에 코드화해 모든 세션이 동일하게 따르도록 했다.

설계 문서만 있는 상태에서 시작해, 먼저 **task list(SoT)를 만들고** 거기서 task를
뽑아 실행 사이클을 돌린다.

```mermaid
graph LR
    DP[설계·계획 문서] -->|task 추출| TL[(Task_Checklist<br/>SoT)]
    TL --> N[다음 task] --> P[계획] --> A{승인} --> CT[코드+테스트] --> RT[테스트 검토·실행] --> CM[커밋]
    CM -->|완료 [x] 갱신| TL
    CM --> N
    style A fill:#dc2626,color:#fff
    style RT fill:#7c3aed,color:#fff
    style TL fill:#2563eb,color:#fff
```

| 규율 | 내용 |
|------|------|
| **task list 우선 생성** | 설계 문서(P0~P6·MoSCoW) → `Task_Checklist`로 전개, 실행의 정본 |
| **계획·승인 우선** | 계획 승인 없이 구현 금지, 커밋 메시지도 사전 승인 |
| **진행 상태 정본화** | 휘발성 TaskList가 아닌 `git log`+task list를 SoT로 명문화 |
| **테스트 유효성** | 언어·프레임워크 동작은 테스트 대상 제외, 핵심 로직만 검증 |
| **소단위 커밋** | 관심사(엔티티/설정/테스트/문서)별로 분리 커밋 |

> **핵심 역량**: AI 거버넌스 설계 · 세션 간 상태 관리 · 테스트 철학

---

<sub>상세: [`WORKFLOW.md`](WORKFLOW.md) / 스킬 설계: [`SKILLS.md`](SKILLS.md)</sub>
