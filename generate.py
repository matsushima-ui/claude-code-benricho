#!/usr/bin/env python3
"""
AI活用定点観測 - GitHub Pages 静的ミラー生成スクリプト

data.json (categories + articles のスナップショット) を読み込み、
index.html を静的に書き出す(ブラウザ側での fetch は行わない)。

このミラーはスナップショットであり、リアルタイムには更新されない。
最新のカテゴリ管理・自動収集は claude.ai 上のArtifact本体で行われ、
このリポジトリへは自動同期ルーティン(毎日 UTC 23:00 頃)が
data.json を更新してこのスクリプトを実行し、差分があれば自動でpushする
(姉妹サイト matsushima-ui/news-desk と同じ方式)。

data.json の形式:
    {
      "syncedAt": "2026-12-05T23:05:00.000Z",
      "categories": [{"id", "name", "order"}, ...],
      "articles": [{"categoryId", "kind", "title", "url", "source",
                    "publishedAt", "summary"}, ...]
    }
    kind は "tips" / "news" / "concept" のいずれか。

使い方:
    python3 generate.py [data.jsonのパス]
"""
import html
import json
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

HERE = Path(__file__).parent
DATA_PATH = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "data.json"
OUT_PATH = HERE / "index.html"
ARTIFACT_URL = "https://claude.ai/code/artifact/3609a89d-43be-4a17-b740-a53c09852672"
JST = timezone(timedelta(hours=9))

PALETTE = ['#B23A48', '#1F7A5C', '#8A5A00', '#4B4E9E', '#0E7C86', '#B2621E',
           '#7A3E9D', '#2C6E49', '#9C4221', '#33608A']

KIND_LABELS = {"tips": "実用Tips", "news": "ニュース", "concept": "考え方"}


def cat_color(cat_id: str) -> str:
    h = 0
    for ch in cat_id:
        h = (h * 31 + ord(ch)) & 0xFFFFFFFF
    return PALETTE[h % len(PALETTE)]


