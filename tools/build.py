#!/usr/bin/env python3
"""src/* 를 하나의 배포용 index.html 로 합친다.

실행: python3 tools/build.py
결과: challenge-30days/saju-webapp/index.html (외부 파일 의존 없음, 폰트만 CDN)

가격·주문 링크는 아래 CONFIG 한 곳에서만 고친다.
src 안의 {{KAKAO_URL}} · {{PRICE_15P}} · {{PRICE_100P}} 자리표시자가 빌드 때 채워진다.
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "src"

# ---- 판매 상품 설정 (여기만 고치면 사이트 전체에 반영) ----
CONFIG = {
    "KAKAO_URL": "https://pf.kakao.com/_FTqDX",  # 카카오톡 채널 '대운박사'
    # ① 유입용 — 15P 정밀 리포트 (가격 표기)
    "PRICE_BASIC": "9,900",      # 2027 정미년 재물운 15P 정밀 리포트
    # ② 업셀용 — 프리미엄 운세 분석(1인) · 2인 정밀 궁합(두 사람). 서로 다른 상품, 가격 숫자 없이 상담 안내
    "CONSULT_LABEL": "맞춤 구성 · 상담 시 별도 안내",
}

HEAD = """<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>대운박사 · 2027 정미년 내 재물운 1분 무료 사주</title>
<meta name="description" content="대운박사(운영: 대운컴퍼니)의 사주·운세 리포트. 생년월일시로 만세력 원국을 세우고 재물 흐름과 2027 정미년 운세를 읽어 드립니다. 무료 1분 사주, 24절기 정밀 계산. 분석서 3종 — 2027 정미년 재물운 15P 정밀 리포트 {{PRICE_BASIC}}원 · 프리미엄 운세 분석(100P+, 1인 심층) · 2인 정밀 궁합(120P+) — 맞춤 상품 견적은 상담 시 안내.">
<meta name="theme-color" content="#0E1013">
<meta property="og:title" content="대운박사 · 2027 정미년 내 재물운 1분 무료 사주">
<meta property="og:description" content="대운박사(대운컴퍼니)의 사주 여덟 자와 정미년의 기운으로 읽는 2027 재물운. 15P 정밀 리포트({{PRICE_BASIC}}원) · 프리미엄 운세 분석(100P+) · 2인 정밀 궁합(120P+) 3종. 맞춤 상품 견적은 상담 시 안내.">
<meta property="og:type" content="website">
<meta name="robots" content="index, follow">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='12' fill='%230E1013'/%3E%3Ctext x='32' y='42' font-family='serif' font-size='26' fill='%23C8A96A' text-anchor='middle'%3E%E4%B8%81%E6%9C%AA%3C/text%3E%3C/svg%3E">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Serif+KR:wght@300;400;500;600;700&display=swap">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.min.css">
<style>
__CSS__
</style>
</head>
<body>
"""

TAIL = """
</body>
</html>
"""

TOKEN = re.compile(r"\{\{([A-Z0-9_]+)\}\}")


def fill(text: str, where: str) -> str:
    """{{KEY}} 자리표시자를 CONFIG 값으로 바꾼다. 모르는 키는 빌드 실패."""
    def sub(m):
        key = m.group(1)
        if key not in CONFIG:
            raise SystemExit(f"!! {where}: 알 수 없는 자리표시자 {{{{{key}}}}}")
        return CONFIG[key]

    out = TOKEN.sub(sub, text)
    if "{{" in out:
        raise SystemExit(f"!! {where}: 채워지지 않은 자리표시자가 남았습니다")
    return out


def main():
    body = (SRC / "body.html").read_text(encoding="utf-8")
    css = (SRC / "styles.css").read_text(encoding="utf-8")

    def inline(m):
        name = m.group(1)
        code = (SRC / name).read_text(encoding="utf-8").strip()
        return "<script>\n" + code + "\n</script>"

    body = re.sub(r'<script src="src/([^"]+)"></script>', inline, body)
    out = HEAD.replace("__CSS__", css.strip()) + body + TAIL
    out = fill(out, "index.html")
    dest = ROOT / "index.html"
    dest.write_text(out, encoding="utf-8")
    print("built", dest, len(out), "bytes")
    print("kakao:", CONFIG["KAKAO_URL"], "| 15P:", CONFIG["PRICE_BASIC"] + "원",
          "| 1:1 상담:", CONFIG["CONSULT_LABEL"])


if __name__ == "__main__":
    main()
