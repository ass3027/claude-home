# 검수 체크리스트

4영역(quality / security / bug / build) × 공통 + 스택별. `/project-review`가 메타의 `stack`에 맞는 절을 선택해 사용한다. 모든 항목은 **근거(파일:라인)** 와 함께 finding으로 기록한다.

---

## 공통 (모든 스택)

### quality
- 계층/책임 분리: 한 함수·클래스가 과도한 책임을 지지 않는가
- 중복 코드: 동일 로직 반복(추출 대상)
- 네이밍: 의도를 드러내는가, 컨벤션 일관성
- 죽은 코드: 미사용 함수/변수/주석 처리된 블록
- 매직 넘버/문자열: 상수화 필요 여부
- 미완성 작업 흔적: TODO/FIXME, 진행 중 브랜치의 반쪽 구현

#### 정량 임계치 (균형 수준 — 초과 시 finding 후보, 단 근거+맥락 확인 후)

| 지표 | 임계치 | 비고 |
|------|--------|------|
| 메서드 길이 | > 80줄 | 주석·빈 줄 제외 |
| 클래스/파일 길이 | > 400줄 | 컨트롤러 분할 기준(프로젝트 관례와 일치) |
| 파라미터 개수 | > 7개 | DTO 묶음 권고 |
| 순환 복잡도(분기) | > 15 | if/for/while/case/&&/\|\| 누적 |
| 중복 블록 | > 15줄 동일/유사 | 추출 대상 |
| 중첩 깊이 | > 4단계 | 가드절/메서드 추출 |
| 메서드 매개 클래스 필드 | 과다 field 주입 | 생성자 주입·책임 분리 검토 |

- **임계치는 자동 finding이 아니라 후보다.** 초과해도 도메인상 합당하면(예: 단순 매핑 나열) 제외. 반대로 미달이어도 응집도·결합도 문제는 정성 판단으로 잡는다.
- 정량 측정은 가능하면 정적분석 도구(Checkstyle/SpotBugs/PMD) 결과를 1차 근거로, 없으면 grep/읽기 샘플링으로 보완(전수 아님을 명시).

### security
- 시크릿 노출: 코드/설정/주석에 토큰·비밀번호·키 하드코딩
- 입력 검증: 외부 입력 경계에서 검증/이스케이프
- 인증·인가: 보호되어야 할 엔드포인트/경로의 가드 누락
- 민감정보 로깅: 비밀번호·토큰·개인정보가 로그로 새는지
- 의존성 취약점: 알려진 취약 버전 사용 여부

### bug
- 예외처리 누락: 실패 경로 미처리, 빈 catch
- 엣지 케이스: null/빈 컬렉션/경계값
- 동시성: 공유 상태 경쟁, 비동기 처리 순서
- 리소스 누수: 파일/커넥션/스트림 미해제
- 잘못된 동작: 명세와 다른 실제 결과

### build
- 빌드 성공 여부(`buildCmd` 실행)
- 설정 외부화: 환경별 설정 분리, 하드코딩된 경로/호스트
- 의존성: 불필요/중복 의존성, 버전 고정 여부
- Docker/배포: Dockerfile 멀티스테이지·캐시·이미지 크기, secret이 이미지에 포함되는지
- 산출물 관리: 빌드 결과물(build/, dist/, __pycache__)이 저장소에 들어갔는지

---

## spring (Java + Spring Boot + MyBatis)

### quality
- 컨트롤러/서비스/매퍼 계층 경계: 컨트롤러에 비즈니스 로직 누수
- DTO/엔티티 책임(이 조직은 DTO가 엔티티 역할 겸함 — 무리한 분리 권고는 지양)
- `@Transactional` 경계와 전파 적절성

### security
- JWT: 시크릿 외부화, 만료/검증 로직, 토큰 저장 위치
- SecurityConfig: 경로별 권한 매트릭스, CSRF/CORS 설정
- 자체 crypto 구현(LEA 등): 표준 대비 검증, 모드/패딩/IV 처리, 테스트 존재 여부
- SQL: MyBatis 매퍼의 `${}` 직접 치환(SQL injection) vs `#{}`

### bug
- MyBatis 매퍼: resultMap 매핑 누락, null 반환 처리
- `GlobalExceptionHandler`: 예외 분기 커버리지, 에러 응답 일관성
- WebFlux/WebSocket 사용 시 블로킹 호출 혼용

### build
- Gradle: `bootJar` 설정, 의존성 스코프, 테스트 제외 빌드의 타당성
- `application-*.yml`: 프로파일 분리, 민감값이 평문으로 들어갔는지

---

## vue (Vue 3 + Vite + Pinia)

### quality
- 컴포넌트 책임 크기, 재사용 컴포넌트 분리
- Pinia store 구조: 상태/액션 경계, 전역 남용
- API 호출 패턴 일관성(공용 래퍼 사용 여부)

### security
- 토큰 저장(localStorage vs 메모리)과 XSS 노출면
- `v-html` 등 비신뢰 입력 렌더링
- 라우터 가드: auth/admin 가드 우회 가능성
- 프록시/`.env`에 민감 타겟 노출

### bug
- axios 래퍼의 에러/타임아웃/취소 처리
- 라우터 가드 비동기 처리 순서
- 반응성 누락(ref/reactive 오용), watch 정리

### build
- Vite 빌드, `dist/`가 저장소에 커밋됐는지
- nginx 리버스 프록시 설정과 상대경로 일관성
- `node_modules`/`dist` 산출물 관리

---

## fastapi / python (FastAPI + VMS + FFmpeg + crypto)

### quality
- vendor adapter 격리: `vendors/<vendor>/` 안에 머무는가, 공통 계층 우회 여부
- core/pipeline 책임 경계 유지
- AGENTS.md 규칙 준수(세션 시작 시 tasks/todo.md, .frozen 등)

### security
- `config/*.ini`, `secrets/` 가 저장소/번들에 노출되는지
- PyInstaller spec: 운영 config/secret이 exe 번들에 포함될 위험
- crypto(LEA GCM 등) 포맷: 테스트 없는 변경 여부, IV/nonce/태그 처리

### bug
- FFmpeg/FFprobe 명령·codec·timestamp 정책 변경의 영향
- job queue 상태 전이, 실패/재시도 처리
- DB schema/status code/alias 호환성
- 외부 DB sync 규칙

### build
- PROFILE 기반 설정 구조 유지
- requirements(runtime/dev/build) 분리, 버전 범위
- Windows exe 빌드 의존성(LEA native, ME.exe/DLL)
- `.venv`, `__pycache__`, `.pytest_cache` 산출물 혼입
