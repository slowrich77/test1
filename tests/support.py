"""기능 중심 테스트의 공용 도구.

- 확인은 유저가 보는 것만 한다: 보이는 글(순서대로), 링크(글과 주소), 그림의 대체 글, 탭 제목.
  태그 구조 · class · 그림 파일 주소 같은 HTML 세부는 보지 않는다.
- 기대값은 2022년 원본(태그 legacy-start, 가상환경 .venv)이 실제로 낸 출력이다(tests/expected/*.json).
- 기대값을 다시 받을 때만 환경 변수 EXPECTED_CAPTURE_DIR에 폴더를 주고 돌린다. 테스트는 그 폴더에 쓰고,
  tests/expected/에는 쓰지 않는다(옮기는 것은 사람이 정한다).
"""
import io
import json
import os
import re
import shutil
import tempfile
from contextlib import redirect_stdout
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from unittest import mock

from django.core.management import call_command
from django.test import TestCase, override_settings

EXPECTED_DIR = Path(__file__).parent / "expected"
_HIDDEN = {"script", "style", "noscript", "template"}


def norm(text):
    return re.sub(r"\s+", " ", text).strip()


class _Visible(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.chunks, self.links, self.alts, self.scripts, self.styles, self._title = [], [], [], [], [], []
        self._hidden = 0
        self._in_title = False
        self._link = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "script" and a.get("src"):
            self.scripts.append(a["src"])
        if tag == "link" and a.get("rel") == "stylesheet":
            self.styles.append(a.get("href"))
        if tag in _HIDDEN:
            self._hidden += 1
        elif tag == "title":
            self._in_title = True
        elif tag == "a":
            self._link = [a.get("href"), []]
        elif tag == "img":
            self.alts.append(norm(a.get("alt") or ""))
        elif tag == "input" and a.get("type") in ("submit", "button") and a.get("value"):
            self.chunks.append(a["value"])

    def handle_endtag(self, tag):
        if tag in _HIDDEN:
            self._hidden -= 1
        elif tag == "title":
            self._in_title = False
        elif tag == "a" and self._link is not None:
            self.links.append([norm(" ".join(self._link[1])), self._link[0]])
            self._link = None

    def handle_data(self, data):
        if self._hidden:
            return
        if self._in_title:
            self._title.append(data)
            return
        self.chunks.append(data)
        if self._link is not None:
            self._link[1].append(data)


class Screen:
    """한 화면에서 유저가 보는 것."""

    def __init__(self, response):
        self.status = response.status_code
        html = response.content.decode("utf-8")
        p = _Visible()
        p.feed(html)
        self.title = norm(" ".join(p._title))
        self.text = norm(" ".join(p.chunks))
        self.links = p.links
        self.alts = p.alts
        self.scripts = p.scripts
        self.styles = p.styles

    def between(self, start, end=None):
        """보이는 글에서 start부터 end 앞까지(둘 다 보이는 글)."""
        i = self.text.index(start)
        j = self.text.index(end, i + len(start)) if end else len(self.text)
        return self.text[i:j].strip()

    def links_under(self, prefix):
        return [link for link in self.links if (link[1] or "").startswith(prefix)]


def check(testcase, name, actual):
    """actual이 원본 출력(tests/expected/<name>.json)과 같은지 본다."""
    actual = json.loads(json.dumps(actual, ensure_ascii=False))
    capture = os.environ.get("EXPECTED_CAPTURE_DIR")
    if capture:
        path = Path(capture) / f"{name}.json"
        path.write_text(json.dumps(actual, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        return
    expected = json.loads((EXPECTED_DIR / f"{name}.json").read_text(encoding="utf-8"))
    testcase.assertEqual(actual, expected, f"원본 출력과 다르다: tests/expected/{name}.json")


def frozen_now(moment):
    """지점 영업 상태가 읽는 「지금」을 moment로 고정한다(원본 코드: locations/models.py의 datetime.now())."""

    class _Fixed(datetime):
        @classmethod
        def now(cls, tz=None):
            return moment

    return mock.patch("bakerydemo.locations.models.datetime", _Fixed)


class SiteTestCase(TestCase):
    """원본 서버와 같은 예제 데이터(load_initial_data)를 넣은 테스트 DB. 그림은 임시 폴더에 둔다."""

    @classmethod
    def setUpClass(cls):
        cls._media = tempfile.mkdtemp(prefix="bakery-test-media-")
        cls._media_settings = override_settings(MEDIA_ROOT=cls._media)
        cls._media_settings.enable()
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls._media_settings.disable()
        shutil.rmtree(cls._media, ignore_errors=True)

    @classmethod
    def setUpTestData(cls):
        with redirect_stdout(io.StringIO()):
            call_command("load_initial_data")

    def screen(self, url, **kwargs):
        return Screen(self.client.get(url, **kwargs))
