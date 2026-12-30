"""Render Collegentic's Devpost banners (looping GIFs) and the pipeline diagram (PNG).

Style matches the app itself: the light page background, navy section bars,
orange highlights, and the app's page-title font (Maintanker, always in
uppercase). Maintanker has no usable digits or "&", so those are set in
Inter. Run:  python make_banners.py [name-filter ...]
"""
import base64
import subprocess
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).parent
FRAMES = Path("/tmp/collegentic-frames")
N_FRAMES = 36
FPS = 12


def data_uri(path, mime):
    return f"data:{mime};base64," + base64.b64encode(Path(path).read_bytes()).decode()


LOGO = data_uri(ROOT / "logo.png", "image/png")
FONT = data_uri(ROOT / "Maintanker.ttf", "font/ttf")

NAVY = "#06234C"
ORANGE = "#FD6302"
TINT = "#FEE6D6"
BG = "#F6F7FA"
INK = "#3A4A63"
MUTED = "#7D8AA0"

BASE_CSS = f"""
@font-face {{ font-family: 'Maintanker'; src: url('{FONT}') format('truetype'); }}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
html, body {{ width: var(--w); height: var(--h); overflow: hidden; font-family: 'Inter', sans-serif; }}
body {{
  background:
    radial-gradient(ellipse 520px 300px at 82% 30%, rgba(253,99,2,.08), transparent 70%),
    linear-gradient(rgba(6,35,76,.045) 1px, transparent 1px) 0 0 / 36px 36px,
    linear-gradient(90deg, rgba(6,35,76,.045) 1px, transparent 1px) 0 0 / 36px 36px,
    {BG};
  position: relative;
}}
.mt {{ font-family: 'Maintanker'; font-weight: normal; text-transform: uppercase; letter-spacing: .01em; }}
.o {{ color: {ORANGE}; }}
.amp {{ font-family: 'Inter'; font-weight: 800; font-size: .74em; color: {MUTED}; text-transform: none; }}
.brand {{ display: flex; align-items: center; gap: 12px; }}
.brand img {{ width: 44px; height: 44px; object-fit: contain; }}
.brand .name {{ font-size: 30px; color: {NAVY}; line-height: 1; }}
.pill {{ margin-left: 4px; padding: 3px 12px; border: 2px solid {ORANGE}; border-radius: 999px;
  color: {ORANGE}; font: 700 14px 'Inter'; letter-spacing: .06em; background: #fff; }}
.band {{ position: absolute; left: 0; right: 0; bottom: 0; height: 46px; background: {NAVY};
  display: flex; align-items: center; gap: 18px; padding: 0 48px; }}
.band .lbl {{ color: #fff; font: 700 13px 'Inter'; letter-spacing: .1em; text-transform: uppercase; white-space: nowrap; }}
.band .track {{ flex: 1; height: 8px; border-radius: 99px; background: rgba(255,255,255,.16); overflow: hidden; }}
.band .track i {{ display: block; height: 100%; width: calc(var(--fill) * 100%); background: {ORANGE}; border-radius: 99px; }}
.band .pct {{ color: {TINT}; font: 700 13px 'Inter'; width: 44px; text-align: right; }}
"""

ANIM_JS = """
window.setT = (t) => {
  const r = document.documentElement.style;
  const fill = Math.min(1, t / 0.78);
  r.setProperty('--fill', fill);
  const p = document.querySelector('.pct'); if (p) p.textContent = Math.round(fill * 100) + '%';
  document.querySelectorAll('[data-at]').forEach(el => {
    el.style.opacity = fill >= parseFloat(el.dataset.at) ? 1 : 0.15;
  });
};
"""

