# bakerydemo 현행 판으로 올리기 검증 기준 — 목표 · 유지할 기능 · 완료 기준 · 변경 범위

- 검증 기준 = 올리기 전후에 바뀌면 안 되는 기능(회귀 테스트)과, 「다 올렸다」고 볼 조건의 목록이다.
- 요청: `notes/request.md` · 지킬 기능 체크리스트: `notes/feature-checklist.md` · 규칙: `CLAUDE.md`
- 테스트가 「맞다」고 볼 값은 **2022년 원본이 실제로 낸 출력**(`tests/expected/`)이다. 업무 규칙으로 다시 계산하지 않는다.
- 기준 태그: `legacy-start`(2022년 원본 커밋 `e6ce35a`). 앱 코드의 바뀐 범위는 이 태그와 비교한다.
- 표의 번호(K1 …)는 「기능 한 줄 → 테스트 → 테스트 출력」을 잇는 고리다. 사람은 기능 이름으로 읽는다.
- 【미정】 = 근거 문서로 정할 수 없어 비워 둔 칸이다. 사람이 정한 뒤 채운다.

## 목표

| 구분 | 지금(원본) | 목표 | 근거 |
|---|---|---|---|
| Python | 3.10.22 | 3.12 | `CLAUDE.md` 첫 절 · `../setup.md:11` |
| Django | 4.0.10 | 6 | 〃 |
| Wagtail | 2.16.3 | 8.1 | 〃 |

- 목표 판으로 한 번에 올린다. 중간 판을 거쳐 나눠 올리지 않는다(`CLAUDE.md` 「공통 규칙」).
- 목표 판은 가상환경 `.venv312`과 DB 사본 `bakerydemodb312`(설정 `bakerydemo.settings.local`)에서 올린다. 원본 `.venv` · `bakerydemodb`는 그대로 둔다(`CLAUDE.md` 「실행 환경」).

## 유지할 기능 (회귀 테스트: 올리기 전후 모두 통과)

기능은 `notes/request.md` 「유지할 기능」의 말 그대로다. 기대값 파일과 테스트 칸은 테스트를 만들 때(feature-tests 스킬) 채운다.

| 번호 | 유지할 기능 (사람이 읽는 이름) | 체크리스트의 절 (`notes/feature-checklist.md`) | 기대값 파일 (`tests/expected/`) | 테스트 |
|---|---|---|---|---|
| K1 | 메뉴: 홈과 위 메뉴로 모든 화면에 간다. 좁은 화면에서는 ☰ 단추로 메뉴가 열린다 | A 상단 메뉴 · 좁은 화면 메뉴 | `l09_top_menu` · `l10_mobile_menu` | `test_l09_top_menu` · `test_l10_mobile_menu` |
| K2 | 블로그: 글 목록의 순서가 그대로이고, 태그를 누르면 그 태그의 글만 남는다 | B 블로그 | `l35` · `l36` · `l38` · `l39` · `l40` · `l41` | `test_l35_blog_list` · `test_l36_blog_tags` · `test_l38_tag_page` · `test_l39_unknown_tag` · `test_l40_tags_root` · `test_l41_blog_page` |
| K3 | 빵: 빵마다 원산지와 종류가 보인다 | B 빵 | `l44` · `l45` · `l46` | `test_l44_bread_list` · `test_l45_bread_page_param` · `test_l46_bread_page` |
| K4 | 매장: 영업시간과 영업 상태 문구가 보인다 | B 지점 | `l49` · `l51` · `l52` | `test_l49_locations` · `test_l51_open_status` · `test_l52_hours` |
| K5 | 검색: 검색하면 맞는 글 · 빵 · 매장이 나온다 | B 검색 | `l11` · `l67` · `l69` | `test_l11_header_search` · `test_l67_search` · `test_l69_search_types` |
| K6 | 문의: 문의를 보내면 감사 화면이 뜬다 | B 기타 페이지 · 문의 폼 | `l61` · `l63` | `test_l61_form_and_csrf` · `test_l63_form_thanks` |
| K7 | 외부 연동 API: `/api/v2/pages/` 응답의 항목 이름과 값이 그대로다 | C `/api/v2/pages/` | `l75_pages_api` | `test_l75_pages_api` |
| K8 | 데이터: DB의 페이지와 이미지가 그대로다 | E 데이터 | `l92_data` | `test_l92_data` |

