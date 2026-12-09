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

    if "errors" in data:
        raise RuntimeError(f"GraphQL error: {data['errors']}")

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
            return "\u2014"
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

    date_start = filtered[0][0] if filtered else ""
    date_end = filtered[-1][0] if filtered else ""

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
        "best_day_iso": best_day_date or "\u2014",
        "avg_active": avg_active,
        "months": months,
        "date_start": date_start,
        "date_end": date_end,
        "filtered_days": filtered,
    }

def render_stats_svg(m):
    user_esc = html.escape(USERNAME)
    bars_svg = []
    max_val = max([x[2] for x in m["months"]] + [1])
    start_x = 36
    step_x = 57.5
    bar_w = 24
    base_y = 632
    max_h = 112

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
                f'<text x="{bx + bar_w/2:.1f}" y="{by - 6}" text-anchor="middle" fill="#e6edf3" font-size="11" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">{val}</text>'
            )
        bars_svg.append(
            f'<text x="{bx + bar_w/2:.1f}" y="{base_y + 18}" text-anchor="middle" fill="#8b949e" font-size="11" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">{html.escape(label)}</text>'
        )

    cur_str_len = len(str(m["current_streak"]))
    cur_unit_x = 32 + cur_str_len * 20 + 8

    long_str_len = len(str(m["longest_streak"]))
    long_unit_x = 392 + long_str_len * 20 + 8

    act_str_len = len(str(m["active_days"]))
    act_unit_x = 392 + act_str_len * 20 + 8

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="740" height="682" viewBox="0 0 740 682">
  <rect x="0.5" y="0.5" width="739" height="681" rx="10" fill="#0d1117" stroke="#30363d" />
  <circle cx="22" cy="20" r="6" fill="#ff5f56" />
  <circle cx="40" cy="20" r="6" fill="#ffbd2e" />
  <circle cx="58" cy="20" r="6" fill="#27c93f" />
  <text x="370" y="24" text-anchor="middle" fill="#8b949e" font-size="12" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">{user_esc}@github: ~ $ ./stats.sh</text>
  <line x1="0" y1="38" x2="740" y2="38" stroke="#21262d" />

  <rect x="18" y="54" width="344" height="104" rx="8" fill="#161b22" stroke="#30363d" />
  <text x="32" y="77" fill="#8b949e" font-size="13" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">$ current streak</text>
  <text x="32" y="117" fill="#3fb950" font-size="30" font-weight="700" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">{m["current_streak"]}</text>
  <text x="{cur_unit_x}" y="117" fill="#8b949e" font-size="14" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">days</text>
  <text x="32" y="143" fill="#6e7681" font-size="12" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">\u2014</text>

  <rect x="378" y="54" width="344" height="104" rx="8" fill="#161b22" stroke="#30363d" />
  <text x="392" y="77" fill="#8b949e" font-size="13" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">$ longest streak</text>
  <text x="392" y="117" fill="#e6edf3" font-size="30" font-weight="700" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">{m["longest_streak"]}</text>
  <text x="{long_unit_x}" y="117" fill="#8b949e" font-size="14" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">days</text>
  <text x="392" y="143" fill="#6e7681" font-size="12" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">{html.escape(m["longest_range"])}</text>

  <rect x="18" y="170" width="344" height="104" rx="8" fill="#161b22" stroke="#30363d" />
  <text x="32" y="193" fill="#8b949e" font-size="13" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">$ contributions</text>
  <text x="32" y="233" fill="#e6edf3" font-size="30" font-weight="700" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">{m["total_contrib"]}</text>
  <text x="32" y="259" fill="#6e7681" font-size="12" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">in the last year</text>

  <rect x="378" y="170" width="344" height="104" rx="8" fill="#161b22" stroke="#30363d" />
  <text x="392" y="193" fill="#8b949e" font-size="13" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">$ active days</text>
  <text x="392" y="233" fill="#e6edf3" font-size="30" font-weight="700" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">{m["active_days"]}</text>
  <text x="{act_unit_x}" y="233" fill="#8b949e" font-size="14" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">/ {m["total_days"]}</text>
  <text x="392" y="259" fill="#6e7681" font-size="12" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">{m["active_pct"]}% of the year</text>

  <rect x="18" y="286" width="344" height="104" rx="8" fill="#161b22" stroke="#30363d" />
  <text x="32" y="309" fill="#8b949e" font-size="13" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">$ best day</text>
  <text x="32" y="349" fill="#e6edf3" font-size="30" font-weight="700" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">{m["best_day_cnt"]}</text>
  <text x="32" y="375" fill="#6e7681" font-size="12" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">{html.escape(m["best_day_date"])}</text>

  <rect x="378" y="286" width="344" height="104" rx="8" fill="#161b22" stroke="#30363d" />
  <text x="392" y="309" fill="#8b949e" font-size="13" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">$ avg / active day</text>
  <text x="392" y="349" fill="#e6edf3" font-size="30" font-weight="700" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">{html.escape(m["avg_active"])}</text>
  <text x="392" y="375" fill="#6e7681" font-size="12" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">contributions</text>

  <rect x="18" y="402" width="704" height="262" rx="8" fill="#161b22" stroke="#30363d" />
  <text x="32" y="424" fill="#8b949e" font-size="12" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">$ contributions / month</text>
  {"".join(bars_svg)}
