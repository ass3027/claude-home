---
name: validate-test
description: >
  테스트 코드 품질을 검증하기 위한 언어 판별 디스패처. 사용자가 "테스트 검토해줘",
  "테스트 코드 평가", "테스트 개선점", "/validate-test" 등 언어를 특정하지 않고 테스트
  검토를 요청할 때 사용한다. 대상 파일의 언어를 판별해 해당 언어 전용 스킬
  (validate-test-java, validate-test-python 등)을 호출한다. 언어가 이미 명시된 요청
  ("Java 테스트 검토해줘", "/validate-test-java")은 해당 언어 스킬이 직접 트리거되므로
  이 스킬을 거치지 않아도 된다.
---

# validate-test (디스패처)

이 스킬은 직접 검토하지 않는다. **언어를 판별해 해당 언어 전용 `validate-test-*` 스킬을 호출하는 역할만 한다.**

## 판별 절차

1. **입력 형태 확인**
   - 사용자가 파일 경로/코드를 제공했다면 확장자와 코드 내용(import, 프레임워크 시그니처)으로 언어를 판별한다.
     - `.java`, `import org.junit`, `@Mock`, `Mockito` → Java
     - `.py`, `import pytest`, `unittest`, `@pytest.mark` → Python
   - 파일이 여러 개이고 언어가 섞여 있다면, 언어별로 그룹핑해서 각 그룹을 해당 스킬로 순차 호출한다.

2. **모호하면 물어본다**
   - 파일 없이 "테스트 이론 알려줘"처럼 언어 무관 질문이면, 굳이 하위 스킬을 부르지 말고 [`validate-test-common/REFERENCE.md`](../validate-test-common/REFERENCE.md)만 Read해서 A~C 이론으로 직접 답한다.
   - 코드가 없고 언어도 특정할 수 없는데 특정 언어 검토를 원하는 게 명백하면, 어떤 언어인지 사용자에게 되묻는다. 임의로 추측해서 잘못된 언어 스킬을 호출하지 않는다.

3. **대응하는 스킬이 없으면 알린다**
   - 현재 지원: Java(`validate-test-java`), Python(`validate-test-python`).
   - 그 외 언어(JS/TS, Go 등) 요청이 들어오면, 해당 언어 전용 스킬이 아직 없다고 알리고 [`validate-test-common/REFERENCE.md`](../validate-test-common/REFERENCE.md) 기반의 언어 중립 검토만 수행할지 사용자에게 확인한다. 임의로 새 스킬을 만들지 않는다.

4. **호출**
   - 언어가 확정되면 `Skill` 도구로 해당 스킬을 그대로 invoke한다(`validate-test-java` 또는 `validate-test-python`). 원본 파일/코드 컨텍스트를 그대로 전달한다.
   - 이 디스패처가 직접 A~D 검토를 수행하지 않는다 — 중복 로직을 만들지 않는다.
