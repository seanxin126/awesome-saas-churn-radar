#!/usr/bin/env python3
"""
Weekly SaaS Churn Radar report generator.
Reads verified B2B buying intent signals from a local JSON file or fetches live
from the Apify SignalRadar Actor, then writes a formatted Markdown report.
"""

import argparse
import json
import os
import sys
import urllib.request
import re
from collections import defaultdict
from datetime import datetime, timezone

APIFY_SYNC_URL = (
    "https://api.apify.com/v2/acts/"
    "seanxin~b2b-buying-intent-pain-radar/run-sync-get-dataset-items"
)


# --- Draft quality gate (not committed) -------------------------------------
# A signal only counts as a *buyer* signal if the author is seeking or leaving
# a tool. Generic discussion that merely mentions a niche word (e.g. "email
# deliverability is a pain") is dropped from the public weekly report.
# Tools whose users plausibly switch to another SaaS. Extend via --competitors.
DEFAULT_COMPETITORS = "HubSpot,Datadog,Apollo.io,Instantly,Airtable,Notion"
EXTRA_TRACKED_TOOLS = ["Lemlist", "Smartlead", "Mailchimp", "Klaviyo", "Parallels", "Kagi"]
TRACKED_COMPETITORS = [c.strip().lower() for c in DEFAULT_COMPETITORS.split(",")] + [
    c.lower() for c in EXTRA_TRACKED_TOOLS
]

# The author is evaluating / leaving a tool (first person or explicit ask).
AUTHOR_INTENT = [
    r"\b(i|we)('m| am| are|'re| have| 've)?\s+(been\s+)?(currently\s+)?(looking\s+for|switching|moving|migrating|considering|evaluating)\b",
    r"\b(any|best|good|cheaper)\s+alternatives?\b",
    r"\blooking\s+for\s+(an?\s+)?[\w.\s]{0,30}?alternatives?\b",
    r"\bswitch(ing|ed)?\s+(from|away\s+from)\s+\w+",
    r"\b(too|getting|so)\s+expensive\b",
    r"\bprice\s+(hike|increase)\b",
    r"\brenewal\b.{0,60}\b(increase|hike|2x|double)",
    r"\bsubscription\s+(just\s+)?expired\b",
    r"\b(cancel(l)?ed|cancelling)\s+(my|our)\b",
]


def mentions_tracked_tool(text: str) -> bool:
    return any(re.search(r"\b" + re.escape(c) + r"\b", text) for c in TRACKED_COMPETITORS)


def is_buyer_signal(item: dict) -> bool:
    """Buyer signal = names a tracked SaaS tool AND the author is seeking or
    leaving a tool. Topical mentions ("email deliverability is a pain") and
    generic "X is an alternative to Y" product news do not qualify."""
    text = f"{item.get('title') or ''} {item.get('snippet') or ''}".lower()
    if not mentions_tracked_tool(text):
        return False
    return any(re.search(p, text) for p in AUTHOR_INTENT)


def add_tracked_tools(competitors: list[str]) -> None:
    for c in competitors:
        c = c.strip().lower()
        if c and c not in TRACKED_COMPETITORS:
            TRACKED_COMPETITORS.append(c)


def dedupe_by_thread(items: list[dict]) -> list[dict]:
    """Keep the highest-scored item per discussion title (HN returns one row per comment)."""
    seen: dict[str, dict] = {}
    for item in items:
        key = re.sub(r"\s+", " ", str(item.get("title") or item.get("url") or "")).strip().lower()
        if key not in seen:
            seen[key] = item
    return list(seen.values())
# ---------------------------------------------------------------------------


def fetch_from_apify(token: str, competitors: list[str], days_back: int = 7) -> list[dict]:
    """Fetch live signals from SignalRadar Apify Actor."""
    payload = json.dumps({
        "competitors": competitors,
        "nicheKeywords": ["cold email", "deliverability", "cold outreach", "crm", "observability", "saas"],
        "sources": ["hackernews", "reddit_rss", "github_issues", "devto"],
        "subreddits": ["SaaS", "sales", "coldemail", "Observability", "CRMSoftware"],
        "daysBack": days_back,
        "minIntentScore": 3,
        "maxResults": 50,
    }).encode("utf-8")

    req = urllib.request.Request(
        f"{APIFY_SYNC_URL}?token={token}",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read().decode("utf-8"))


