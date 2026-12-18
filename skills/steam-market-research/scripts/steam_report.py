"""steam_collect.py가 만든 CSV들을 장르(태그 묶음)별로 비교하는 마크다운 표를 만든다.

판매량은 공개되지 않으므로 리뷰 수 × 배율(기본 30~60)로 구간 추정한다. 자세한 정의는 references/metrics.md.

예:
  python steam_report.py --data <작업 폴더>/data
  python steam_report.py --data <작업 폴더>/data --only incremental,idler --md <작업 폴더>/reports/2026-12-15.md
"""
import argparse
import csv
import datetime as dt
import glob
import json
import os
import statistics
import sys


def load(path):
    """CSV 한 파일을 읽어 숫자 열을 변환한 목록으로 돌려준다."""
    rows = []
    with open(path, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            r["release"] = dt.date.fromisoformat(r["release_date"]) if r["release_date"] else None
            r["price"] = float(r["price_usd"]) if r["price_usd"] else None
            r["free"] = r["is_free"] == "1"
            # 리뷰 요약이 없으면 10개 미만으로 보고 숫자 계산에서는 0으로 둔다.
            r["rev"] = int(r["reviews"]) if r["reviews"] else 0
            r["rev_known"] = bool(r["reviews"])
            r["pct"] = int(r["review_pct"]) if r["review_pct"] else None
            rows.append(r)
    return rows


def pctl(values, q):
    """값 목록의 q 분위수(0~1). 비어 있으면 0."""
    if not values:
        return 0
    s = sorted(values)
    k = (len(s) - 1) * q
    lo, hi = int(k), min(int(k) + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (k - lo)


def money(v):
    """달러 금액을 짧게 쓴다(K/M)."""
    if v >= 1e6:
        return f"${v / 1e6:.1f}M"
    if v >= 1e3:
        return f"${v / 1e3:.0f}K"
    return f"${v:.0f}"


def share(n, d):
    """비율을 백분율 문자열로 쓴다."""
    return f"{100 * n / d:.0f}%" if d else "-"


def summarize(rows, mature_cutoff, lo, hi):
    """한 묶음의 공급·성과·쏠림 지표를 계산한다. 성과 지표는 출시 후 충분히 지난(성숙) 유료 게임만 쓴다."""
    paid = [r for r in rows if not r["free"] and r["price"]]
    mature = [r for r in paid if r["release"] and r["release"] <= mature_cutoff]
    revs = [r["rev"] for r in mature]
    # 총매출(정가 기준) 추정 = 리뷰 × 배율 × 정가. 낮은 배율과 높은 배율로 구간을 만든다.
    gross_lo = [r["rev"] * lo * r["price"] for r in mature]
    gross_hi = [r["rev"] * hi * r["price"] for r in mature]
    top10 = sum(sorted(gross_lo, reverse=True)[:10])
    by_year = {}
    for r in rows:
        if r["release"]:
            by_year[r["release"].year] = by_year.get(r["release"].year, 0) + 1
    pcts = [r["pct"] for r in mature if r["pct"] is not None]
    return {
        "n": len(rows), "free": len(rows) - len(paid), "mature": len(mature),
        "by_year": by_year,
        "ge10": sum(1 for r in mature if r["rev"] >= 10),
        "ge100": sum(1 for r in mature if r["rev"] >= 100),
        "ge1000": sum(1 for r in mature if r["rev"] >= 1000),
        "rev_med": pctl(revs, 0.5), "rev_p90": pctl(revs, 0.9),
        "gross_med": (pctl(gross_lo, 0.5), pctl(gross_hi, 0.5)),
        "gross_p90": (pctl(gross_lo, 0.9), pctl(gross_hi, 0.9)),
        "gross_sum": (sum(gross_lo), sum(gross_hi)),
        "top10_share": top10 / sum(gross_lo) if sum(gross_lo) else 0,
        "price_med": pctl([r["price"] for r in paid], 0.5),
        "pct_med": pctl(pcts, 0.5),
        "top": sorted(mature, key=lambda r: r["rev"], reverse=True)[:5],
    }


def main():
    """CSV들을 읽어 묶음별 비교 표와 상위 게임 목록을 출력한다."""
    # Windows 콘솔(cp949)에서 특수 문자가 든 게임 이름 때문에 멈추지 않게 한다.
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="Steam 태그 묶음별 시장 비교 표")
    ap.add_argument("--data", required=True, help="steam_collect.py 결과의 data 폴더")
    ap.add_argument("--only", help="쉼표로 구분한 CSV 이름(확장자 없이)만 본다")
    ap.add_argument("--ratio-low", type=float, default=30, help="리뷰 1개당 판매 수 낮은 추정(기본 30)")
    ap.add_argument("--ratio-high", type=float, default=60, help="리뷰 1개당 판매 수 높은 추정(기본 60)")
    ap.add_argument("--mature-days", type=int, default=90, help="성과 지표에 넣을 최소 출시 경과 일수(기본 90)")
    ap.add_argument("--md", help="마크다운을 이 파일에도 저장한다")
    args = ap.parse_args()

    files = sorted(glob.glob(os.path.join(args.data, "*.csv")))
    if args.only:
        keep = {s.strip() for s in args.only.split(",")}
        files = [f for f in files if os.path.splitext(os.path.basename(f))[0] in keep]
    if not files:
        sys.exit("CSV가 없다: " + args.data)

    today = dt.date.today()
    cutoff = today - dt.timedelta(days=args.mature_days)
    out = []
    groups = []
    for f in files:
        name = os.path.splitext(os.path.basename(f))[0]
        meta_path = os.path.splitext(f)[0] + ".meta.json"
        meta = json.load(open(meta_path, encoding="utf-8")) if os.path.exists(meta_path) else {}
        groups.append((meta.get("label", name), meta, summarize(load(f), cutoff, args.ratio_low, args.ratio_high)))

    periods = {(m.get("since"), m.get("until")) for _, m, _ in groups}
    out.append(f"# Steam 태그 묶음 비교 ({today})")
    out.append("")
    out.append(f"- 출시 기간: {', '.join(f'{a} ~ {b}' for a, b in periods)}")
    out.append(f"- 성과 지표: 출시 {args.mature_days}일 이상 지난 유료 게임만(기준일 {cutoff})")
    out.append(f"- 판매 추정: 리뷰 × {args.ratio_low:g}~{args.ratio_high:g}. 총매출은 정가 기준이며 실제 개발사 수령액은 할인·지역 가격·환불·세금·스팀 수수료로 대략 그 절반 이하다")
    out.append("- 리뷰 요약이 없는 게임(대개 리뷰 10개 미만)은 리뷰 0으로 계산한다")
    out.append("")
    out.append("## 공급과 성과")
    out.append("| 묶음 | 출시 | 무료 | 성숙 유료 | 리뷰 10+ | 100+ | 1000+ | 리뷰 중앙값 | 리뷰 상위10% | 정가 중앙값 | 긍정률 중앙값 |")
    out.append("|---|---|---|---|---|---|---|---|---|---|---|")
    for label, _, s in groups:
        m = s["mature"]
        out.append(f"| {label} | {s['n']} | {s['free']} | {m} | {share(s['ge10'], m)} | {share(s['ge100'], m)} | {share(s['ge1000'], m)} "
                   f"| {s['rev_med']:.0f} | {s['rev_p90']:.0f} | ${s['price_med']:.2f} | {s['pct_med']:.0f}% |")
    out.append("")
    out.append("## 추정 총매출(정가 기준, 성숙 유료 게임)")
    out.append("| 묶음 | 중앙값 | 상위 10% 경계 | 합계 | 상위 10개 몫 |")
    out.append("|---|---|---|---|---|")
    for label, _, s in groups:
        g = lambda t: f"{money(t[0])}~{money(t[1])}"
        out.append(f"| {label} | {g(s['gross_med'])} | {g(s['gross_p90'])} | {g(s['gross_sum'])} | {s['top10_share'] * 100:.0f}% |")
    out.append("")
    years = sorted({y for _, _, s in groups for y in s["by_year"]})
    out.append("## 연도별 출시 수")
    out.append("| 묶음 | " + " | ".join(str(y) for y in years) + " |")
    out.append("|---|" + "---|" * len(years))
    for label, _, s in groups:
        out.append(f"| {label} | " + " | ".join(str(s["by_year"].get(y, 0)) for y in years) + " |")
    out.append("")
    out.append("## 묶음별 리뷰 상위 5개(성숙 유료)")
    for label, _, s in groups:
        out.append(f"- **{label}**: " + "; ".join(f"{r['name']}({r['release_date'][:7]}, ${r['price']:.2f}, 리뷰 {r['rev']:,})" for r in s["top"]))
    text = "\n".join(out)
    print(text)
    if args.md:
        os.makedirs(os.path.dirname(os.path.abspath(args.md)), exist_ok=True)
        with open(args.md, "w", encoding="utf-8") as f:
            f.write(text + "\n")


if __name__ == "__main__":
    main()
