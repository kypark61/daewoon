# CLAUDE.md — 대운박사 2027 사주 웹앱 (`kypark61/daewoon`)

이 저장소는 **대운박사**(운영: **대운컴퍼니**, 대표 박경철, 사업자등록번호 **610-51-01171**)의
**2027 정미년 무료 사주 웹앱**과 **15P 유료 리포트 PDF 생성기** 소스입니다.

- 라이브(정적): https://kypark61.github.io/daewoon/ — `main` 브랜치 루트(`/`), `.nojekyll`, GitHub Pages
- 미니앱(Pickle): `05d2d20e-f9b0-498c-bedd-3cfd57ef10d2` (원래 작업 환경에서 `mini-app update`로 배포)
- 문의: 카카오톡 채널 `대운박사` https://pf.kakao.com/_FTqDX

---

## ⚠️ 라이브 UI 보호 · 절대 규칙

1. **`index.html` 화면에는 사업자 정보·가격·상품 3종 구조가 반드시 유지되어야 한다.**
   - 사업자 정보: 대운컴퍼니 · 대표 박경철 · 610-51-01171 · 인천광역시 서구 청라한내로72번길 13, 413-비23호(청라동, 청라 큐브시그니처 2차 오피스텔) · 정보통신업 / 포털 및 기타 인터넷 정보 매매 서비스업 · 문의 카카오톡 채널 `대운박사` (pf.kakao.com/_FTqDX).
   - **휴대폰 번호는 화면·문서 어디에도 표기하지 않는다** — 문의·신청은 카카오톡 채널 `대운박사` 하나로 받는다.
   - 상품 3종:
     | 상품 | 분량 | 가격 표기 |
     | --- | --- | --- |
     | 2027 정미년 재물운 15P 정밀 리포트 | 15P | **9,900원** (부가세 포함) |
     | 프리미엄 운세 분석 (100P+) — 1인 심층 | 100P+ | **맞춤 구성 · 상담 시 별도 안내** |
     | 2인 정밀 궁합 (120P+) — 두 사람 | 120P+ | **맞춤 구성 · 상담 시 별도 안내** |
   - 표시광고 안전을 위해 사이트에서 뺀 값은 되살리지 말 것: `39,800` · `49,800` · `59,800` · `79,000` · `19,800` · `59,000`원, `"정가"` 취소선, 통합 상품명 `1:1 심층 운명분석서`.
   - 모든 주문 버튼은 카카오톡 채널 `대운박사`(`https://pf.kakao.com/_FTqDX`)로 새 창 연결(`target="_blank"`). 현재는 PG 자동결제 없이 **카톡 접수 → 입금 → 24시간 내 이메일 PDF 발송** 안내.
2. **카카오톡 채널 비즈 심사가 진행 중이다. 기존 라이브 UI·문구·가격·상품 구조를 깨뜨리지 말 것.**
   변경 후에는 아래 검증 스크립트를 통과시킨 뒤에만 push한다.
3. **지출 0원 유지** — 유료 API·유료 호스팅·광고 없이 정적 GitHub Pages(폰트 CDN 제외 외부 의존 없음)로 동작한다.
4. `index.html`은 **생성물**이다. 직접 손편집하지 말고 `src/`를 고친 뒤 `python3 tools/build.py`로 다시 만든다.
5. 사주 해석은 재미·참고용 콘텐츠다. 공포·단정 표현, 투자/금전 결정 지시, 랜덤 문구는 넣지 않는다.

---

## 1. 현재 구조 요약

