"""Render Collegentic Devpost section banners as looping GIFs.

Style follows the app: navy structure, orange for highlights, the Maintanker
display face for titles, Inter for text, and the blueprint grid from the
architecture diagrams. The loop animates a research-style progress bar.
"""
import base64
import math
import subprocess
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).parent
FRAMES = ROOT / "frames"
OUT = ROOT / "out"
N_FRAMES = 40
FPS = 12


def data_uri(path, mime):
    return f"data:{mime};base64," + base64.b64encode(Path(path).read_bytes()).decode()


LOGO = data_uri(ROOT / "logo.png", "image/png")
FONT = data_uri(ROOT / "Maintanker.ttf", "font/ttf")

NAVY = "#06234C"
NAVY_DEEP = "#04193A"
ORANGE = "#FD6302"
ORANGE_SOFT = "#FFB27A"
INK_SOFT = "#B9C7DD"
SUCCESS = "#3FA873"

BASE_CSS = f"""
@font-face {{ font-family: 'Maintanker'; src: url('{FONT}') format('truetype'); }}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
html, body {{ width: var(--w); height: var(--h); overflow: hidden; font-family: 'Inter', sans-serif; }}
body {{
  background:
    radial-gradient(ellipse 560px 320px at 85% 40%, rgba(253,99,2,.13), transparent 70%),
    linear-gradient(rgba(120,150,200,.09) 1px, transparent 1px) 0 0 / 40px 40px,
    linear-gradient(90deg, rgba(120,150,200,.09) 1px, transparent 1px) 0 0 / 40px 40px,
    linear-gradient(180deg, {NAVY} 0%, {NAVY_DEEP} 100%);
}}
.brand {{ display: flex; align-items: center; gap: 12px; color: #fff; }}
.brand img {{ width: 38px; height: 38px; border-radius: 8px; }}
.brand .name {{ font-family: 'Maintanker'; font-size: 24px; letter-spacing: .02em; }}
.pill {{ margin-left: 6px; padding: 3px 12px; border: 1.5px solid rgba(253,99,2,.7); border-radius: 999px;
  color: {ORANGE_SOFT}; font-size: 14px; font-weight: 600; letter-spacing: .08em; }}
.bar {{ position: absolute; left: 64px; right: 64px; bottom: 26px; height: 8px; border-radius: 99px;
  background: rgba(255,255,255,.10); overflow: hidden; }}
.bar i {{ display: block; height: 100%; width: calc(var(--fill) * 100%); border-radius: 99px;
  background: linear-gradient(90deg, {ORANGE}, {ORANGE_SOFT}); box-shadow: 0 0 14px rgba(253,99,2,.6); }}
.barlabel {{ position: absolute; right: 64px; bottom: 40px; font: 600 13px 'Inter'; color: {INK_SOFT};
  letter-spacing: .06em; text-transform: uppercase; }}
.barlabel b {{ color: {ORANGE_SOFT}; }}
"""

SECTION_TMPL = """<!doctype html><html><head><meta charset="utf-8"><style>
{base}
.left {{ position: absolute; left: 64px; top: 46px; width: 800px; }}
h1 {{ font-family: 'Maintanker'; font-weight: normal; font-size: 74px; line-height: 1.02; color: #fff; margin-top: 20px; letter-spacing: .01em; }}
h1 .o {{ color: {orange}; }}
h1 .amp {{ font-family: 'Inter'; font-weight: 800; font-size: .8em; color: {ink}; }}
h2 {{ font-weight: 500; font-size: 23px; color: {ink}; margin-top: 10px; }}
.art {{ position: absolute; right: 74px; top: 34px; width: 280px; height: 200px; }}
.art svg {{ width: 100%; height: 100%; overflow: visible; }}
</style></head><body>
<div class="left">
  <div class="brand"><img src="{logo}"><span class="name">Collegentic</span><span class="pill">{num}</span></div>
  <h1>{title}</h1>
  <h2>{subtitle}</h2>
</div>
<div class="art">{svg}</div>
<div class="barlabel">{barlabel} <b class="pct"></b></div>
<div class="bar"><i></i></div>
<script>
window.setT = (t) => {{
  const r = document.documentElement.style;
  r.setProperty('--t', t);
  const fill = Math.min(1, t / 0.8);
  r.setProperty('--fill', fill);
  document.querySelector('.pct').textContent = Math.round(fill * 100) + '%';
  document.querySelectorAll('[data-at]').forEach(el => {{
    el.style.opacity = fill >= parseFloat(el.dataset.at) ? 1 : 0.18;
  }});
}};
</script>
</body></html>"""

