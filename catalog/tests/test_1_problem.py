"""문제 1 상품 목록 — 재현 테스트. 고치기 전에는 실패가 정상이고, 고친 뒤 통과해야 한다."""

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from catalog.tests.factories import make_category, make_products, make_store

MAX_QUERIES = 8


class ProductListProblemTest(TestCase):
    def count_queries(self):
        with CaptureQueriesContext(connection) as captured:
            self.client.get("/products/")
        return len(captured.captured_queries)

    # 목록을 여는 쿼리 수가 상품 수와 무관하다
    def test_g1_query_count_independent_of_rows(self):
        category = make_category("대량", "bulk", display_order=1)
        stores = [make_store(), make_store(), make_store(is_open=False)]
        make_products(5, category, stores)
        small = self.count_queries()
        make_products(20, category, stores)
        large = self.count_queries()

        message = f"상품 5개 → 쿼리 {small}개, 상품 25개 → 쿼리 {large}개({large - small}개 증가)"
        self.assertEqual(large, small, f"쿼리 수가 상품 수에 따라 늘어난다 : {message}")
        self.assertLessEqual(large, MAX_QUERIES, f"쿼리가 {MAX_QUERIES}개를 넘는다 : {message}")
