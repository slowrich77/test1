"""기능 중심 테스트 — 지금 사이트가 하는 동작을 그대로 지킨다(「옳은 동작」이 아니라 「지금 동작」).

- 테스트 하나 = notes/feature-checklist.md의 한 줄. 이름의 lNN은 그 줄 번호다.
- 확인은 유저가 보는 글 · 순서 · 링크로 한다(tests/support.py). 기대값은 2022년 원본의 출력이다.
- 「원본 버그」 주석이 붙은 곳은 원본의 버그나 이상한 동작을 알고도 그대로 지키는 곳이다.
- 「추가한 데이터」 주석이 붙은 곳은 예제 데이터에 없는 경우를 보려고 그 테스트에서만 데이터를 더한다.
"""
import re
from datetime import datetime, timezone
from urllib.parse import parse_qs, urlparse

from django.contrib.staticfiles import finders
from django.core import mail
from django.core.files.base import ContentFile
from django.test import Client, RequestFactory
from django.views.defaults import server_error

from .support import Screen, SiteTestCase, check, frozen_now

MENU = 8  # 머리글의 링크: 로고, ☰, 메뉴 6개
FOOTER = 3  # 바닥글의 링크: GitHub, Twitter, Wagtail
MON, TUE, THU, SAT = (datetime(2026, 12, d, 10, 0) for d in (7, 8, 10, 12))  # 지점 영업 상태용 고정 시각
CONTACT = {"subject": "Hello", "your_name": "Kim", "your_email": "kim@example.com",
           "purpose": "Question", "body": "Do you bake rye?"}


def content(s):
    """머리글 메뉴(마지막 항목 About) 뒤부터 바닥글(Copyright) 앞까지 보이는 글."""
    start = s.text.index(" About ") + len(" About ")
    end = s.text.rfind(" Copyright ")
    return s.text[start:end].strip() if end > start else s.text[start:].strip()


def body_links(s):
    return s.links[MENU:-FOOTER]


class CommonTests(SiteTestCase):
    # 줄 9 상단 메뉴. 원본은 메뉴 페이지에 하위 메뉴가 없어 드롭다운이 비어 있다. 활성 표시는 class라 보지 않는다
    def test_l09_top_menu(self):
        check(self, "l09_top_menu", {u: self.screen(u).links[:MENU] for u in ["/", "/breads/", "/blog/wild-yeast/"]})

    # 줄 10 좁은 화면 메뉴. 펼치는 동작은 브라우저가 필요해서, 단추 이름과 그 동작을 맡은 JS를 부르는지만 본다
    def test_l10_mobile_menu(self):
        s = self.screen("/")
        check(self, "l10_mobile_menu", {"toggle_label": "Toggle navigation" in s.text, "scripts": s.scripts})

    # 줄 11 헤더 검색창: /search?q= 로 보내면 /search/ 로 옮겨져 결과가 나온다
    def test_l11_header_search(self):
        r = self.client.get("/search?q=bread")
        s = Screen(self.client.get(r["Location"]))
        check(self, "l11_header_search", {"status": r.status_code, "location": r["Location"], "result": content(s)})

    # 줄 12 경로 표시
    def test_l12_breadcrumbs(self):
        out = {}
        for url, title in [("/breads/anadama-bread/", "Anadama"), ("/blog/wild-yeast/", "Tracking Wild Yeast"),
                           ("/locations/new-york/", "Hof")]:
            s = self.screen(url)
            out[url] = {"text": content(s).split(" " + title)[0], "links": body_links(s)[:2]}
        check(self, "l12_breadcrumbs", out)

    # 줄 13 바닥글 문구
    def test_l13_footer(self):
        s = self.screen("/breads/")
        check(self, "l13_footer", {"text": s.between("Copyright"), "links": s.links[-FOOTER:]})

    # 줄 14 안내 메시지는 한 번만 나온다
    def test_l14_message_once(self):
        first = Screen(self.client.get("/blog/tags/nope/", follow=True))
        again = self.screen("/blog/")
        check(self, "l14_message_once", {"first": content(first).split(" Home ")[0],
                                         "again_has_message": "There are no blog posts" in again.text})

    # 줄 15 페이지 제목
    # 원본 버그: 태그 화면(/blog/tags/yeast/)은 탭 제목에 페이지 이름이 없다
    def test_l15_titles(self):
        urls = ["/", "/breads/", "/blog/", "/blog/tags/yeast/", "/about/", "/locations/new-york/"]
        check(self, "l15_titles", {u: self.screen(u).title for u in urls})

    # 줄 16 정적 파일(CSS · 웹폰트 · Font Awesome · JS). favicon은 DEBUG에서만 나와서 보지 않는다
    def test_l16_static(self):
        s = self.screen("/")
        check(self, "l16_static", [[u, finders.find(u.split("/static/", 1)[1]) is not None] for u in s.styles + s.scripts])

    # 줄 17 없는 주소의 404 화면
    def test_l17_not_found(self):
        r = self.client.get("/no-such-page/")
        check(self, "l17_not_found", {"status": r.status_code, "text": content(Screen(r))})

    # 줄 18 서버 오류의 500 화면(Django가 오류 때 부르는 처리기로 그린다)
    def test_l18_server_error(self):
        s = Screen(server_error(RequestFactory().get("/")))
        check(self, "l18_server_error", {"status": s.status, "title": s.title, "text": s.text})

    # 줄 19 관리자에서 등록한 리다이렉트
    # 추가한 데이터: 옛 주소 /old-breads → /breads/ 리다이렉트 1건
    def test_l19_redirect(self):
        from wagtail.contrib.redirects.models import Redirect
        Redirect.objects.create(old_path=Redirect.normalise_path("/old-breads/"), redirect_link="/breads/")
        r = self.client.get("/old-breads/")
        check(self, "l19_redirect", {"status": r.status_code, "location": r["Location"]})