```text
/
├── index.html            # 배포용 단일 HTML (src → tools/build.py 생성물)
├── src/                  # 웹앱 원본 소스 (빌드 시 index.html 로 인라인됨)
│   ├── body.html         # 마크업: 입력 폼(관심 분야 4종 칩)·리포트 컨테이너·로딩·주문 모달·상품 3종 랜딩
│   ├── styles.css        # 디자인: 딥 옵시디언 / 한지 크림 / 샴페인 골드, 모바일 390px 우선
│   ├── app.js            # UI 컨트롤러: 입력 검증·카테고리 전환·리포트 렌더·주문 모달·공유·스크롤 CTA
│   ├── engine.js         # 만세력 엔진 SAJU: compute / interpret(r, category) / selfTest
│   ├── data.js           # 해석 문장 데이터 COPY (일간·2027 세운·카테고리 4종·십신·오행·궁합 관계)
│   └── jeolgi.js         # 24절기 절입 시각 테이블 (tools/build_jeolgi.py 로 생성)
├── tools/
│   ├── build.py          # src/* → index.html 빌드 (CONFIG: 카카오 URL·가격·상담 라벨)
│   ├── build_miniapp.py  # index.html → miniapp/index.html (Pickle 미니앱: 외부 폰트 제거·data-wide·Hahmlet)
│   ├── build_jeolgi.py   # 절입 시각 테이블 재생성 (pymeeus 천문 계산)
│   ├── saju_bridge.py    # 헤드리스 Chromium으로 src/engine.js를 호출하는 Python 브리지 (PDF 생성기 공용)
│   ├── book_common.py · book_style.css   # PDF 책자 공통 렌더 유틸(브리지 사용)
│   └── verify_gh_pages.py · verify_miniapp.py · verify_categories.py   # 배포 검증(원래 작업 환경 기준)
├── report/
│   ├── build_report.py   # 15P 유료 리포트 샘플 생성기 (엔진 → HTML → A4 PDF)
│   ├── report.css        # 인쇄용 CSS (@page A4, margin 0, 15쪽 레이아웃)
│   └── report.html       # 마지막 생성본 (build_report.py가 덮어씀)
└── CLAUDE.md
```

사이트의 **입력 폼 → 무료 결과**는 모두 브라우저에서 계산된다(입력값 서버 전송 없음, 외부 API 없음).
무료 결과는 표지(점수) → 01 원국 → 02 오행 → 03 일간 → 04 2027 세운 + **2027 포인트** → 05 세 줄 요약 →
잠금 미리보기(`#lock-section`, `.lock-cta`) → 상품 3종(`.prod-stack`) → 공유 → 사업자 푸터 순서다.

### 1.1 `src/engine.js` — 만세력 엔진과 교체 포인트

- `var SAJU = (function () { ... })()` IIFE. 브라우저와 헤드리스 크로미움(`saju_bridge.py`, `build_report.py`)에서 그대로 돈다.
- 주요 공개 API
  - `SAJU.compute(input)` — 입력 `{year, month, day, hour, minute, unknownTime, gender, name}`.
    년주(입춘 기준)·월주(12절 절입 시각, `jeolgi.js`)·일주(율리우스일, 조자시 23시 이후 다음 날)·시주(12시진) 계산.
    반환: `pillars`, `idx`, `counts`(오행), `elementPercent`, `tenGods`, `groups`(비겁/식상/재성/관성/인성),
    `year2027`(천간 정화·지지 미토 본기의 십신과 그룹), `score`(재물 지수 48~95), `months`(12개월 월운),
    `luckyEl`(간이 희용신), `strongest`, `weakest`.
  - `SAJU.interpret(r, category)` — `category` ∈ `"wealth"`(기본) | `"career"` | `"love"` | `"health"`.
    반환: `category`, `cat`(카테고리 메타), `stem`, `stemHanja`, `year`(일간별 2027 데이터), `score`, `scoreLabel`,
    `head`(05 제목), `summary`(04 세운 해석), `keywords[3]`, `leak[3]`, `earn[3]`, `points[3]`(2027 포인트),
    `notes`(오행 구조 註 + 분야 관점 註), `months`, `best`, `caution`, `lucky`, `luckyEl`.
  - `SAJU.tenGod(dayStemIdx, otherStemIdx)`, `SAJU.termsOfYear(year)`, `SAJU.selfTest()`(10개 기준 원국).
    상수: `SAJU.STEMS`, `SAJU.BRANCHES`, `SAJU.ELEMENTS`, `SAJU.EL_HANJA`, `SAJU.EL_COLOR`.
