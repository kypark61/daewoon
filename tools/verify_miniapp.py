#!/usr/bin/env python3
"""미니앱 페이지를 헤드리스 크로미움으로 열어 엔진 결과와 화면 표기를 확인한다.

확인 항목
  1. 콘솔 에러 0
  2. 만세력 엔진 자체 검증(selfTest) 전부 통과
  3. 1990-06-24 기준 원국(경오 임오 경신) · 2027 세운(정관/정인) · 재물 지수
  4. 첫 화면에 채널명(대운박사)과 사업자 정보 푸터(상호·대표·사업자등록번호·소재지·문의)가 보임
  5. 폼 제출 후 리포트가 렌더되고, 푸터 사업자 정보 · 상품명/가격(부가세 포함) · 표지 발행처가 보임

실행
    python3 tools/verify_miniapp.py                          # 배포본을 pull 해서 검사
    python3 tools/verify_miniapp.py --file miniapp/index.html  # 배포 전 로컬 페이지 검사
    python3 tools/verify_miniapp.py --shot preview            # 화면 캡처도 저장
"""
import argparse
import json
import os
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
WORK = ROOT.parent.parent
TARGET = ROOT / "_deployed_check.html"
BUILD = WORK / ".apt"
APP_ID = "05d2d20e-f9b0-498c-bedd-3cfd57ef10d2"

BIZ_KEYS = ["대운컴퍼니", "박경철", "610-51-01171", "대운박사",
            "인천광역시 서구 청라한내로72번길 13", "413-비23호(청라동", "청라 큐브시그니처 2차 오피스텔",
            "정보통신업", "포털 및 기타 인터넷 정보 매매 서비스업"]
# 휴대폰 번호는 화면에서 내리고 카톡 채널로 통일했다 — 번호를 적지 않고 패턴으로 검사한다.
PHONE_RE = re.compile(r"01[016789][-.\s]?\d{3,4}[-.\s]?\d{4}")
PROD_KEYS = [
    "대운박사 2027 정미년 재물운 15P 정밀 리포트 (PDF)",
    "대운박사 프리미엄 운세 분석",
    "대운박사 2인 정밀 궁합",
    "9,900원",
    "맞춤 구성 · 상담 시 별도 안내",
    "100P",
    "120P",
    "부가세 포함",
]
# 2단 개편에서 떼어낸 가격·정가 취소선은 화면에 남으면 안 된다.
ABSENT_KEYS = ["39,800", "49,800", "59,800", "79,000", "19,800", "59,000",
               "1:1 심층 운명분석서"]