</svg>
"""

def render_heatmap_svg(m):
    user_esc = html.escape(USERNAME)
    day_map = {dt: cnt for dt, cnt in m["filtered_days"]}
    if not m["filtered_days"]:
        return render_stats_svg(m)

    first_dt = datetime.datetime.strptime(m["filtered_days"][0][0], "%Y-%m-%d").date()
    last_dt = datetime.datetime.strptime(m["filtered_days"][-1][0], "%Y-%m-%d").date()
    offset_sun = (first_dt.weekday() + 1) % 7
    grid_start = first_dt - datetime.timedelta(days=offset_sun)
    total_days_span = (last_dt - grid_start).days + 1
    num_weeks = (total_days_span + 6) // 7

    cell = 11
    gap = 3
    step = cell + gap
    origin_x = 58
    origin_y = 84

    palette = ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"]
    max_c = max([m["best_day_cnt"], 1])

    rects = []
    month_labels = []
    seen_months = set()

    for w in range(num_weeks):
        x = origin_x + w * step
        wk_date = grid_start + datetime.timedelta(days=w * 7)
        ym = wk_date.strftime("%Y-%m")
        if ym not in seen_months and wk_date <= last_dt:
            seen_months.add(ym)
            month_labels.append(
                f'<text x="{x}" y="72" fill="#8b949e" font-size="11" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">{wk_date.strftime("%b")}</text>'
            )
        for d in range(7):
            cur = grid_start + datetime.timedelta(days=w * 7 + d)
            if cur > last_dt:
                continue
            y = origin_y + d * step
            cnt = day_map.get(cur.strftime("%Y-%m-%d"), 0)
            if cnt == 0:
                lvl = 0
            else:
                ratio = cnt / max_c
                lvl = 1 if ratio <= 0.25 else (2 if ratio <= 0.5 else (3 if ratio <= 0.75 else 4))
            rects.append(
                f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2" fill="{palette[lvl]}" />'
            )

    width = max(860, origin_x + num_weeks * step + 28)
    height = 248

    legend_x_start = width - 165
    legend_boxes = []
    for idx_c, col in enumerate(palette):
        legend_boxes.append(
            f'<rect x="{legend_x_start + 34 + idx_c * 14}" y="185" width="11" height="11" rx="2" fill="{col}" />'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
  <rect x="0.5" y="0.5" width="{width-1}" height="{height-1}" rx="10" fill="#0d1117" stroke="#30363d" />
  <circle cx="22" cy="20" r="6" fill="#ff5f56" />
  <circle cx="40" cy="20" r="6" fill="#ffbd2e" />
  <circle cx="58" cy="20" r="6" fill="#27c93f" />
  <text x="{width/2}" y="24" text-anchor="middle" fill="#8b949e" font-size="12" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">{user_esc}@github: ~/contributions --graph</text>
  <line x1="0" y1="38" x2="{width}" y2="38" stroke="#21262d" />

  {"".join(month_labels)}
  <text x="24" y="{origin_y + step + 9}" fill="#8b949e" font-size="11" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">Mon</text>
  <text x="24" y="{origin_y + 3*step + 9}" fill="#8b949e" font-size="11" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">Wed</text>
  <text x="24" y="{origin_y + 5*step + 9}" fill="#8b949e" font-size="11" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">Fri</text>

  {"".join(rects)}

  <text x="{legend_x_start}" y="194" fill="#8b949e" font-size="11" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">Less</text>
  {"".join(legend_boxes)}
  <text x="{legend_x_start + 34 + 5*14 + 4}" y="194" fill="#8b949e" font-size="11" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">More</text>

  <text x="24" y="214" fill="#e6edf3" font-size="12" font-family="ui-monospace, SFMono-Regular, Menlo, monospace"><tspan fill="#3fb950" font-weight="700">{m["total_contrib"]}</tspan> contributions in the last year</text>
  <text x="{width - 24}" y="214" text-anchor="end" fill="#8b949e" font-size="12" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">{html.escape(m["date_start"])} \u2192 {html.escape(m["date_end"])}</text>

  <text x="24" y="233" fill="#8b949e" font-size="12" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">current streak <tspan fill="#39d353" font-weight="700">{m["current_streak"]}</tspan> days \u00b7 longest <tspan fill="#39d353" font-weight="700">{m["longest_streak"]}</tspan> days</text>
  <text x="{width - 24}" y="233" text-anchor="end" fill="#8b949e" font-size="12" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">best day <tspan fill="#39d353" font-weight="700">{m["best_day_cnt"]}</tspan> on {html.escape(m["best_day_iso"])}</text>
</svg>
"""

def main():
    _, days = fetch_calendar()
    metrics = compute_metrics(days)
    with open("stats.svg", "w", encoding="utf-8") as f:
        f.write(render_stats_svg(metrics))
    with open("contrib-heatmap.svg", "w", encoding="utf-8") as f:
        f.write(render_heatmap_svg(metrics))

if __name__ == "__main__":
    main()