- 교체/수정 포인트
  - **절입 시각**: `src/jeolgi.js`의 `JEOLGI_FROM_YEAR`·`JEOLGI_DATA`(1년 48자 base-36). 재생성 `python3 tools/build_jeolgi.py`.
  - **기준 연도(2027 丁未)**: `compute()` 안
    `var y2027 = { stemIdx: 3, branchIdx: 7 };` 과 `var yTG = { gan: tenGod(dayStemIdx, y2027.stemIdx), zhi: tenGod(dayStemIdx, 5) };`
    (未 본기 己土 = `STEMS` 인덱스 5). 다른 해로 바꾸면 `COPY.year2027`·`buildMonths()`의 기준 간지(`2*3+2` 부분)도 함께 수정.
  - **재물 지수**: `tgScore`, `structural`, `yearBoost`, `COPY.year2027[일간].base` 가중합(0.55·0.45) → `clamp(48,95)`.
  - **십신·오행**: `tenGod()`, `GENERATE`/`CONTROL`, `groupOf()`.
  - **분야별 로직**(`interpret` + `buildMonths`):
    - `wealth`: 기존 재물 로직(`r.months` 그대로, `COPY.year2027` 문장·점수).
    - `career`: 관성(조직·직함)·인성(문서·자격)·식상(실무·표현)·재성·비겁 가중치, **직장궁=월지와 2027 未의 관계**(`relPair(r.idx.month.b, 7)` → `COPY.careerRel`).
    - `love`: 성별에 따른 **인연의 별**(남=재성, 여=관성), **배우자궁=일지와 2027 未의 관계**(`relPair(r.idx.day.b, 7)` → `COPY.loveRel`), 라이벌 기운(남=비겁, 여=식상).
    - `health`: 오행 counts 편차(균형도) + 2027 丁火·未土 가산 + 세운 지수 합산, 강한/얇은 오행별 장기·생활 처방(`COPY.healthEl`), 월별 오행 보완.
    - 합충 판정 `relPair(a, b)` — 육합·반합(삼합)·충·형·해·복음. 12지지 인덱스(子=0 … 未=7) 기준.
  - **문구 데이터**: `src/data.js`의 `COPY` — `categories`(4종 메타: 칩/CTA/히어로/점수 라벨/세 줄 제목/잠금 문구/공유 제목), `careerTG`(10 십신), `careerRel`, `loveRole`, `loveRel`, `healthEl`, `scoreLabels`, `year2027`(일간 10종), `stems`, `elementNotes`, `tenGodDesc`, `lucky`.
  - 모든 분야 결과는 원국·오행·십성·2027 세운·합충 계산에서 나와야 한다. **랜덤·고정 문구 금지.**
  - 엔진 교체 시 `selfTest()`와 `tools/verify_categories.py`의 기준 케이스(1990-06-24 남 = 경오 임오 경신, 2027 정관/정인, 직장운 월지 午–未 육합, 건강운 화 3개·토 0개, 1995-03-08 여성 연애운 일지 戌–未 형·관성 별)를 통과시킬 것.

### 1.2 `src/app.js` — UI · 상품 구조

- **관심 분야 4종**: `input[name="category"]` 라디오(기본 `wealth`), 라벨 칩 4개 —
  `재물 · 사업운` / `직장 · 이직운` / `연애 · 궁합운` / `건강 · 2027 총운`.
  - `applyCategory(key)`가 히어로(`#hero-kicker`, `#hero-t1`, `#hero-t2`, `#hero-lede`)·브랜드(`#brand-mode`)·메인 CTA(`#submit-label`)·로딩 마지막 단계(`#load-step-last`) 문구를 연동.
  - 제출 시 `SAJU.interpret(data, category)` → `state.it` → `buildReport(r, it)`.
