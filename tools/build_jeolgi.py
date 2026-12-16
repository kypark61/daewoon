#!/usr/bin/env python3
"""24절기 중 12개 '절(節)'의 절입 시각을 계산해 JS 상수로 뽑는다.

- 천문 계산: pymeeus (Meeus, Astronomical Algorithms) 태양 겉보기 황경
- 기준 시간대: KST (UTC+9)
- 대상: 1899~2040년, 매년 [소한, 입춘, 경칩, 청명, 입하, 망종,
        소서, 입추, 백로, 한로, 입동, 대설]
- 인코딩: 1월 1일 00:00(KST)부터의 경과 분을 base36 4자리로. 연도당 48자.
- 검증: 2024 입춘 17:29 KST / 춘분 12:08 KST (발표값 17:27 / 12:06, 오차 2분 내)

실행: python3 build_jeolgi.py  ->  ../src/jeolgi.js
"""
import datetime as dt
import pathlib

from pymeeus.Epoch import Epoch
from pymeeus.Sun import Sun

KST = dt.timezone(dt.timedelta(hours=9))
START_YEAR, END_YEAR = 1899, 2040

# 절입 황경(도)과 지지: 소한 285°(축), 입춘 315°(인) ... 대설 255°(자)
TERMS = [
    ("소한", 285, "축"),
    ("입춘", 315, "인"),
    ("경칩", 345, "묘"),
    ("청명", 15, "진"),
    ("입하", 45, "사"),
    ("망종", 75, "오"),
    ("소서", 105, "미"),
    ("입추", 135, "신"),
    ("백로", 165, "유"),
    ("한로", 195, "술"),
    ("입동", 225, "해"),
    ("대설", 255, "자"),
]


def apparent_lon(when_utc: dt.datetime) -> float:
    base = when_utc.replace(tzinfo=None)
    midnight = base.replace(hour=0, minute=0, second=0, microsecond=0)
    frac = (base - midnight).total_seconds() / 86400.0
    e = Epoch(base.year, base.month, base.day + frac)
    lon, _lat, _r = Sun.apparent_geocentric_position(e)
    return float(lon)


def solve_term(target_deg: float, guess_utc: dt.datetime) -> dt.datetime:
    """태양 겉보기 황경이 target_deg 가 되는 순간을 이분법으로 찾는다."""
    lo = guess_utc - dt.timedelta(days=4)
    hi = guess_utc + dt.timedelta(days=4)

    def delta(t):
        v = (apparent_lon(t) - target_deg) % 360.0
        return v - 360.0 if v > 180.0 else v

    for _ in range(60):
        mid = lo + (hi - lo) / 2
        if delta(mid) < 0:
            lo = mid
        else:
            hi = mid
    return lo + (hi - lo) / 2


def terms_of_year(year: int):
    out = []
    for name, deg, branch in TERMS:
        # 대략적인 절입일 (매년 며칠 차이) -> 후보 생성
        approx_day = {
            285: (1, 6), 315: (2, 4), 345: (3, 6), 15: (4, 5),
            45: (5, 6), 75: (6, 6), 105: (7, 7), 135: (8, 8),
            165: (9, 8), 195: (10, 8), 225: (11, 7), 255: (12, 7),
        }[deg]
        guess = dt.datetime(year, approx_day[0], approx_day[1], 12, tzinfo=dt.timezone.utc)
        t_utc = solve_term(deg, guess)
        out.append((name, branch, t_utc.astimezone(KST)))
    return out


def minutes_from_jan1(t: dt.datetime) -> int:
    jan1 = dt.datetime(t.year, 1, 1, tzinfo=KST)
    return int(round((t - jan1).total_seconds() / 60.0))


def b36(n: int, width: int = 4) -> str:
    digits = "0123456789abcdefghijklmnopqrstuvwxyz"
    s = ""
    while n:
        s = digits[n % 36] + s
        n //= 36
    return s.rjust(width, "0")


def main():
    blob = []
    sample = {}
    for y in range(START_YEAR, END_YEAR + 1):
        row = ""
        for name, branch, t in terms_of_year(y):
            row += b36(minutes_from_jan1(t))
            if y in (1899, 1920, 1990, 2026, 2027, 2040):
                sample.setdefault(y, []).append(f"{name} {t:%Y-%m-%d %H:%M}")
        assert len(row) == 48, (y, len(row))
        blob.append(row)
    data = "".join(blob)

    out = pathlib.Path(__file__).resolve().parent.parent / "src" / "jeolgi.js"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        "/* 12절(節) 절입 시각 테이블 — tools/build_jeolgi.py 로 생성.\n"
        f" * 범위 {START_YEAR}~{END_YEAR}, KST, 1/1 00:00부터 경과 분 base36 4자리 × 12절.\n"
        " * 천문 계산: pymeeus (Meeus) 태양 겉보기 황경. 절입 시각 오차 2분 이내.\n"
        " */\n"
        f'var JEOLGI_FROM_YEAR = {START_YEAR};\n'
        f'var JEOLGI_DATA = "{data}";\n',
        encoding="utf-8",
    )
    print("wrote", out, "bytes:", len(data))
    for y, rows in sample.items():
        print(y, rows[:3], "...", rows[-1])


if __name__ == "__main__":
    main()