S = f'fill="none" stroke="#FFFFFF" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"'
SO = f'fill="none" stroke="{ORANGE}" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"'
SS = f'fill="none" stroke="{INK_SOFT}" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"'

ICONS = {
    # stacked application folders with checks appearing
    "folders": f"""<svg viewBox="0 0 280 200">
      <rect x="40" y="20" width="200" height="44" rx="10" {SS}/><rect x="40" y="78" width="200" height="44" rx="10" {SS}/><rect x="40" y="136" width="200" height="44" rx="10" {SS}/>
      <path d="M62 42 H170 M62 100 H150 M62 158 H180" {S}/>
      <path data-at=".3" d="M202 40 l8 8 l14 -16" {SO}/><path data-at=".6" d="M202 98 l8 8 l14 -16" {SO}/><path data-at=".95" d="M202 156 l8 8 l14 -16" {SO}/>
    </svg>""",
    "tabs": f"""<svg viewBox="0 0 280 200">
      <rect x="20" y="40" width="240" height="150" rx="12" {S}/>
      <path d="M20 70 H260" {SS}/>
      <path d="M30 40 v-18 h50 v18 M86 40 v-18 h50 v18 M142 40 v-18 h50 v18 M198 40 v-18 h50 v18" {SS}/>
      <path d="M48 100 H140 M48 124 H200 M48 148 H120" {SS}/>
      <circle cx="214" cy="140" r="26" {SO}/><path d="M214 126 v16 l10 8" {SO}/>
    </svg>""",
    "flow": f"""<svg viewBox="0 0 280 200">
      <rect x="10" y="20" width="76" height="46" rx="10" {S}/><rect x="102" y="20" width="76" height="46" rx="10" {S}/><rect x="194" y="20" width="76" height="46" rx="10" {S}/>
      <path d="M86 43 H102 M178 43 H194" {SS}/>
      <path d="M232 66 V100 H48 V134" {SS}/>
      <rect x="10" y="134" width="260" height="50" rx="12" {SO}/>
      <path d="M34 159 H120" stroke="#fff" stroke-width="5" stroke-linecap="round"/><circle data-at=".9" cx="244" cy="159" r="9" fill="{ORANGE}"/>
    </svg>""",
    "agents": f"""<svg viewBox="0 0 280 200">
      <circle cx="140" cy="44" r="28" {SO}/><path d="M128 44 h24 M140 32 v24" {SO}/>
      <path d="M140 72 V96 M60 96 H220 M60 96 V120 M140 96 V120 M220 96 V120" {SS}/>
      <rect data-at=".25" x="24" y="120" width="72" height="56" rx="12" {S}/><rect data-at=".5" x="104" y="120" width="72" height="56" rx="12" {S}/><rect data-at=".75" x="184" y="120" width="72" height="56" rx="12" {S}/>
    </svg>""",
    "stack": f"""<svg viewBox="0 0 280 200">
      <path d="M140 20 L250 64 L140 108 L30 64 Z" {SO}/>
      <path d="M30 100 L140 144 L250 100" {S}/>
      <path d="M30 136 L140 180 L250 136" {SS}/>
    </svg>""",
    "source": f"""<svg viewBox="0 0 280 200">
      <rect x="30" y="20" width="150" height="170" rx="12" {S}/>
      <path d="M54 54 H156 M54 80 H140 M54 106 H150 M54 132 H120" {SS}/>
      <circle cx="196" cy="118" r="44" {SO}/><path d="M228 150 L262 184" {SO}/>
      <path d="M180 118 l10 10 l20 -22" stroke="#fff" stroke-width="5" fill="none" stroke-linecap="round" stroke-linejoin="round"/>
    </svg>""",
    "tests": f"""<svg viewBox="0 0 280 200">
      <rect x="30" y="16" width="220" height="172" rx="14" {S}/>
      <g data-at=".2"><path d="M56 54 l10 10 l18 -20" {SO}/><path d="M104 54 H220" {SS}/></g>
      <g data-at=".45"><path d="M56 96 l10 10 l18 -20" {SO}/><path d="M104 96 H200" {SS}/></g>
      <g data-at=".7"><path d="M56 138 l10 10 l18 -20" {SO}/><path d="M104 138 H212" {SS}/></g>
    </svg>""",
    "access": f"""<svg viewBox="0 0 280 200">
      <circle cx="140" cy="100" r="88" {S}/>
      <circle cx="140" cy="48" r="13" fill="{ORANGE}"/>
      <path d="M84 76 H196 M140 76 V124 L110 168 M140 124 L170 168" {SO}/>
    </svg>""",
    "bulb": f"""<svg viewBox="0 0 280 200">
      <path d="M140 14 a64 64 0 0 1 38 116 V152 H102 V130 a64 64 0 0 1 38 -116 Z" {S}/>
      <path d="M110 172 H170 M122 190 H158" {S}/>
      <path d="M120 84 l20 20 l20 -20 M140 104 V140" {SO}/>
    </svg>""",
    "caution": f"""<svg viewBox="0 0 280 200">
      <path d="M140 14 L258 190 H22 Z" {S}/>
      <path d="M140 74 V132" stroke="{ORANGE}" stroke-width="10" stroke-linecap="round"/><circle cx="140" cy="162" r="7" fill="{ORANGE}"/>
    </svg>""",
    "next": f"""<svg viewBox="0 0 280 200">
      <path d="M20 170 H260" {SS}/>
      <circle data-at=".2" cx="50" cy="170" r="10" fill="#fff"/><circle data-at=".45" cx="120" cy="170" r="10" fill="#fff"/><circle data-at=".7" cx="190" cy="170" r="10" fill="#fff"/>
      <path d="M50 160 L120 110 L190 70 L250 24" {SO}/><path d="M222 22 H252 V52" {SO}/>
    </svg>""",
    "launch": f"""<svg viewBox="0 0 280 200">
      <rect x="20" y="20" width="240" height="160" rx="14" {S}/>
      <path d="M20 54 H260" {SS}/><g fill="{INK_SOFT}"><circle cx="42" cy="37" r="5"/><circle cx="60" cy="37" r="5"/><circle cx="78" cy="37" r="5"/></g>
      <path d="M118 84 L178 118 L118 152 Z" fill="{ORANGE}"/>
    </svg>""",
    "map": f"""<svg viewBox="0 0 280 200">
      <path d="M60 50 L140 100 L220 40 M60 50 L80 160 L140 100 L210 160 M220 40 L210 160" {SS}/>
      <circle cx="60" cy="50" r="16" fill="{NAVY}" stroke="#fff" stroke-width="4.5"/><circle cx="220" cy="40" r="16" fill="{NAVY}" stroke="#fff" stroke-width="4.5"/>
      <circle cx="80" cy="160" r="16" fill="{NAVY}" stroke="#fff" stroke-width="4.5"/><circle cx="210" cy="160" r="16" fill="{NAVY}" stroke="#fff" stroke-width="4.5"/>
      <circle cx="140" cy="100" r="22" fill="{ORANGE}"/>
    </svg>""",
}

