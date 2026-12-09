import html
import os

from databricks.sdk import WorkspaceClient
from databricks.sdk.service.sql import StatementState
from fastapi import FastAPI
from fastapi.responses import HTMLResponse

app = FastAPI(title="Sunnybrook Toys - Read-Only Report")

WAREHOUSE_ID = os.environ["WAREHOUSE_ID"]

# Optional "Open" buttons. Set these as env vars in app.yaml; a card without a URL shows no button.
LINKS = {
    "data": os.environ.get("DATA_URL", ""),
    "pipeline": os.environ.get("PIPELINE_URL", ""),
    "dashboard": os.environ.get("DASHBOARD_URL", ""),
    "genie": os.environ.get("GENIE_URL", ""),
}

# Two fixed, read-only queries. No user input ever reaches SQL.
QUERY_BEST_SELLERS = """
SELECT
  toy_id,
  toy_name,
  category,
  total_units_sold,
  total_revenue,
  transaction_count
FROM workspace.demo_sunnybrook_t4a9b2.gold_best_selling_toys
ORDER BY total_revenue DESC, total_units_sold DESC
""".strip()

QUERY_QUARANTINE = """
SELECT
  quarantine_reason,
  COUNT(*) AS quarantined_rows
FROM workspace.demo_sunnybrook_t4a9b2.silver_quarantine_sales
GROUP BY quarantine_reason
ORDER BY quarantined_rows DESC, quarantine_reason ASC
""".strip()


def run_fixed_select(statement: str) -> tuple[list[str], list[list[str]]]:
    w = WorkspaceClient()
    resp = w.statement_execution.execute_statement(
        warehouse_id=WAREHOUSE_ID,
        statement=statement,
        wait_timeout="30s",
    )
    if resp.status is None or resp.status.state != StatementState.SUCCEEDED:
        err = resp.status.error.message if resp.status and resp.status.error else "Unknown SQL error"
        raise RuntimeError(err)
    cols = [c.name for c in (resp.manifest.schema.columns or [])] if resp.manifest and resp.manifest.schema else []
    rows = resp.result.data_array or [] if resp.result else []
    return cols, rows


def num(v, default=0.0) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def esc(v) -> str:
    return html.escape("" if v is None else str(v))


def money(v: float) -> str:
    return f"${v:,.2f}"


def money0(v: float) -> str:
    return f"${v:,.0f}"


def bar_rows(items: list[tuple[str, float, str]], fill: str, track: str, max_v: float) -> str:
    out = []
    for label, value, shown in items:
        pct = 0 if max_v <= 0 else max(2, round(100 * value / max_v))
        out.append(
            f'<div class="brow"><span class="blabel">{esc(label)}</span>'
            f'<div class="track" style="background:{track}"><div class="fill" style="width:{pct}%;background:{fill}"></div></div>'
            f'<span class="bval">{esc(shown)}</span></div>'
        )
    return "".join(out)


def link_button(key: str, color: str) -> str:
    url = LINKS.get(key, "")
    if not url.startswith("https://"):
        return ""
    return f'<a class="open" style="background:{color}" href="{esc(url)}" target="_blank" rel="noopener">Open</a>'


def resource_card(title: str, sub: str, bg: str, key: str, color: str) -> str:
    return (
        f'<div class="rcard" style="background:{bg}"><div><div class="rt">{esc(title)}</div>'
        f'<div class="rs">{esc(sub)}</div></div>{link_button(key, color)}</div>'
    )