SECTION_TMPL = """<!doctype html><html><head><meta charset="utf-8"><style>
{base}
.left {{ position: absolute; left: 48px; top: 30px; width: 820px; }}
h1 {{ font-size: {size}px; line-height: .98; color: {navy}; margin-top: 18px; }}
h2 {{ font: 500 21px 'Inter'; color: {ink}; margin-top: 10px; }}
.art {{ position: absolute; right: 64px; top: 22px; width: 250px; height: 200px; }}
.art::before {{ content: ''; position: absolute; inset: 10px 20px; border-radius: 50%; background: {tint}; opacity: .55; }}
.art svg {{ position: relative; width: 100%; height: 100%; overflow: visible; }}
</style></head><body>
<div class="left">
  <div class="brand"><img src="{logo}"><span class="name mt">Collegentic</span>{pill}</div>
  <h1 class="mt">{title}</h1>
  <h2>{subtitle}</h2>
</div>
<div class="art">{svg}</div>
<div class="band"><span class="lbl">{barlabel}</span><span class="track"><i></i></span><span class="pct"></span></div>
<script>{js}</script>
</body></html>"""

N = f'fill="none" stroke="{NAVY}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"'
NS = f'fill="none" stroke="{NAVY}" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round" opacity=".45"'
O = f'fill="none" stroke="{ORANGE}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"'
W = 'fill="#fff"'