class HomeTests(SiteTestCase):
    # 줄 24 히어로: 문구와 버튼, 버튼을 누르면 가는 화면. 배경 그림은 CSS라 보지 않는다
    def test_l24_hero(self):
        s = self.screen("/")
        button = [link for link in s.links if link[0] == "Learn more about Wagtail"]
        target = self.screen(button[0][1])
        check(self, "l24_hero", {"text": s.between("Welcome to the Wagtail Bakery!", "Our most excellent bread"),
                                 "button": button, "target_title": target.title})

    # 줄 25 프로모
    def test_l25_promo(self):
        s = self.screen("/")
        check(self, "l25_promo", s.between("Our most excellent bread", " Breads Anadama"))

    # 줄 26 홈 본문 블록
    def test_l26_home_body(self):
        s = self.screen("/")
        check(self, "l26_home_body", {"text": s.between("Bread is a staple food", " Locations Hof"),
                                      "links": s.links_under("https://en.wikipedia.org/")})

    # 줄 27 추천 섹션 1 · 2 · 3(빵 4개 · 지점 3개 · 블로그 6개)
    def test_l27_featured(self):
        s = self.screen("/")
        links = [link for link in body_links(s) if re.match(r"^/(breads|locations|blog)/[\w-]+/$", link[1] or "")]
        check(self, "l27_featured", {"links": links, "sections": s.between(" Locations Hof", " Copyright")})


class BlockTests(SiteTestCase):
    # 줄 30 제목 블록. 예제 데이터에는 h3만 있고, 크기는 태그라서 글과 순서만 본다
    def test_l30_heading_block(self):
        with frozen_now(MON):
            s = self.screen("/locations/london/")
        check(self, "l30_heading_block", content(s))

    # 줄 31 문단 · 이미지(캡션 · 출처) · 인용문
    def test_l31_blocks(self):
        s = self.screen("/blog/sliced-bread/")
        check(self, "l31_blocks", {"text": content(s), "image_alts": s.alts})