CARD_COUNT = 3
KAKAO = "https://pf.kakao.com/_FTqDX"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", help="검사할 로컬 html (없으면 배포본을 pull)")
    ap.add_argument("--shot", help="화면 캡처를 저장할 디렉터리 (ROOT 기준)")
    args = ap.parse_args()

    if args.file:
        target = (ROOT / args.file).resolve()
        print("대상:", target.relative_to(WORK))
    else:
        target = TARGET
        subprocess.run(["mini-app", "pull", APP_ID, "--out",
                        str(target.relative_to(WORK)), "--force"], check=True, cwd=str(WORK))
        print("대상:", target.relative_to(WORK), "(배포본)")

    os.environ.setdefault("LD_LIBRARY_PATH",
                          f"{WORK}/.sysroot/usr/lib/x86_64-linux-gnu:{WORK}/.sysroot/lib/x86_64-linux-gnu")
    os.environ.setdefault("FONTCONFIG_FILE", str(BUILD / "fonts.conf"))
    os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(WORK / ".pw"))

    from playwright.sync_api import sync_playwright

    exe = str(WORK / ".pw/chromium_headless_shell-1259/chrome-headless-shell-linux64/chrome-headless-shell")
    shot_dir = (ROOT / args.shot) if args.shot else None
    if shot_dir:
        shot_dir.mkdir(parents=True, exist_ok=True)

    errors = []
    fails = []

    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=exe)
        pg = b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2)
        pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.goto("file://" + str(target))
        pg.wait_for_timeout(600)

        res = pg.evaluate("""() => {
            const r = window.__saju.compute({year:1990, month:6, day:24, hour:12, minute:0, unknownTime:false, gender:'m'});
            return {
                selfTest: window.__saju.selfTest(),
                pillars: {year:r.pillars.year.stem.k + r.pillars.year.branch.k,
                          month:r.pillars.month.stem.k + r.pillars.month.branch.k,
                          day:r.pillars.day.stem.k + r.pillars.day.branch.k,
                          hour:r.pillars.hour.stem.k + r.pillars.hour.branch.k,
                          hanja:r.pillars.year.stem.h + r.pillars.year.branch.h + ' ' + r.pillars.month.stem.h + r.pillars.month.branch.h + ' ' + r.pillars.day.stem.h + r.pillars.day.branch.h + ' ' + r.pillars.hour.stem.h + r.pillars.hour.branch.h},
                sewoon2027: r.year2027,
                score: r.score,
                title: document.title,
            };
        }""")

        # ---- 첫 화면: 채널명 + 사업자 푸터 ----
        landing = pg.evaluate("""() => {
            const vis = (el) => {
                if (!el) return false;
                const cs = getComputedStyle(el);
                const r = el.getBoundingClientRect();
                return cs.display !== 'none' && cs.visibility !== 'hidden' && r.width > 0 && r.height > 0;
            };
            const brand = document.querySelector('.brand-txt');
            const foot = document.querySelector('#biz-footer');
            const hero = document.querySelector('.kicker');
            return {
                brandText: brand ? brand.textContent.replace(/\\s+/g, ' ').trim() : null,
                brandVisible: vis(brand),
                heroText: hero ? hero.textContent.replace(/\\s+/g, ' ').trim() : null,
                footVisible: vis(foot),
                footText: foot ? foot.innerText.replace(/\\s+/g, ' ').trim() : null,
                screen: document.querySelector('.screen.is-active') ? document.querySelector('.screen.is-active').id : null,
            };
        }""")

        if shot_dir:
            pg.add_style_tag(content="html{scroll-behavior:auto !important}")
            pg.screenshot(path=str(shot_dir / "check-01-landing.png"), full_page=False)
            pg.evaluate("() => document.querySelector('#biz-footer').scrollIntoView({block:'center'})")
            pg.wait_for_timeout(700)
            pg.screenshot(path=str(shot_dir / "check-02-landing-footer.png"), full_page=False)

        # ---- 폼 제출 → 리포트 ----
        pg.select_option("#f-year", "1990")
        pg.select_option("#f-month", "6")
        pg.select_option("#f-day", "24")
        pg.select_option("#f-time", "12")
        pg.fill("#f-name", "테스트")
        pg.click("#submit-btn")
        pg.wait_for_selector("#screen-report.is-active", timeout=8000)
        pg.wait_for_timeout(900)

        report = pg.evaluate("""() => {
            const vis = (el) => {
                if (!el) return false;
                const cs = getComputedStyle(el);
                const r = el.getBoundingClientRect();
                return cs.display !== 'none' && cs.visibility !== 'hidden' && r.width > 0 && r.height > 0;
            };
            const q = (s) => document.querySelector(s);
            const foot = q('#report-root .foot');
            const spec = q('.prod-spec');
            const cover = q('.cover-brand');
            const prod = q('.prod-title');
            const specs = [...document.querySelectorAll('.prod-spec')].map(e => e.innerText.replace(/\\s+/g, ' ').trim());
            const titles = [...document.querySelectorAll('.prod-title')].map(e => e.innerText.replace(/\\s+/g, ' ').trim());
            const cards = [...document.querySelectorAll('.prod-card')];
            return {
                hasReport: !!q('#report-root .report'),
                coverVisible: vis(cover),
                coverText: cover ? cover.innerText.replace(/\\s+/g, ' ').trim() : null,
                prodTitle: prod ? prod.innerText.replace(/\\s+/g, ' ').trim() : null,
                titles: titles,
                cardCount: cards.length,
                cardCtas: cards.map(c => {
                    const a = c.querySelector('a.btn');
                    return a ? {href: a.getAttribute('href'), target: a.getAttribute('target'), text: a.innerText.replace(/\\s+/g, ' ').trim()} : null;
                }),
                cmpRows: document.querySelectorAll('.cmp-row').length,
                specVisible: vis(spec),
                specText: specs.join(' | ') || null,
                extraText: [...document.querySelectorAll('.prod-extra')].map(e => e.innerText.replace(/\\s+/g, ' ').trim()).join(' | '),
                footVisible: vis(foot),
                footText: foot ? foot.innerText.replace(/\\s+/g, ' ').trim() : null,
                tbNote: q('#tb-note') ? q('#tb-note').textContent : null,
            };
        }""")

        if shot_dir:
            pg.evaluate("() => document.querySelector('.prod-spec').scrollIntoView({block:'center'})")
            pg.wait_for_timeout(700)
            pg.screenshot(path=str(shot_dir / "check-03-report-product.png"), full_page=False)
            pg.evaluate("() => document.querySelector('#report-root .foot').scrollIntoView({block:'center'})")
            pg.wait_for_timeout(700)
            pg.screenshot(path=str(shot_dir / "check-04-report-footer.png"), full_page=False)

        b.close()

    # ---- 판정 ----
    st = res["selfTest"]
    bad = [c for c in st if not c["ok"]]
    if bad:
        fails.append(f"selfTest 실패: {bad}")
    if res["pillars"]["year"] + res["pillars"]["month"] + res["pillars"]["day"] != "경오임오경신":
        fails.append(f"원국 불일치: {res['pillars']}")
    if res["sewoon2027"]["gan"] != "정관" or res["sewoon2027"]["zhi"] != "정인":
        fails.append(f"2027 세운 불일치: {res['sewoon2027']}")
    if errors:
        fails.append(f"콘솔 에러: {errors}")
    if "대운박사" not in (landing["brandText"] or ""):
        fails.append(f"상단 채널명 미표기: {landing['brandText']}")
    if not landing["footVisible"]:
        fails.append("첫 화면 사업자 푸터가 보이지 않음")
    for k in BIZ_KEYS:
        if k not in (landing["footText"] or ""):
            fails.append(f"첫 화면 푸터에 '{k}' 없음")
    if not report["hasReport"]:
        fails.append("리포트 렌더 실패")
    if not report["footVisible"] or not report["specVisible"] or not report["coverVisible"]:
        fails.append("리포트 푸터/상품 스펙/표지 발행처가 보이지 않음")
    for k in BIZ_KEYS:
        if k not in (report["footText"] or ""):
            fails.append(f"리포트 푸터에 '{k}' 없음")
    combined = " ".join([report["specText"] or "", report["prodTitle"] or "",
                         " ".join(report["titles"] or []), report["footText"] or "",
                         report.get("extraText") or ""])
    for k in PROD_KEYS:
        if k not in combined:
            fails.append(f"상품 표기에 '{k}' 없음")
    if report["cardCount"] != CARD_COUNT:
        fails.append(f"상품 카드가 {CARD_COUNT}개가 아님: {report['cardCount']}")
    for cta in report["cardCtas"]:
        if not cta or cta["href"] != KAKAO or cta["target"] != "_blank":
            fails.append(f"주문 버튼이 카톡 채널로 연결되지 않음: {cta}")
    if report["cmpRows"] < 6:
        fails.append(f"3종 비교표 행이 부족: {report['cmpRows']}")
    if "9,900원" not in (landing["footText"] or ""):
        fails.append("첫 화면 판매 상품에 15P 리포트(9,900원) 없음")
    if "맞춤 구성 · 상담 시 별도 안내" not in (landing["footText"] or ""):
        fails.append("첫 화면 판매 상품에 1:1 심층 분석(상담 시 안내) 없음")
    page_text = " ".join([landing["footText"] or "", combined])
    for k in ABSENT_KEYS:
        if k in page_text:
            fails.append(f"2단 개편에서 뺐던 가격이 남아 있음: '{k}'")
    phone_hits = PHONE_RE.findall(target.read_text(encoding="utf-8"))
    if phone_hits:
        fails.append(f"휴대폰 번호가 페이지에 남아 있음: {sorted(set(phone_hits))[:3]}")

    print(json.dumps({
        "selfTest": f"{len(st) - len(bad)}/{len(st)} ok",
        "pillars": res["pillars"],
        "sewoon2027": f"{res['sewoon2027']['gan']}/{res['sewoon2027']['zhi']}",
        "score": res["score"],
        "title": res["title"],
        "landing": landing,
        "report": report,
        "consoleErrors": errors,
        "externalFontLinks": "fonts.googleapis.com" in target.read_text(encoding="utf-8"),
    }, ensure_ascii=False, indent=1))

    print("\n판정:", "통과" if not fails else "실패")
    for f in fails:
        print(" -", f)
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