- **`buildReport(r, it)`**가 리포트 HTML 전체를 문자열로 조립한다.
  - 카테고리 메타 `it.cat`으로 표지 kicker·제목·점수 라벨·04 세운 제목·05 세 줄 제목·잠금 문구가 바뀐다.
  - 04 아래 `2027 포인트` 카드(`.year-points` / `.yp-list`)에 `it.points` 3개.
  - `연애 · 궁합운`(`it.category === "love"`)이면: 잠금 CTA에 `.lock-gunghap-hint` 안내, **주버튼을 `data-order="gunghap"`(2인 정밀 궁합 · 120P+)으로 교체**, 상품 3종의 궁합 카드에 `.prod-ribbon` 리본, 상품 섹션 설명·2027 포인트에 궁합 안내를 추가한다.
  - 다른 카테고리는 잠금 CTA 주버튼이 `data-order="basic"`(15P 리포트 9,900원).
- **상품 3종**: `PRODUCTS` / `productCard()` / `productSection(category)` — `basic`(15P 9,900원) · `premium`(100P+) · `gunghap`(120P+). 주문 링크는 `{{KAKAO_URL}}`(빌드 시 치환).
- **주문 모달**: `bindOrderLinks()`·`openGuide(key)` — `data-order`/`data-guide` 버튼 처리, 모달 열기·포커스 트랩·Esc 닫기.
- **공유**: `shareText()` — 카테고리별 공유 제목(`it.cat.shareTitle`), 점수(`it.score`), 키워드, `it.head`.
- **스크롤 CTA**: `onScroll()`이 잠금 영역 진입 시 `.sticky-cta` 표시.
- 테스트 훅: `window.__saju = { compute, interpret, selfTest, state, applyCategory, getCategory }`.

### 1.3 `tools/build.py` — 빌드·배포

```bash
python3 tools/build.py            # src/* → index.html (루트)
python3 tools/build_miniapp.py    # index.html → miniapp/index.html (Pickle 미니앱용)
# 미니앱 반영(원래 작업 환경): mini-app update 05d2d20e-f9b0-498c-bedd-3cfd57ef10d2 \
#   --file challenge-30days/saju-webapp/miniapp/index.html --seen <marker>
git add -A && git commit -m "..." && git push origin main   # GitHub Pages 1분 내 반영
```

- `build.py`는 `src/body.html`의 `<script src="src/x.js">`를 인라인하고 `src/styles.css`를 `<style>`로 넣어 단일 파일을 만든다.
- **`CONFIG` 단일 출처**: `KAKAO_URL` = `https://pf.kakao.com/_FTqDX`, `PRICE_BASIC` = `9,900`, `CONSULT_LABEL` = `맞춤 구성 · 상담 시 별도 안내`.
  `src/`의 `{{KAKAO_URL}}`·`{{PRICE_BASIC}}`·`{{CONSULT_LABEL}}`가 빌드 때 치환되고, 모르는 `{{KEY}}`가 남으면 빌드 실패.
- `build_miniapp.py`는 외부 폰트 `<link>`를 제거하고 `<html data-wide>`, `--ff-serif`에 `Hahmlet` 우선을 적용한다(Pickle 미니앱은 네트워크 차단).
- **검증 스크립트**(원래 작업 환경 `/workspace`의 `.pw` 크로미움·`.apt` 폰트·`mini-app` CLI 전제 — 다른 환경에서는 상단 `WORK`·크로미움 경로를 조정):
  - `python3 tools/verify_gh_pages.py` — 라이브 HTTP 200, 콘솔/페이지 에러 0, 사업자 정보·9,900원·상담 라벨·상품 카드 3·라인업 3·뺀 가격 0건·주문 링크 확인. 스크린샷 `preview/gh-pages/`.
  - `python3 tools/verify_miniapp.py [--file miniapp/index.html]` — 배포본(또는 로컬) 미니앱: selfTest, 원국·세운, 사업자 푸터, 상품 표기, 콘솔 에러 0, 외부 폰트 링크 0.
  - `python3 tools/verify_categories.py --file miniapp/index.html --prefix local` (또는 `--url <live>` / `--miniapp`) — 관심 분야 4종 전환, CTA 연동, 분야별 점수·해석·2027 포인트·세 줄 요약 차이, 연애 궁합 CTA, 엔진 다원국 검증 + 390px 모바일 스크린샷(`browser/saju-cat/`).

