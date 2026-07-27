---
name: validate-test-python
description: >
  Python 테스트 코드의 품질을 테스트 이론에 근거해 검증하는 스킬. 사용자가 Python 테스트
  파일(.py, pytest/unittest 사용)을 보여주거나 "Python 테스트 검토해줘",
  "/validate-test-python" 등을 언급할 때 사용한다. 언어 판별이 필요한 일반 요청은
  validate-test 디스패처가 이 스킬을 호출한다. 단순 pytest/mock 문법뿐 아니라
  (1)테스트 원칙(FIRST, 행위 검증, 무엇을 테스트하지 말아야 하는가) (2)가독성(네이밍,
  AAA 구조, DAMP) (3)커버리지·품질(경계값, 부정 케이스, 단언의 구체성) (4)pytest/mock
  패턴까지 체계적으로 점검하고, 각 지적에 "왜 그런가"의 이론적 근거를 함께 설명한다.
---

# validate-test-python

Python 테스트 파일을 읽고 언어 중립 이론(A~C)과 Python 전용 패턴(D)을 순서대로 점검한다.

**시작 전 필수**: [`validate-test-common/REFERENCE.md`](../validate-test-common/REFERENCE.md)를 Read하여 A(테스트 원칙) · B(가독성) · C(커버리지·품질) 범주를 로드한다. 이 문서에는 D(pytest/mock 패턴)만 정의한다. 두 문서를 합쳐 A~D 전체를 점검한다.

먼저 테스트 대상(SUT, System Under Test)을 함께 읽어야 행위 검증과 커버리지를 제대로 판단할 수 있다. import와 SUT 소스를 먼저 확인한 뒤 점검을 시작한다.

---

## D. pytest / unittest.mock 패턴 (단위 테스트 메커니즘, Python 전용)

### D1. pytest 함수 스타일 vs unittest.TestCase 클래스 스타일
`unittest.TestCase`를 상속한 클래스 기반 테스트는 pytest의 plain assert, fixture 조합 등 핵심 기능을 활용하지 못하고 보일러플레이트(`self.assertEqual` 등)만 늘어난다.
- 권장: 순수 함수 + `assert` 문. pytest가 assert 실패 시 좌우값을 자동으로 상세히 출력해준다.
- 프로젝트가 이미 `unittest.TestCase` 컨벤션이면 억지로 바꿀 필요는 없다 — 일관성이 우선.

### D2. fixture 활용과 스코프
`setUp`/`tearDown`이나 매 테스트마다 반복되는 객체 생성 코드는 `@pytest.fixture`로 추출할 수 있다.
- `scope="function"`(기본값)이 아닌 `scope="module"`/`scope="session"`을 쓰면 테스트 간 상태 공유 위험이 생긴다 — mutable 객체를 넓은 스코프로 두면 A3(Independent)를 위반할 수 있다. 공유 자원이 실제로 불변이거나 매 테스트에서 리셋되는지 확인한다.
- fixture 이름이 무엇을 준비하는지 드러나지 않으면(`data`, `obj` 등) B1(네이밍) 위반이다.

### D3. Mock 대상은 "정의된 곳"이 아니라 "사용되는 곳"
`unittest.mock.patch`는 임포트된 이름을 패치한다. `module_a.py`가 `from module_b import foo`로 가져와 쓰는 경우, `patch("module_b.foo")`가 아니라 `patch("module_a.foo")`를 해야 실제로 적용된다.
```python
# module_a.py
from module_b import foo

def do_something():
    return foo()
```
```python
# 틀림 — module_a.do_something()엔 영향 없음
@patch("module_b.foo")
# 맞음 — module_a의 네임스페이스를 패치
@patch("module_a.foo")
```
- 이 패턴을 놓치면 "패치했는데 실제 호출이 안 막힌다"는 조용한 실패로 이어진다.

