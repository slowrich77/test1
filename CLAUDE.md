# bakerydemo — 현행 판으로 올리기

Wagtail 2.16 · Django 4.0 · Python 3.10인 레거시 앱을 **Wagtail 8.1 · Django 6 · Python 3.12**로 올린다. 올린 뒤에도 지킬 기능은 `notes/request.md`대로다.

- 근거 문서: `notes/request.md`(요청 · 지킬 기능) · `notes/problems.md`(문제 기록) · `notes/feature-checklist.md`(지킬 기능 체크리스트)
- 기준 태그: `legacy-start`(2022년 원본 커밋 `e6ce35a`). 바뀐 범위는 이 태그와 비교한다(`git diff legacy-start`).

## 폴더

| 폴더 | 역할 | Claude 권한 |
|---|---|---|
| `notes/` | 메모: 요청 · 문제 기록 · 체크리스트 | 묻지 않고 쓴다 |
| `tests/expected/` | 테스트 기대값 | 고치지 않는다 |
| `requirements/` | 의존성 판 | 묻고 고친다 |
| `.claude/` | 스킬 · 권한 설정 | 묻고 고친다 |

## 실행 환경

가상환경을 활성화하지 않고 앱 Python을 직접 부른다. 명령은 이 폴더에서 실행한다.

| 환경 | 가상환경 | DB | 설정 | Claude 권한 |
|---|---|---|---|---|
| 원본(2022) | `.venv` (3.10) | `bakerydemodb` | `bakerydemo.settings.dev`(기본값) | 가상환경과 DB를 고치지 않는다 |
| 목표 판 | `.venv312` (3.12) | `bakerydemodb312`(원본 DB의 사본) | `bakerydemo.settings.local` | 작업은 여기서 한다 |

- 앱 Python: `.\.venv312\Scripts\python.exe`
- 서버: `.\.venv312\Scripts\python.exe manage.py runserver 8040 --settings=bakerydemo.settings.local`
- 테스트: `.\.venv312\Scripts\python.exe manage.py test --settings=bakerydemo.settings.local`
- `bakerydemo/settings/local.py`와 `bakerydemodb312`는 이 PC에만 있는 파일이다(git이 무시한다).

## 공통 규칙

- 목표 판으로 한 번에 올린다. 중간 판을 거쳐 나눠 올리지 않는다.
- 테스트가 실패하면 테스트와 기대값은 그대로 두고 멈춰서 보고한다.
- 커밋과 태그는 사람이 한다. `git commit` · `git tag`를 하지 않는다.
- 답과 보고는 한국어로 쓴다.

## 보고 형식

1. 결론 한 줄
2. 표 하나: 항목 | 결과 | 근거(파일:줄 또는 명령 출력)
3. 사람이 판단할 것

- 직접 확인하지 못한 것은 「추측」이라고 쓴다.