---

## 2. 15P PDF 생성기 — `report/build_report.py` · `report/report.css`

**9,900원 "2027 정미년 재물운 15P 정밀 리포트"의 실물 샘플(A4 15쪽)을 만드는 생성기**다.
원국·오행·십신·점수·월운·길일은 모두 `src/engine.js` 계산 결과를 그대로 사용한다.

```bash
# 준비: Python 3 + playwright + Chromium (pip install playwright && playwright install chromium)
#       Noto Serif KR / Noto Sans KR 폰트(원래 작업 환경은 .apt/fonts.conf 자동 사용)
python3 report/build_report.py
```

- **입력**: `build_report.py` 상단 `INPUT = {"year": 1990, "month": 6, "day": 24, "hour": 12, "minute": 0, "unknownTime": False, "gender": "m", "name": "벤"}`.
- **출력**: `sample-15p-report.pdf`(저장소 루트, A4 210×297mm, 15쪽, 텍스트 선택 가능) · `report/report.html`(CSS 인라인 생성본).
- **HTML → PDF 변환 구조**
  1. `engine_data()` — `.apt/harness.html`(또는 `$SAJU_BUILD/harness.html`)에 `src/jeolgi.js`·`data.js`·`engine.js`를 `<script src="file://...">`로 붙이고, 헤드리스 Chromium에서 `SAJU.compute`/`SAJU.interpret` + 2027년 1~12월 365일 일진(십신·합충)을 뽑는다.
  2. `score_days(data)` — 2027 길일·주의일 점수(월별 상위/하위 3일).
  3. `build_html(data)` — `report/report.css`를 `<style>`로 인라인해 15쪽 HTML 문자열을 조립한다(`pillar_card`, `radar_svg`, `gauge_svg`, 월별 표, 30일 체크리스트 등).
  4. `report/report.html` 저장 → Playwright로 열고 `emulate_media(media="print")` → `page.pdf(format="A4", print_background=True, margin=0, prefer_css_page_size=True)`.
- **페이지 구성**: 01 표지 · 02 목차/읽는 법 · 03 원국표 · 04 오행 레이더 · 05 일간·신강신약 · 06 십신 구조 · 07 2027 총운 · 08 재물운 · 09 사업·부업운 · 10 상반기 · 11 하반기 · 12 12개월 한눈에 · 13 길일·주의일 · 14 개운 가이드 · 15 30일 체크리스트.
- **`report/report.css`**: `@page { size: A4; margin: 0; }`, `.page`(A4 고정 크기·페이지 나눔), 딥 옵시디언/한지 크림/샴페인 골드 팔레트, `print-color-adjust`로 인쇄 색상 보존.
- ⚠️ **현재 해석 문장은 샘플 인물(1990-06-24 정오, 경금 일간) 기준으로 하드코딩**되어 있다. 다른 사람용으로 즉시 생성하려면 `build_html(data)` 안 문장들을 `data`(원국·십성·세운) 기반으로 치환해야 한다.
- 경로 처리: `report/build_report.py`·`tools/saju_bridge.py`는 원래 `/workspace` 레이아웃(`WORK=ROOT.parent.parent`, `.pw` 크로미움, `.apt/fonts.conf`)과 **일반 저장소 클론(저장소 루트 기준)** 모두에서 동작한다. `SAJU_WORK` / `SAJU_BUILD` 환경변수로 덮어쓸 수 있고, `.pw` 크로미움이 없으면 Playwright 기본 브라우저를 쓴다.
- **`tools/saju_bridge.py`** — PDF 생성기 공용 엔진 브리지. `engine_data(inp)`로 임의 생년월일시의 원국·대운·세운·월운·일진·신살 데이터를 뽑고, `daewoon(inp, data)`·`sinsal(pillars, day_stem_h)`·`relations(branches)`·`gan_relations(stems)`·`relation_of(a,b)` 유틸을 제공한다. `book_common.py`가 이 모듈을 import해 책자 PDF를 렌더한다.

---

