# 문제 1 원인 분석 — 상품 목록이 점점 느려진다

코드는 고치지 않았다. 근거는 읽은 코드(파일:줄)와 측정(`harness/results/1/measure-before.json`)이다.

## 원인

상품 한 줄마다 DB 쿼리를 따로 보낸다(N+1). 목록 뷰가 상품만 가져오고(`catalog/views.py:29`), 템플릿이 줄마다 모델 속성을 불러 그때마다 쿼리가 나간다.

| 줄마다 나가는 쿼리 | 어디서 | 근거 |
|---|---|---|
| 종류 이름 1 | `product.category.name` — `select_related` 없음 | `templates/catalog/product_list.html:20`, `catalog/views.py:29` |
| 재료 1 | `ingredient_names` → `self.ingredients.order_by("name")` | `catalog/models.py:54`, `product_list.html:23` |
| 재고 1 | `stock_total` → `self.stocks.filter(...).aggregate(...)` | `catalog/models.py:62`, `product_list.html:24` |
| 별점 2 | `rating_summary` → `self.reviews.filter(...).aggregate(...)`. 템플릿이 줄마다 두 번 부른다 | `catalog/models.py:68`, `product_list.html:27` (한 줄에 2번) |

합계는 줄마다 1 + 1 + 1 + 2 = 5개다. 측정과 맞는다: 쿼리 ÷ 상품 = 5.15 · 5.03 · 5.00. 나머지 고정 2~3개는 상품 목록 · 종류 개수(`category_nav`, `views.py:9`) 쿼리와 세션 조회로 **추측**이다(쿼리 목록은 열어 보지 않았다).
`.filter()` · `.order_by()`를 붙인 관계 조회는 `prefetch_related`로 가져와도 미리 가져온 값을 쓰지 못하고 다시 쿼리한다. 그래서 `prefetch_related`만 뷰에 붙이는 것으로는 안 낫는다.

## 추천 방법

1. `catalog/views.py` `product_list`: `select_related("category")` + `prefetch_related`로 재료 · 재고(매장 포함) · 리뷰를 한 번에 가져온다.
2. `catalog/models.py` 세 속성: `.filter()` · `.order_by()` 대신 `.all()`로 받은 값을 파이썬에서 거르고 센다(영업 중 매장만 합, 숨김 리뷰 제외, 재료는 이름순 정렬). 미리 가져오지 않은 곳(상세 화면)에서도 똑같이 동작한다.

예상 쿼리: 상품 1 + 재료 1 + 재고 1 + 리뷰 1 + 종류 개수 1 + 세션 ≈ 6개로, 상품 수와 무관하다(G1: 8개 이하).

대안과 버린 이유:
- 뷰에서 `annotate`(Sum · Count) — 상품 목록은 빨라지지만 R4 · R5 계산식이 모델과 뷰 두 곳에 갈라지고, 재료 3개 줄임(R3)은 어차피 따로 가져와야 한다.
- 결과 캐시 · 페이지 나누기 — 제약 1 · 2 위반(쓰지 않는다).

## 바꿀 파일의 근거 — 쓰는 곳 검색 결과

| 검색어 | 찾은 곳 | 뜻 |
|---|---|---|
| `product_list` · `Product.objects` | 뷰 정의 `catalog/views.py:27` · 상품 쿼리 `:29`, 이 뷰를 잇는 곳 `catalog/urls.py:9`(링크 `base.html:54` · `home.html:11` · `product_detail.html:5` 등은 주소만 쓴다) | 목록 상품을 가져오는 곳은 `views.py:29` 하나다 → 미리 가져오기는 여기에 붙인다 |
| 그 밖의 `Product.objects` | `catalog/views.py:18`(개수), `shop_views.py:15` · `62` · `82`(상세 · 장바구니 · 주문), `reservations/views.py:21` · `32` | 이 속성들을 쓰지 않는다 → 바꾸지 않는다 |
| `ingredient_names` | 정의 `models.py:52`, 쓰는 곳 `product_list.html:23` | 목록 화면만 쓴다 |
| `stock_total` | 정의 `models.py:60`, 쓰는 곳 `product_list.html:24` | 목록 화면만 쓴다 |
| `rating_summary` | 정의 `models.py:66`, 쓰는 곳 `product_list.html:27`(2번) · `product_detail.html:21` | 목록과 상세가 같이 쓴다 → 상세도 영향권 |
| 속성 안의 쿼리 | `models.py:54` `.order_by` · `:62` `.filter().aggregate` · `:68` `.filter().aggregate` | `.filter()` · `.order_by()` · `aggregate`는 미리 가져온 값을 안 쓰고 새로 쿼리한다 → 속성 안도 고쳐야 한다 |

이 검색으로 정한 것:
- 바꿀 파일 = `catalog/views.py`(상품을 가져오는 한 곳) + `catalog/models.py`(쿼리를 보내는 속성 세 곳). 둘 중 하나만 고치면 쿼리 수가 그대로다.
- 템플릿은 속성 이름을 그대로 쓰므로 바꾸지 않는다. 같은 속성을 쓰는 곳은 목록 · 상세 템플릿뿐이어서 영향권도 그 두 화면이다.
- 다른 방법(뷰에서 `annotate`)이면 `models.py` 대신 `templates/catalog/product_list.html`이 바뀌고 계산식이 모델과 뷰 두 곳으로 갈라진다.

## 규칙 · 제약 점검

- R1 · R2: 뷰의 `filter` · `order_by`를 그대로 둔다.
- R3: 이름 가나다순은 파이썬 `sorted`로 한다. DB 정렬과 한글 순서가 같은지는 **추측**이다(둘 다 유니코드 값 기준). 3단계 테스트로 확인한다.
- R4: 영업 중인 매장만 더한다. `store.is_open` 거르기를 파이썬으로 옮길 때 빠뜨리기 쉽다.
- R5: 숨김 리뷰 제외 · `ROUND_HALF_UP` 반올림을 그대로 둔다(파이썬 `round` 쓰지 않는다).
- R7: 요청마다 새로 가져오므로 바로 보인다. 요청 사이에 저장해 두지 않는다(제약 2).
- 제약 1: 페이지를 나누지 않는다.

## 바꿀 파일 · 건드리지 않을 파일

- 바꿀 파일: `catalog/views.py` · `catalog/models.py`
- 건드리지 않을 파일: `templates/catalog/product_list.html`(속성 이름이 그대로라 바꿀 필요 없다) · `catalog/shop_views.py` · `catalog/seeding.py` · `bakery/diagnostics.py` · `catalog/tests/` 제공 도구 · 문제 2 · 3의 파일 · 회원가 칸(`catalog/templatetags/member.py`, `context_processors.py`)

## 고친 코드가 닿는 화면

- 상품 목록 `/products/`와 종류별 목록 `/products/?category=<slug>`
- 상품 상세 `/products/<slug>/` — `rating_summary`를 쓴다(`templates/catalog/product_detail.html:21`). 속성 안을 바꾸므로 닿는다.
- 홈 · 장바구니 · 주문 화면은 이 코드를 쓰지 않는다(홈은 `category_nav`만 쓰고 바꾸지 않는다).

## 알림

- 상품 상세의 별점(`rating_summary`)은 지킬 기능 체크리스트 `notes/keep-1.md`에 없다. 이번 수정에 영향을 받으므로 테스트로 지켜야 한다 — ★ 줄로 더하는 것을 추천한다.
