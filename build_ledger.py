#!/usr/bin/env python3
"""Build /ledger/ : the live Graveyard Ledger count and every verdict that has aired.

    python3 build_ledger.py

Reads CHANNEL/ledger/ledger.csv through the same loader the video's ledger card uses
(ledger/make_ledger_card.py), so the page and the card always agree for the same date.
Only rows whose air date is today or earlier are published; a verdict never ships early.
Run daily (launchd com.backtestgraveyard.ledgerpage); the page says which date it was built.
"""
import importlib.util
import sys
from datetime import date
from pathlib import Path

from build_pages import BASE_URL, CHANNEL, ROOT, YT_CHANNEL, e, page

spec = importlib.util.spec_from_file_location("make_ledger_card", CHANNEL / "ledger/make_ledger_card.py")
mlc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mlc)

BUCKET_LABEL = {"DEAD": "Buried", "HALF": "Half-true", "KEEPER": "Survived",
                "METHOD": "Method (not counted)"}


def main():
    today = date.today()
    _, live = mlc.load(today.isoformat())
    live = [r for r in live if r["status"] == "aired"]  # the loader's date filter alone admits unaired rows
    counted = [r for r in live if r["bucket"] in mlc.COUNTED]
    tested = len(counted)
    buried = sum(r["bucket"] == "DEAD" for r in counted)
    half = sum(r["bucket"] == "HALF" for r in counted)
    survived = sum(r["bucket"] == "KEEPER" for r in counted)
    asof = f"{today.strftime('%B')} {today.day}, {today.year}"

    items = []
    for r in sorted(live, key=lambda r: (r["date"], int(r["episode"])), reverse=True):
        d = date.fromisoformat(r["date"])
        title = e(r["strategy"])
        if r["video_id"]:
            title = f'<a href="https://www.youtube.com/watch?v={e(r["video_id"])}">{title}</a>'
        items.append(
            f'<li><strong>{title}</strong> <span class="cap">{e(BUCKET_LABEL[r["bucket"]])}'
            f' &middot; verdict: {e(r["stamp"])} &middot; aired {d.strftime("%b")} {d.day}, {d.year}</span>'
            f'<span class="cap">{e(r["headline"])}</span></li>')

    url = f"{BASE_URL}/ledger/"
    desc = (f"{tested} trading strategies tested, {buried} buried, {survived} survived, as of {asof}. "
            "Every verdict and the number behind it.")
    body = f"""<p class="crumb"><a href="/">&larr; Links &amp; corrections</a></p>
<h1>The Graveyard Ledger</h1>
<p class="sub">Every strategy <a href="{YT_CHANNEL}">The Backtest Graveyard</a> has put on the bench,
with the verdict and the number that decided it. Built {e(asof)}.</p>
<p><strong>{tested}</strong> tested &middot; <strong>{buried}</strong> buried &middot;
<strong>{half}</strong> half-true &middot; <strong>{survived}</strong> survived</p>
<p class="cap">Buried: the edge was not there, or did not survive costs. Half-true: something real, but not the
way it is sold. Method episodes teach how to test, so they are listed but not counted. Only episodes that
have already aired are listed. The count on a video's ledger card is a snapshot from the month it was built;
this page is the current one. Not financial advice.</p>
<h2>Every verdict, newest first</h2>
<ul>
{chr(10).join(items)}
</ul>"""
    (ROOT / "ledger").mkdir(exist_ok=True)
    (ROOT / "ledger/index.html").write_text(
        page(f"The Graveyard Ledger: {tested} Strategies Tested, {buried} Buried | The Backtest Graveyard",
             desc, url, body))

    sm = ROOT / "sitemap.xml"
    s = sm.read_text()
    entry = f"  <url><loc>{url}</loc><lastmod>{today.isoformat()}</lastmod></url>\n"
    if url in s:
        i = s.index(f"  <url><loc>{url}</loc>")
        j = s.index("\n", i) + 1
        s = s[:i] + entry + s[j:]
    else:
        s = s.replace("</urlset>", entry + "</urlset>")
    sm.write_text(s)
    print(f"ledger page: {tested} tested, {buried} buried, {half} half, {survived} survived "
          f"({len(live)} rows listed) as of {today}")


if __name__ == "__main__":
    sys.exit(main())
