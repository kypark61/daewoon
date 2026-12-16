#!/usr/bin/env python3
"""GitHub Pages 배포본(https://kypark61.github.io/daewoon/) 실검증.

- 첫 화면 · 사업자 정보 카드 · 상품/가격 표기
- 1990-06-24 만세력 계산(경오년·임오월·경신일) 및 재물운 결과 렌더
- 콘솔 에러 0 / pageerror 0 / 실패 요청(404 등) 점검
- 스크린샷 저장 (PC 첫화면·결과, 모바일 첫화면)

사용: python3 tools/verify_gh_pages.py [URL]
"""
import json
import os
import re
import sys
from pathlib import Path

# 문의는 카카오톡 채널 하나로 받는다 — 휴대폰 번호 표기가 다시 생기면 안 된다(번호 자체를 적지 않고 패턴으로 검사).
PHONE_RE = re.compile(r"01[016789][-.\s]?\d{3,4}[-.\s]?\d{4}")

BASE = Path(__file__).resolve().parent.parent
WORK = Path(__file__).resolve().parents[3]
os.environ.setdefault("LD_LIBRARY_PATH",
                      f"{WORK}/.sysroot/usr/lib/x86_64-linux-gnu:{WORK}/.sysroot/lib/x86_64-linux-gnu")
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", f"{WORK}/.pw")
FONTCONF = BASE / "tools" / "fonts.conf"
if FONTCONF.exists():
    os.environ.setdefault("FONTCONFIG_FILE", str(FONTCONF))

from playwright.sync_api import sync_playwright

CHROME = f"{WORK}/.pw/chromium_headless_shell-1259/chrome-headless-shell-linux64/chrome-headless-shell"

URL = sys.argv[1] if len(sys.argv) > 1 else "https://kypark61.github.io/daewoon/"
SHOT = BASE / "preview" / "gh-pages"
SHOT.mkdir(parents=True, exist_ok=True)

report = {"url": URL, "console_errors": [], "console_warnings": [], "page_errors": [],
          "failed_requests": [], "checks": {}}