- 테스트는 모두 `tests/test_features.py`에 있고, 기대값 파일 이름은 `tests/expected/<테스트 이름에서 test_를 뺀 것>.json`이다. 위 표 밖의 테스트(체크리스트에만 있는 기능 — 경로 표시, 푸터 문구, 갤러리, `/api/v2/images/` · `/documents/`, `sitemap.xml`, Google 지도, 404 · 500 화면 등)도 같은 파일에 함께 있다. 이것을 유지 대상에 넣을지: 【미정】
- 테스트 수: 50개(체크리스트 56줄 중 6줄은 테스트가 없다 — 임베드 · oEmbed · 검색어 기록 · API namespace · 이미지 주소 · Elasticsearch).
- 기대값을 받은 방법(2026-12-10): 작업 트리의 앱 코드가 `legacy-start`와 같음을 `git diff legacy-start`로 확인한 뒤, 원본 가상환경 `.venv`로 테스트를 `EXPECTED_CAPTURE_DIR`(작업 트리 밖 임시 폴더)를 주어 돌려 받았다. 두 번 받아 50개 파일이 모두 같음을 확인하고, `tests/expected/`의 잠금(권한 deny · 훅)을 잠시 풀어 옮긴 뒤 다시 잠갔다.
- 테스트 DB의 데이터: 원본 서버와 같은 예제 데이터(`load_initial_data`). 지점 영업 상태는 시각을 2026-12-07(월) · 08(화) · 10(목) · 12(토) 10:00으로 고정한다. 테스트가 예제 데이터에 더한 것은 「추가한 데이터」 주석이 붙은 5곳뿐이다.

## 완료 기준

아래를 모두 채워야 「다 올렸다」고 본다. 근거는 명령 출력 그대로 붙인다. `manage.py` 명령은 `CLAUDE.md` 「실행 환경」의 목표 판 Python과 설정(`--settings=bakerydemo.settings.local`)으로 실행한다.

| 번호 | 완료 조건 | 확인 명령 | 통과로 보는 출력 |
|---|---|---|---|
| D1 | 목표 판이 깔려 있다 | `.\.venv312\Scripts\python.exe`로 `--version` · `-m django --version` · `-c "import wagtail; print(wagtail.__version__)"` | `3.12.x` · `6.x` · `8.1.x` |
| D2 | 유지할 기능 K1~K8의 테스트가 모두 통과한다 | `manage.py test` (`CLAUDE.md` 「실행 환경」) | 실패 0, 오류 0, **실행한 테스트 수가 「유지할 기능」 표의 테스트 수와 같다**. `Ran 0 tests … OK`는 완료가 아니다 |
| D3 | Django 점검에 문제가 없다 | `manage.py check` | `System check identified no issues` |
| D4 | 모델과 마이그레이션이 맞다 | `manage.py makemigrations --check --dry-run` | `No changes detected` |
| D5 | 기대값이 바뀌지 않았다 | `git diff --exit-code <비교 커밋> -- tests/expected` | 출력 없음. 비교 커밋: 【미정: `legacy-start`에는 기대값이 아직 없다】 |
| D6 | 원본 DB의 페이지 · 이미지가 그대로다 (K8) | 원본 `bakerydemodb`와 목표 판 `bakerydemodb312`의 `wagtailcore_page` · `wagtailimages_image` 행 수를 읽기 전용으로 센다 | 원본과 같은 수(사본을 만든 때 페이지 31 · 이미지 37). 페이지 내용까지 같은지 볼 방법: 【미정】 |
| D7 | 원본 환경이 바뀌지 않았다 | `bakerydemodb`의 SHA-256 · `.\.venv\Scripts\python.exe -m pip freeze` | DB 해시 `618eaf4d…9850`(사본을 만든 때). `pip freeze` 기준값: 【미정】 |

## 변경 범위

### 고칠 파일

| 파일 · 폴더 | 무엇 때문에 | 권한 (`CLAUDE.md` 「폴더」) |
|---|---|---|
| `requirements/` · `requirements.txt` | 목표 판으로 의존성을 올린다 | `requirements/`는 묻고 고친다 |
| `bakerydemo/` 아래 앱 코드(`.py` · 템플릿) | 바뀐 API에 맞춘다 | 규칙 없음 |
| `bakerydemo/*/migrations/` (새 파일) | 목표 판이 요구하는 마이그레이션 | 규칙 없음 |
| 배포 파일(`runtime.txt` · `Dockerfile` · `docker-compose.yml` · `Procfile` · `app.json` · `.travis.yml` · `.gitpod*` · `Vagrantfile` · `vagrant/`) | 함께 올릴지: 【미정】 | 규칙 없음 |

### 고치지 않을 파일

| 파일 · 폴더 | 이유 |
|---|---|
| `tests/expected/` | 2022년 원본의 출력이다(`CLAUDE.md` 「폴더」) |
| 원본 가상환경 `.venv` | 원본 출력과 비교할 기준 환경이다(셋업이 만든 것: `../setup/bootstrap.py:303`). 목표 판은 `.venv312`에 깐다 |
| 원본 DB `bakerydemodb` | K8의 기준 데이터다(셋업이 만든 것: `../setup/bootstrap.py:340-363`). 목표 판은 사본 `bakerydemodb312`을 쓴다 |
| 그림 `bakerydemo/media/` | 원본과 목표 판이 함께 쓴다. 나눌지: 【미정】 |
| `.claude/` · `CLAUDE.md` | 규칙과 권한이다. `.claude/`는 묻고 고친다 |
| 기존 마이그레이션 파일 · 초기 데이터(`bakerydemo/base/fixtures/`) | 고칠지: 【미정】 |