def render_markdown(items: list[dict], generated_date: str) -> str:
    """Filter, sort, and render qualified intent signals as Markdown."""
    scored = [x for x in items if isinstance(x, dict) and int(x.get("intentScore", 0)) >= 3]
    scored.sort(key=lambda x: int(x.get("intentScore", 0)), reverse=True)
    qualified = dedupe_by_thread([x for x in scored if is_buyer_signal(x)])
    dropped = len(scored) - len(qualified)

    grouped: dict[str, list[dict]] = defaultdict(list)
    for item in qualified:
        cat = str(item.get("painCategory") or "general")
        grouped[cat].append(item)

    lines = [
        f"# SaaS Churn Radar Report ({generated_date})",
        "",
        f"Total qualified switching/pain signals (`intentScore >= 3`): **{len(qualified)}**",
        "",
    ]
    if dropped:
        lines.append(
            f"_{dropped} scored item(s) hidden: duplicate thread or no buyer-intent phrase "
            "(alternative / switching / looking for / too expensive / renewal / cancel ...)._"
        )
    if not qualified:
        lines.extend(["_No buyer-intent signals found this week._", ""])
    lines.extend([
        "> Powered by [SignalRadar on Apify Store](https://apify.com/seanxin/b2b-buying-intent-pain-radar)",
        "",
        "## Summary Table",
        "",
        "| Score | Category | Source | Title | Link |",
        "| :---: | :--- | :--- | :--- | :--- |",
    ])

    for item in qualified:
        score = item.get("intentScore", "-")
        cat = str(item.get("painCategory") or "general").replace("|", "\\|")
        src = str(item.get("source") or "unknown").replace("|", "\\|")
        title = str(item.get("title") or "Untitled").replace("|", "\\|").replace("\n", " ")[:90]
        url = str(item.get("url") or "")
        link_md = f"[View Thread]({url})" if url else "-"
        lines.append(f"| **{score}/5** | `{cat}` | {src} | {title} | {link_md} |")

    lines.extend(["", "## Signals by Pain Category", ""])
    for cat in sorted(grouped.keys()):
        lines.append(f"### `{cat}` ({len(grouped[cat])})")
        lines.append("")
        for item in grouped[cat]:
            score = item.get("intentScore", "-")
            title = str(item.get("title") or "Untitled").replace("\n", " ")
            url = str(item.get("url") or "")
            snippet = str(item.get("snippet") or "").strip().replace("\n", " ")[:240]
            angle = str(item.get("safeReplyAngle") or "").strip().replace("\n", " ")
            lines.append(f"- **[{score}/5] {title}** ({item.get('source', 'unknown')})")
            if snippet:
                lines.append(f"  > {snippet}")
            if angle:
                lines.append(f"  - `safeReplyAngle`: {angle}")
            if url:
                lines.append(f"  - Source: {url}")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate SaaS Churn Radar Markdown report.")
    parser.add_argument("--input", help="Path to local JSON array of signals.")
    parser.add_argument("--fetch", action="store_true", help="Fetch live signals from Apify using APIFY_TOKEN.")
    parser.add_argument("--output", required=True, help="Output Markdown file path.")
    parser.add_argument(
        "--competitors",
        default="HubSpot,Datadog,Apollo.io,Instantly,Airtable,Notion",
        help="Comma-separated competitor names when using --fetch.",
    )
    args = parser.parse_args()

    add_tracked_tools(args.competitors.split(","))

    if args.fetch:
        token = os.environ.get("APIFY_TOKEN", "").strip()
        if not token:
            print("Error: APIFY_TOKEN environment variable is required with --fetch.", file=sys.stderr)
            return 1
        competitors = [c.strip() for c in args.competitors.split(",") if c.strip()]
        items = fetch_from_apify(token, competitors)
    elif args.input:
        with open(args.input, "r", encoding="utf-8") as f:
            items = json.load(f)
    else:
        print("Error: Provide either --input <path> or --fetch.", file=sys.stderr)
        return 1


    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    md = render_markdown(items, today)

    out_dir = os.path.dirname(os.path.abspath(args.output))
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(md)

    print(f"Wrote {len(md)} bytes to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