# name, number, title (HTML), subtitle, icon, bar label
SECTIONS = [
    ("01-overview", "01", "Overview", "One place for every deadline, essay and requirement.", "folders", "Application ready"),
    ("02-the-problem", "02", "The <span class='o'>Problem</span>", "One student, too many admissions pages.", "tabs", "Tabs closed"),
    ("03-features", "03", "Features <span class='amp'>&amp;</span> <span class='o'>Functionality</span>", "From a list of colleges to a clear next step.", "flow", "Next step ready"),
    ("04-how-it-works", "04", "How It <span class='o'>Works</span>", "One isolated agent session per college, all at once.", "agents", "Researching colleges"),
    ("05-technologies", "05", "Technologies <span class='o'>Used</span>", "Google ADK, Gemini, Gemma and one Cloud Run service.", "stack", "Deploying"),
    ("06-data-sources", "06", "Data <span class='o'>Sources</span>", "Official pages first, every requirement linked.", "source", "Sources checked"),
    ("07-essay-map", "07", "The Essay <span class='o'>Map</span>", "One draft, many prompts, connections made visible.", "map", "Drafts matched"),
    ("08-testing", "08", "Testing <span class='amp'>&amp;</span> <span class='o'>Results</span>", "158 code tests plus judged agent behavior evals.", "tests", "Tests passing"),
    ("09-accessibility", "09", "Accessibility <span class='amp'>&amp;</span> <span class='o'>Ease of Use</span>", "Calmer screens, plain language, one next step.", "access", "Clarity"),
    ("10-findings", "10", "Findings <span class='amp'>&amp;</span> <span class='o'>Learnings</span>", "How agents are orchestrated matters as much as the agents.", "bulb", "Lessons logged"),
    ("11-limitations", "11", "<span class='o'>Limitations</span>", "What Collegentic can't do yet.", "caution", "Known gaps"),
    ("12-whats-next", "12", "What's <span class='o'>Next</span>", "From a working prototype to a student's daily tool.", "next", "Roadmap"),
    ("13-try-it", "13", "Try It <span class='o'>Yourself</span>", "Hosted link, Demo Mode, or run it locally.", "launch", "Loading demo"),
]

