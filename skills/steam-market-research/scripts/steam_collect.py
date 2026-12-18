"""Steam 상점 태그 검색 결과를 모아 CSV로 저장한다.

표준 라이브러리만 쓴다. 공개 상점 검색 결과(출시일, 가격, 상위 태그, 리뷰 요약)만 읽고, 로그인·API 키가 필요 없다.

예:
  python steam_collect.py --tags "Incremental" --since 2023-12-15 --out <작업 폴더>
  python steam_collect.py --tags "Roguelike Deckbuilder" --indie --since 2023-12-15 --out <폴더>
  python steam_collect.py --find-tag deck          # 태그 이름 찾기
"""
import argparse
import csv
import datetime as dt
import difflib
import html
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

USER_AGENT = "steam-market-research/0.1"
SEARCH_URL = "https://store.steampowered.com/search/results/?"
TAGS_URL = "https://store.steampowered.com/tagdata/populartags/english"
INDIE_TAG_ID = 492
PAGE_SIZE = 100

CSV_FIELDS = ["appid", "name", "release_date", "release_raw", "price_usd", "price_now_usd", "discount_pct", "is_free",
              "reviews", "review_pct", "review_label", "has_indie_tag", "top_tags", "url"]


def fetch(url, retries=4):
    """URL을 읽어 문자열로 돌려준다. 429·5xx는 점점 길게 기다리며 다시 시도한다."""
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and attempt < retries:
                time.sleep(5 * (2 ** attempt))
                continue
            raise
        except urllib.error.URLError:
            if attempt < retries:
                time.sleep(5 * (2 ** attempt))
                continue
            raise


