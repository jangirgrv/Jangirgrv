from pathlib import Path


def build_scroll_motion_html(repo_dir: Path) -> str:
    ascii_svg = (repo_dir / "avi-ascii.svg").read_text(encoding="utf-8")
    stats_svg = (repo_dir / "stats.svg").read_text(encoding="utf-8")
    heatmap_svg = (repo_dir / "contrib-heatmap.svg").read_text(encoding="utf-8")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>jangirgrv — GitHub Profile</title>
  <style>
    * {{
      box-sizing: border-box;
    }}
    html {{
      scroll-behavior: smooth;
    }}
    body {{
      margin: 0;
      padding: 32px 20px 140px;
      background: #0d1117;
      color: #e6edf3;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
    }}
    .readme-box {{
      max-width: 896px;
      margin: 0 auto;
      padding: 24px 28px 36px;
      border: 1px solid #30363d;
      border-radius: 6px;
      background: #0d1117;
    }}
    h2.cmd-heading,
    h3.cmd-heading {{
      text-align: center;
      font-weight: 600;
      padding-bottom: 10px;
      margin: 8px 0 18px;
      border-bottom: 1px solid #21262d;
    }}
    h2.cmd-heading {{
      font-size: 20px;
    }}
    h2.cmd-heading code,
    h3.cmd-heading code {{
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      background: rgba(110, 118, 129, 0.25);
      padding: 4px 10px;
      border-radius: 6px;
      font-size: 0.92em;
    }}
    .split-table {{
      width: 100%;
      table-layout: fixed;
      border-collapse: collapse;
      margin-bottom: 26px;
    }}
    .split-table td {{
      border: 1px solid #30363d;
      padding: 10px;
      vertical-align: top;
      text-align: center;
    }}
    .col-left {{
      width: 36%;
    }}
    .col-right {{
      width: 64%;
    }}
    .svg-wrap svg,
    .heatmap-wrap svg {{
      width: 100%;
      height: auto;
      display: block;
    }}
    .heatmap-wrap {{
      margin: 14px 0 28px;
    }}
    .footer-block {{
      text-align: center;
      margin-top: 12px;
    }}
    .role-line {{
      font-weight: 600;
      font-size: 14px;
      margin: 12px 0 14px;
      color: #e6edf3;
    }}
    .gh-badge {{
      display: inline-flex;
      align-items: center;
      gap: 6px;
      background: #161b22;
      border: 1px solid #30363d;
      color: #ffffff;
      text-decoration: none;
      font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
      font-size: 11px;
      font-weight: 700;
      letter-spacing: 0.8px;
      padding: 6px 12px;
    }}

    /* Silky bidirectional scroll motion without altering layout/size */
    [data-motion] {{
      --offset-y: 14px;
      --drift-y: 0px;
      opacity: 0;
      transform: translate3d(0, calc(var(--offset-y) + var(--drift-y)), 0) scale(0.995);
      transition:
        transform 1.1s cubic-bezier(0.22, 1, 0.36, 1),
        opacity 0.9s cubic-bezier(0.22, 1, 0.36, 1);
      will-change: transform, opacity;
    }}
    [data-motion].is-active {{
      --offset-y: 0px;
      opacity: 1;
      transform: translate3d(0, var(--drift-y), 0) scale(1);
      transition:
        transform 0.18s linear,
        opacity 0.9s cubic-bezier(0.22, 1, 0.36, 1);
    }}
    [data-motion].is-entering {{
      transition:
        transform 1.1s cubic-bezier(0.22, 1, 0.36, 1),
        opacity 0.9s cubic-bezier(0.22, 1, 0.36, 1);
    }}
    [data-motion].is-gone-top {{
      --offset-y: -16px;
      opacity: 0.08;
      transform: translate3d(0, calc(var(--offset-y) + var(--drift-y)), 0) scale(0.993);
      transition:
        transform 1.0s cubic-bezier(0.22, 1, 0.36, 1),
        opacity 0.8s cubic-bezier(0.22, 1, 0.36, 1);
    }}
    .stagger-1 {{
      transition-delay: 0.08s;
    }}
  </style>