HERO = f"""<!doctype html><html><head><meta charset="utf-8"><style>
{BASE_CSS}
.left {{ position: absolute; left: 64px; top: 62px; }}
.logo {{ display: flex; align-items: center; gap: 22px; }}
.logo img {{ width: 104px; height: 104px; border-radius: 18px; }}
.logo span {{ font-family: 'Maintanker'; font-size: 112px; color: #fff; line-height: 1; }}
.tag {{ color: #fff; font-weight: 700; font-size: 32px; margin-top: 18px; }}
.tag .o {{ color: {ORANGE}; }}
.sub {{ color: {INK_SOFT}; font-weight: 500; font-size: 21px; margin-top: 8px; }}
.card {{ position: absolute; right: 56px; top: 54px; width: 380px; background: rgba(255,255,255,.06);
  border: 1.5px solid rgba(255,255,255,.14); border-radius: 14px; padding: 16px 18px; }}
.card h4 {{ font: 700 13px 'Inter'; color: {INK_SOFT}; letter-spacing: .08em; text-transform: uppercase; margin-bottom: 10px; }}
.row {{ display: flex; align-items: center; gap: 10px; margin: 11px 0; }}
.dot {{ width: 26px; height: 26px; border-radius: 7px; flex-shrink: 0; }}
.cn {{ color: #fff; font: 600 15px 'Inter'; width: 118px; }}
.pb {{ flex: 1; height: 7px; background: rgba(255,255,255,.12); border-radius: 9px; overflow: hidden; }}
.pb i {{ display: block; height: 100%; background: {ORANGE}; border-radius: 9px; }}
.ok {{ width: 52px; text-align: right; font: 700 12px 'Inter'; color: {ORANGE_SOFT}; }}
.bar, .barlabel {{ display: none; }}
</style></head><body>
<div class="left">
  <div class="logo"><img src="{LOGO}"><span>Collegentic</span></div>
  <div class="tag">College applications, <span class="o">minus the busywork.</span></div>
  <div class="sub">AI agents research every deadline, so students can focus on the essays.</div>
</div>
<div class="card">
  <h4>Researching colleges</h4>
  <div class="row"><div class="dot" style="background:#A31F34"></div><div class="cn">College A</div><div class="pb"><i data-d="0"></i></div><div class="ok"></div></div>
  <div class="row"><div class="dot" style="background:#2774AE"></div><div class="cn">College B</div><div class="pb"><i data-d=".12"></i></div><div class="ok"></div></div>
  <div class="row"><div class="dot" style="background:#E84A27"></div><div class="cn">College C</div><div class="pb"><i data-d=".06"></i></div><div class="ok"></div></div>
  <div class="row"><div class="dot" style="background:#00843D"></div><div class="cn">College D</div><div class="pb"><i data-d=".2"></i></div><div class="ok"></div></div>
</div>
<script>
window.setT = (t) => {{
  document.documentElement.style.setProperty('--t', t);
  document.querySelectorAll('.pb i').forEach(el => {{
    const d = parseFloat(el.dataset.d);
    const f = Math.max(0, Math.min(1, (t - d) / 0.55));
    el.style.width = (f * 100) + '%';
    el.parentElement.nextElementSibling.textContent = f >= 1 ? 'DONE' : Math.round(f * 100) + '%';
  }});
}};
</script>
</body></html>"""