## 3. 향후 확장 스펙(미구현) — Vercel + 포트원/토스페이먼츠 9,900원 결제 + 15P PDF 즉시 생성/다운로드

> 현재는 GitHub Pages 정적 배포 + **카카오톡 채널 `대운박사` 수동 접수**(버튼 → `pf.kakao.com/_FTqDX` → 입금 → 24시간 내 PDF 발송).
> 자동결제가 붙기 전까지 이 플로우와 기존 라이브 UI를 그대로 유지한다. 아래는 구현 시 권장 설계다.

### 3.1 목표 아키텍처

- 호스팅: **Vercel** 무료 Hobby 티어(정적 `index.html` + Serverless Functions `/api/*`). *(Hobby 약관상 상업 이용 조건이 있으니 실매출 발생 전 요금제/약관 확인 — 필요 시 Pro 또는 Cloudflare·Railway 등 대체 검토.)*
- 판매자: **대운컴퍼니**(사업자등록번호 **610-51-01171**, 대표 박경철). 상품: `대운박사 2027 정미년 재물운 15P 정밀 리포트 (PDF)` / **9,900원(VAT 포함)** / 1회 결제.
- 저장소: 주문·결제 상태는 Vercel KV/Postgres/Upstash 등(무료 한도), PDF 파일은 Vercel Blob 또는 S3/Supabase Storage(비공개 버킷). 선택: 이메일 발송(Resend 무료 티어).
- 프론트(`index.html`/`src/app.js`): 무료 결과까지는 지금처럼 브라우저에서 계산. 결제 버튼에서 생년월일시·성별·이름을 `/api/orders`로 보내 주문을 만들고 결제 SDK를 호출한다. `data-order="basic"`만 자동결제 대상(프리미엄·궁합은 상담 유지).

### 3.2 결제 연동 (포트원 V2 또는 토스페이먼츠 중 택 1)

공통 원칙: **금액은 서버가 정한다(9,900원 고정). 클라이언트가 보낸 금액을 절대 신뢰하지 않는다.** 비밀키는 Vercel Environment Variables에만 두고 클라이언트 번들에 넣지 않는다.

1. `POST /api/orders` — `{product: "report-15p", input: {year, month, day, hour, minute, unknownTime, gender, name}}` 검증(연도 1920~현재 등) 후 `orderId` 생성, `amount = 9900`, `currency = "KRW"`, status `PENDING`으로 저장. 생년월일시는 암호화·최소 보관.
2. 결제 호출(브라우저)
   - **포트원 V2**: `PortOne.requestPayment({ storeId, channelKey, paymentId, orderId, amount: { total: 9900 }, currency: "KRW", payMethod: "CARD", ... })` — `storeId`·`channelKey`는 공개값, `apiSecret`은 서버 전용.
   - **토스페이먼츠**: 결제위젯/결제창에서 `{ clientKey, orderId, amount: 9900, orderName: "대운박사 2027 정미년 재물운 15P 정밀 리포트" }` 요청 → 성공 시 `paymentKey` 수신.
3. 서버 검증 — `/api/payments/verify`(또는 포트원 웹훅 `/api/webhooks/portone`):
   - **포트원 V2**: `GET https://api.portone.io/payments/{paymentId}` + 헤더 `Authorization: PortOne <PORTONE_API_SECRET>` → `status === "PAID"`, `amount.total === 9900`, `currency === "KRW"`, `orderId`·`customData` 일치 확인. 웹훅 `Transaction.Paid`는 서명 검증 후 처리(중복 이벤트 idempotent).
   - **토스페이먼츠**: `POST https://api.tosspayments.com/v1/payments/confirm` — 헤더 `Authorization: Basic base64(TOSS_SECRET_KEY + ":")`, body `{ paymentKey, orderId, amount: 9900 }` → 200 승인 응답 + 서버 주문 금액과 대조.
   - 검증 성공 시 주문 status `PAID`·결제키·승인시각 저장. 실패/금액 변조는 `FAILED` 기록 후 400/409 반환, 절대 PDF 생성 금지.