def load_tags(cache_dir, refresh=False):
    """Steam 인기 태그 목록(이름 → ID)을 읽는다. 하루 동안 캐시를 쓴다."""
    path = os.path.join(cache_dir, "tags.json")
    if not refresh and os.path.exists(path) and time.time() - os.path.getmtime(path) < 86400:
        with open(path, encoding="utf-8") as f:
            tags = json.load(f)
    else:
        tags = json.loads(fetch(TAGS_URL))
        os.makedirs(cache_dir, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(tags, f, ensure_ascii=False, indent=1)
    return {t["name"]: int(t["tagid"]) for t in tags}


def resolve_tags(names, tag_map):
    """쉼표로 구분한 태그 이름(또는 숫자 ID)을 ID 목록으로 바꾼다. 모르는 이름이면 비슷한 이름을 알려 주고 끝낸다."""
    lower = {k.lower(): v for k, v in tag_map.items()}
    ids = []
    for raw in [n.strip() for n in names.split(",") if n.strip()]:
        if raw.isdigit():
            ids.append(int(raw))
        elif raw.lower() in lower:
            ids.append(lower[raw.lower()])
        else:
            near = difflib.get_close_matches(raw, list(tag_map), n=5, cutoff=0.5)
            sys.exit(f"모르는 태그: {raw!r}. 비슷한 태그: {near}")
    return ids


def parse_date(text):
    """검색 결과의 출시일 문구를 날짜로 바꾼다. 'Coming soon', 'Q1 2027'처럼 날짜가 아니면 None."""
    text = text.strip()
    for fmt, day1 in (("%b %d, %Y", False), ("%d %b, %Y", False), ("%B %d, %Y", False), ("%b %Y", True), ("%B %Y", True), ("%Y", True)):
        try:
            return dt.datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None


def parse_money(text):
    """'$4.99' 같은 가격 문구를 숫자로 바꾼다. 읽을 수 없으면 None."""
    m = re.search(r"([\d,]+(?:\.\d+)?)", text or "")
    return float(m.group(1).replace(",", "")) if m else None


def parse_row(row, id_to_name):
    """검색 결과 한 줄(HTML)을 사전으로 바꾼다. 게임이 아니면(번들·패키지) None."""
    m = re.search(r'data-ds-appid="(\d+)"', row)
    if not m or 'data-ds-bundleid' in row or 'data-ds-packageid' in row:
        return None
    appid = int(m.group(1))
    name = html.unescape(re.search(r'<span class="title">(.*?)</span>', row, re.S).group(1)).strip()
    rel_m = re.search(r'search_released[^>]*>\s*(.*?)\s*</div>', row, re.S)
    release_raw = html.unescape(rel_m.group(1)).strip() if rel_m else ""
    release = parse_date(release_raw)

    tag_m = re.search(r'data-ds-tagids="\[([\d,]*)\]"', row)
    tag_ids = [int(t) for t in tag_m.group(1).split(",") if t] if tag_m else []

    price_list = price_now = None
    discount = 0
    is_free = False
    final_m = re.search(r'class="discount_final_price[^"]*">\s*(.*?)\s*</div>', row, re.S)
    orig_m = re.search(r'class="discount_original_price">\s*(.*?)\s*</div>', row, re.S)
    disc_m = re.search(r'data-discount="(\d+)"', row)
    if final_m:
        final_text = html.unescape(final_m.group(1))
        if "free" in final_text.lower():
            is_free, price_list, price_now = True, 0.0, 0.0
        else:
            price_now = parse_money(final_text)
            price_list = parse_money(html.unescape(orig_m.group(1))) if orig_m else price_now
            discount = int(disc_m.group(1)) if disc_m else 0

    reviews = review_pct = None
    review_label = ""
    rev_m = re.search(r'search_review_summary[^"]*"\s+data-tooltip-html="([^"]*)"', row)
    if rev_m:
        tip = html.unescape(rev_m.group(1))
        review_label = tip.split("<br>")[0].strip()
        pct_m = re.search(r"(\d+)%", tip)
        cnt_m = re.search(r"of the ([\d,]+) user review", tip)
        review_pct = int(pct_m.group(1)) if pct_m else None
        reviews = int(cnt_m.group(1).replace(",", "")) if cnt_m else None

    return {
        "appid": appid,
        "name": name,
        "release_date": release.isoformat() if release else "",
        "release_raw": release_raw,
        "price_usd": "" if price_list is None else f"{price_list:.2f}",
        "price_now_usd": "" if price_now is None else f"{price_now:.2f}",
        "discount_pct": discount,
        "is_free": int(is_free),
        # 리뷰 요약이 없으면(보통 리뷰 10개 미만) 빈칸으로 둔다.
        "reviews": "" if reviews is None else reviews,
        "review_pct": "" if review_pct is None else review_pct,
        "review_label": review_label,
        "has_indie_tag": int(INDIE_TAG_ID in tag_ids),
        "top_tags": "|".join(id_to_name.get(t, str(t)) for t in tag_ids),
        "url": f"https://store.steampowered.com/app/{appid}/",
        "_date": release,
    }


def search_page(tag_ids, start):
    """태그 검색 한 쪽(최대 100개)을 읽어 (전체 개수, 줄 목록)을 돌려준다."""
    q = urllib.parse.urlencode({
        "tags": ",".join(str(t) for t in tag_ids), "category1": 998, "sort_by": "Released_DESC",
        "start": start, "count": PAGE_SIZE, "infinite": 1, "cc": "us", "l": "english", "ignore_preferences": 1,
    })
    data = json.loads(fetch(SEARCH_URL + q))
    rows = re.split(r'(?=<a href="https://store\.steampowered\.com/)', data.get("results_html", ""))[1:]
    return int(data.get("total_count", 0)), rows


def collect(tag_ids, since, until, delay, id_to_name, max_pages):
    """출시일 내림차순으로 쪽을 넘기며 [since, until] 안의 게임을 모은다. 한 쪽 전체가 since보다 오래되면 멈춘다."""
    games, seen = [], set()
    start, pages, total = 0, 0, None
    stats = {"no_date": 0, "future": 0}
    while True:
        total, rows = search_page(tag_ids, start)
        pages += 1
        if not rows:
            break
        in_window_or_newer = 0
        for row in rows:
            g = parse_row(row, id_to_name)
            if not g or g["appid"] in seen:
                continue
            seen.add(g["appid"])
            d = g["_date"]
            if d is None:
                stats["no_date"] += 1
                in_window_or_newer += 1
                continue
            if d > until:
                stats["future"] += 1
                in_window_or_newer += 1
                continue
            if d >= since:
                games.append(g)
                in_window_or_newer += 1
        print(f"  쪽 {pages}: {start}~{start + len(rows)} / {total}, 누적 {len(games)}개", file=sys.stderr)
        start += len(rows)
        if in_window_or_newer == 0 or start >= total or (max_pages and pages >= max_pages):
            break
        time.sleep(delay)
    return total, games, stats


def lookup(names, out_dir, delay, id_to_name):
    """게임 이름마다 상점 검색 첫 결과 몇 개를 읽어 출력하고 lookup.csv에 저장한다(레퍼런스·경쟁작 확인용)."""
    found = []
    for name in names:
        q = urllib.parse.urlencode({"term": name, "category1": 998, "start": 0, "count": 3, "infinite": 1,
                                    "cc": "us", "l": "english", "ignore_preferences": 1})
        data = json.loads(fetch(SEARCH_URL + q))
        rows = re.split(r'(?=<a href="https://store\.steampowered\.com/)', data.get("results_html", ""))[1:]
        # infinite 모드는 count를 무시하므로 앞의 3개만 쓴다.
        games = [g for g in (parse_row(r, id_to_name) for r in rows) if g][:3]
        if not games:
            print(f"{name}\t(검색 결과 없음)")
        for i, g in enumerate(games):
            g["query"] = name
            found.append(g)
            mark = "*" if i == 0 else " "
            print(f"{mark} {name} → {g['name']} | {g['release_date'] or g['release_raw']} | ${g['price_usd'] or '-'} "
                  f"| 리뷰 {g['reviews'] or '<10'} ({g['review_pct'] or '-'}%) | {g['top_tags']}")
        time.sleep(delay)
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "lookup.csv")
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["query"] + CSV_FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(found)
    print(f"→ {path}", file=sys.stderr)


