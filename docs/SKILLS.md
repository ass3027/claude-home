# Claude Code 커스텀 스킬 카탈로그

> 개인 개발 환경에 직접 설계·구축한 Claude Code 스킬(skill) 생태계 정리 문서.
> "AI 에이전트에게 무엇을 시킬 것인가"가 아니라 **"AI 에이전트가 신뢰할 수 있게
> 일하도록 어떻게 구조를 설계했는가"**에 초점을 둔다.
>
> 이 스킬들을 엮어 만든 실제 작업 흐름은 [`WORKFLOW.md`](WORKFLOW.md) 참조.

---

## 1. 한눈에 보기

일회성 프롬프트에 의존하지 않고, **반복되는 개발 작업을 재사용 가능한 스킬로 코드화**했다.
스킬은 크게 세 개의 워크플로우 클러스터로 나뉜다.

| 클러스터 | 목적 | 핵심 설계 특징 |
|----------|------|----------------|
| **코드 리뷰 파이프라인** | 프로젝트 검수 → 이슈 발행 → 작업 되먹임 (닫힌 루프) | 오케스트레이터 + 4개 자식 스킬, **승인 게이트** |
| **테스트 검증 스위트** | 테스트 코드 품질을 이론 기반으로 심사 | **디스패처 패턴**(언어 판별 → 전용 스킬 위임) |
| **개발 사이클 보조** | 구현·리팩터링·커밋을 안전하게 | 역할 분리 에이전트 + 세이프티넷 테스트 |

```mermaid
graph TB
    subgraph review["코드 리뷰 파이프라인"]
        PR[project-review<br/>오케스트레이터]
        PR --> M[review-analyze-metadata]
        PR --> O[review-organize-tasks]
        PR --> P[review-publish-issues]
        PR --> II[review-import-issues<br/>이슈→task 되먹임]
    end

    subgraph test["테스트 검증 스위트"]
        VT[validate-test<br/>디스패처]
        VT --> VJ[validate-test-java]
        VT --> VP[validate-test-python]
        VJ -.공유 이론.-> VC[(validate-test-common<br/>REFERENCE)]
        VP -.공유 이론.-> VC
        VK[validate-k6<br/>부하테스트 전용]
    end

    subgraph dev["개발 사이클 보조"]
        IMP[implement<br/>구현 에이전트]
        REF[refactor<br/>리팩터링 에이전트]
        RST[refactor-safety-test-writer]
        CH[commit-helper]
        RST --> REF
    end

    style PR fill:#2563eb,color:#fff
    style VT fill:#2563eb,color:#fff
    style VC fill:#334155,color:#fff
```

---

## 2. 코드 리뷰 파이프라인 — 오케스트레이션 + 승인 게이트

### 설계 의도

프로젝트 코드 리뷰는 "훑어보고 끝"이 아니라 **검수 → 분류 → 발행**이라는 여러 단계를
거친다. 이걸 하나의 거대한 프롬프트로 처리하면 (1) 각 단계의 책임이 뒤섞이고,
(2) AI가 사용자 확인 없이 GitLab에 이슈를 마구 발행하는 **되돌리기 어려운 부작용**이
생긴다.

그래서 **오케스트레이터 1개 + 자식 스킬 4개**로 분리했다. 각 자식은 독립적으로도
호출 가능하며, 오케스트레이터는 *순서*와 *단계별 승인*만 책임진다. 마지막 자식
(`review-import-issues`)이 발행된 이슈를 다시 작업으로 되먹여 **파이프라인을 루프로
닫는다.**

