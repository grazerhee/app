"""문제 1 상품 목록 — 회귀 테스트(지킬 기능). 고치기 전후 모두 통과해야 한다.

맞다고 보는 값은 업무 규칙(docs/rules-1.md R1~R7)으로 계산한 값이다. 화면에 보이는 글자로 확인한다.
"""

import re

from django.test import TestCase

from catalog.models import Review, Stock
from catalog.tests.factories import make_category, make_product, make_store
from catalog.tests.pages import by_name, names, read_rows

RATING_HEAD = re.compile(r"<h2>리뷰\s*<span[^>]*>(.*?)</span>", re.S)


class ProductListFeatureTest(TestCase):
    def rows(self, url="/products/"):
        return read_rows(self.client.get(url).content)

    # 판매 중인 상품만 목록에 보인다
    def test_r1_inactive_products_hidden(self):
        cake = make_category("케이크", "cake", display_order=1)
        for name in ["녹차 롤", "딸기 케이크", "호두 롤"]:
            make_product(name, cake)
        make_product("단종 케이크", cake, is_active=False)

        for url in ["/products/", "/products/?category=cake"]:
            with self.subTest(url=url):
                shown = names(self.rows(url))
                self.assertEqual(
                    sorted(shown), ["녹차 롤", "딸기 케이크", "호두 롤"],
                    f"{url} : 판매 중 3개 + 판매 중지 1개 → 3줄이어야 하는데 {len(shown)}줄 {shown}",
                )
        html = self.client.get("/products/").content.decode("utf-8")
        self.assertIn("케이크 (3)", html, "종류 필터 : 케이크의 판매 중 상품 수는 3개여야 한다")

    # 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다
    def test_r2_order_by_category_then_name(self):
        bread = make_category("식빵", "bread", display_order=2)  # 먼저 만들어 id순과 표시 순서를 다르게 한다
        cake = make_category("케이크", "cake", display_order=1)
        make_product("우유 식빵", bread)
        make_product("호두 롤", cake)
        make_product("녹차 롤", cake)

        shown = names(self.rows())
        self.assertEqual(shown, ["녹차 롤", "호두 롤", "우유 식빵"], f"나열 순서 : {shown}")

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_ingredients_sorted_and_trimmed(self):
        cake = make_category("케이크", "cake")
        # 3개 상품을 먼저 만들어 재료 id순(설탕, 버터, 밀가루)이 가나다순과 다르게 한다
        make_product("재료 3개", cake, ingredients=["설탕", "버터", "밀가루"])
        make_product("재료 4개", cake, ingredients=["호두", "버터", "밀가루", "설탕"])
        make_product("재료 5개", cake, ingredients=["호두", "버터", "밀가루", "설탕", "달걀"])

        rows = by_name(self.rows())
        expected = {
            "재료 3개": "밀가루, 버터, 설탕",
            "재료 4개": "밀가루, 버터, 설탕 외 1개",
            "재료 5개": "달걀, 밀가루, 버터 외 2개",
        }
        for name, value in expected.items():
            with self.subTest(name=name):
                self.assertEqual(rows[name]["ingredients"], value, f"{name} : 주요 재료 칸")

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_open_store_stock_only(self):
        cake = make_category("케이크", "cake")
        main, gangnam = make_store("본점"), make_store("강남점")
        suwon = make_store("수원점", is_open=False)
        # 리뷰를 2개 넣어 재고와 리뷰를 한 번에 JOIN하면 합계가 부풀려지는 실수도 드러나게 한다
        make_product("세 매장", cake, stocks=[(main, 3), (gangnam, 4), (suwon, 10)], reviews=[4, 5])
        make_product("영업 1개", cake, stocks=[(main, 1), (suwon, 5)])
        make_product("영업 0개", cake, stocks=[(main, 0), (suwon, 5)])
        make_product("휴업 매장에만", cake, stocks=[(suwon, 5)])

        rows = by_name(self.rows())
        expected = {"세 매장": "7개", "영업 1개": "1개", "영업 0개": "품절", "휴업 매장에만": "품절"}
        for name, value in expected.items():
            with self.subTest(name=name):
                self.assertEqual(rows[name]["stock"], value, f"{name} : 재고 칸")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_rating_excludes_hidden(self):
        cake = make_category("케이크", "cake")
        make_product("숨김 섞임", cake, reviews=[4, 4, 5, 4, (1, True)])
        make_product("리뷰 1개", cake, reviews=[5])
        make_product("리뷰 0개", cake)
        make_product("숨김만", cake, reviews=[(3, True)])

        rows = by_name(self.rows())
        expected = {"숨김 섞임": "4.3 (4)", "리뷰 1개": "5.0 (1)", "리뷰 0개": "리뷰 없음", "숨김만": "리뷰 없음"}
        for name, value in expected.items():
            with self.subTest(name=name):
                self.assertEqual(rows[name]["rating"], value, f"{name} : 별점 칸")

    # 상품명을 누르면 그 상품의 상세 화면으로 간다
    def test_r6_name_links_to_detail(self):
        cake = make_category("케이크", "cake")
        make_product("호두 롤", cake, slug="cake-001")
        make_product("녹차 롤", cake, slug="cake-002")

        rows = by_name(self.rows())
        self.assertEqual(rows["호두 롤"]["href"], "/products/cake-001/", "호두 롤 : 상품명 링크")
        self.assertEqual(rows["녹차 롤"]["href"], "/products/cake-002/", "녹차 롤 : 상품명 링크")
        detail = self.client.get(rows["호두 롤"]["href"])
        self.assertEqual(detail.status_code, 200, "호두 롤 : 상세 화면 응답")
        self.assertContains(detail, '<h1 id="product-name">호두 롤</h1>')

    # 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_changes_show_on_next_request(self):
        cake = make_category("케이크", "cake")
        main, gangnam = make_store("본점"), make_store("강남점")
        product = make_product("호두 롤", cake, stocks=[(main, 3), (gangnam, 4)], reviews=[4])

        before = by_name(self.rows())["호두 롤"]
        self.assertEqual((before["stock"], before["rating"]), ("7개", "4.0 (1)"), "바꾸기 전 : 재고 · 별점 칸")

        Stock.objects.filter(store=main, product=product).update(quantity=8)
        Review.objects.create(product=product, rating=5)
        after = by_name(self.rows())["호두 롤"]
        self.assertEqual(after["stock"], "12개", "본점 재고 3 → 8개로 바꾼 뒤 : 재고 칸")
        self.assertEqual(after["rating"], "4.5 (2)", "별점 5 리뷰를 더한 뒤 : 별점 칸")

    # 상품 상세의 별점도 목록과 같게 보인다
    def test_r8_detail_rating_matches_list(self):
        cake = make_category("케이크", "cake")
        mixed = make_product("숨김 섞임", cake, reviews=[4, 4, 5, 4, (1, True)])
        empty = make_product("리뷰 0개", cake)

        rows = by_name(self.rows())
        for product, value in [(mixed, "4.3 (4)"), (empty, "리뷰 없음")]:
            with self.subTest(name=product.name):
                html = self.client.get(f"/products/{product.slug}/").content.decode("utf-8")
                found = RATING_HEAD.search(html)
                head = " ".join(found.group(1).split()) if found else None
                self.assertEqual(head, value, f"{product.name} : 상세 리뷰 머리의 별점")
                self.assertEqual(rows[product.name]["rating"], value, f"{product.name} : 목록 별점 칸")

    # 상품 목록의 종류 칸에 그 상품의 종류 이름이 보인다
    def test_r9_category_name_shown(self):
        cake = make_category("케이크", "cake", display_order=1)
        bread = make_category("식빵", "bread", display_order=2)
        make_product("호두 롤", cake)
        make_product("우유 식빵", bread)

        rows = by_name(self.rows())
        self.assertEqual(rows["호두 롤"]["category"], "케이크", "호두 롤 : 종류 칸")
        self.assertEqual(rows["우유 식빵"]["category"], "식빵", "우유 식빵 : 종류 칸")