ICONS = {
    "bulb": f"""<svg viewBox="0 0 250 200">
      <path d="M125 16 a58 58 0 0 1 34 105 V140 H91 V121 a58 58 0 0 1 34 -105 Z" {W} {N}/>
      <path d="M97 160 H153 M108 180 H142" {N}/>
      <path d="M108 78 l17 17 l17 -17 M125 95 V128" {O}/>
      <path data-at=".3" d="M40 60 l-16 -8 M40 96 H22 M210 60 l16 -8 M210 96 H228" {O}/>
    </svg>""",
    "tabs": f"""<svg viewBox="0 0 250 200">
      <rect x="18" y="44" width="214" height="140" rx="12" {W} {N}/>
      <path d="M18 72 H232" {NS}/>
      <path d="M28 44 v-18 h44 v18 M78 44 v-18 h44 v18 M128 44 v-18 h44 v18 M178 44 v-18 h44 v18" {N}/>
      <path d="M42 100 H130 M42 124 H170 M42 148 H110" {NS}/>
      <circle cx="186" cy="140" r="26" {W} {O}/><path d="M186 126 v16 l10 8" {O}/>
    </svg>""",
    "flow": f"""<svg viewBox="0 0 250 200">
      <rect x="8" y="22" width="66" height="44" rx="10" {W} {N}/><rect x="92" y="22" width="66" height="44" rx="10" {W} {N}/><rect x="176" y="22" width="66" height="44" rx="10" {W} {N}/>
      <path d="M74 44 H92 M158 44 H176" {N}/>
      <path d="M209 66 V100 H40 V130" {NS}/>
      <rect x="8" y="130" width="234" height="50" rx="12" {W} {O}/>
      <path d="M30 155 H120" {N}/><circle data-at=".9" cx="218" cy="155" r="10" fill="{ORANGE}"/>
    </svg>""",
    "agents": f"""<svg viewBox="0 0 250 200">
      <rect x="95" y="14" width="60" height="50" rx="12" {W} {O}/><circle cx="114" cy="38" r="4" fill="{ORANGE}"/><circle cx="136" cy="38" r="4" fill="{ORANGE}"/>
      <path d="M125 64 V88 M45 88 H205 M45 88 V112 M125 88 V112 M205 88 V112" {NS}/>
      <rect data-at=".25" x="12" y="112" width="66" height="60" rx="12" {W} {N}/><rect data-at=".5" x="92" y="112" width="66" height="60" rx="12" {W} {N}/><rect data-at=".75" x="172" y="112" width="66" height="60" rx="12" {W} {N}/>
      <path data-at=".25" d="M30 142 l8 8 l14 -16" {O}/><path data-at=".5" d="M110 142 l8 8 l14 -16" {O}/><path data-at=".75" d="M190 142 l8 8 l14 -16" {O}/>
    </svg>""",
    "map": f"""<svg viewBox="0 0 250 200">
      <path d="M50 50 L125 100 L200 40 M50 50 L70 160 L125 100 L190 160 M200 40 L190 160" {NS}/>
      <circle cx="50" cy="50" r="16" {W} {N}/><circle cx="200" cy="40" r="16" {W} {N}/>
      <circle cx="70" cy="160" r="16" {W} {N}/><circle cx="190" cy="160" r="16" {W} {N}/>
      <circle cx="125" cy="100" r="24" fill="{ORANGE}"/><path d="M114 100 H136 M114 92 H136 M114 108 H130" stroke="#fff" stroke-width="3.5" stroke-linecap="round"/>
    </svg>""",
    "shield": f"""<svg viewBox="0 0 250 200">
      <path d="M125 14 L196 40 V96 C196 140 164 170 125 186 C86 170 54 140 54 96 V40 Z" {W} {N}/>
      <rect x="100" y="90" width="50" height="40" rx="8" {O}/><path d="M108 90 V78 a17 17 0 0 1 34 0 V90" {O}/>
      <circle data-at=".6" cx="125" cy="110" r="5" fill="{ORANGE}"/>
    </svg>""",
    "growth": f"""<svg viewBox="0 0 250 200">
      <path d="M20 184 H232" {N}/>
      <rect data-at=".15" x="34" y="134" width="34" height="50" rx="6" {W} {N}/>
      <rect data-at=".4" x="88" y="104" width="34" height="80" rx="6" {W} {N}/>
      <rect data-at=".65" x="142" y="70" width="34" height="114" rx="6" {W} {N}/>
      <path d="M40 112 L104 74 L158 46 L214 18" {O}/><path d="M188 16 H216 V44" {O}/>
    </svg>""",
    "next": f"""<svg viewBox="0 0 250 200">
      <path d="M20 168 H230" {NS}/>
      <circle data-at=".2" cx="50" cy="168" r="12" {W} {N}/><circle data-at=".45" cx="118" cy="168" r="12" {W} {N}/><circle data-at=".7" cx="186" cy="168" r="12" {W} {N}/>
      <path d="M50 154 L118 108 L186 70 L226 26" {O}/><path d="M198 22 H228 V52" {O}/>
    </svg>""",
    "tests": f"""<svg viewBox="0 0 250 200">
      <rect x="24" y="14" width="202" height="174" rx="14" {W} {N}/>
      <g data-at=".2"><path d="M48 52 l10 10 l18 -20" {O}/><path d="M96 52 H200" {NS}/></g>
      <g data-at=".45"><path d="M48 98 l10 10 l18 -20" {O}/><path d="M96 98 H184" {NS}/></g>
      <g data-at=".7"><path d="M48 144 l10 10 l18 -20" {O}/><path d="M96 144 H194" {NS}/></g>
    </svg>""",
    "access": f"""<svg viewBox="0 0 250 200">
      <circle cx="125" cy="100" r="86" {W} {N}/>
      <circle cx="125" cy="50" r="13" fill="{ORANGE}"/>
      <path d="M72 78 H178 M125 78 V124 L96 166 M125 124 L154 166" {O}/>
    </svg>""",
    "learn": f"""<svg viewBox="0 0 250 200">
      <path d="M125 50 C100 34 64 30 26 36 V170 C64 164 100 168 125 184 C150 168 186 164 224 170 V36 C186 30 150 34 125 50 Z" {W} {N}/>
      <path d="M125 50 V184" {NS}/>
      <path data-at=".3" d="M48 72 H104 M48 96 H100" {NS}/><path data-at=".6" d="M146 72 H202 M146 96 H198" {NS}/>
      <path data-at=".85" d="M148 128 l12 12 l24 -26" {O}/>
    </svg>""",
    "caution": f"""<svg viewBox="0 0 250 200">
      <path d="M125 16 L234 186 H16 Z" {W} {N}/>
      <path d="M125 76 V132" stroke="{ORANGE}" stroke-width="11" stroke-linecap="round"/><circle cx="125" cy="160" r="7" fill="{ORANGE}"/>
    </svg>""",
    "launch": f"""<svg viewBox="0 0 250 200">
      <rect x="16" y="18" width="218" height="164" rx="14" {W} {N}/>
      <path d="M16 52 H234" {NS}/><g fill="{NAVY}" opacity=".5"><circle cx="38" cy="35" r="5"/><circle cx="56" cy="35" r="5"/><circle cx="74" cy="35" r="5"/></g>
      <path d="M106 82 L166 116 L106 150 Z" fill="{ORANGE}"/>
    </svg>""",
    "cap": f"""<svg viewBox="0 0 250 200">
      <path d="M125 30 L232 76 L125 122 L18 76 Z" {W} {N}/>
      <path d="M64 96 V146 C64 166 186 166 186 146 V96" {W} {N}/>
      <path d="M232 76 V132" {O}/><circle data-at=".6" cx="232" cy="140" r="9" fill="{ORANGE}"/>
    </svg>""",
    "gear": f"""<svg viewBox="0 0 250 200">
      <circle cx="105" cy="104" r="46" {W} {N}/><circle cx="105" cy="104" r="16" {O}/>
      <path d="M105 42 V30 M105 166 V178 M43 104 H31 M167 104 H179 M61 60 L52 51 M149 148 L158 157 M61 148 L52 157 M149 60 L158 51" {N}/>
      <circle data-at=".5" cx="196" cy="50" r="24" {W} {O}/><path data-at=".5" d="M186 50 l7 7 l13 -14" {O}/>
    </svg>""",
    "spark": f"""<svg viewBox="0 0 250 200">
      <path d="M125 18 L142 82 L206 100 L142 118 L125 182 L108 118 L44 100 L108 82 Z" {W} {N}/>
      <path d="M125 62 L132 93 L163 100 L132 107 L125 138 L118 107 L87 100 L118 93 Z" fill="{ORANGE}"/>
      <path data-at=".4" d="M206 30 V58 M192 44 H220" {O}/><path data-at=".7" d="M44 150 V172 M33 161 H55" {O}/>
    </svg>""",
    "stack": f"""<svg viewBox="0 0 250 200">
      <path d="M125 18 L230 60 L125 102 L20 60 Z" {W} {O}/>
      <path d="M20 98 L125 140 L230 98" {N}/>
      <path d="M20 134 L125 176 L230 134" {NS}/>
    </svg>""",
}