CSS = """
*{box-sizing:border-box}
body{font-family:system-ui,-apple-system,"Segoe UI",sans-serif;background:#F5F7FB;color:#1A2238;margin:0;padding:24px 16px;line-height:1.35}
.wrap{max-width:980px;margin:0 auto}
h1{font-size:22px;margin:0}
.sub{font-size:13px;color:#667394;margin:2px 0 0}
.pill{font-size:11px;color:#667394;background:#fff;border:1px solid #E3E8F2;border-radius:999px;padding:4px 10px;white-space:nowrap}
.top{display:flex;justify-content:space-between;align-items:flex-start;gap:12px;flex-wrap:wrap}
.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-top:16px}
.card{background:#fff;border:1px solid #E3E8F2;border-radius:12px;padding:14px}
.kl{font-size:11px;color:#667394;letter-spacing:.04em}
.kv{font-size:24px;font-weight:600;margin-top:4px}
.two{display:grid;grid-template-columns:1.4fr 1fr;gap:10px;margin-top:10px}
.ct{font-size:14px;font-weight:600;margin-bottom:10px}
.brow{display:grid;grid-template-columns:120px 1fr 70px;gap:8px;align-items:center;font-size:13px;margin-bottom:6px}
.brow .bval{text-align:right}
.track{border-radius:6px;height:12px}
.fill{height:12px;border-radius:6px}
.note{font-size:12px;color:#667394;margin-top:10px}
.sec{font-size:11px;letter-spacing:.08em;color:#667394;margin:22px 0 8px}
.cols{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}
.ch{font-size:11px;letter-spacing:.08em;padding-bottom:4px;margin-bottom:8px;border-bottom:2px solid}
.rcard{border-radius:12px;padding:10px 12px;margin-bottom:8px;display:flex;justify-content:space-between;align-items:center;gap:8px;min-height:56px}
.rt{font-size:14px;font-weight:600}
.rs{font-size:12px;color:#667394}
.open{color:#fff;font-size:12px;border-radius:999px;padding:4px 12px;text-decoration:none}
.me{background:#1A2238;color:#fff;border-radius:12px;padding:12px;min-height:56px}
.me .rs{color:#B8C2DB}
.err{background:#FDEAF2;border:1px solid #F3C2D7;border-radius:12px;padding:14px;margin-top:16px;font-size:14px}
.nav{display:flex;gap:8px;margin:14px 0 0;flex-wrap:wrap}
.nav a{font-size:13px;text-decoration:none;color:#1A2238;background:#fff;border:1px solid #E3E8F2;border-radius:999px;padding:6px 14px}
.nav a.on{background:#1A2238;color:#fff;border-color:#1A2238}
.badge{font-size:11px;border-radius:999px;padding:3px 10px;white-space:nowrap;font-weight:600}
.b-ready{background:#DDF3EA;color:#14795F}
.b-not{background:#E6E8EE;color:#6B7490}
.rcard.notbuilt{opacity:.75}
.rright{display:flex;align-items:center;gap:6px}
.sumline{font-size:13px;color:#667394;margin-top:14px}
.legend{display:flex;gap:16px;font-size:12px;color:#667394;margin-top:10px;flex-wrap:wrap}
.dot{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:6px;vertical-align:-1px}
svg{width:100%;height:auto;display:block}
@media(max-width:720px){.kpis{grid-template-columns:repeat(2,1fr)}.two,.cols{grid-template-columns:1fr}}
"""


def page(body: str) -> str:
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8"/>'
        '<meta name="viewport" content="width=device-width, initial-scale=1"/>'
        "<title>Sunnybrook Toys - Sales &amp; Quality</title>"
        f"<style>{CSS}</style></head><body><div class=\"wrap\">{body}</div></body></html>"
    )


HEADER = (
    '<div class="top"><div><h1>Sunnybrook Toys: trustworthy best-sellers</h1>'
    '<p class="sub">Read-only view of the pipeline\'s Gold and quarantine tables</p></div>'
    '<span class="pill">read-only &middot; 2 tables</span></div>'
)


def nav(active: str) -> str:
    items = [("/", "Report", "home"), ("/architecture", "Architecture", "arch"), ("/pipelines", "Data pipelines", "pipes")]
    links = "".join(f'<a href="{h}"{" class=on" if k == active else ""}>{t}</a>' for h, t, k in items)
    return f'<div class="nav">{links}</div>'


NAV_HOME = nav("home")

TEAL = "#1FA58A"

# Status of each resource in THIS project. Edit here if something changes.
# status: "ready" or "not_built"
RESOURCE_COLUMNS = [
    ("DATA PIPELINE", "#3B7DDD", [
        ("Synthetic data", "sample point-of-sale rows", "ready", "#EAF1FD", "data"),
        ("SDP pipeline", "bronze, silver, quarantine, gold", "ready", "#E3F6F1", "pipeline"),
    ]),
    ("DATA ANALYSIS", "#D1457F", [
        ("AI/BI dashboard", "2 pages, built by hand", "ready", "#FDEAF2", "dashboard"),
        ("Genie agent", "not in this story", "not_built", "#EEEBFD", "genie"),
        ("ML training and serving", "not in this story", "not_built", "#F1F2F6", ""),
    ]),
    ("APP AND ADDITIONS", "#1A2238", [
        ("Databricks App", "this read-only app", "ready", "#EDEFF5", ""),
        ("Test stage (3.2)", "mock, mutation and built-table checks", "ready", "#E3F6F1", ""),
        ("Bundle + CI", "validate-only, not run on GitHub yet", "ready", "#E3F6F1", ""),
    ]),
]


