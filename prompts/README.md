# prompts — 내가 Claude에게 보내는 프롬프트

파일은 세 종류다. 이름 앞머리가 종류를 말한다.

| 앞머리 | 종류 | 하는 일 | 보내는 법 |
|---|---|---|---|
| `harness.md` | 기본 하네스 프롬프트(완성본) | 폴더 단위 권한을 만든다 — 처음 한 번 | `@prompts/harness.md` |
| `skill-*.md` | 스킬 생성 프롬프트 | 한 번 보내 스킬 파일을 만든다 — 문제 1에서만 | `@prompts/skill-tests.md` |
| `pN-*.md` | 실행 프롬프트 | 문제 N의 사실을 붙여 일을 시킨다 | `/feature-tests @prompts/pN-tests.md` |
| `oss/` | 경로 B(오픈 소스 스킬) 프롬프트(완성본) | 문제 2 · 3을 설치한 오픈 소스 스킬로 풀 때 | 아래 「경로 A · 경로 B」 |

## 쓰는 순서

| 순서 | 파일 | 단계 | 만들어지는 것 |
|---|---|---|---|
| 1 | `harness.md` | 시작 | `.claude/settings.local.json`(권한) |
| 2 | `p1-analyze.md` | 문제 1 · 2단계 원인 · 범위 | `notes/analysis-1.md` · 검증 기준의 추천안과 영향 범위 표 |
| 3 | `skill-analyze.md` | 〃 (방금 한 분석을 스킬로) | `/analyze-cause` |
| 4 | `skill-tests.md` | 문제 1 · 3단계 테스트 | `/feature-tests` |
| 5 | `p1-tests.md` | 〃 | 테스트 파일 · 검증 기준의 표 |
| 6 | `skill-review.md` → `skill-fix.md` | 문제 1 · 4단계 수정 | `review-diff` · `/fix-issue` |
| 7 | `p1-fix.md` | 〃 (파일 여럿을 고치므로 plan mode에서) | 고친 코드 · `notes/review-1.md` |
| 8 | `p2-analyze.md` → `p2-tests.md` → `p2-fix.md` | 문제 2 (스킬은 이미 있다) | 문제 1과 같은 것, 번호만 2 |
| 9 | `p3-analyze.md` → `p3-tests.md` → `p3-fix.md` | 문제 3 | 〃 번호만 3 |

## 초안을 이어 쓴다

`harness.md` · `skill-analyze.md` · `oss/`는 완성본이라 읽고 그대로 보낸다. 나머지는 **초안**이다 — 첫 문장만 들어 있다. 그 아래에 내 말로 이어 쓴 뒤 보낸다.

프롬프트에는 나만 아는 것을 적는다. 규칙과 형식은 `CLAUDE.md`에 있으니 다시 적지 않고 가리킨다.

| 적을 것 | 이렇게 쓴다 |
|---|---|
| 목적 | 무슨 일이고 왜 맡기는지 한두 문장으로 |
| 컨텍스트 | Claude가 짐작하지 않게, 읽을 파일을 경로로 |
| 판단 기준 · 요구사항 | 문서에 없는 것 — 내가 본 숫자, 고르는 기준, 꼭 넣을 데이터 |
| 작업 범위 · 검증 방법 | 어디까지 하고 멈추는지, 끝났는지 무엇으로 볼지 |

- 한 줄에 한 가지를 쓰고, 까닭이 있으면 붙인다.
- 문제 2 · 3의 `pN-*.md`는 문제 1에서 같은 단계에 쓴 `p1-*.md`가 본보기다. 번호와 그 문제의 사실만 바꾼다.
- 모르는 것은 경로 · 항목 이름 · 규칙의 뜻 같은 자료만 Claude에게 묻고 끝에 「파일은 고치지 마」를 붙인다. 프롬프트를 대신 써 달라고 하지 않는다 — 무엇을 지키고 어디까지 맡길지는 내가 정한다.
- plan mode는 파일 여럿을 고치는 큰 수정에서만 쓴다. 분석 · 스킬 만들기 · 테스트 만들기는 그냥 보내고, 쓰기 확인 창에서 읽고 승인한다.
- 만든 하네스와 스킬은 `.\.venv\Scripts\python.exe harness\check.py harness`로 확인한다. 아직 만들지 않은 스킬은 「아직」으로 보인다.

## 경로 A · 경로 B (문제 2 · 3)

- 경로 A = 문제 1에서 만든 내 스킬로 푼다. 베이스라인 태그는 `baseline-N`이다.
- 경로 B = 설치한 오픈 소스 스킬로 푼다. 베이스라인 태그는 `oss-N`이다. 설치는 `@prompts/oss/install.md 대로 설치해 줘`, 그 뒤 차례로 보낸다(N = 2 · 3).
  1. `/tdd @prompts/oss/pN-tests.md`
  2. `/diagnosing-bugs @prompts/oss/pN-fix.md` — 원인을 찾아 고치는 큰 걸음이라 plan mode에서
  3. `/code-review @prompts/oss/pN-review.md`