# file name, number, title (HTML), subtitle, icon, band label
SECTIONS = [
    ("banner-inspiration", "01", "<span class='o'>Inspiration</span>", "I applied to college last year. This is the tool I wanted.", "bulb", "Why I built it"),
    ("banner-the-problem", "02", "The <span class='o'>Problem</span>", "One student, dozens of admissions pages, no clear next step.", "tabs", "Tabs open"),
    ("banner-what-it-does", "03", "What It <span class='o'>Does</span>", "College names in, one prioritized plan out.", "flow", "Plan ready"),
    ("banner-learning-value", "04", "Learning <span class='o'>Value</span>", "Students learn how applications work while they plan.", "cap", "Understanding"),
    ("banner-how-it-works", "05", "How It <span class='o'>Works</span>", "A team of AI agents, each with one job.", "agents", "Agents finished"),
    ("banner-engineering", "06", "Engineering <span class='o'>Deep Dive</span>", "Reliable agents, fast pipelines, private state.", "gear", "Systems check"),
    ("banner-different", "07", "What Makes It <span class='o'>Different</span>", "Research, planning and essays in one place, with sources.", "spark", "Originality"),
    ("banner-essay-map", "08", "The Essay <span class='o'>Map</span>", "One strong draft can answer several prompts.", "map", "Drafts matched"),
    ("banner-trust", "09", "Trust <span class='amp'>&amp;</span> <span class='o'>Privacy</span>", "Official sources, honest uncertainty, no accounts.", "shield", "Sources checked"),
    ("banner-inclusive", "10", "Inclusive <span class='o'>Design</span>", "Plain language, keyboard friendly, light on data.", "access", "For every student"),
    ("banner-business-plan", "11", "Business <span class='o'>Plan</span>", "Free for students, sustained by schools and counselors.", "growth", "Growing"),
    ("banner-testing", "12", "Testing <span class='amp'>&amp;</span> <span class='o'>Results</span>", "Tested in code, and on real colleges.", "tests", "Tests passing"),
    ("banner-next-steps", "13", "The Next <span class='o'>Three Months</span>", "From a working product to real students using it.", "next", "Roadmap"),
    ("banner-learnings", "14", "What I <span class='o'>Learned</span>", "Rebuilding taught me as much as building.", "learn", "Lessons logged"),
    ("banner-limitations", "15", "<span class='o'>Limitations</span>", "What Collegentic can't do yet, stated plainly.", "caution", "Known gaps"),
    ("banner-built-with", "16", "Built <span class='o'>With</span>", "What I built, what I reused, and who to credit.", "stack", "Deployed"),
    ("banner-try-it", "17", "Try It <span class='o'>Yourself</span>", "Live site, one-click demo, or run it locally.", "launch", "Loading demo"),
]

