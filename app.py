"""Stage 6: the web interface. Run with:  streamlit run app.py"""
import base64
import glob
import hmac
import html
import os
from pathlib import Path

import streamlit as st

# On Streamlit Cloud, keys come from "Secrets". Locally, they come from .env.
try:
    for key, value in st.secrets.items():
        if isinstance(value, str):
            os.environ.setdefault(key, value)
except Exception:
    pass

import report  # imported after the keys are loaded
from agent import MAX_STEPS, MODELS
from icons import data_uri, icon
from tools import source_score

MAX_RUNS = int(os.getenv("MAX_RUNS_PER_SESSION", "3"))
NAME = os.getenv("DISPLAY_NAME", "").strip()[:30]  # optional, shown in the greeting
EXAMPLES = {
    "How does HTTPS work?": "How does HTTPS work?",
    "REST vs GraphQL": "Compare REST and GraphQL for a small project",
    "What is RAG?": "What is retrieval-augmented generation?",
    "How do solar panels work?": "How do solar panels work?",
}
PAGES = {"home": "Home", "research": "My Research", "library": "Library", "about": "About",
         "settings": "Settings", "landing": "Start page"}
PAGE_ICONS = {"home": "home", "research": "research", "library": "library", "about": "about",
              "settings": "settings", "landing": "sparkle"}

ASSETS = Path(__file__).parent / "assets"
LOGO_FILE, FAVICON_FILE = ASSETS / "ra_logo.png", ASSETS / "favicon.png"
# The RA logo is embedded in the page, so it always shows. Without the file, the app falls back to a plain name.
RA_URI = ("data:image/png;base64," + base64.b64encode(LOGO_FILE.read_bytes()).decode()) if LOGO_FILE.exists() else ""

