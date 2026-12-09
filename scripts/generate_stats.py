import datetime
import html
import json
import os
import urllib.request

TOKEN = os.environ["GITHUB_TOKEN"]
USERNAME = os.environ["GITHUB_USERNAME"]

QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            contributionCount
            date
          }
        }
      }
    }
  }
}
"""

def fetch_calendar():
    now = datetime.datetime.now(datetime.timezone.utc)
    start = (now - datetime.timedelta(days=366)).strftime("%Y-%m-%dT00:00:00Z")
    end = now.strftime("%Y-%m-%dT23:59:59Z")
    payload = json.dumps({
        "query": QUERY,
        "variables": {"login": USERNAME, "from": start, "to": end}
    }).encode("utf-8")

    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "stats-svg-generator"
        }
    )
    with urllib.request.urlopen(req) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    days = []
    for week in cal["weeks"]:
        for d in week["contributionDays"]:
            days.append((d["date"], int(d["contributionCount"])))
    days.sort(key=lambda x: x[0])
    return cal["totalContributions"], days

def compute_metrics(days):
    today_str = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
    filtered = [(dt, cnt) for dt, cnt in days if dt <= today_str]

    current_streak = 0
    idx = len(filtered) - 1
    if idx >= 0 and filtered[idx][1] == 0 and idx - 1 >= 0 and filtered[idx - 1][1] > 0:
        idx -= 1
    while idx >= 0 and filtered[idx][1] > 0:
        current_streak += 1
        idx -= 1

    best_streak = 0
    best_start = best_end = None
    run = 0
    run_start = None
    for dt, cnt in filtered:
        if cnt > 0:
            if run == 0:
                run_start = dt
            run += 1
            if run > best_streak:
                best_streak = run
                best_start = run_start
                best_end = dt
        else:
            run = 0
            run_start = None

    def fmt_date(d_str):
        if not d_str:
            return "-"
        dt = datetime.datetime.strptime(d_str, "%Y-%m-%d")
        return dt.strftime("%b %-d") if os.name != "nt" else dt.strftime("%b %#d")

    longest_range = f"{fmt_date(best_start)} \u2014 {fmt_date(best_end)}" if best_streak > 0 else "\u2014"

    total_days = len(filtered)
    active_days = sum(1 for _, c in filtered if c > 0)
    active_pct = int(round((active_days / total_days) * 100)) if total_days else 0

    best_day_cnt = 0
    best_day_date = None
    for dt, cnt in filtered:
        if cnt > best_day_cnt:
            best_day_cnt = cnt
            best_day_date = dt

    total_contrib = sum(c for _, c in filtered)
    avg_active = f"{(total_contrib / active_days):.1f}" if active_days else "0.0"

    now = datetime.datetime.now(datetime.timezone.utc)
    months = []
    for offset in range(11, -1, -1):
        y = now.year
        m = now.month - offset
        while m <= 0:
            m += 12
            y -= 1
        key = f"{y:04d}-{m:02d}"
        label = datetime.date(y, m, 1).strftime("%b")[0]
        months.append([key, label, 0])

    month_map = {m[0]: m for m in months}
    for dt, cnt in filtered:
        ym = dt[:7]
        if ym in month_map:
            month_map[ym][2] += cnt

    return {
        "current_streak": current_streak,
        "longest_streak": best_streak,
        "longest_range": longest_range,
        "total_contrib": total_contrib,
        "active_days": active_days,
        "total_days": total_days,
        "active_pct": active_pct,
        "best_day_cnt": best_day_cnt,
        "best_day_date": fmt_date(best_day_date) if best_day_date else "\u2014",
        "avg_active": avg_active,
        "months": months,
    }

def render_svg(m):
    user_esc = html.escape(USERNAME)
    bars_svg = []
    max_val = max([x[2] for x in m["months"]] + [1])
    start_x = 34
    step_x = 58
    bar_w = 24
    base_y = 445
    max_h = 85

    for i, (_, label, val) in enumerate(m["months"]):
        bx = start_x + i * step_x
        bh = int(round((val / max_val) * max_h)) if val > 0 else 3
        by = base_y - bh
        color = "#3fb950" if val > 0 else "#21262d"
        bars_svg.append(
            f'<rect x="{bx}" y="{by}" width="{bar_w}" height="{bh}" rx="3" fill="{color}" />'
        )
        if val > 0:
            bars_svg.append(
                f'<text x="{bx + bar_w/2}" y="{by - 6}" text-anchor="middle" fill="#e6edf3" font-size="11" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">{val}</text>'
            )
        bars_svg.append(
            f'<text x="{bx + bar_w/2}" y="{base_y + 18}" text-anchor="middle" fill="#8b949e" font-size="11" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">{html.escape(label)}</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="740" height="500" viewBox="0 0 740 500">
  <rect x="0" y="0" width="740" height="500" rx="10" fill="#0d1117" stroke="#30363d" />
  <circle cx="22" cy="20" r="6" fill="#ff5f56" />
  <circle cx="40" cy="20" r="6" fill="#ffbd2e" />
  <circle cx="58" cy="20" r="6" fill="#27c93f" />
  <text x="370" y="24" text-anchor="middle" fill="#8b949e" font-size="12" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">{user_esc}@github: ~ $ ./stats.sh</text>
  <line x1="0" y1="38" x2="740" y2="38" stroke="#21262d" />

  <rect x="18" y="52" width="344" height="96" rx="8" fill="#161b22" stroke="#30363d" />
  <text x="32" y="74" fill="#8b949e" font-size="13" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">$ current streak</text>
  <text x="32" y="112" fill="#3fb950" font-size="30" font-weight="700" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">{m["current_streak"]}</text>
  <text x="72" y="112" fill="#8b949e" font-size="14" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">days</text>
  <text x="32" y="135" fill="#6e7681" font-size="12" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">\u2014</text>

  <rect x="378" y="52" width="344" height="96" rx="8" fill="#161b22" stroke="#30363d" />
  <text x="392" y="74" fill="#8b949e" font-size="13" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">$ longest streak</text>
  <text x="392" y="112" fill="#e6edf3" font-size="30" font-weight="700" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">{m["longest_streak"]}</text>
  <text x="444" y="112" fill="#8b949e" font-size="14" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">days</text>
  <text x="392" y="135" fill="#6e7681" font-size="12" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">{html.escape(m["longest_range"])}</text>

  <rect x="18" y="160" width="344" height="96" rx="8" fill="#161b22" stroke="#30363d" />
  <text x="32" y="182" fill="#8b949e" font-size="13" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">$ contributions</text>
  <text x="32" y="220" fill="#e6edf3" font-size="30" font-weight="700" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">{m["total_contrib"]}</text>
  <text x="32" y="243" fill="#6e7681" font-size="12" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">in the last year</text>

  <rect x="378" y="160" width="344" height="96" rx="8" fill="#161b22" stroke="#30363d" />
  <text x="392" y="182" fill="#8b949e" font-size="13" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">$ active days</text>
  <text x="392" y="220" fill="#e6edf3" font-size="30" font-weight="700" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">{m["active_days"]}</text>
  <text x="442" y="220" fill="#8b949e" font-size="14" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">/ {m["total_days"]}</text>
  <text x="392" y="243" fill="#6e7681" font-size="12" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">{m["active_pct"]}% of the year</text>

  <rect x="18" y="268" width="344" height="96" rx="8" fill="#161b22" stroke="#30363d" />
  <text x="32" y="290" fill="#8b949e" font-size="13" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">$ best day</text>
  <text x="32" y="328" fill="#e6edf3" font-size="30" font-weight="700" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">{m["best_day_cnt"]}</text>
  <text x="32" y="351" fill="#6e7681" font-size="12" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">{html.escape(m["best_day_date"])}</text>

  <rect x="378" y="268" width="344" height="96" rx="8" fill="#161b22" stroke="#30363d" />
  <text x="392" y="290" fill="#8b949e" font-size="13" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">$ avg / active day</text>
  <text x="392" y="328" fill="#e6edf3" font-size="30" font-weight="700" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">{html.escape(m["avg_active"])}</text>
  <text x="392" y="351" fill="#6e7681" font-size="12" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">contributions</text>

  <rect x="18" y="376" width="704" height="108" rx="8" fill="#161b22" stroke="#30363d" />
  <text x="32" y="396" fill="#8b949e" font-size="12" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">$ contributions / month</text>
  {"".join(bars_svg)}
</svg>
"""

def main():
    _, days = fetch_calendar()
    metrics = compute_metrics(days)
    svg = render_svg(metrics)
    with open("stats.svg", "w", encoding="utf-8") as f:
        f.write(svg)

if __name__ == "__main__":
    main()