# README banners: no section numbers.
SECTIONS += [
    ("readme-features", "", "<span class='o'>Features</span>", "From a list of college names to a ranked, sourced plan.", "flow", "Plan ready"),
    ("readme-architecture", "", "<span class='o'>Architecture</span>", "Stateless FastAPI agents, a browser-side data layer.", "agents", "Pipeline"),
    ("readme-engineering", "", "<span class='o'>Engineering</span>", "Schema-forced tools, source checks, recovery, caching.", "gear", "Systems check"),
    ("readme-scoring", "", "<span class='o'>Scoring</span>", "Deterministic, explainable priority and readiness.", "growth", "Scored"),
    ("readme-api", "", "API <span class='o'>Reference</span>", "Six stateless endpoints under /api.", "stack", "Endpoints"),
    ("readme-testing", "", "<span class='o'>Testing</span>", "pytest, Vitest and Playwright end-to-end runs.", "tests", "Tests passing"),
    ("readme-setup", "", "Run It <span class='o'>Locally</span>", "A Claude API key, Python and Node.", "launch", "Starting"),
    ("readme-deploy", "", "<span class='o'>Deployment</span>", "Render for the server, Vercel for the site.", "next", "Deploying"),
    ("readme-limitations", "", "<span class='o'>Limitations</span>", "Known technical gaps.", "caution", "Known gaps"),
]