class BlogTests(SiteTestCase):
    # 줄 35 블로그 목록: 발행일 최신순, 카드의 제목 · 소개 · 날짜 · 작성자
    def test_l35_blog_list(self):
        s = self.screen("/blog/")
        cards = [link for link in s.links if re.match(r"^/blog/[\w-]+/$", link[1] or "")]
        check(self, "l35_blog_list", {"cards": cards, "image_alts": s.alts})

    # 줄 36 목록의 태그
    # 원본 버그: 태그 링크 주소 끝에 / 가 없다(눌렀을 때의 동작은 줄 41이 본다)
    def test_l36_blog_tags(self):
        check(self, "l36_blog_tags", self.screen("/blog/").links_under("/blog/tags/"))

    # 줄 38 태그 화면에는 그 태그의 글만 나온다
    # 원본 버그: 목록과 달리 발행일 순이 아니다
    def test_l38_tag_page(self):
        s = self.screen("/blog/tags/yeast/")
        cards = [link for link in s.links if re.match(r"^/blog/[\w-]+/$", link[1] or "")]
        check(self, "l38_tag_page", {"text": content(s), "cards": cards})

    # 줄 39 없는 태그는 메시지와 함께 목록으로 돌아간다
    def test_l39_unknown_tag(self):
        r = self.client.get("/blog/tags/nope/", follow=True)
        check(self, "l39_unknown_tag", {"redirects": r.redirect_chain, "message": content(Screen(r)).split(" Home ")[0]})

    # 줄 40 /tags/ 만 열면 목록으로 돌아간다
    def test_l40_tags_root(self):
        r = self.client.get("/blog/tags/")
        check(self, "l40_tags_root", {"status": r.status_code, "location": r["Location"]})

    # 줄 41 블로그 글, 태그를 누르면 태그 화면으로 간다(주소 끝 / 가 없어 한 번 301로 옮겨진다)
    def test_l41_blog_page(self):
        s = self.screen("/blog/wild-yeast/")
        tag = s.links_under("/blog/tags/")[0]
        r = self.client.get(tag[1], follow=True)
        check(self, "l41_blog_page", {"text": content(s), "image_alts": s.alts, "tags": s.links_under("/blog/tags/"),
                                      "tag_click": {"redirects": r.redirect_chain,
                                                    "shown": content(Screen(r)).split(" Tracking")[0]}})


class BreadTests(SiteTestCase):
    def add_two_breads(self):
        """추가한 데이터: 빵 2개(옛 게시일). 예제 데이터는 11개라 한 쪽(12개)을 넘지 않는다."""
        from wagtail.images import get_image_model
        from bakerydemo.breads.models import BreadPage, BreadsIndexPage
        index = BreadsIndexPage.objects.get()
        image = get_image_model().objects.order_by("id").first()
        for n in (1, 2):
            index.add_child(instance=BreadPage(title=f"Test bread {n}", slug=f"test-bread-{n}", image=image,
                                               first_published_at=datetime(2001, 1, n, tzinfo=timezone.utc)))

    def cards(self, url):
        s = self.screen(url)
        return {"cards": [link for link in s.links if re.match(r"^/breads/[\w-]+/$", link[1] or "")],
                "pager": s.between("previous", " Copyright"),
                "pager_links": [link for link in body_links(s) if link[0] in ("previous", "next") or link[0].isdigit()]}

    # 줄 44 빵 목록: 최초 게시일 최신순, 12개씩
    # 원본 버그: 한 쪽뿐이어도 previous · next가 주소 없이 나온다
    # 원본 버그: 쪽 번호 링크 주소가 ?page=&page=2 처럼 page를 두 번 붙인다
    def test_l44_bread_list(self):
        only_example = self.cards("/breads/")
        self.add_two_breads()
        check(self, "l44_bread_list", {"example_data": only_example, "page1": self.cards("/breads/"),
                                       "page2": self.cards("/breads/?page=2")})

    # 줄 45 ?page= 가 숫자가 아니면 첫 쪽, 범위를 넘으면 마지막 쪽
    def test_l45_bread_page_param(self):
        self.add_two_breads()
        check(self, "l45_bread_page_param", {"abc": self.cards("/breads/?page=abc"),
                                             "99": self.cards("/breads/?page=99")})

    # 줄 46 빵 상세: 소개 · 본문 · 원산지 · 종류 · 재료
    # 추가한 데이터: Anadama에 재료 Flour · Yeast(예제 데이터에는 재료가 붙은 빵이 없다)
    def test_l46_bread_page(self):
        from bakerydemo.breads.models import BreadIngredient, BreadPage
        before = content(self.screen("/breads/anadama-bread/"))
        page = BreadPage.objects.get(slug="anadama-bread")
        page.ingredients.set(BreadIngredient.objects.filter(name__in=["Flour", "Yeast"]))
        page.save()
        after = content(self.screen("/breads/anadama-bread/"))
        check(self, "l46_bread_page", {"example_data": before, "with_ingredients": after})