def slug(text):
    """파일 이름에 쓸 수 있게 바꾼다."""
    return re.sub(r"[^a-z0-9+]+", "-", text.lower()).strip("-")


def main():
    """명령줄 인자를 읽고 태그 묶음마다 CSV와 실행 기록을 저장한다."""
    # Windows 콘솔(cp949)에서 한자·특수 문자가 든 게임 이름 때문에 멈추지 않게 한다.
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="Steam 태그 검색 결과를 CSV로 모은다")
    ap.add_argument("--tags", help="태그 묶음. 묶음은 ';'로, 한 묶음 안의 AND 조건은 ','로 구분. 예: \"Incremental;Idler;Roguelike Deckbuilder\"")
    ap.add_argument("--indie", action="store_true", help="모든 묶음에 Indie 태그 조건을 더한다")
    ap.add_argument("--since", help="출시일 시작(YYYY-MM-DD)")
    ap.add_argument("--until", help="출시일 끝(YYYY-MM-DD, 기본 오늘)")
    ap.add_argument("--out", help="결과 폴더(git에서 제외된 작업 폴더)")
    ap.add_argument("--delay", type=float, default=1.5, help="요청 사이 대기 초(기본 1.5)")
    ap.add_argument("--max-pages", type=int, default=0, help="묶음당 최대 쪽 수(시험용, 0 = 제한 없음)")
    ap.add_argument("--find-tag", help="태그 이름 일부로 태그를 찾는다")
    ap.add_argument("--lookup", help="게임 이름을 ';'로 구분해 검색 결과를 본다. 예: \"Loop Hero;Reus 2\"")
    args = ap.parse_args()

    cache_dir = os.path.join(args.out or ".", "cache")
    tag_map = load_tags(cache_dir)
    id_to_name = {v: k for k, v in tag_map.items()}

    if args.find_tag:
        for name, tid in sorted(tag_map.items()):
            if args.find_tag.lower() in name.lower():
                print(f"{tid}\t{name}")
        return

    if args.lookup:
        lookup([n.strip() for n in args.lookup.split(";") if n.strip()], args.out or ".", args.delay, id_to_name)
        return

    if not (args.tags and args.since and args.out):
        ap.error("--tags, --since, --out이 필요하다")
    since = dt.date.fromisoformat(args.since)
    until = dt.date.fromisoformat(args.until) if args.until else dt.date.today()
    os.makedirs(os.path.join(args.out, "data"), exist_ok=True)

    for group in [g.strip() for g in args.tags.split(";") if g.strip()]:
        ids = resolve_tags(group, tag_map)
        if args.indie and INDIE_TAG_ID not in ids:
            ids.append(INDIE_TAG_ID)
        label = "+".join(id_to_name.get(i, str(i)) for i in ids)
        print(f"[{label}] 수집 시작 ({since} ~ {until})", file=sys.stderr)
        total, games, stats = collect(ids, since, until, args.delay, id_to_name, args.max_pages)

        name = slug(label)
        csv_path = os.path.join(args.out, "data", f"{name}.csv")
        with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=CSV_FIELDS, extrasaction="ignore")
            w.writeheader()
            w.writerows(games)
        meta = {
            "label": label, "tag_ids": ids, "since": since.isoformat(), "until": until.isoformat(),
            "collected_at": dt.datetime.now().isoformat(timespec="seconds"), "search_total_all_time": total,
            "games_in_window": len(games), "skipped_no_date": stats["no_date"], "skipped_future": stats["future"],
            "source": "store.steampowered.com/search (cc=us, l=english)",
        }
        with open(os.path.join(args.out, "data", f"{name}.meta.json"), "w", encoding="utf-8") as f:
            json.dump(meta, f, ensure_ascii=False, indent=1)
        print(f"[{label}] {len(games)}개 → {csv_path}", file=sys.stderr)
        time.sleep(args.delay)


if __name__ == "__main__":
    main()