HERO = f"""<!doctype html><html><head><meta charset="utf-8"><style>
{BASE_CSS}
.left {{ position: absolute; left: 52px; top: 48px; }}
.logo {{ display: flex; align-items: center; gap: 18px; }}
.left {{ top: 40px !important; }}
.logo img {{ width: 112px; height: 112px; object-fit: contain; }}
.logo span {{ font-size: 118px; color: {NAVY}; line-height: .9; }}
.tag {{ color: {NAVY}; font: 800 34px 'Inter'; margin-top: 22px; letter-spacing: -.01em; line-height: 1.15; width: 620px; }}
.sub {{ color: {INK}; font: 500 19px 'Inter'; margin-top: 12px; width: 600px; line-height: 1.4; }}
.card {{ position: absolute; right: 48px; top: 92px; width: 400px; background: #fff; border-radius: 12px;
  border: 1.5px solid #DCE3EE; overflow: hidden; box-shadow: 0 10px 30px rgba(6,35,76,.10); }}
.card .hd {{ background: {NAVY}; color: #fff; font: 700 12.5px 'Inter'; letter-spacing: .1em; padding: 11px 16px;
  text-transform: uppercase; display: flex; justify-content: space-between; }}
.card .hd b {{ color: {ORANGE}; }}
.row {{ display: flex; align-items: center; gap: 10px; padding: 10px 16px; border-top: 1px solid #EDF1F7; }}
.av {{ width: 26px; height: 26px; border-radius: 50%; color: #fff; font: 800 12px 'Inter'; display: grid; place-items: center; flex-shrink: 0; }}
.cn {{ color: {NAVY}; font: 600 14px 'Inter'; width: 120px; }}
.pb {{ flex: 1; height: 7px; background: #EDF1F7; border-radius: 9px; overflow: hidden; }}
.pb i {{ display: block; height: 100%; background: {ORANGE}; border-radius: 9px; }}
.ok {{ width: 66px; text-align: right; font: 700 11.5px 'Inter'; color: {MUTED}; }}
.ok.done {{ color: {ORANGE}; }}
.stripe {{ position: absolute; left: 0; right: 0; bottom: 0; height: 14px; background: {NAVY}; }}
.stripe::after {{ content: ''; position: absolute; left: 0; top: 0; height: 100%; width: 22%; background: {ORANGE}; }}
</style></head><body>
<div class="left">
  <div class="logo"><img src="{LOGO}"><span class="mt">Collegentic</span></div>
  <div class="tag">Your multi-agent research team<br><span class="o">for college applications.</span></div>
  <div class="sub">AI agents read every college's official admissions pages and turn them into one prioritized plan.</div>
</div>
<div class="card">
  <div class="hd"><span>Researching colleges</span><b class="cnt"></b></div>
  <div class="row"><div class="av" style="background:#4B2E83">U</div><div class="cn">U. of Washington</div><div class="pb"><i data-d="0"></i></div><div class="ok"></div></div>
  <div class="row"><div class="av" style="background:#00205B">R</div><div class="cn">Rice University</div><div class="pb"><i data-d=".1"></i></div><div class="ok"></div></div>
  <div class="row"><div class="av" style="background:#B3A369">G</div><div class="cn">Georgia Tech</div><div class="pb"><i data-d=".05"></i></div><div class="ok"></div></div>
</div>
<div class="stripe"></div>
<script>
const REQS = [9, 15, 11];
window.setT = (t) => {{
  let done = 0;
  document.querySelectorAll('.pb i').forEach((el, k) => {{
    const d = parseFloat(el.dataset.d);
    const f = Math.max(0, Math.min(1, (t - d) / 0.55));
    el.style.width = (f * 100) + '%';
    const ok = el.parentElement.nextElementSibling;
    if (f >= 1) {{ done++; ok.textContent = REQS[k] + ' found'; ok.className = 'ok done'; }}
    else {{ ok.textContent = Math.round(f * 100) + '%'; ok.className = 'ok'; }}
  }});
  document.querySelector('.cnt').textContent = done + ' of 3 done';
}};
</script>
</body></html>"""

STAT_CARDS = [
    ("3.3M", "students apply to college for the first time each year"),
    ("89%", "of seniors report moderate to severe anxiety during their college search"),
    ("50%+", "of students rank applications as their most stressful academic experience"),
    ("372:1", "students per school counselor in the US, on average"),
]