class LocationTests(SiteTestCase):
    def hof(self, moment=MON):
        with frozen_now(moment):
            return self.screen("/locations/new-york/")

    # 줄 49 지점 목록: 이름순, 주소, 지도 링크
    # 원본 버그: 일부 지도 링크 좌표에 공백이 섞여 있다(데이터 그대로)
    def test_l49_locations(self):
        s = self.screen("/locations/")
        check(self, "l49_locations", {"text": content(s), "links": body_links(s)})

    # 줄 51 영업 상태: 월 · 화 · 목 · 토 10:00로 시각을 고정한다
    # 원본 버그: 요일 비교가 TUE · THU와 데이터의 TUES · THUR로 어긋나 화 · 목에는 영업시간 안이어도 닫혔다고 나온다
    def test_l51_open_status(self):
        out = {}
        for name, moment in [("mon", MON), ("tue", TUE), ("thu", THU), ("sat", SAT)]:
            for url, title in [("/locations/new-york/", "Hof"), ("/locations/reykjavik/", "Reykjavik")]:
                with frozen_now(moment):
                    s = self.screen(url)
                out[f"{name} {title}"] = content(s).split(f"{title} {title} ", 1)[1].split(" currently ")[1].split(" ")[0]
        check(self, "l51_open_status", out)

    # 줄 52 요일별 영업시간, 휴무
    def test_l52_hours(self):
        check(self, "l52_hours", self.hof().between("Opening hours", " Address"))

    # 줄 53 주소. 줄바꿈은 태그라서 글만 본다
    def test_l53_address(self):
        check(self, "l53_address", self.hof().between("Address", " Chocolate bar"))

    # 줄 54 지점 본문
    def test_l54_location_body(self):
        check(self, "l54_location_body", self.hof().between("Chocolate bar", " Copyright"))

    # 줄 55 지도: 지점 화면이 Google 지도 스크립트를 부른다(마커는 그 스크립트가 그린다)
    def test_l55_map(self):
        check(self, "l55_map", [u.split("?")[0] for u in self.hof().scripts if "google" in u])


class OtherPageTests(SiteTestCase):
    # 줄 58 일반 페이지
    def test_l58_standard_page(self):
        s = self.screen("/about/")
        check(self, "l58_standard_page", {"text": content(s), "links": body_links(s), "image_alts": s.alts})

    # 줄 59 갤러리: 선택한 이미지 모음의 그림
    # 원본 버그: 그림의 대체 글(alt)이 모두 비어 있다
    def test_l59_gallery(self):
        s = self.screen("/gallery/")
        check(self, "l59_gallery", {"text": content(s), "image_alts": s.alts})

    # 줄 61 관리자가 정한 필드로 폼이 그려지고, CSRF 토큰 없이 보내면 막힌다
    def test_l61_form_and_csrf(self):
        s = self.screen("/contact-us/")
        r = Client(enforce_csrf_checks=True).post("/contact-us/", CONTACT)
        check(self, "l61_form_and_csrf", {"form": content(s), "post_without_token": r.status_code})

    # 줄 62 잘못 입력하면 오류가 보인다
    # 원본 버그: 화면에는 Subject 필드의 오류만 나온다(다른 필드의 오류 · 이메일 형식 오류는 보이지 않는다)
    def test_l62_form_errors(self):
        r = self.client.post("/contact-us/", {"your_email": "not-an-email"})
        check(self, "l62_form_errors", {"status": r.status_code, "text": content(Screen(r))})

    # 줄 63 제출하면 감사 화면
    def test_l63_form_thanks(self):
        r = self.client.post("/contact-us/", CONTACT)
        check(self, "l63_form_thanks", {"status": r.status_code, "text": content(Screen(r))})

    # 줄 64 제출하면 지정한 주소로 알림이 간다. 제출 내용 저장은 화면에 보이지 않아 보지 않는다
    def test_l64_form_notify(self):
        self.client.post("/contact-us/", CONTACT)
        check(self, "l64_form_notify", [[m.to, m.subject] for m in mail.outbox])