4. 서버 환경변수(예): `PORTONE_API_SECRET`, `PORTONE_STORE_ID`, `PORTONE_CHANNEL_KEY`, `PORTONE_WEBHOOK_SECRET` / `TOSS_SECRET_KEY`, `TOSS_CLIENT_KEY` / `PDF_BLOB_TOKEN`, `ORDER_DB_URL`. 절대 git·클라이언트에 노출 금지.

### 3.3 결제 완료 → 15P PDF 즉시 생성 → 다운로드 플로우

1. **결제 검증 성공(PAID)** → 주문의 생년월일시·성별·이름으로 리포트 입력 구성.
2. **엔진 데이터 산출** — 저장소의 `src/engine.js`(+`data.js`,`jeolgi.js`)를 서버에서 실행: Node면 `vm`으로 로드, Python이면 `tools/saju_bridge.py`의 `engine_data(inp)`.
3. **15P HTML 렌더** — `report/report.css`를 인라인한 15쪽 HTML 생성(`report/build_report.py`의 `build_html(data)`를 사용자 입력 데이터로 일반화; 해석 문장은 `SAJU.interpret`·`year2027` 데이터 기반으로 교체).
4. **HTML → PDF** — 서버리스에서 헤드리스 Chromium으로 A4 인쇄: Node는 `@sparticuz/chromium` + `puppeteer-core`(Vercel Node Function 메모리/크기 제한 주의), Python은 Playwright. `print_background: true`, margin 0, `prefer_css_page_size: true`, `media: "print"`.
5. **저장·전달** — 비공개 스토리지에 `orders/{orderId}.pdf` 저장 → 단기 서명 URL(예: 10분~24시간) 발급 → `GET /api/reports/{orderId}/download?token=...`에서 `Content-Type: application/pdf`, `Content-Disposition: attachment`로 다운로드. 또는 검증 응답에서 PDF 바이트를 바로 스트리밍. 선택: 입력한 이메일로 다운로드 링크 발송.
6. **실패 처리** — 결제는 PAID인데 생성이 실패하면 재시도 큐 + 운영자 알림, 최후 fallback으로 카카오톡 채널 `대운박사` 수동 발송(현재 운영과 동일, 24시간 내).
7. **운영·법적 고지** — 결제 화면/영수증에 상호 대운컴퍼니 · 대표 박경철 · 610-51-01171 · 주소 · 문의 카카오톡 채널 `대운박사`(pf.kakao.com/_FTqDX) · 이용약관/개인정보 처리방침/환불 규정 링크. 생년월일시·이름은 리포트 생성 목적 외 사용 금지, 보관 기간 후 파기. rate limit·웹훅 서명 검증·HTTPS·서버 로그 PII 금지·멱등성 키 적용.
8. **단계적 배포** — 포트원/토스 **테스트 키**로 (a) 정상 9,900원 결제, (b) 금액 변조 거부, (c) 중복 웹훅, (d) PDF 생성 실패 복구를 검증한 뒤 실키 전환. Vercel 배포 중에도 GitHub Pages(`https://kypark61.github.io/daewoon/`)는 200 OK·기존 UI 유지(롤백 경로).

---

## 4. 작업 후 체크리스트

- [ ] `python3 tools/build.py` → `python3 tools/build_miniapp.py`
- [ ] `python3 tools/verify_categories.py --file miniapp/index.html` (4종 카테고리·분야별 결과·궁합 CTA)
- [ ] (원래 작업 환경) `mini-app update … --seen <marker>` 후 `python3 tools/verify_miniapp.py`, `python3 tools/verify_categories.py --miniapp`
- [ ] `git push origin main` 후 `python3 tools/verify_gh_pages.py` — HTTP 200·콘솔 에러 0·사업자 정보·9,900원·3종 구조 유지·뺀 가격 0건
- [ ] 15P PDF 수정 시 `python3 report/build_report.py`로 `report/report.html`·`sample-15p-report.pdf` 재생성
- [ ] 지출 0원 유지 · 사업자 정보·카톡 채널 링크 유지