def parse_dt(iso):
    """ISO8601(日付のみも可)を aware datetime に。失敗時は None。"""
    if not iso or not isinstance(iso, str):
        return None
    try:
        d = datetime.fromisoformat(iso.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    if d.tzinfo is None:
        # 日付のみ・タイムゾーン無しはJSTとみなす
        d = d.replace(tzinfo=JST)
    return d


def fmt_date(iso) -> str:
    d = parse_dt(iso)
    if d is None:
        return ""
    d = d.astimezone(JST)
    return f"{d.year}/{d.month}/{d.day}"


def esc(s) -> str:
    return html.escape(str(s or ""), quote=True)


def safe_url(u) -> str:
    u = str(u or "").strip()
    return u if u.startswith(("http://", "https://")) else ""


def sort_key(a):
    d = parse_dt(a.get("publishedAt"))
    # 日付不正・欠損は末尾
    return (d is not None, d.timestamp() if d else 0)


def build():
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    categories = sorted(data.get("categories", []),
                        key=lambda c: (c.get("order") if isinstance(c.get("order"), (int, float)) else 9999))
    synced_at = data.get("syncedAt", "")

    cat_by_id = {c["id"]: c for c in categories if c.get("id")}
    articles = [a for a in data.get("articles", [])
                if a.get("categoryId") in cat_by_id and a.get("rating") != "bad"]
    for a in articles:
        if a.get("kind") not in KIND_LABELS:
            a["kind"] = "news"
    articles.sort(key=sort_key, reverse=True)

    # カテゴリごとのセクション
    sections = []
    for c in categories:
        color = cat_color(c["id"])
        items = [a for a in articles if a["categoryId"] == c["id"]]
        cards = []
        for a in items:
            url = safe_url(a.get("url"))
            title = esc(a.get("title") or "(無題)")
            title_html = (f'<a href="{esc(url)}" target="_blank" rel="noopener noreferrer">{title}</a>'
                          if url else title)
            kind = a["kind"]
            cards.append(f'''
        <article class="card" data-kind="{esc(kind)}">
          <div class="card-meta">
            <span class="badge badge-{esc(kind)}">{esc(KIND_LABELS[kind])}</span>
            <span class="src">{esc(a.get("source"))}</span>
            <time>{esc(fmt_date(a.get("publishedAt")))}</time>
          </div>
          <h3>{title_html}</h3>
          <p>{esc(a.get("summary"))}</p>
        </article>''')
        empty_hidden = "" if not items else " hidden"
        sections.append(f'''
    <section class="cat-section" data-cat="{esc(c["id"])}">
      <h2><span class="dot" style="background:{color}"></span>{esc(c.get("name"))}<span class="count">{len(items)}件</span></h2>
      <div class="feed">{"".join(cards)}</div>
      <p class="empty"{empty_hidden}>まだ記事がありません</p>
    </section>''')

    cat_tabs = ['<button class="tab active" data-cat="all">全分野</button>']
    for c in categories:
        cat_tabs.append(f'<button class="tab" data-cat="{esc(c["id"])}">'
                        f'<span class="dot" style="background:{cat_color(c["id"])}"></span>{esc(c.get("name"))}</button>')

    kind_counts = {k: sum(1 for a in articles if a["kind"] == k) for k in KIND_LABELS}
    kind_tabs = [f'<button class="ktab active" data-kind="all">すべて <span>{len(articles)}</span></button>']
    for k, label in KIND_LABELS.items():
        kind_tabs.append(f'<button class="ktab" data-kind="{k}">{label} <span>{kind_counts[k]}</span></button>')

    sd = parse_dt(synced_at)
    synced_display = sd.astimezone(JST).strftime("%Y/%m/%d %H:%M") if sd else esc(synced_at)

    html_out = f'''<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>AI活用定点観測</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Shippori+Mincho+B1:wght@400;700;800&family=Zen+Kaku+Gothic+New:wght@400;500;700&family=JetBrains+Mono:wght@400;500;700&display=swap">
<style>
  :root {{
    --bg:#f4f5f7; --surface:#fff; --border:#d8dbe2; --text:#14181f; --text-muted:#5b6270;
    --accent:#2453c2; --accent-soft:#e4ebfc; --shadow:0 1px 2px rgba(20,24,31,.04),0 8px 24px -12px rgba(20,24,31,.12);
    --tips:#1F7A5C; --tips-soft:#e1f2ea; --news:#2453c2; --news-soft:#e4ebfc; --concept:#7A3E9D; --concept-soft:#f1e6f7;
  }}
  @media (prefers-color-scheme: dark) {{
    :root {{
      --bg:#10131a; --surface:#171b24; --border:#2b3140; --text:#e7e9ee; --text-muted:#9aa1b0;
      --accent:#6e93f2; --accent-soft:#22304f; --shadow:0 1px 2px rgba(0,0,0,.3),0 12px 28px -14px rgba(0,0,0,.55);
      --tips:#5cc49a; --tips-soft:#163328; --news:#6e93f2; --news-soft:#22304f; --concept:#c08ae0; --concept-soft:#33223f;
    }}
  }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; background:var(--bg); color:var(--text); font-family:"Zen Kaku Gothic New","Hiragino Sans","Noto Sans JP",sans-serif; -webkit-font-smoothing:antialiased; }}
  .app {{ max-width:1080px; margin:0 auto; padding:20px 20px 64px; }}
  .masthead {{ border-bottom:3px solid var(--text); padding-bottom:14px; margin-bottom:10px; }}
  .site-title {{ font-family:"Shippori Mincho B1",serif; font-weight:800; font-size:clamp(26px,4vw,34px); letter-spacing:.04em; margin:0; }}
  .site-sub {{ font-size:12px; color:var(--text-muted); margin-top:2px; }}
  .sync-note {{ font-size:11.5px; color:var(--text-muted); background:var(--accent-soft); border:1px solid var(--border); border-radius:8px; padding:8px 12px; margin:14px 0; line-height:1.6; }}
  .sync-note a {{ color:var(--accent); font-weight:700; }}
  .tabs {{ display:flex; gap:6px; overflow-x:auto; padding:8px 0; }}
  button {{ font:inherit; }}
  .tab, .ktab {{ flex:none; display:flex; align-items:center; gap:6px; background:var(--surface); border:1px solid var(--border); color:var(--text-muted); padding:7px 13px; border-radius:999px; font-size:13px; font-weight:500; cursor:pointer; white-space:nowrap; }}
  .ktab span {{ font-family:"JetBrains Mono",monospace; font-size:11px; opacity:.7; }}
  .dot {{ display:inline-block; width:8px; height:8px; border-radius:50%; }}
  .tab.active, .ktab.active {{ background:var(--text); border-color:var(--text); color:var(--bg); }}
  .cat-section {{ margin-top:26px; }}
  .cat-section h2 {{ display:flex; align-items:center; gap:8px; font-family:"Shippori Mincho B1",serif; font-size:20px; margin:0 0 12px; padding-bottom:6px; border-bottom:1px solid var(--border); }}
  .cat-section h2 .count {{ margin-left:auto; font-family:"JetBrains Mono",monospace; font-size:12px; font-weight:400; color:var(--text-muted); }}
  .feed {{ display:grid; grid-template-columns:repeat(2,1fr); gap:14px; }}
  @media (max-width:680px) {{ .feed {{ grid-template-columns:1fr; }} .app {{ padding:16px 14px 48px; }} }}
  .card {{ background:var(--surface); border:1px solid var(--border); border-radius:12px; padding:16px; box-shadow:var(--shadow); display:flex; flex-direction:column; gap:8px; }}
  .card:hover {{ border-color:var(--accent); }}
  .card-meta {{ display:flex; align-items:center; gap:8px; font-size:11.5px; color:var(--text-muted); flex-wrap:wrap; }}
  .card-meta time {{ font-family:"JetBrains Mono",monospace; margin-left:auto; }}
  .badge {{ font-size:11px; font-weight:700; padding:2px 8px; border-radius:999px; }}
  .badge-tips {{ color:var(--tips); background:var(--tips-soft); }}
  .badge-news {{ color:var(--news); background:var(--news-soft); }}
  .badge-concept {{ color:var(--concept); background:var(--concept-soft); }}
  .card h3 {{ margin:0; font-size:16px; line-height:1.45; font-weight:700; }}
  .card h3 a {{ color:var(--text); text-decoration:none; }}
  .card h3 a:hover {{ color:var(--accent); text-decoration:underline; }}
  .card p {{ margin:0; font-size:13px; line-height:1.65; color:var(--text-muted); }}
  .empty {{ font-size:13px; color:var(--text-muted); background:var(--surface); border:1px dashed var(--border); border-radius:10px; padding:14px; margin:0; }}
  footer {{ margin-top:34px; padding-top:16px; border-top:1px solid var(--border); font-size:11.5px; color:var(--text-muted); }}
  footer a {{ color:var(--accent); }}
  [hidden] {{ display:none !important; }}
</style>
</head>
<body>
<div class="app">
  <header class="masthead">
    <h1 class="site-title">AI活用定点観測</h1>
    <div class="site-sub">Claude Code・AIコーディングツールの実用Tipsから、生成AI業界の動き、AIをめぐる考え方まで(静的ミラー)</div>
  </header>
  <div class="sync-note">最終同期: <strong>{synced_display}</strong>(JST)。これは1日1回自動で同期されるスナップショットです。最新の記事や評価・分野の管理は <a href="{esc(ARTIFACT_URL)}" target="_blank" rel="noopener">claude.ai の本体ページ</a> で行われます。</div>
  <nav class="tabs" id="cat-tabs">{"".join(cat_tabs)}</nav>
  <nav class="tabs" id="kind-tabs">{"".join(kind_tabs)}</nav>
  <main id="main">{"".join(sections)}</main>
  <footer>AI活用定点観測 ・ 静的ミラー ・ <a href="https://github.com/matsushima-ui/claude-code-benricho" target="_blank" rel="noopener">matsushima-ui/claude-code-benricho</a></footer>
</div>
<script>
(function () {{
  var cat = 'all', kind = 'all';
  function apply() {{
    document.querySelectorAll('.cat-section').forEach(function (s) {{
      s.hidden = (cat !== 'all' && s.getAttribute('data-cat') !== cat);
      var shown = 0;
      s.querySelectorAll('.card').forEach(function (c) {{
        var hide = (kind !== 'all' && c.getAttribute('data-kind') !== kind);
        c.hidden = hide;
        if (!hide) shown++;
      }});
      s.querySelector('.count').textContent = shown + '件';
      s.querySelector('.empty').hidden = shown > 0;
    }});
  }}
  function bind(id, cls, attr, set) {{
    var nav = document.getElementById(id);
    nav.addEventListener('click', function (e) {{
      var b = e.target.closest('.' + cls);
      if (!b) return;
      nav.querySelectorAll('.' + cls).forEach(function (t) {{ t.classList.remove('active'); }});
      b.classList.add('active');
      set(b.getAttribute(attr));
      apply();
    }});
  }}
  bind('cat-tabs', 'tab', 'data-cat', function (v) {{ cat = v; }});
  bind('kind-tabs', 'ktab', 'data-kind', function (v) {{ kind = v; }});
}})();
</script>
</body>
</html>
'''
    OUT_PATH.write_text(html_out, encoding="utf-8")
    print(f"Wrote {OUT_PATH} ({len(articles)} articles, {len(categories)} categories)")


if __name__ == "__main__":
    build()