def status_card(title: str, sub: str, status: str, bg: str, key: str, color: str) -> str:
    ready = status == "ready"
    badge = f'<span class="badge {"b-ready" if ready else "b-not"}">{"Ready" if ready else "Not built"}</span>'
    btn = link_button(key, color) if (ready and key) else ""
    cls = "rcard" if ready else "rcard notbuilt"
    bg = bg if ready else "#F1F2F6"
    return (
        f'<div class="{cls}" style="background:{bg}"><div><div class="rt">{esc(title)}</div>'
        f'<div class="rs">{esc(sub)}</div></div><div class="rright">{badge}{btn}</div></div>'
    )


def build_pipelines_page() -> str:
    cols = ""
    n_ready = n_total = 0
    for head, color, cards in RESOURCE_COLUMNS:
        inner = ""
        for title, sub, status, bg, key in cards:
            n_total += 1
            n_ready += status == "ready"
            inner += status_card(title, sub, status, bg, key, color)
        cols += f'<div><div class="ch" style="color:{color};border-color:{color}">{head}</div>{inner}</div>'
    return (
        HEADER_PLAIN + nav("pipes")
        + f'<div class="sumline">{n_ready} of {n_total} resources ready. Grey items were not part of this story.</div>'
        + f'<div class="sec">WHAT THIS PROJECT CONTAINS</div><div class="cols">{cols}</div>'
    )


def _box(x, y, w, h, fill, stroke, title, sub="", dashed=False, tcolor="#1A2238"):
    d = ' stroke-dasharray="5 4"' if dashed else ""
    out = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{fill}" stroke="{stroke}" stroke-width="1.5"{d}/>'
    ty = y + h / 2 - (6 if sub else -5)
    out += f'<text x="{x + w / 2}" y="{ty}" text-anchor="middle" font-size="14" font-weight="600" fill="{tcolor}">{esc(title)}</text>'
    if sub:
        out += f'<text x="{x + w / 2}" y="{ty + 18}" text-anchor="middle" font-size="11.5" fill="#667394">{esc(sub)}</text>'
    return out


def _arrow(x1, y1, x2, y2, color="#8A94AD"):
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="1.8" marker-end="url(#ah)"/>'


def build_architecture_page() -> str:
    g = []
    g.append('<defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
             '<path d="M0 0L10 5L0 10z" fill="#8A94AD"/></marker></defs>')
    # row 1: story -> agent -> specs
    g.append(_box(20, 20, 210, 80, "#fff", "#C9D1E3", "1. Describe the story", "plain-English toy-shop use case"))
    g.append(_box(270, 20, 250, 80, "#EEEBFD", "#6E4FF6", "2. Agent + Solution Builder skill", "Antigravity, plus my additions"))
    g.append(_box(560, 20, 250, 80, "#E3F6F1", TEAL, "3. Specs", "plans a quarantine table (added)"))
    g.append(_arrow(230, 60, 268, 60))
    g.append(_arrow(520, 60, 558, 60))
    # pipeline container
    g.append('<rect x="10" y="135" width="540" height="190" rx="14" fill="#F7F9FE" stroke="#C9D1E3" stroke-dasharray="5 4"/>')
    g.append('<text x="24" y="156" font-size="11" letter-spacing="1" fill="#667394">4. SPARK DECLARATIVE PIPELINE</text>')
    g.append(_box(24, 205, 130, 60, "#EAF1FD", "#3B7DDD", "Bronze", "raw rows, as-is"))
    g.append(_box(200, 168, 140, 60, "#EAF1FD", "#3B7DDD", "Silver", "clean rows"))
    g.append(_box(200, 250, 140, 60, "#E3F6F1", TEAL, "Quarantine", "rejected rows + reason"))
    g.append(_box(390, 168, 140, 60, "#FDF3D9", "#D9A21B", "Gold", "best-selling toys"))
    g.append(_arrow(154, 225, 198, 200))
    g.append(_arrow(154, 245, 198, 275))
    g.append(_arrow(340, 198, 388, 198))
    g.append(_arrow(675, 100, 520, 168))
    # tests
    g.append(_box(590, 168, 230, 90, "#E3F6F1", TEAL, "5. Tests the agent must finish", "mock + mutation + built-table checks"))
    g.append(_arrow(532, 198, 588, 205))
    g.append(_arrow(340, 285, 700, 258, TEAL))
    # outputs
    g.append('<text x="20" y="372" font-size="11" letter-spacing="1" fill="#667394">6. OUTPUTS</text>')
    g.append(_box(20, 385, 210, 80, "#FDEAF2", "#D1457F", "AI/BI dashboard", "hand-built, 2 pages"))
    g.append(_box(260, 385, 210, 80, "#EDEFF5", "#1A2238", "Databricks App", "read-only report (this app)"))
    g.append(_box(500, 385, 210, 80, "#E3F6F1", TEAL, "Bundle + CI", "validate-only template"))
    g.append(_box(740, 385, 200, 80, "#F1F2F6", "#B5BBCB", "ML / Genie agent", "Not built in this story", dashed=True, tcolor="#6B7490"))
    g.append(_arrow(460, 228, 140, 383))
    g.append(_arrow(460, 228, 365, 383))
    g.append(_arrow(705, 258, 605, 383, TEAL))
    svg = f'<svg viewBox="0 0 960 490" role="img" aria-label="Project architecture" font-family="system-ui,-apple-system,Segoe UI,sans-serif">{"".join(g)}</svg>'
    legend = (
        '<div class="legend">'
        '<span><span class="dot" style="background:#3B7DDD"></span>original flow</span>'
        f'<span><span class="dot" style="background:{TEAL}"></span>my additions</span>'
        '<span><span class="dot" style="background:#6E4FF6"></span>agent</span>'
        '<span><span class="dot" style="background:#B5BBCB"></span>not built (dashed)</span></div>'
    )
    return (
        HEADER_PLAIN + nav("arch")
        + f'<div class="card" style="margin-top:16px">{svg}</div>{legend}'
        + '<div class="note">Dashboards and this app were built by hand on the pipeline\'s tables. The CI template has not run on GitHub yet.</div>'
    )