</head>
<body>
  <div class="readme-box">
    <h2 class="cmd-heading" data-motion data-drift="3"><code>jangirgrv@github ~ $ whoami Gaurav Jangir</code></h2>

    <table class="split-table">
      <tr>
        <td class="col-left">
          <div class="svg-wrap" data-motion data-drift="6">
            {ascii_svg}
          </div>
        </td>
        <td class="col-right">
          <div class="svg-wrap stagger-1" data-motion data-drift="9">
            {stats_svg}
          </div>
        </td>
      </tr>
    </table>

    <h2 class="cmd-heading" data-motion data-drift="4"><code>jangirgrv@github ~ $ ./contributions.sh</code></h2>

    <div class="heatmap-wrap" data-motion data-drift="7">
      {heatmap_svg}
    </div>

    <div class="footer-block" data-motion data-drift="3">
      <h3 class="cmd-heading"><code>jangirgrv@github ~ $ ./links.sh</code></h3>
      <div class="role-line">DevOps Engineer | Cloud (AWS, Azure) | Linux &amp; CI/CD</div>
      <a class="gh-badge" href="https://github.com/jangirgrv" target="_blank" rel="noopener">GITHUB · JANGIRGRV</a>
    </div>
  </div>

  <script>
    const items = Array.from(document.querySelectorAll("[data-motion]")).map((el) => ({{
      el,
      driftMax: parseFloat(el.dataset.drift || "5"),
      currentDrift: 0,
      wasActive: false,
    }}));

    let lastTime = performance.now();

    function updateStates(now) {{
      const dt = Math.min(0.05, Math.max(0.001, (now - lastTime) / 1000));
      lastTime = now;
      const smoothFactor = 1 - Math.exp(-8.5 * dt);

      const vh = window.innerHeight || document.documentElement.clientHeight;
      const enterThreshold = vh * 0.94;
      const exitTopThreshold = 28;

      for (const item of items) {{
        const rect = item.el.getBoundingClientRect();
        const centerNorm = (rect.top + rect.height * 0.5) / vh - 0.5;
        const targetDrift = Math.max(
          -item.driftMax,
          Math.min(item.driftMax, centerNorm * item.driftMax * 1.25)
        );
        item.currentDrift += (targetDrift - item.currentDrift) * smoothFactor;
        item.el.style.setProperty("--drift-y", `${{item.currentDrift.toFixed(2)}}px`);

        if (rect.bottom < exitTopThreshold) {{
          item.el.classList.remove("is-active", "is-entering");
          item.el.classList.add("is-gone-top");
          item.wasActive = false;
        }} else if (rect.top <= enterThreshold && rect.bottom >= exitTopThreshold) {{
          item.el.classList.remove("is-gone-top");
          if (!item.wasActive) {{
            item.el.classList.add("is-entering");
            requestAnimationFrame(() => {{
              item.el.classList.add("is-active");
            }});
            setTimeout(() => item.el.classList.remove("is-entering"), 1150);
            item.wasActive = true;
          }} else {{
            item.el.classList.add("is-active");
          }}
        }} else if (rect.top > enterThreshold) {{
          item.el.classList.remove("is-active", "is-gone-top", "is-entering");
          item.wasActive = false;
        }}
      }}
    }}

    function loop(now) {{
      updateStates(now);
      window.requestAnimationFrame(loop);
    }}

    window.requestAnimationFrame(loop);
  </script>
</body>
</html>
"""


def main() -> None:
    repo_dir = Path(__file__).resolve().parent.parent
    out_file = repo_dir / "scroll-motion-preview.html"
    out_file.write_text(build_scroll_motion_html(repo_dir), encoding="utf-8")
    print(f"Polished preview generated: {out_file}")


if __name__ == "__main__":
    main()