### D4. MagicMock의 과잉 관용: 존재하지 않는 속성도 통과된다
`MagicMock()`은 어떤 속성/메서드에 접근해도 자동으로 새 Mock을 반환한다. 오타(`mock.slave` vs `mock.save`)나 실제로는 없는 메서드를 호출해도 `AttributeError`가 나지 않는다.
- `spec=` 또는 `spec_set=`(실제 클래스/인스턴스 기준으로 인터페이스 제한)을 지정하면 실제 타입에 없는 속성 접근 시 즉시 실패해 이런 은폐를 막는다.
- 특히 리팩터링으로 SUT의 인터페이스가 바뀌었을 때, spec 없는 Mock은 깨져야 할 테스트를 통과시켜 버린다 — A1의 "환경 불일치 테스트"와 같은 계열의 문제.

### D5. `@pytest.mark.parametrize`로 분기 로직 제거
여러 입력·기대값 조합을 `for`문이나 반복된 테스트 함수로 작성하는 대신 `@pytest.mark.parametrize`로 데이터화한다.
- `ids=`를 지정하지 않으면 실패 리포트에 `test_foo[0]`, `test_foo[1]`처럼 인덱스만 나와 어떤 케이스가 실패했는지 알기 어렵다 — 의미 있는 `ids`를 붙이거나 파라미터 자체를 읽을 수 있는 값으로 구성한다.

### D6. 비동기 코드는 `AsyncMock`으로
`async def`로 정의된 협력자를 일반 `Mock`/`MagicMock`으로 대체하면 `await`했을 때 코루틴이 아닌 Mock 객체가 반환되어 `TypeError`가 나거나, awaited 여부 검증이 무의미해진다.
- Python 3.8+에서는 `unittest.mock.AsyncMock`을 사용한다. `patch(..., new_callable=AsyncMock)` 또는 `AsyncMock(spec=...)`.

---

## 보고 형식

형식은 고정 템플릿이 아니다. **문제의 수와 심각도에 비례해 분량을 조절한다.** 작은 파일에 16칸 매트릭스를 억지로 채우지 말 것 — 신호 대 잡음만 나빠진다. 아래는 뼈대일 뿐, 해당 없는 칸·범주는 통째로 생략한다.

```
## 테스트 코드 검토: {파일명}

### 핵심 진단 (1~3줄)
가장 중요한 문제 한두 개를 먼저 못박는다. 표보다 이게 먼저다.
예: "patch 대상이 정의 모듈을 가리키고 있어 실제로는 아무것도 막지 못한다 — 이 테스트는 실제 API를 호출한다."

### (선택) 한눈에 보기
지적이 4개 이상으로 많을 때만 표를 쓴다. 적으면 표 없이 바로 본론으로.
표를 쓸 때도 ✅인 항목·해당 없는(N/A) 항목·범주는 행에서 뺀다. ⚠️만 남긴다.

### 개선 필요 (우선순위 순)
심각도 순으로 정렬. 개수 제한 없음 — 보이는 만큼 다 적어도 된다.
단, 파생 문제는 근본 원인 아래에 묶어 인과를 드러낸다.
각 항목:
- **무엇이**: 문제 코드 인용
- **왜 문제인가**: 위반한 원칙과 그 원칙이 중요한 이유 ← 이 부분이 핵심
- **어떻게**: 개선 코드 예시

### (선택) 잘 된 점
형식 채우기용 빈말 금지. 유지할 가치가 분명한 패턴이 있을 때만 적고, 없으면 생략한다.

### 테스트 이론 한 줄 정리
이번 검토에서 도출되는 일반 원칙 1~2개 (다음 테스트에도 적용할 수 있게). 이건 항상 남긴다.
```

**톤**: 채점관이 아니라 코치처럼. 지적의 **개수는 제한하지 않는다** — 보이는 문제는 사소해 보여도 다 짚어도 된다. 다만 그것들을 평평하게 나열하지 말고 **심각도로 정렬하고 인과로 묶어서**, 사용자가 "무엇부터 고쳐야 하는가"를 알 수 있게 한다. 지적의 양보다 정렬과 "왜"의 깊이가 가치를 만든다. 반복해서 받으면 사용자가 스스로 같은 판단을 내릴 수 있게 되는 것이 최종 목표다.