STATS = f"""<!doctype html><html><head><meta charset="utf-8"><style>
{BASE_CSS}
.head {{ position: absolute; left: 48px; top: 26px; display: flex; align-items: center; gap: 14px; }}
.head h3 {{ font-size: 40px; color: {NAVY}; margin-left: 10px; line-height: 1; }}
.cards {{ position: absolute; left: 48px; right: 48px; top: 92px; display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; }}
.c {{ background: #fff; border: 1.5px solid #DCE3EE; border-radius: 12px; overflow: hidden; height: 168px; position: relative;
  box-shadow: 0 6px 18px rgba(6,35,76,.07); }}
.c .top {{ height: 8px; background: {NAVY}; }}
.c .top i {{ display: block; height: 100%; width: calc(var(--fill) * 100%); background: {ORANGE}; }}
.c .n {{ font: 800 46px 'Inter'; letter-spacing: -.02em; color: {ORANGE}; line-height: 1; padding: 18px 20px 0; }}
.c .d {{ color: {NAVY}; font: 500 15.5px 'Inter'; line-height: 1.38; padding: 10px 20px 0; }}
</style></head><body>
<div class="head"><div class="brand"><img src="{LOGO}"><span class="name mt">Collegentic</span></div><h3 class="mt">By the <span class="o">numbers</span></h3></div>
<div class="cards">
{''.join(f'<div class="c"><div class="top"><i></i></div><div class="n">{n}</div><div class="d">{d}</div></div>' for n, d in STAT_CARDS)}
</div>
<script>{ANIM_JS}</script>
</body></html>"""

# Static pipeline diagram (PNG).
def node(title, sub, tag, accent=False):
    border = ORANGE if accent else "#DCE3EE"
    return (f'<div class="nd" style="border-color:{border}"><div class="nh">{title}</div>'
            f'<div class="ns">{sub}</div><div class="tg {"ai" if "Claude" in tag else ""}">{tag}</div></div>')


DIAGRAM = f"""<!doctype html><html><head><meta charset="utf-8"><style>
{BASE_CSS}
body {{ padding: 30px 40px; }}
.ttl {{ display: flex; align-items: center; gap: 14px; }}
.ttl h3 {{ font-size: 40px; color: {NAVY}; line-height: 1; margin-left: 10px; }}
.zone {{ border: 2px dashed #C8D2E2; border-radius: 14px; padding: 30px 16px 16px; position: relative; background: rgba(255,255,255,.55); }}
.zone > .zl {{ position: absolute; top: -13px; left: 16px; background: {NAVY}; color: #fff; font: 700 12px 'Inter';
  letter-spacing: .1em; text-transform: uppercase; padding: 5px 12px; border-radius: 6px; }}
.zone.br > .zl {{ background: {ORANGE}; }}
.grid {{ display: grid; gap: 14px; align-items: stretch; }}
.nd {{ background: #fff; border: 2px solid; border-radius: 12px; padding: 12px 14px; position: relative; }}
.nh {{ font: 800 16px 'Inter'; color: {NAVY}; }}
.ns {{ font: 500 13px 'Inter'; color: {INK}; margin-top: 4px; line-height: 1.35; }}
.tg {{ display: inline-block; margin-top: 8px; font: 700 11px 'Inter'; letter-spacing: .06em; text-transform: uppercase;
  color: {NAVY}; background: #E4EAF6; padding: 3px 8px; border-radius: 5px; }}
.tg.ai {{ color: {ORANGE}; background: {TINT}; }}
.arrow {{ text-align: center; color: {ORANGE}; font: 800 22px 'Inter'; line-height: 1; }}
.rowflow {{ display: grid; grid-template-columns: 1fr 34px 1.4fr 34px 1fr; align-items: center; }}
.par {{ display: grid; gap: 8px; }}
.par .nd {{ padding: 9px 12px; }}
.par .nd .ns {{ display: none; }}
.par .nd .tg {{ margin-top: 4px; }}
.wrap {{ display: grid; grid-template-columns: 1fr; gap: 26px; margin-top: 22px; }}
.cap {{ font: 500 13px 'Inter'; color: {MUTED}; margin-top: 14px; }}
</style></head><body>
<div class="ttl"><div class="brand"><img src="{LOGO}"><span class="name mt">Collegentic</span></div><h3 class="mt">The agent <span class="o">pipeline</span></h3></div>
<div class="wrap">
  <div class="zone"><span class="zl">On the server (Claude API)</span>
    <div class="rowflow">
      {node("1. College intake", "Reads the student's message. 'gt' becomes Georgia Institute of Technology.", "Claude")}
      <div class="arrow">&rarr;</div>
      <div class="par">
        {node("2. Research agent: College A", "", "Claude + web search", True)}
        {node("2. Research agent: College B", "", "Claude + web search", True)}
        {node("2. Research agent: College C", "", "Claude + web search", True)}
      </div>
      <div class="arrow">&rarr;</div>
      {node("3. Task planning", "One concrete task per requirement, with time estimates.", "Claude")}
    </div>
  </div>
  <div class="zone br"><span class="zl">In the student&apos;s browser (instant, private)</span>
    <div class="grid" style="grid-template-columns: repeat(4, 1fr)">
      {node("4. Readiness", "How ready each application is, per college, with the reasons.", "Rules")}
      {node("5. Priorities", "Every task ranked by deadline, workload and importance.", "Rules")}
      {node("6. Essay matching", "Which existing drafts fit which prompts.", "Rules")}
      {node("7. Conflicts", "Clashes across colleges. Rules here, subtler ones checked by Claude.", "Rules + Claude")}
    </div>
  </div>
</div>
<div class="cap">Each research agent reads one college's official admissions pages in parallel (3 at a time), and the server drops any source it didn't actually open. Every step is logged on the Agent Activity page.</div>
</body></html>"""