st.set_page_config(page_title="ResearchAgent", page_icon=str(FAVICON_FILE) if FAVICON_FILE.exists() else "🔎", layout="wide")
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;800&display=swap');
html, body, .stApp, button, input { font-family: 'Inter', sans-serif; }
.stApp { background: radial-gradient(700px 460px at 74% 36%, #6d4cff4d, transparent),
         radial-gradient(900px 500px at 90% -5%, #3b2a9a77, transparent),
         radial-gradient(800px 520px at -8% 108%, #1f4fc255, transparent), #070a14; }
[data-testid="stHeader"] { background: transparent; }
#MainMenu, footer { visibility: hidden; }
section[data-testid="stSidebar"] { background: #0b0f1e; border-right: 1px solid #ffffff14; }
[data-testid="stVerticalBlockBorderWrapper"] { background: linear-gradient(145deg, #ffffff12, #ffffff05);
         border: 1px solid #a78bfa33 !important; border-radius: 22px; backdrop-filter: blur(18px);
         box-shadow: inset 0 1px 0 #ffffff22, inset 0 0 70px #7c5cff14, 0 24px 60px #0009; }
button[data-testid^="stBaseButton-secondary"] { border-radius: 14px; border: 1px solid #ffffff1f; background: #ffffff0a; font-weight: 600; }
button[data-testid^="stBaseButton-secondary"]:hover { border-color: #7c5cff; color: #fff; }
button[data-testid^="stBaseButton-primary"] { border-radius: 14px; border: 0; font-weight: 700; color: #fff;
         background: linear-gradient(135deg, #8b6cff, #5b6cff); box-shadow: 0 0 26px #7c5cff77; }
.st-key-hero_start button, .st-key-hero_more button, .st-key-top_start button { border-radius: 99px; padding: .65rem 1.4rem; }
.st-key-hero_more button { background: transparent; border: 1px solid #ffffff40; }
[class*="st-key-nav_top"] button { background: transparent; border: 0; box-shadow: none; color: #cbd2ee; font-weight: 500; }
[class*="st-key-nav_top"] button:hover { color: #fff; background: #ffffff0d; }
.stTextInput input { border-radius: 16px; background: #121a33; border: 1px solid #ffffff1f; padding: .95rem 1.1rem; }
.hero { font-size: clamp(1.8rem, 4vw, 2.6rem); font-weight: 800; margin: .5rem 0 0; }
.hero span, .logo span { background: linear-gradient(90deg, #a78bfa, #60a5fa); -webkit-background-clip: text; background-clip: text; color: transparent; }
.logo { font-size: 1.3rem; font-weight: 800; padding: .3rem 0 1rem; display: flex; align-items: center; gap: .6rem; }
.ra { height: 40px; width: auto; filter: drop-shadow(0 0 10px #6d8bff77); }
.ra.big { height: 58px; }
.ttl { display: flex; align-items: center; gap: .8rem; font-weight: 800; margin: .4rem 0 .6rem; }
.ttl.big { font-size: 2.1rem; }
.ttl.mid { font-size: 1.7rem; }
.ttl.small { font-size: 1.05rem; font-weight: 700; margin: 0 0 .3rem; }
.muted { color: #9aa3c4; }
.land-h1 { font-size: clamp(2.6rem, 6vw, 4.3rem); font-weight: 800; line-height: 1.05; margin: 1.2rem 0 .8rem; }
.land-h1 span { background: linear-gradient(90deg, #a78bfa, #7c5cff); -webkit-background-clip: text; background-clip: text; color: transparent; }
.land-sub { font-size: 1.35rem; font-weight: 600; margin-bottom: .4rem; }
.pill { display: inline-block; padding: .15rem .7rem; border-radius: 99px; font-size: .8rem; background: #16a34a26; color: #4ade80; }
.pill.bad { background: #dc262626; color: #f87171; }
.feature { text-align: center; padding: .4rem .6rem; }
.feature.line { border-left: 1px solid #ffffff1a; }
.feature svg { display: block; margin: 0 auto; }
.feature b { display: block; margin: .5rem 0 .2rem; }
.feature span { color: #9aa3c4; font-size: .85rem; }
</style>
""", unsafe_allow_html=True)

# Sidebar buttons get a 3D icon in front of their text (a CSS picture, since buttons can't hold SVG)
st.markdown("<style>" + "".join(
    f".st-key-nav_{page} button {{ justify-content: flex-start; padding-left: .8rem; }}"
    f".st-key-nav_{page} button > div {{ flex: 1; display: flex; justify-content: flex-start; text-align: left; }}"
    f'.st-key-nav_{page} button::before {{ content: ""; flex: none; width: 32px; height: 34px; margin-right: .75rem;'
    f' background: url("{data_uri(PAGE_ICONS[page])}") center / contain no-repeat; }}' for page in PAGES) + "</style>",
    unsafe_allow_html=True)

RA_IMG = f'<img class="ra" src="{RA_URI}" alt="RA logo">' if RA_URI else ""
LOGO = f'<div class="logo">{RA_IMG}<span>ResearchAgent</span></div>'
AVATAR = data_uri("sparkle", 40)
USER_AVATAR = data_uri("user", 40)


def brand_title(text):
    big_logo = RA_IMG.replace('class="ra"', 'class="ra big"')
    st.markdown(f'<div class="ttl big">{big_logo}<span>{html.escape(text)}</span></div>', unsafe_allow_html=True)


def title(name, text, size="mid", pixels=40):
    st.markdown(f'<div class="ttl {size}">{icon(name, pixels)}<span>{html.escape(text)}</span></div>', unsafe_allow_html=True)


# Optional access code, so a public link can't use up your free API requests
access_code = os.getenv("APP_PASSWORD")
if access_code and not st.session_state.get("unlocked"):
    st.markdown(LOGO, unsafe_allow_html=True)
    entered = st.text_input("Access code", type="password")
    if entered and hmac.compare_digest(entered, access_code):
        st.session_state.unlocked = True
        st.rerun()
    elif entered:
        st.error("That code isn't right.")
    st.stop()

for name, default in [("page", "landing"), ("mode", "research"), ("last", None), ("runs", 0)]:
    st.session_state.setdefault(name, default)


def go(page):
    st.session_state.page = page


def start(topic):
    topic = topic.strip()
    if not topic:
        st.warning("Type a topic first.")
        return
    if st.session_state.mode == "compare" and not topic.lower().startswith("compare"):
        topic = f"Compare {topic}"
    st.session_state.pending = topic
    st.session_state.mode = "research"
    go("research")
    st.rerun()


def split_report(markdown):
    body, _, tail = markdown.partition("\n## Sources")
    urls = [line.split("<", 1)[1].rstrip(">") for line in tail.splitlines() if "<http" in line]
    return body.strip(), urls


def research(topic):
    """Run the agent with a live step list. Returns a result dictionary."""
    steps, result = [], {"topic": topic, "error": None}

    def log(message):
        steps.append(message)
        st.text(message)

    with st.status("Researching...", expanded=True) as status:
        try:
            if st.session_state.runs >= MAX_RUNS:
                raise RuntimeError(f"This demo allows {MAX_RUNS} reports per visit, to protect the free API limits.")
            st.session_state.runs += 1
            path, markdown = report.make_report(topic, log=log)
            if not markdown:
                raise RuntimeError("The agent found nothing reliable to cite. Try rephrasing the topic.")
            result.update(path=path, markdown=markdown)
            status.update(label="Research complete", state="complete", expanded=False)
        except (ValueError, RuntimeError) as err:
            result["error"] = str(err)
            status.update(label="Could not finish", state="error")
        except Exception as err:  # never show raw tracebacks to visitors
            result["error"] = f"Unexpected error ({type(err).__name__}). Please try again later."
            status.update(label="Something went wrong", state="error")
    result["steps"] = steps
    return result


def show(result):
    if result["error"]:
        st.error(result["error"])
        return
    body, urls = split_report(result["markdown"])
    answer, sources, steps, export = st.tabs(["Answer", f"Sources ({len(urls)})", "Steps", "Export"])
    with answer:
        st.markdown(body)
    with sources:
        for number, url in enumerate(urls, 1):
            host = (url.split("/")[2] if url.count("/") >= 2 else url).removeprefix("www.")
            safe = url.replace("(", "%28").replace(")", "%29")
            trust = "Trusted site" if source_score(url) == 2 else "Reliability unknown, check it yourself"
            with st.container(border=True):
                st.markdown(f"**{number}. [{host}]({safe})**")
                st.caption(trust)
    with steps:
        for line in result.get("steps", []):
            st.text(line)
    with export:
        st.download_button("Download report (.md)", result["markdown"],
                           file_name=os.path.basename(result["path"]), mime="text/markdown")


HERO_ART = """
<svg viewBox="0 0 440 360" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Glass documents and a glowing magnifying glass" style="width:100%;max-width:480px">
<defs>
<linearGradient id="ring" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#5b6cff" stop-opacity=".1"/><stop offset=".5" stop-color="#a78bfa"/><stop offset="1" stop-color="#60a5fa" stop-opacity=".9"/></linearGradient>
<linearGradient id="glass" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#c4b5fd" stop-opacity=".42"/><stop offset="1" stop-color="#4f46e5" stop-opacity=".16"/></linearGradient>
<linearGradient id="edge" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#e0e7ff" stop-opacity=".75"/><stop offset="1" stop-color="#7c5cff" stop-opacity=".25"/></linearGradient>
<radialGradient id="lens" cx=".35" cy=".3" r=".8"><stop offset="0" stop-color="#ffffff" stop-opacity=".35"/><stop offset=".5" stop-color="#8b9cff" stop-opacity=".12"/><stop offset="1" stop-color="#4f46e5" stop-opacity=".2"/></radialGradient>
<filter id="glow" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="5" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<filter id="soft" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="28"/></filter>
</defs>
<ellipse cx="225" cy="200" rx="150" ry="120" fill="#7c5cff" opacity=".45" filter="url(#soft)"/>
<path d="M20 250 A195 58 0 0 1 430 250" transform="rotate(-14 225 250)" fill="none" stroke="url(#ring)" stroke-width="2.5" filter="url(#glow)" opacity=".8"/>
<g transform="rotate(5 235 130)"><rect x="150" y="26" width="175" height="215" rx="16" fill="url(#glass)" stroke="url(#edge)" stroke-width="1.5"/>
<g fill="#ddd6fe" opacity=".5"><rect x="172" y="62" width="95" height="8" rx="4"/><rect x="172" y="86" width="125" height="8" rx="4"/><rect x="172" y="110" width="80" height="8" rx="4"/></g></g>
<g transform="rotate(-4 180 175)"><rect x="82" y="78" width="195" height="195" rx="16" fill="url(#glass)" stroke="url(#edge)" stroke-width="1.5"/>
<g fill="#e0e7ff" opacity=".6"><rect x="106" y="112" width="110" height="8" rx="4"/><rect x="106" y="136" width="145" height="8" rx="4"/><rect x="106" y="160" width="95" height="8" rx="4"/><rect x="106" y="184" width="130" height="8" rx="4"/><rect x="106" y="208" width="85" height="8" rx="4"/></g></g>
<circle cx="250" cy="190" r="54" fill="url(#lens)" stroke="url(#ring)" stroke-width="9" filter="url(#glow)"/>
<path d="M222 160 A38 38 0 0 1 258 150" fill="none" stroke="#fff" stroke-opacity=".6" stroke-width="4" stroke-linecap="round"/>
<line x1="289" y1="230" x2="350" y2="300" stroke="url(#ring)" stroke-width="17" stroke-linecap="round" filter="url(#glow)"/>
<path d="M430 250 A195 58 0 0 1 20 250" transform="rotate(-14 225 250)" fill="none" stroke="url(#ring)" stroke-width="3" filter="url(#glow)"/>
<path d="M382 50 L389 75 L414 82 L389 89 L382 114 L375 89 L350 82 L375 75 Z" fill="#c4b5fd" filter="url(#glow)"/>
<path d="M50 100 L54 112 L66 116 L54 120 L50 132 L46 120 L34 116 L46 112 Z" fill="#8b9cff" opacity=".9" filter="url(#glow)"/>
</svg>
"""

WAVE = """
<svg viewBox="0 0 1200 70" preserveAspectRatio="none" style="width:100%;height:56px;display:block" aria-hidden="true">
<defs><linearGradient id="wv" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#5b6cff" stop-opacity="0"/><stop offset=".55" stop-color="#8b6cff"/><stop offset="1" stop-color="#60a5fa" stop-opacity=".2"/></linearGradient>
<filter id="wg"><feGaussianBlur stdDeviation="3"/></filter></defs>
<path d="M0 55 C250 70 420 10 700 38 S1050 18 1200 6" fill="none" stroke="url(#wv)" stroke-width="3" filter="url(#wg)"/>
<path d="M0 55 C250 70 420 10 700 38 S1050 18 1200 6" fill="none" stroke="url(#wv)" stroke-width="1.2"/></svg>
"""

FEATURES = [
    ("bolt", "Live Web Search", "Finds current pages through Tavily"),
    ("shield", "Cited Sources", "Every [1] points to a page it read"),
    ("doc", "AI Reports", "Summary, findings and limitations"),
    ("export", "Export Reports", "Download as Markdown"),
]


def landing():
    st.markdown("<style>[data-testid='stSidebar'], [data-testid='stSidebarCollapsedControl'], "
                "[data-testid='collapsedControl'], [data-testid='stExpandSidebarButton'] { display: none; }</style>",
                unsafe_allow_html=True)
    with st.container(border=True):
        logo, _, n1, n2, n3, button = st.columns([4, 2, 1.2, 1.2, 1.2, 2.2], vertical_alignment="center")
        logo.markdown(LOGO, unsafe_allow_html=True)
        for column, label in zip((n1, n2, n3), ("Features", "About", "FAQ")):
            column.button(label, key=f"nav_top_{label}", use_container_width=True, on_click=go, args=("about",))
        button.button("Get Started", type="primary", use_container_width=True, on_click=go, args=("home",), key="top_start")
        text, art = st.columns([6, 5], vertical_alignment="center")
        with text:
            st.markdown('<div class="land-h1">Your AI<br><span>Research</span> Partner</div>'
                        '<div class="land-sub">Search. Analyze. Summarize.</div>'
                        '<div class="muted">Ask anything and get a well-researched report<br>'
                        'with the sources it actually read.</div>', unsafe_allow_html=True)
            st.write("")
            first, second, _ = st.columns([3, 3, 1.5])
            first.button("Start Research  →", type="primary", use_container_width=True, on_click=go, args=("home",), key="hero_start")
            second.button("Learn more", use_container_width=True, on_click=go, args=("about",), key="hero_more")
        art.markdown(HERO_ART, unsafe_allow_html=True)
        st.markdown(WAVE, unsafe_allow_html=True)
        for index, (column, (icon_name, heading, caption)) in enumerate(zip(st.columns(len(FEATURES)), FEATURES)):
            column.markdown(
                f'<div class="feature{" line" if index else ""}">{icon(icon_name, 54)}'
                f"<b>{heading}</b><span>{caption}</span></div>", unsafe_allow_html=True)


def about():
    title("about", "About ResearchAgent")
    with st.container(border=True):
        st.markdown("**How it works**")
        st.markdown("1. **Plan:** the AI model decides what to search for.\n"
                    "2. **Read:** the agent opens a few pages and takes notes.\n"
                    "3. **Write:** it writes a report that cites only the pages it read.")
    with st.container(border=True):
        st.markdown("**What it can't do yet**")
        st.markdown("- It can't judge whether a source is correct, so check the links yourself.\n"
                    "- Scanned images and paywalled pages can't be read.\n"
                    "- Free API limits allow only a few reports a day.")
    for question, answer in [
        ("Where do the sources come from?", "From a web search. The report lists only pages the agent actually opened."),
        ("Is my topic stored?", "Reports are saved on the computer or server running the app. This demo has no accounts."),
        ("Why was my topic refused?", "Topics must be 1 to 200 characters. Addresses on private networks are blocked."),
    ]:
        with st.expander(question):
            st.write(answer)
    st.button("← Back to start page", on_click=go, args=("landing",))


def home():
    brand_title(f"Hello, {NAME}" if NAME else "Hello")
    st.markdown('<div class="muted">What would you like to research today?</div>', unsafe_allow_html=True)
    compare = st.session_state.mode == "compare"
    with st.form("ask", border=False):
        left, right = st.columns([9, 1])
        text = left.text_input("Topic", max_chars=200, label_visibility="collapsed",
                               placeholder="Compare: Supabase vs Firebase" if compare else "Ask anything, e.g. How do vector databases work?")
        sent = right.form_submit_button("➜", type="primary", use_container_width=True)
    if compare:
        st.caption("Compare mode is on: name two or more things.")
    if sent:
        start(text)
    for column, label in zip(st.columns(len(EXAMPLES)), EXAMPLES):
        if column.button(label, use_container_width=True):
            start(EXAMPLES[label])

    st.markdown("#### Quick Actions")
    cards = st.columns(4)
    with cards[0], st.container(border=True):
        title("research", "Research topic", "small", 36)
        st.caption("Deep dive into any subject")
        st.button("Start", key="qa1", on_click=lambda: st.session_state.update(mode="research"))
    with cards[1], st.container(border=True):
        title("compare", "Compare topics", "small", 36)
        st.caption("Analyze and compare")
        st.button("Start", key="qa2", on_click=lambda: st.session_state.update(mode="compare"))
    with cards[2], st.container(border=True):
        title("library", "Open library", "small", 36)
        st.caption("Your saved reports")
        st.button("Open", key="qa3", on_click=go, args=("library",))
    with cards[3], st.container(border=True):
        title("export", "Export report", "small", 36)
        st.caption("Download as Markdown")
        last = st.session_state.last
        if last and last.get("markdown"):
            st.download_button("Download", last["markdown"], file_name=os.path.basename(last["path"]), key="qa4")
        else:
            st.button("No report yet", key="qa4b", disabled=True)


def workspace():
    pending = st.session_state.pop("pending", None)
    last = st.session_state.last
    topic = pending or (last and last["topic"])
    if not topic:
        title("research", "My Research")
        st.info("No research yet. Ask a question on the Home page.")
        st.button("Go to Home", on_click=go, args=("home",))
        return
    with st.chat_message("user", avatar=USER_AVATAR):
        st.write(topic)
    with st.chat_message("assistant", avatar=AVATAR):
        if pending:
            st.session_state.last = None
            st.session_state.last = result = research(pending)
            show(result)
        else:
            show(last)


def library():
    title("library", "Library")
    files = sorted(glob.glob(os.path.join("reports", "*.md")), reverse=True)
    if not files:
        st.info("No saved reports yet.")
    for path in files:
        with open(path, encoding="utf-8") as f:
            text = f.read()
        label = text.splitlines()[0].lstrip("# ").strip() if text else os.path.basename(path)
        with st.container(border=True):
            st.markdown(f"**{label}**")
            st.caption(os.path.basename(path)[:10])
            if st.button("Open", key=path):
                st.session_state.last = {"topic": label, "error": None, "path": path, "markdown": text, "steps": []}
                go("research")
                st.rerun()


def settings():
    title("settings", "Settings")
    with st.container(border=True):
        st.markdown("**How it works**")
        st.write("The agent searches the web, reads pages, and writes a report that cites only pages it actually read.")
        st.markdown(f"- Models, in order: `{'`, `'.join(MODELS)}`")
        st.markdown(f"- Research steps per run: **{MAX_STEPS}**")
        st.markdown(f"- Reports this visit: **{st.session_state.runs} of {MAX_RUNS}**")
        st.caption("Page text is treated as untrusted. Private addresses are blocked, and the report is checked for leaked keys.")


with st.sidebar:
    st.markdown(LOGO, unsafe_allow_html=True)
    for key, label in PAGES.items():
        st.button(label, key=f"nav_{key}", use_container_width=True, on_click=go, args=(key,),
                  type="primary" if st.session_state.page == key else "secondary")
    st.divider()
    ready = bool(os.getenv("GEMINI_API_KEY")) and bool(os.getenv("TAVILY_API_KEY"))
    st.markdown('<span class="pill">● Keys ready</span>' if ready else '<span class="pill bad">● API keys missing</span>',
                unsafe_allow_html=True)

{"landing": landing, "home": home, "research": workspace, "library": library, "about": about,
 "settings": settings}[st.session_state.page]()
