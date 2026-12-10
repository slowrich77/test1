# 문제 기록

## P1 검색 결과의 Bagel — 원본 검색 백엔드의 id 충돌 버그 (2026-12-10, 업그레이드 중 발견)

- 증상: `.venv312`(Wagtail 8.1)로 테스트하면 l11 · l67 · l68 · l69 · l75가 실패한다. 다른 45개는 통과한다.
  - l11 · l67 · l68 · l69: 원본은 "bread" 검색 결과에 Bagel이 있는데, 새 판에는 없다.
  - l75: API `?search=bread`에서도 Bagel이 빠지고, 결과 순서(관련도)도 다르다.
- 원인: 원본 Wagtail 2.16 SQLite 검색 백엔드는 모든 모델의 색인에서 전문 검색을 한다(`.venv/.../search/backends/database/sqlite/sqlite.py:456`). 그다음 맞은 항목의 id만 모아(`:470`) 페이지를 `id__in`으로 거른다(`:474`).
  - 그래서 그림 39 "Rye Bread"가 맞으면, id가 같은 페이지 39 Bagel이 결과에 끼어든다.
  - 원본 DB 색인에서 확인했다: `wagtailsearch_indexentry`에 (content_type=wagtailimages.image, object_id=39, title=Rye Bread)가 있다.
- 새 판(modelsearch SQLite 백엔드)은 모델 유형을 구분하므로 이 버그가 없다.
- 기대값을 맞추려면 그림 제목이 페이지 검색에 걸리는 버그를 일부러 다시 만들어야 한다. 그래서 고치지 않고 멈췄다.
- 판단할 사람: 사용자 — 기대값을 새 동작으로 바꿀지, 버그를 재현할지 정한다.
- 결정(2026-12-10, 사용자 「나」): 버그를 재현한다. `bakerydemo/search/backend.py`가 새 SQLite 백엔드의 query compiler만 바꿔 원본 동작을 지킨다. 원본 동작은 두 가지다.
  - 모델 유형을 거르지 않는다.
  - 관련도로 다시 정렬하지 않는다.
- `settings/base.py`의 `WAGTAILSEARCH_BACKENDS`는 이 모듈을 가리킨다. SQLite가 아닌 DB에서는 기본 백엔드를 그대로 쓴다.
- 이 버그를 고치려면 `BACKEND`를 `wagtail.search.backends.database`로 되돌리고, l11 · l67 · l68 · l69 · l75 기대값을 다시 받으면 된다.