HEADER_PLAIN = (
    '<div class="top"><div><h1>Sunnybrook Toys: trustworthy best-sellers</h1>'
    '<p class="sub">Built from a plain-English story with Databricks Solution Builder</p></div></div>'
)


def build_body(bs_cols: list[str], bs_rows: list[list[str]], q_cols: list[str], q_rows: list[list[str]]) -> str:
    bi = {c: i for i, c in enumerate(bs_cols)}
    qi = {c: i for i, c in enumerate(q_cols)}

    toys = [
        (
            str(r[bi["toy_name"]]),
            num(r[bi["total_revenue"]]),
            num(r[bi["transaction_count"]]),
        )
        for r in bs_rows
    ]
    reasons = [(str(r[qi["quarantine_reason"]]), num(r[qi["quarantined_rows"]])) for r in q_rows]

    revenue = sum(t[1] for t in toys)
    clean_rows = int(sum(t[2] for t in toys))  # Gold transaction_count = clean rows
    quarantined = int(sum(r[1] for r in reasons))
    rows_in = clean_rows + quarantined

    def kpi(label: str, value: str, color: str = "") -> str:
        style = f' style="color:{color}"' if color else ""
        return f'<div class="card"><div class="kl">{label}</div><div class="kv"{style}>{value}</div></div>'

    kpis = (
        '<div class="kpis">'
        + kpi("TOTAL REVENUE", money(revenue))
        + kpi("CLEAN ROWS", f"{clean_rows:,}", "#1FA58A")
        + kpi("QUARANTINED", f"{quarantined:,}", "#E0735B")
        + kpi("ROWS IN", f"{rows_in:,}")
        + "</div>"
    )

    toy_bars = bar_rows([(n, v, money0(v)) for n, v, _ in toys], "#3B7DDD", "#EDF1F8", max((t[1] for t in toys), default=0))
    reason_bars = bar_rows([(n, v, f"{int(v)}") for n, v in reasons], "#E0735B", "#FBEEEA", max((r[1] for r in reasons), default=0))

    charts = (
        '<div class="two">'
        f'<div class="card"><div class="ct">Revenue by toy</div>{toy_bars or "<div class=note>No rows.</div>"}</div>'
        f'<div class="card"><div class="ct">Why rows were quarantined</div>{reason_bars or "<div class=note>No quarantined rows.</div>"}'
        f'<div class="note">{rows_in:,} in = {clean_rows:,} clean + {quarantined:,} quarantined</div></div>'
        "</div>"
    )
    return HEADER + NAV_HOME + kpis + charts


@app.get("/architecture", response_class=HTMLResponse)
def architecture() -> str:
    return page(build_architecture_page())


@app.get("/pipelines", response_class=HTMLResponse)
def pipelines() -> str:
    return page(build_pipelines_page())


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    try:
        bs_cols, bs_rows = run_fixed_select(QUERY_BEST_SELLERS)
        q_cols, q_rows = run_fixed_select(QUERY_QUARANTINE)
        return page(build_body(bs_cols, bs_rows, q_cols, q_rows))
    except Exception as exc:  # keep the page readable if a permission or warehouse problem occurs
        msg = esc(str(exc)[:300])
        return page(HEADER + NAV_HOME + f'<div class="err"><b>Could not read the tables.</b><br>{msg}</div>')