class SearchTests(SiteTestCase):
    # 줄 67 검색: 블로그 · 빵 · 지점에서 찾는다
    def test_l67_search(self):
        check(self, "l67_search", {q: content(self.screen(f"/search/?q={q}")) for q in ["bread", "Iceland", "yeast"]})

    # 줄 68 쪽 나누기와 ?page= 예외. 결과가 10개를 넘는 예제 검색어가 없어 10개 경계는 보지 못한다
    def test_l68_search_pages(self):
        check(self, "l68_search_pages", {p: content(self.screen(f"/search/?q=bread&page={p}")) for p in ["2", "abc"]})

    # 줄 69 결과마다 유형 표시와 링크
    def test_l69_search_types(self):
        check(self, "l69_search_types", {q: body_links(self.screen(f"/search/?q={q}")) for q in ["bread", "Iceland"]})

    # 줄 70 결과가 없을 때와 검색어가 없을 때의 문구
    def test_l70_search_empty(self):
        check(self, "l70_search_empty", {"no_result": content(self.screen("/search/?q=zzzz")),
                                         "no_query": content(self.screen("/search/"))})


class ApiTests(SiteTestCase):
    def json(self, url):
        r = self.client.get(url)
        return {"status": r.status_code, "json": r.json()}

    # 줄 75 pages API: 목록 · 상세 · 필터 · fields · 쪽 나누기
    def test_l75_pages_api(self):
        urls = ["/api/v2/pages/", "/api/v2/pages/62/", "/api/v2/pages/?type=blog.BlogPage", "/api/v2/pages/?child_of=61",
                "/api/v2/pages/?search=bread", "/api/v2/pages/?type=blog.BlogPage&fields=*",
                "/api/v2/pages/?limit=2&offset=1"]
        check(self, "l75_pages_api", {u: self.json(u) for u in urls})

    # 줄 76 images API
    def test_l76_images_api(self):
        check(self, "l76_images_api", {u: self.json(u) for u in ["/api/v2/images/", "/api/v2/images/9/"]})

    # 줄 77 documents API(예제 데이터에는 문서가 없다)
    def test_l77_documents_api(self):
        check(self, "l77_documents_api", {u: self.json(u) for u in ["/api/v2/documents/", "/api/v2/documents/1/"]})

    # 줄 79 sitemap: 공개 페이지의 주소와 최종 수정일
    def test_l79_sitemap(self):
        r = self.client.get("/sitemap.xml")
        urls = re.findall(r"<loc>(.*?)</loc>\s*<lastmod>(.*?)</lastmod>", r.content.decode())
        check(self, "l79_sitemap", {"status": r.status_code, "urls": urls})

    # 줄 80 문서 내려받기
    # 추가한 데이터: 문서 1개(menu.txt)
    def test_l80_document_download(self):
        from wagtail.documents import get_document_model
        doc = get_document_model().objects.create(title="Menu", file=ContentFile(b"rye and spelt", name="menu.txt"))
        r = self.client.get(doc.url)
        check(self, "l80_document_download", {"status": r.status_code, "body": b"".join(r).decode()})

    # 줄 92 데이터: 페이지와 이미지가 그대로다
    def test_l92_data(self):
        out = {}
        for kind in ("pages", "images"):
            first = self.client.get(f"/api/v2/{kind}/?limit=20").json()
            rest = self.client.get(f"/api/v2/{kind}/?limit=20&offset=20").json()
            out[kind] = [first["meta"]["total_count"], [x["title"] for x in first["items"] + rest["items"]]]
        check(self, "l92_data", out)


class ExternalTests(SiteTestCase):
    # 줄 85 Google Maps: 설정의 키와 callback을 지도 스크립트 주소로 넘긴다
    def test_l85_google_maps(self):
        with frozen_now(MON):
            s = self.screen("/locations/new-york/")
        src = [u for u in s.scripts if "maps.googleapis.com" in u][0]
        query = parse_qs(urlparse(src).query)
        check(self, "l85_google_maps", {"host": urlparse(src).netloc, "key": query["key"], "callback": query["callback"]})

    # 줄 87 메일 발송: 문의를 보내면 메일이 한 통 나간다
    def test_l87_mail(self):
        self.client.post("/contact-us/", CONTACT)
        check(self, "l87_mail", [{"from": m.from_email, "to": m.to, "subject": m.subject, "body": m.body}
                                 for m in mail.outbox])