STAT_CARDS = [
    ("3.3M", "students applying to college for the first time"),
    ("89%", "of high school seniors report moderate to severe anxiety during their college search"),
    ("50%+", "of students rank college applications as their most stressful academic experience"),
]

STATS = f"""<!doctype html><html><head><meta charset="utf-8"><style>
{BASE_CSS}
.head {{ position: absolute; left: 56px; top: 30px; display: flex; align-items: center; gap: 16px; }}
.head h3 {{ font-family: 'Maintanker'; font-weight: normal; font-size: 34px; color: #fff; margin-left: 8px; }}
.head h3 .o {{ color: {ORANGE}; }}
.cards {{ position: absolute; left: 56px; right: 56px; top: 100px; display: grid; grid-template-columns: repeat(3, 1fr); gap: 18px; }}
.c {{ background: rgba(255,255,255,.06); border: 1.5px solid rgba(255,255,255,.14); border-radius: 14px; padding: 20px 24px; height: 172px; position: relative; overflow: hidden; }}
.c .n {{ font-family: 'Inter'; font-weight: 800; font-size: 54px; letter-spacing: -.02em; color: {ORANGE}; line-height: 1; }}
.c .d {{ color: #fff; font-size: 17px; line-height: 1.35; margin-top: 12px; font-weight: 500; }}
.c::after {{ content: ''; position: absolute; left: 0; bottom: 0; height: 4px; width: calc(var(--fill) * 100%); background: {ORANGE}; }}
.bar, .barlabel {{ display: none; }}
</style></head><body>
<div class="head"><div class="brand"><img src="{LOGO}"><span class="name">Collegentic</span></div><h3>By the <span class="o">numbers</span></h3></div>
<div class="cards">
{''.join(f'<div class="c"><div class="n">{n}</div><div class="d">{d}</div></div>' for n, d in STAT_CARDS)}
</div>
<script>
window.setT = (t) => {{
  const r = document.documentElement.style; r.setProperty('--t', t); r.setProperty('--fill', Math.min(1, t / 0.8));
}};
</script>
</body></html>"""


def render(page, html, name, w, h):
    page.set_viewport_size({"width": w, "height": h})
    page.set_content(html.replace("var(--w)", f"{w}px").replace("var(--h)", f"{h}px"))
    page.wait_for_timeout(400)
    fdir = FRAMES / name
    fdir.mkdir(parents=True, exist_ok=True)
    for i in range(N_FRAMES):
        page.evaluate("t => window.setT(t)", i / N_FRAMES)
        page.screenshot(path=str(fdir / f"f{i:03d}.png"))
    gif = OUT / f"{name}.gif"
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", str(fdir / "f%03d.png"),
         "-vf", "split[a][b];[a]palettegen=max_colors=96:stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle",
         "-loop", "0", str(gif)],
        check=True,
    )
    print(f"{gif.name}: {gif.stat().st_size // 1024} KB")


def main(only=None):
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path="/usr/bin/google-chrome")
        page = browser.new_page()
        jobs = [("00-collegentic", HERO, 1200, 380), ("02b-by-the-numbers", STATS, 1200, 300)]
        for name, num, title, sub, icon, bar in SECTIONS:
            html = SECTION_TMPL.format(base=BASE_CSS, orange=ORANGE, ink=INK_SOFT, logo=LOGO, num=num,
                                       title=title, subtitle=sub, svg=ICONS[icon], barlabel=bar)
            jobs.append((name, html, 1200, 300))
        for name, html, w, h in jobs:
            if only and not any(o in name for o in only):
                continue
            render(page, html, name, w, h)
        browser.close()


if __name__ == "__main__":
    main(sys.argv[1:] or None)
