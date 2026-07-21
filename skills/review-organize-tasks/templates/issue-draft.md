<!--
이슈 초안 템플릿. /review-organize-tasks 가 이 형식으로 항목을 생성하고,
/review-publish-issues 가 동일 형식을 파싱해 GitLab/GitHub 이슈로 발행한다.

파싱 규칙:
- 항목 구분자: 줄 시작이 "## [" 인 헤더
- 헤더 형식: ## [<severity>][<area>] <제목>
- 메타 라인: "- labels:", "- priority:", "- evidence:" (헤더 직후, 순서 무관)
- 본문: 다음 "## [" 헤더 또는 파일 끝까지
-->

# Review Issue Drafts — <project-name> (<YYYY-MM-DD>)

> 검수 범위: quality / security / bug / build
> 브랜치: <branch> · tracker: <gitlab|github>
> 총 N건 (critical X · major Y · minor Z)

---

## [critical][security] <간결한 제목>
- labels: severity::critical, area::security
- priority: 1
- evidence: src/path/File.java:42, src/path/Other.java:88

**문제**
무엇이 잘못되었는지 1~3문장.

**근거**
관련 코드/동작을 구체적으로. 파일:라인 인용.

**영향**
누가/무엇이 영향받는지. 악용 시나리오나 실패 케이스.

**제안**
수정 방향(구현까지는 아님). 대안이 있으면 트레이드오프 명시.

---

## [major][bug] <제목>
- labels: severity::major, area::bug
- priority: 2
- evidence: <path:line>

**문제**

**근거**

**제안**

---

## [minor][quality] <제목>
- labels: severity::minor, area::quality
- priority: 3
- evidence: <path:line>

**문제**

**제안**