def attach_logging(page, rec):
    def on_console(msg):
        if msg.type == "error":
            rec["console_errors"].append(msg.text)
        elif msg.type == "warning":
            rec["console_warnings"].append(msg.text)

    page.on("console", on_console)
    page.on("pageerror", lambda e: rec["page_errors"].append(str(e)))
    page.on("requestfailed",
            lambda r: rec["failed_requests"].append(f"{r.method} {r.url} :: {r.failure}"))
    page.on("response",
            lambda r: rec["failed_requests"].append(f"HTTP {r.status} {r.url}")
            if r.status >= 400 else None)


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=CHROME)

    # ---------- PC ----------
    ctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR")
    page = ctx.new_page()
    attach_logging(page, report)

    resp = page.goto(URL, wait_until="networkidle", timeout=60000)
    report["checks"]["status"] = resp.status if resp else None
    report["checks"]["title"] = page.title()
    page.wait_for_timeout(1200)

    body = page.inner_text("body")
    for token, key in [("대운박사", "brand_daewoonbaksa"), ("대운컴퍼니", "brand_company"),
                       ("610-51-01171", "biz_number"), ("9,900", "price_9900"),
                       ("맞춤 구성 · 상담 시 별도 안내", "consult_label"),
                       ("프리미엄 운세 분석 (100P+)", "premium_label"),
                       ("2인 정밀 궁합 (120P+)", "gunghap_label"),
                       ("박경철", "ceo_name")]:
        report["checks"][key] = token in body
    # 휴대폰 번호는 내리고 카톡 채널로 통일 → 화면·원본 HTML 어디에도 남으면 안 된다
    report["checks"]["phone_absent_text"] = not PHONE_RE.search(body)
    report["checks"]["phone_absent_html"] = not PHONE_RE.search(page.content())
    # 프리미엄과 궁합은 따로 선다 — 묶여 있던 예전 상품명이 남아 있으면 안 된다
    report["checks"]["absent_merged_title"] = not any(
        t in body for t in ("1:1 심층 운명분석서", "심층 운명분석서 · 풀패키지 · 2인 궁합"))
    # 3단 개편 — 떼어낸 가격·정가 취소선이 남아 있으면 안 된다
    for token, key in [("39,800", "absent_39800"), ("49,800", "absent_49800"),
                       ("59,800", "absent_59800"), ("79,000", "absent_79000"),
                       ("19,800", "absent_19800"), ("59,000", "absent_59000"),
                       ("정가", "absent_anchor_word")]:
        report["checks"][key] = token not in body

    # 주문 버튼이 카톡 채널로 연결되는지 (상품 카드·랜딩 라인업 각각)
    report["checks"]["order_links"] = page.evaluate("""() =>
        [...document.querySelectorAll('.prod-card a.btn, .lineup a.li-btn')].map(a => ({
            href: a.getAttribute('href'), target: a.getAttribute('target')
        }))""")
    report["checks"]["landing_lineup"] = page.evaluate(
        "() => !!document.querySelector('.lineup') && document.querySelectorAll('.lineup-item').length")

    hero = SHOT / "gh-pages-01-hero-pc.png"
    page.screenshot(path=str(hero), full_page=False)

    # 사업자 정보 카드 영역 캡처
    try:
        card = page.locator("text=사업자등록번호").first
        card.scroll_into_view_if_needed()
        page.wait_for_timeout(400)
        page.screenshot(path=str(SHOT / "gh-pages-02-biz-card.png"), full_page=False)
    except Exception as exc:  # noqa: BLE001
        report["checks"]["biz_card_capture"] = f"skip: {exc}"

    # ---------- 1990-06-24 만세력 계산 ----------
    page.select_option("#f-year", "1990")
    page.select_option("#f-month", "6")
    page.select_option("#f-day", "24")
    page.select_option("#f-time", "unknown")
    page.check('input[name="gender"][value="m"]')
    page.click("#submit-btn")
    page.wait_for_timeout(2500)

    result_text = page.inner_text("body")
    # 만세력 값은 한자로 렌더된다(庚午년 · 壬午월 · 庚申일).
    report["checks"]["result_has_gyeongo"] = "庚午" in result_text     # 1990 경오년
    report["checks"]["result_has_imo"] = ("壬" in result_text and "午" in result_text and "식신" in result_text)  # 임오월(壬午) — 표에서 한자/한글 분리 렌더
    report["checks"]["result_has_gyeongsin"] = "庚申" in result_text   # 1990-06-24 일주

    # 엔진 직접 호출로 교차 확인
    try:
        calc = page.evaluate("""() => {
            const r = window.__saju.compute({year:1990, month:6, day:24, hour:12, minute:0,
                                             unknownTime:true, gender:'m'});
            const P = r.pillars;
            const gz = (p) => p ? (p.stem.h + p.branch.h) : null;
            return {year: gz(P.year), month: gz(P.month), day: gz(P.day),
                    hour: gz(P.hour), score: r.score, sewoon: r.year2027};
        }""")
        report["checks"]["engine_pillars"] = calc
    except Exception as exc:  # noqa: BLE001
        report["checks"]["engine_pillars"] = f"err: {exc}"
    report["checks"]["result_has_2027"] = "정미" in result_text
    report["checks"]["result_no_removed_prices"] = not any(
        t in result_text for t in ("39,800", "49,800", "59,800"))
    report["checks"]["result_has_wealth_index"] = "재물" in result_text or "재물지수" in result_text

    # 결과 원국 표 텍스트 일부 보관
    try:
        table_text = page.locator("table").first.inner_text()
        report["checks"]["wonguk_table"] = " | ".join(table_text.split("\n"))[:400]
    except Exception:  # noqa: BLE001
        report["checks"]["wonguk_table"] = None

    page.screenshot(path=str(SHOT / "gh-pages-03-result-pc.png"), full_page=False)
    try:
        page.locator(".prod-stack").scroll_into_view_if_needed()
        page.wait_for_timeout(700)
        page.screenshot(path=str(SHOT / "gh-pages-07-products-pc.png"), full_page=False)
        page.locator(".cmp-block").scroll_into_view_if_needed()
        page.wait_for_timeout(500)
        page.screenshot(path=str(SHOT / "gh-pages-08-compare-pc.png"), full_page=False)
    except Exception:  # noqa: BLE001
        pass
    report["checks"]["product_count"] = page.evaluate("() => document.querySelectorAll('.prod-card').length")
    try:
        page.locator("text=MYEONGSIK").first.scroll_into_view_if_needed()
        page.wait_for_timeout(500)
        page.screenshot(path=str(SHOT / "gh-pages-05-wonguk-pc.png"), full_page=False)
    except Exception:  # noqa: BLE001
        pass

    # 결과 요약 길이(내용이 비어있지 않은지)
    report["checks"]["result_text_len"] = len(result_text)

    ctx.close()

    # ---------- 모바일 ----------
    mctx = browser.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR",
                               device_scale_factor=2, is_mobile=True, has_touch=True)
    mpage = mctx.new_page()
    attach_logging(mpage, report)
    mresp = mpage.goto(URL, wait_until="networkidle", timeout=60000)
    report["checks"]["mobile_status"] = mresp.status if mresp else None
    mpage.wait_for_timeout(1200)
    mpage.screenshot(path=str(SHOT / "gh-pages-04-hero-mobile.png"), full_page=False)
    mctx.close()

    browser.close()

report["console_errors"] = report["console_errors"][:20]
report["console_warnings"] = report["console_warnings"][:20]
report["page_errors"] = report["page_errors"][:20]
report["failed_requests"] = sorted(set(report["failed_requests"]))[:20]

print(json.dumps(report, ensure_ascii=False, indent=2))
ok = (report["checks"].get("status") == 200 and not report["console_errors"]
      and not report["page_errors"] and report["checks"].get("biz_number")
      and report["checks"].get("phone_absent_text") and report["checks"].get("phone_absent_html")
      and report["checks"].get("price_9900") and report["checks"].get("consult_label")
      and report["checks"].get("premium_label") and report["checks"].get("gunghap_label")
      and report["checks"].get("absent_merged_title")
      and report["checks"].get("absent_39800") and report["checks"].get("absent_49800")
      and report["checks"].get("absent_59800") and report["checks"].get("absent_79000")
      and report["checks"].get("absent_anchor_word")
      and report["checks"].get("product_count") == 3 and report["checks"].get("landing_lineup") == 3
      and report["checks"].get("result_no_removed_prices")
      and report["checks"].get("result_has_gyeongo") and report["checks"].get("result_has_gyeongsin"))
print("\nVERDICT:", "PASS" if ok else "CHECK")