```mermaid
sequenceDiagram
    participant U as 사용자
    participant O as project-review
    participant M as analyze-metadata
    participant Org as organize-tasks
    participant Pub as publish-issues
    participant G as GitLab

    U->>O: /project-review [경로]
    O->>M: 0. 스택·tracker 감지 (1회 캐시)
    M-->>O: .review-meta.json
    O->>O: 1. 4영역 검수<br/>(quality/security/bug/build)
    O->>Org: 2. findings → 이슈 초안
    Org-->>O: review-issues-YYYYMMDD.md
    O->>U: 3. 초안 표 요약 후 정지 ⛔
    Note over O,U: 승인 게이트 — 명시적 승인 전 발행 금지
    U->>O: 발행 승인
    O->>Pub: 4. dry-run → 실제 발행
    Pub->>G: REST API로 이슈 생성
    Note over G: (웹훅 → 카카오워크 팀 알림)
    U->>O: 개선 착수
    O->>G: 5. import-issues: 열린 이슈 조회
    G-->>O: severity 정렬 task 목록
    O->>U: 작업 순서 제시 후 정지 ⛔ → 승인 후 착수
```

### 엔지니어링 판단 (면접 포인트)

- **되돌리기 어려운 작업 앞에 명시적 게이트를 둔다.**
  3단계에서 초안을 표로 요약해 제시하고 *멈춘다*. 명시적 발행 승인 전에는 4단계로
  넘어가지 않는다. AI 자율성과 사람의 통제권 사이의 경계를 코드로 강제했다.
- **모든 finding은 근거(`파일:라인`)를 갖는다.** 근거 없는 추측은 finding으로
  올리지 않는다 — 리뷰의 신뢰도를 담보하는 규칙.
- **메타데이터 1회 캐시.** 스택·빌드 커맨드·tracker 감지는 비싸므로 `.review-meta.json`에
  캐시해 재실행 비용을 없앤다.
- **프로젝트 고유 규칙 우선.** `CLAUDE.md`/`AGENTS.md`가 있으면 먼저 읽고 그 규칙
  위반도 finding으로 잡는다.

---

## 3. 테스트 검증 스위트 — 디스패처 패턴

### 설계 의도

테스트 코드 리뷰는 언어마다 관용구(JUnit/Mockito vs pytest/mock)가 다르지만,
**바탕이 되는 테스트 이론(FIRST 원칙, 행위 검증, 경계값, 무엇을 테스트하지 말아야
하는가)은 공통**이다. 언어별 스킬에 이론을 중복 복사하면 유지보수가 지옥이 된다.

해결책: **디스패처 + 공유 참조 + 언어별 얇은 스킬**.

```mermaid
graph LR
    U[테스트 검토 요청] --> D{validate-test<br/>디스패처}
    D -->|.java, Mockito| J[validate-test-java]
    D -->|.py, pytest| P[validate-test-python]
    D -->|언어 무관 질문| C[common/REFERENCE만 읽고 직접 답]
    D -->|미지원 언어| Q[사용자에게 확인<br/>임의 추측 금지]
    J -.이론 참조.-> REF[(validate-test-common)]
    P -.이론 참조.-> REF
```

### 엔지니어링 판단 (면접 포인트)

- **DRY를 스킬 아키텍처에 적용.** 공통 이론은 `validate-test-common/REFERENCE.md`
  한 곳에만 두고, 언어별 스킬은 이를 참조한다. 디스패처는 *직접 검토하지 않는다* —
  중복 로직을 만들지 않는다.
- **모호하면 추측하지 않는다.** 언어를 특정할 수 없으면 임의로 언어 스킬을
  호출하는 대신 사용자에게 되묻는다. 잘못된 도구를 자신 있게 쓰는 실패를 차단.
- **확장 가능한 구조.** JS/TS·Go 등 새 언어는 `validate-test-<lang>` 스킬을
  추가하고 디스패처 분기만 늘리면 된다.
- **"왜"를 함께 설명한다.** 단순 지적이 아니라 위반한 원칙과 그 원칙이 중요한
  이유를 붙여, 사용자의 테스트 이론 정립을 돕는 것을 목표로 한다.

### 부수 스킬: `validate-k6` (부하 테스트 전용)

성능 테스트는 일반 단위 테스트와 결이 다르므로 별도 스킬로 분리했다. 핵심 통찰은
**"통과했지만 아무것도 증명하지 못하는 테스트"를 잡아내는 것**:

- 죽은 메트릭 / 공허한 threshold (`.add()` 미호출 → 항상 0 → 무조건 통과)
- 부하 모델의 현실성 (executor 선택, `__VU` 의미, 실제 동시성 달성 여부)
- threshold/SLO 정합성 (태그 스코프, 통계량, 맥락)

---

## 4. 개발 사이클 보조 — 역할 분리와 세이프티넷

### 설계 의도

구현과 리팩터링은 **정반대의 마인드셋**을 요구한다. 구현은 "새 기능을 만든다",
리팩터링은 "동작을 바꾸지 않고 구조를 개선한다". 한 에이전트에게 둘을 동시에
시키면 경계가 무너진다 — 리팩터링 중에 슬며시 기능을 추가하거나, 구현 중에
멋대로 아키텍처를 바꾼다.

그래서 **역할을 명시적으로 분리**했다.

```mermaid
graph TB
    subgraph 구현["implement — 구현 에이전트"]
        I1[새 코드 작성]
        I2["❌ 기존 코드 리팩터링 금지"]
        I3["❌ 승인 없이 아키텍처 변경 금지"]
    end
    subgraph 리팩터["refactor — 리팩터링 에이전트"]
        R1[구조·가독성 개선]
        R2["❌ 새 기능 추가 금지"]
        R3["✅ 기존 동작 유지"]
    end

    SN[refactor-safety-test-writer] -->|리팩터 전 세이프티넷| 리팩터
```

### `refactor-safety-test-writer` — 이 워크플로우의 핵심

리팩터링 전에 **테스트 세이프티넷을 먼저 짠다.** 단순한 characterization test와
의도적으로 다르다. 두 가지 일을 동시에 한다:

1. **회귀 방지** — 리팩터 후 재실행해 동작이 안 바뀌었음을 증명한다.
2. **기능 검증** — 현재 동작을 그대로 박제하는 게 아니라, 기능이 *올바르게*
   동작하는지를 단언한다. 현재 코드가 이미 틀렸다면 테스트가 그걸 드러낸다 —
   리팩터가 선재(先在) 버그를 발견하는 좋은 계기가 된다.

> 교과서적 characterization test는 "잘못된 동작이라도 현재 그대로" 고정한다.
> 이 스킬은 "기능이 마땅히 가져야 할 동작"을 단언한다는 점에서 의도적으로 갈라진다.

### `commit-helper` — 관심사 분리를 커밋에 강제

- **하나의 커밋에 여러 관심사를 섞지 않는다.** 파일을 논리적 목적(feat/fix/
  refactor/test/docs/chore)별로 그룹핑하고, 여러 카테고리에 걸치면 여러 커밋으로
  나눈다.
- **승인 없이 커밋하지 않는다.** 커밋 계획을 먼저 제시하고 명시적 승인을 기다린다.
- Conventional Commits 포맷을 강제한다.

---

## 5. 이 워크플로우가 보여주는 것

이 스킬 생태계는 몇 가지 일관된 소프트웨어 엔지니어링 원칙을 AI 에이전트
운영에 적용한 결과다.

| 원칙 | 어디에 적용했나 |
|------|-----------------|
| **단일 책임 / 오케스트레이션** | project-review가 조율만 하고 자식이 실제 일 |
| **DRY** | validate-test-common으로 이론 중복 제거 |
| **디스패처 패턴** | validate-test → 언어별 위임 |
| **역할 분리** | implement ↔ refactor 마인드셋 격리 |
| **되돌리기 어려운 작업의 승인 게이트** | 이슈 발행·커밋 전 사람 확인 강제 |
| **근거 기반 판단** | 모든 finding에 `파일:라인`, 추측 금지 |
| **확장성** | 새 언어·새 tracker를 분기 추가로 흡수 |

핵심 메시지: **AI 에이전트를 "똑똑한 자동완성"이 아니라, 명확한 경계와 검증
가능한 규칙을 가진 협업 시스템으로 설계했다.**

---

<sub>대상 프로젝트: 개인 Claude Code 환경 (`~/.claude/skills`, `~/.claude/commands`)</sub>