def render(page, html, name, w, h, animated=True):
    page.set_viewport_size({"width": w, "height": h})
    page.set_content(html.replace("var(--w)", f"{w}px").replace("var(--h)", f"{h}px"))
    page.wait_for_timeout(500)
    if not animated:
        out = ROOT / f"{name}.png"
        page.screenshot(path=str(out), full_page=True)
        print(f"{out.name}: {out.stat().st_size // 1024} KB")
        return
    fdir = FRAMES / name
    fdir.mkdir(parents=True, exist_ok=True)
    for i in range(N_FRAMES):
        page.evaluate("t => window.setT(t)", i / N_FRAMES)
        page.screenshot(path=str(fdir / f"f{i:03d}.png"))
    # Hold the finished state for a beat before looping.
    for i in range(N_FRAMES, N_FRAMES + 10):
        (fdir / f"f{i:03d}.png").write_bytes((fdir / f"f{N_FRAMES - 1:03d}.png").read_bytes())
    gif = ROOT / f"{name}.gif"
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", str(fdir / "f%03d.png"),
         "-vf", "split[a][b];[a]palettegen=max_colors=128:stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle",
         "-loop", "0", str(gif)],
        check=True,
    )
    print(f"{gif.name}: {gif.stat().st_size // 1024} KB")


def main(only=None):
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path="/usr/bin/google-chrome")
        page = browser.new_page()
        jobs = [("00-collegentic", HERO, 1200, 400, True), ("02b-by-the-numbers", STATS, 1200, 300, True),
                ("diagram-pipeline", DIAGRAM, 1200, 600, False)]
        for name, num, title, sub, icon, bar in SECTIONS:
            size = 76 if len(title.replace("<span class='o'>", "").replace("</span>", "")) < 22 else 64
            pill = f'<span class="pill">{num}</span>' if num else ""
            html = SECTION_TMPL.format(base=BASE_CSS, navy=NAVY, ink=INK, tint=TINT, logo=LOGO, pill=pill, size=size,
                                       title=title, subtitle=sub, svg=ICONS[icon], barlabel=bar, js=ANIM_JS)
            jobs.append((name, html, 1200, 300, True))
        for name, html, w, h, animated in jobs:
            if only and not any(o in name for o in only):
                continue
            render(page, html, name, w, h, animated)
        browser.close()


if __name__ == "__main__":
    main(sys.argv[1:] or None)
