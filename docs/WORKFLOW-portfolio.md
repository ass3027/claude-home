# Claude Code 실전 워크플로우

AI 에이전트를 **명확한 책임 경계, 승인 게이트, 검증 규칙을 갖춘 협업 시스템**으로
설계하고 실제 프로젝트에 적용했다. 대표 사례는 다음과 같다.

---

## 1. 사내 프로젝트 개선 파이프라인 — 코드 리뷰 자동화 루프

코드 리뷰·팀 알림·후속 작업 착수를 연결한 **폐쇄형 개선 루프 구축**

이슈 발행·작업 착수 단계의 **사람 승인 게이트 적용**

```mermaid
graph TB
    A[프로젝트] --> B[① 문제점 분석]
    B -.승인.-> C[② 이슈 발행]
    C --> D[③ 카카오워크 알림]
    D --> E[④ 이슈→task 정리]
    E -.승인.-> F[⑤ 작업 착수]
    F -.다시 분석.-> A
    style B fill:#2563eb,color:#fff
    style C fill:#2563eb,color:#fff
    style D fill:#16a34a,color:#fff
    style E fill:#2563eb,color:#fff
    style F fill:#7c3aed,color:#fff
```

- **① 분석** — `project-review` 스킬을 활용한 품질·보안·버그·빌드 4개 영역 점검 및
  `파일:라인` 근거 기반 지적 관리
- **② 발행** — 이슈 초안 요약·제시 및 **승인된 항목만** GitLab REST API로 발행
- **③ 알림** — GitLab 웹훅과 카카오워크 채널 간 자동 알림 연동 구축 및 동작 확인
- **④ 후속 작업화** — `review-import-issues` 스킬을 활용한 이슈 조회 및 심각도 순 작업 목록화
- **⑤ 착수** — 승인 후 우선순위 기반 작업 수행 및 분석 단계로의 개선 결과 환류

> **핵심 역량**: 폐쇄형 개선 루프 설계 · 오케스트레이션 · 엔드투엔드 도구 통합 · 되돌리기
> 어려운 작업의 승인 게이트

---

## 2. 공통 인간·AI 협업 워크플로우

모든 작업에 적용한 **계획·승인·검증 중심의 인간·AI 협업 워크플로우**

`CLAUDE.md` 기반 **협업 규율 문서화 및 세션 간 일관성 확보**

**작업 목록(SoT) 기반 작업 선정·실행 사이클 운영**

```mermaid
graph TB
    DP[설계·계획 문서] -->|task 추출| TL[(Task_Checklist<br/>SoT)]
    TL --> N[다음 task]
    N --> P[계획]
    P --> A{승인}
    A --> CT[코드+테스트]
    CT --> RT[테스트 검토·실행]
    RT --> CM[커밋]
    CM -.다음 task.-> N
    CM -->|Phase 완료 시| PR[Phase 결과 md<br/>검토·마감]
    PR -->|[x] 갱신| TL
    style A fill:#dc2626,color:#fff
    style RT fill:#7c3aed,color:#fff
    style PR fill:#7c3aed,color:#fff
    style TL fill:#2563eb,color:#fff
```

| 규율 | 내용 |
|------|------|
| **작업 목록 우선 생성** | 설계 문서(P0~P6·MoSCoW)의 `Task_Checklist` 전개 및 실행 단일 기준 적용 |
| **계획·승인 우선** | 계획 승인 전 구현 금지 및 커밋 메시지 사전 승인 적용 |
| **진행 상태의 단일 기준화** | 휘발성 TaskList 대신 `git log`와 작업 목록을 SoT로 명문화 |
| **테스트 범위의 명확화** | 언어·프레임워크 자체 동작 제외 및 핵심 비즈니스 로직 검증 적용 |
| **소단위 커밋** | 엔티티·설정·테스트·문서 등 관심사별 커밋 분리 |
| **Phase 단위 검토** | Phase 완료 시 결과 문서 기반 목표 충족 여부 확인 및 체크리스트 마감 |

> **핵심 역량**: AI 거버넌스 설계 · 세션 간 상태 관리 · 테스트 철학

---

<sub>상세: [`WORKFLOW.md`](WORKFLOW.md) / 스킬 설계: [`SKILLS.md`](SKILLS.md)</sub>
