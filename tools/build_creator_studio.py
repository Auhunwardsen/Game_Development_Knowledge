#!/usr/bin/env python3
"""Build a single-document Creator Studio from its editor workspaces."""
from __future__ import annotations

import argparse
import html
import json
from pathlib import Path
import re
import tempfile


CATEGORIES = [
    ("Create", [("Scene Builder", "creator", "model"), ("Model & Part Inspector", "studio", "model"),
                ("Image & Capture", "creator", "scan"), ("Asset Exchange", "studio", "exchange"),
                ("GUI Designer", "studio", "designer"), ("Validate & Export", "creator", "export")]),
    ("Animate", [("Skeleton Rig", "creator", "rig"), ("Clip Animator", "studio", "anim"),
                  ("Motion Capture", "studio", "motion")]),
    ("Look", [("Effects Composer", "creator", "vfx"), ("Lighting & Effects", "studio", "lighting"),
               ("Texture Painter", "creator", "paint"), ("Sprite & Palette", "studio", "sprite")]),
    ("Audio", [("SFX Builder", "creator", "audio"), ("Audio Mixer", "studio", "audio")]),
    ("World", [("Level & Arena", "studio", "level"), ("Narrative Studio", "studio", "narrative")]),
]


def _parts(source: str) -> tuple[str, str, str]:
    head = re.search(r"<head\b[^>]*>(.*?)</head\s*>", source, re.I | re.S)
    body = re.search(r"<body\b([^>]*)>(.*?)</body\s*>", source, re.I | re.S)
    if not head or not body:
        raise ValueError("workspace HTML needs head and body elements")
    if re.search(r"<(?:script|link)\b[^>]+(?:src|href)=", head.group(1), re.I):
        raise ValueError("external head dependencies cannot be merged into the dashboard")
    if re.search(r"<script\b[^>]+src=", body.group(2), re.I):
        raise ValueError("external scripts cannot be merged into the dashboard")
    styles = "\n".join(re.findall(r"<style\b[^>]*>(.*?)</style\s*>", head.group(1), re.I | re.S))
    body_inner = re.sub(r"<style\b[^>]*>.*?</style\s*>", "", body.group(2), flags=re.I | re.S)
    class_match = re.search(r"\bclass=[\"']([^\"']*)[\"']", body.group(1), re.I)
    return styles, body_inner, class_match.group(1) if class_match else ""


def _scope_css(css: str, root_id: str) -> str:
    css = re.sub(r":root\b", ":scope", css)
    css = re.sub(r"\bhtml\s*,\s*body\b", ":scope", css, flags=re.I)
    css = re.sub(r"\bbody\b", ":scope", css, flags=re.I)
    return f"@scope (#{root_id}) {{\n{css}\n}}"


def _ids(source: str) -> set[str]:
    return set(re.findall(r"\bid=[\"']([^\"']+)[\"']", source, re.I))


def _namespace_regular(source: str) -> str:
    for ident in sorted(_ids(source), key=len, reverse=True):
        renamed = "studio_" + ident
        source = source.replace(f'"{ident}"', f'"{renamed}"')
        source = source.replace(f"'{ident}'", f"'{renamed}'")
        source = re.sub(r"#" + re.escape(ident) + r"(?![\w-])", "#" + renamed, source)
    for quote in ("'", '"'):
        source = source.replace(quote + "room-" + quote, quote + "studio_room-" + quote)
        source = source.replace(quote + "tab-" + quote, quote + "studio_tab-" + quote)
        source = source.replace(quote + "wsFocus-" + quote, quote + "studio_wsFocus-" + quote)
        source = source.replace(quote + "#room-", quote + "#studio_room-")
        source = source.replace(quote + "#tab-", quote + "#studio_tab-")
    source = source.replace("document.querySelectorAll(", "studioRoot.querySelectorAll(")
    source = source.replace("document.querySelector(", "studioRoot.querySelector(")
    source = source.replace("document.body", "studioRoot")
    source = source.replace("document.documentElement", "studioRoot")
    patch_panel = re.compile(
        r'(<div id="studio_studioPatchPanel"[^>]*>)\s*<div class="card">\s*'
        r'<strong>(.*?)</strong>\s*<pre id="studio_patchBox">(.*?)</pre>\s*'
        r'</div>\s*</div>', re.S,
    )
    source, patch_count = patch_panel.subn(
        r'\1<details class="studio-patch-details"><summary>\2</summary>'
        r'<div class="card"><pre id="studio_patchBox">\3</pre></div></details></div>',
        source,
    )
    if patch_count != 1:
        raise ValueError("regular Studio patch preview structure changed; scrollable dock cannot be wired safely")
    for original, unified in (
        ("<h1>3D Model &amp; Parts</h1>", "<h1>Model &amp; Part Inspector</h1>"),
        ("<h1>Animation</h1>", "<h1>Clip Animator</h1>"),
        ("<h1>Lighting &amp; VFX</h1>", "<h1>Lighting &amp; Effects</h1>"),
        ("<h1>Sound &amp; Mix</h1>", "<h1>Audio Mixer</h1>"),
    ):
        source = source.replace(original, unified)
    source = source.replace(">3D Model &amp; Parts<", ">Model &amp; Part Inspector<")
    # Most regular workspace IDs are explicit strings and were prefixed above.
    # GUI Designer also iterates an object whose keys are IDs, so its helper must
    # accept both those dynamic names and already-prefixed literal names.
    source = source.replace(
        "document.getElementById(id)",
        "document.getElementById(String(id).startsWith('studio_')?id:'studio_'+id)",
    )
    return source


def _creator_body(source: str) -> str:
    boot = "window.onload = boot;"
    if source.count(boot) != 1 or "(function() {\n  'use strict';" not in source:
        raise ValueError("GDK Creator script structure changed; workspace control cannot be wired safely")
    source = source.replace(
        "(function() {\n  'use strict';",
        "(function() {\n  'use strict';\n  const creatorRoot = window.document.getElementById('creator-app');",
        1,
    )
    source = source.replace("document.querySelectorAll(", "creatorRoot.querySelectorAll(")
    source = source.replace("document.querySelector(", "creatorRoot.querySelector(")
    source = source.replace("document.body", "creatorRoot")
    source = source.replace(">GDK Studio<", ">Creator Studio<")
    source = source.replace(boot, "window.setCreatorWorkspace = setWorkspace;\n  " + boot, 1)
    return source


def build(creator_path: Path, studio_path: Path, out_path: Path, title: str) -> dict:
    creator = creator_path.read_text(encoding="utf-8")
    studio = studio_path.read_text(encoding="utf-8")
    creator_styles, creator_body, _ = _parts(creator)
    studio = _namespace_regular(studio)
    studio_styles, studio_body, studio_classes = _parts(studio)
    studio_body = "<script>const studioRoot=window.document.getElementById('studio-app');</script>" + studio_body
    creator_body = _creator_body(creator_body)
    creator_ids = _ids(creator)
    regular_namespaced_ids = {"studio_" + ident for ident in _ids(studio)}
    collisions = creator_ids & regular_namespaced_ids
    if collisions:
        raise ValueError("workspace element ID collision after merge: " + ", ".join(sorted(collisions)[:8]))
    if "@keyframes" in (creator_styles + studio_styles).lower() or "@font-face" in (creator_styles + studio_styles).lower():
        raise ValueError("global CSS at-rules need a scoped merge rule before packaging")

    common_style = """
:root{color-scheme:dark;--bg:#0c1420;--panel:#121e2d;--panel2:#182538;--ink:#e7eef8;--muted:#9aadc2;--accent:#75e1cb;--border:#26374a;--ok:#5fe3b5;--canvas:#0c1420}
*{box-sizing:border-box}html,body{margin:0;width:100%;height:100%;overflow:hidden;background:var(--canvas);color:var(--ink);font:13px/1.4 system-ui,Segoe UI,sans-serif}
.app{height:100%;display:grid;grid-template-rows:48px 38px 26px minmax(0,1fr)}
#tab-words-btn{margin-left:auto;min-height:28px;padding:2px 12px;background:#20363b;color:#74e0cc;border:1px solid #396e72;border-radius:8px;cursor:pointer}#tab-words{position:fixed;right:12px;top:52px;width:360px;max-width:calc(100vw - 24px);max-height:70vh;overflow:auto;z-index:400;background:#101a2b;color:#dbe6ff;border:1px solid #396e72;border-radius:10px;padding:12px;font:13px/1.45 system-ui,sans-serif}#tab-words[hidden]{display:none}#tab-words input{width:100%;box-sizing:border-box;margin-bottom:8px;padding:6px 8px;background:#0b1120;color:inherit;border:1px solid #2a3c5f;border-radius:6px}#tab-words dl{margin:0}#tab-words dt{font-weight:700;color:#74e0cc;margin-top:8px}#tab-words dd{margin:0}#tab-words i{display:block;font-style:normal;font-size:12px;color:#ffc76b}
.tab-purpose{margin:0;padding:4px 14px;font-size:12px;line-height:18px;color:var(--muted);background:#0e1824;border-bottom:1px solid var(--border);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.tab-purpose b{color:var(--ink);font-weight:600}
#studio-app .bridge-bar{display:flex;flex-wrap:wrap;align-items:center;gap:6px;flex-basis:100%;margin-top:8px}#studio-app .bridge-bar button{min-height:30px;padding:4px 10px}#studio-app .bridge-bar input[type=text]{width:130px}#studio-app .bridge-bar span{color:var(--muted);font-size:12px}#studio-app .ws-heading{flex-wrap:wrap}
.app-header{display:flex;align-items:center;gap:14px;min-width:0;padding:0 12px;background:var(--panel);border-bottom:1px solid var(--border)}
.brand{font-weight:800;font-size:16px;white-space:nowrap;letter-spacing:.02em}
.category-nav,.workspace-nav{display:flex;align-items:center;gap:5px;min-width:0;overflow-x:auto;scrollbar-width:thin;padding:0 12px;background:#101a27;border-bottom:1px solid var(--border)}
.workspace-nav{background:#0e1824}.category-tab,.workspace-tab{font:inherit;font-weight:650;color:var(--muted);background:transparent;border:1px solid transparent;border-radius:6px;padding:6px 11px;white-space:nowrap;cursor:pointer}
.category-tab{border-radius:0;padding-inline:13px}.category-tab[aria-selected=true]{color:var(--accent);box-shadow:inset 0 -2px var(--accent)}
.workspace-tab[aria-selected=true]{color:var(--accent);background:#20363b;border-color:#396e72}
.category-tab:focus-visible,.workspace-tab:focus-visible{outline:2px solid var(--accent);outline-offset:1px}
.work-area{position:relative;min-height:0}.cs-work-root{position:absolute;inset:0;display:none!important;overflow:hidden;background:var(--canvas)}.cs-work-root.active{display:block!important}#studio-app.cs-work-root.active{display:grid!important;overflow-y:auto!important;overflow-x:hidden!important}
#creator-app{--bg-canvas:#0c1420;--bg-panel:#121e2d;--bg-elev:#182538;--bg-card:#162233;--bg-hover:#20363b;--line:#26374a;--line-soft:#202e40;--txt:#e7eef8;--muted:#9aadc2;--gold:#75e1cb;--amber:#e9a45c;--crimson:#e16b7a;--mint:#75e1cb;--blue:#73aee8}
#creator-app{width:100%;height:100%;min-height:0;overflow:hidden}
#creator-app.cs-work-root.active{overflow:auto!important}
#creator-app #boneOutliner{max-height:none!important;overflow:visible!important;overscroll-behavior:initial!important}
#creator-app #appShell{width:100%;height:100%;min-height:0}
#creator-app #topBar .brand{display:none}
#creator-app #workspaceTabs{display:none!important}
#studio-app #studio_studioNavigation .tabs{display:none!important}
#studio-app #studio_studioNavigation div:first-child{display:none!important}
#studio-app #studio_studioNavigation{min-height:38px;padding:6px 12px;justify-content:flex-end}
#studio-app .studio-breadcrumb{display:none!important}
#studio-app #studio_studioNavigation{display:block!important;position:relative!important;grid-row:1!important;height:0!important;min-height:0!important;overflow:visible!important;padding:0!important;border:0!important;background:transparent!important;z-index:12}
#studio-app #studio_studioNavigation>div:last-child{position:absolute;top:6px;left:12px;display:flex!important;align-items:center;gap:6px!important;margin:0!important}
#studio-app .studio-topbar{grid-row:1!important;min-height:46px!important;padding:5px 12px!important;gap:8px!important}
#studio-app .studio-context{display:none!important}
#studio-app .studio-top-actions{flex-wrap:nowrap;justify-content:flex-end;gap:6px;min-width:0}
#studio-app .studio-top-actions button{min-height:32px;padding:5px 9px}
#studio-app #studio_studioQuickOpen,#studio-app #studio_studioOverview,#studio-app #studio_studioLayout{display:inline-flex!important}
#studio-app.studio-wide{height:100%!important;min-height:100%!important;grid-template-rows:46px 0 auto auto!important}
#studio-app #studio_studioPatchPanel{grid-column:1!important;grid-row:4!important;height:auto!important;max-height:none!important;min-height:0!important;overflow:visible!important;padding:0 12px 14px!important}
#studio-app .studio-patch-details{border:1px solid var(--border);border-radius:9px;background:var(--panel);overflow:hidden}
#studio-app .studio-patch-details>summary{cursor:pointer;list-style:none;padding:10px 14px;font-weight:700;color:var(--ink)}
#studio-app .studio-patch-details>summary::-webkit-details-marker{display:none}
#studio-app .studio-patch-details>summary::before{content:'▸';display:inline-block;width:18px;color:var(--accent)}
#studio-app .studio-patch-details[open]>summary::before{content:'▾'}
#studio-app .studio-patch-details:not([open])>.card{display:none!important}
#studio-app .studio-patch-details[open]>.card{display:block!important}
#studio-app .studio-patch-details .card{margin:0;border:0;border-top:1px solid var(--border);border-radius:0;padding:10px 12px}
#studio-app .studio-patch-details pre{max-height:42vh;overflow:auto;margin:0;white-space:pre-wrap;overflow-wrap:anywhere}
#studio-app details:not([open])>:not(summary){display:none!important}
/* Keep the merged Studio on one vertical scroll surface. Docked editor panels
   grow with their content so controls stay reachable by scrolling the workspace. */
#studio-app :is(.anim-panel-body,.ws-panel-body){max-height:none!important;overflow-y:visible!important;overscroll-behavior:initial!important}
#studio-app header{overflow:visible!important}
#studio-app input[type=range]{accent-color:var(--accent)!important}
#studio-app :is(button,select,input,textarea,a,canvas):focus-visible{outline:2px solid var(--accent)!important;outline-offset:2px}
#studio-app button,#studio-app select{border-radius:7px}
#studio-app .studio-top-actions{flex-wrap:nowrap!important;white-space:nowrap;margin-left:auto!important}
#studio-app #studio_studioNavigation>div:last-child{left:12px;top:6px}
@media(min-width:901px) and (max-width:1100px){#creator-app.left-hidden #toolShelf{left:12px!important}}
@media(max-width:900px){
 #studio-app #studio_room-anim.animation-workspace.active{grid-template-columns:minmax(0,1fr)!important;grid-template-areas:"heading" "viewport" "timeline" "outliner" "inspector"!important}
 #creator-app #leftDock,#creator-app #rightDock{top:350px!important}
 #creator-app #toolShelf{top:12px!important;left:12px!important;right:auto!important;flex-direction:column!important;flex-wrap:nowrap!important;max-width:60px!important}
 #studio-app.studio-wide{grid-template-rows:82px 0 auto auto!important}
 #studio-app #studio_studioNavigation{height:38px!important;min-height:38px!important}
 #studio-app #studio_studioNavigation>div:last-child{top:4px;left:8px}
 #studio-app .studio-topbar{grid-row:1!important;min-height:44px!important;margin-top:38px!important;padding:4px 8px!important}
 #studio-app .studio-top-actions{width:100%!important;margin:0!important;overflow-x:auto!important;justify-content:flex-start!important;scrollbar-width:thin}
}
#studio-app:not(.prod-light){--bg:#0c1420;--panel:#121e2d;--panel2:#182538;--ink:#e7eef8;--muted:#9aadc2;--accent:#75e1cb;--border:#26374a;--ok:#5fe3b5;--canvas:#0c1420;background:var(--bg);color:var(--ink)}
#studio-app:not(.prod-light) .studio-topbar,#studio-app:not(.prod-light) #studioPatchPanel{background:var(--panel);color:var(--ink);border-color:var(--border)}
#studio-app:not(.prod-light) .card,#studio-app:not(.prod-light) .room .card{background:var(--panel);border-color:var(--border);box-shadow:none}
#studio-app:not(.prod-light) :is(button,select,input:not([type=range]):not([type=checkbox]):not([type=file]),textarea){background:var(--panel2);color:var(--ink);border-color:var(--border)}
#studio-app:not(.prod-light) button:hover{background:#20363b;border-color:#396e72}
#studio-app:not(.prod-light) .btn-primary{color:#0b2421;background:var(--accent);border-color:var(--accent)}
#studio-app:not(.prod-light) .btn-primary:hover{background:#98eddb;color:#0b2421}
#studio-app:not(.prod-light) .tab.active{color:var(--accent);background:#20363b;border-color:#396e72;box-shadow:inset 0 -2px var(--accent)}
#studio-app:not(.prod-light) .nav-group{color:var(--muted)}
#studio-app:not(.prod-light) input[type=range]{accent-color:var(--accent)!important}
#studio-app:not(.prod-light) canvas{background:var(--canvas)!important;border-color:var(--border)!important}
#studio-app.ws-focus .room.active.ws-room:not(.animation-workspace):not(#_){grid-template-columns:minmax(0,1fr);grid-template-areas:"heading" "viewport" "timeline"}
#studio-app.ws-focus .room.active.ws-room:not(#_) :is(.ws-inspector,.ws-outliner){display:none!important}
#studio-app:not(.prod-light) :is(button,select,input,textarea,a,canvas):focus-visible{outline:2px solid var(--accent)!important;outline-offset:2px}
#studio-app .tab.active,#studio-app .btn-primary{background:#20363b;border-color:#396e72;color:var(--accent)}
#studio-app .card,#studio-app .room .card{background:var(--panel);border-color:var(--border)}
@media(max-width:620px){.app{grid-template-rows:46px 36px 26px minmax(0,1fr)}.app-header{gap:8px;padding:0 7px}.brand{font-size:14px}.category-nav,.workspace-nav{padding:0 6px}.category-tab,.workspace-tab{padding:5px 8px;font-size:12px}}
"""
    nav = "".join(
        f'<button type="button" id="category-tab-{i}" class="category-tab" role="tab" aria-selected="{"true" if i == 0 else "false"}" aria-controls="workspace-panel" tabindex="{"0" if i == 0 else "-1"}" data-category="{i}">{html.escape(label)}</button>'
        for i, (label, _) in enumerate(CATEGORIES)
    )
    categories_json = json.dumps(CATEGORIES, ensure_ascii=True).replace("</", "<\\/")
    ui = Path(__file__).resolve().parent / "studio_ui"
    tabs = json.loads((ui / "tab_contract.json").read_text(encoding="utf-8"))["tabs"]
    missing = {f"{app}:{key}" for _, items in CATEGORIES for _, app, key in items} ^ set(tabs)
    if missing:
        raise ValueError("tab_contract.json and CATEGORIES disagree: " + ", ".join(sorted(missing)))
    tabs_json = json.dumps(tabs, ensure_ascii=True).replace("</", "<\\/")
    words_json = json.dumps(json.loads((ui / "words.json").read_text(encoding="utf-8")), ensure_ascii=False).replace("</", "<\\/")
    bridge = (ui / "scene_bridge.js").read_text(encoding="utf-8")
    page = f'''<!doctype html><html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(title)}</title>
<style>{common_style}</style><style>{_scope_css(creator_styles, "creator-app")}</style><style>{_scope_css(studio_styles, "studio-app")}</style>
</head><body><section id="tab-words" aria-label="Words" hidden></section><div class="app">
<header class="app-header"><div class="brand">Creator Studio</div><nav class="category-nav" role="tablist" aria-label="Workspace categories">{nav}</nav><button id="tab-words-btn" type="button" aria-expanded="false" aria-controls="tab-words" title="What the terms mean, and where to see them">Words</button></header>
<nav id="workspace-nav" class="workspace-nav" role="tablist" aria-label="Creator Studio workspaces"></nav>
<p id="tab-purpose" class="tab-purpose" role="note"></p>
<main id="workspace-panel" class="work-area" role="tabpanel" aria-labelledby="category-tab-0"><div id="creator-app" class="cs-work-root active" role="tabpanel" aria-labelledby="workspace-tab-creator-model">{creator_body}</div>
<div id="studio-app" class="cs-work-root {html.escape(studio_classes)}" role="tabpanel" aria-labelledby="workspace-tab-studio-model">{studio_body}</div></main></div>
<script>window.CREATOR_TABS={tabs_json};window.CREATOR_WORDS={words_json};
{bridge}</script>
<script>(function(){{
const categories={categories_json};
const creatorRoot=document.getElementById('creator-app'),studioRoot=document.getElementById('studio-app');
const categoryTabs=[...document.querySelectorAll('.category-tab')],workspaceNav=document.getElementById('workspace-nav');
function bindTabKeys(list,selector){{list.addEventListener('keydown',event=>{{if(!['ArrowLeft','ArrowRight','Home','End'].includes(event.key))return;const tabs=[...list.querySelectorAll(selector)];const current=tabs.indexOf(document.activeElement);if(current<0)return;event.preventDefault();const next=event.key==='Home'?0:event.key==='End'?tabs.length-1:(current+(event.key==='ArrowRight'?1:-1)+tabs.length)%tabs.length;tabs[next].focus();tabs[next].click();}});}}
function openWorkspace(tab){{const app=tab.dataset.app,key=tab.dataset.workspace,creator=app==='creator';creatorRoot.classList.toggle('active',creator);studioRoot.classList.toggle('active',!creator);workspaceNav.querySelectorAll('.workspace-tab').forEach(t=>{{const selected=t===tab;t.setAttribute('aria-selected',String(selected));t.tabIndex=selected?0:-1;}});const panel=creator?creatorRoot:studioRoot;panel.setAttribute('aria-labelledby',tab.id);if(creator){{window.setCreatorWorkspace(key);window.syncCreatorVideoReviewUi?.();}}else window.showRoom(key,document.getElementById('studio_tab-'+key));document.dispatchEvent(new CustomEvent('creator-workspace',{{detail:{{app,key}}}}));}}
function showCategory(index,route){{const items=categories[index][1],selected=categoryTabs[index];categoryTabs.forEach(t=>{{const active=t===selected;t.setAttribute('aria-selected',String(active));t.tabIndex=active?0:-1;}});document.getElementById('workspace-panel').setAttribute('aria-labelledby',selected.id);workspaceNav.innerHTML=items.map(([label,app,key],i)=>`<button type="button" id="workspace-tab-${{app}}-${{key}}" class="workspace-tab" role="tab" aria-selected="${{i===0}}" aria-controls="${{app}}-app" tabindex="${{i===0?0:-1}}" data-app="${{app}}" data-workspace="${{key}}">${{label}}</button>`).join('');const tabs=[...workspaceNav.querySelectorAll('.workspace-tab')],tab=route?tabs.find(t=>t.dataset.app===route.app&&t.dataset.workspace===route.key):tabs[0];if(tab)openWorkspace(tab);}}
window.openCreatorStudioWorkspace=(app,key)=>{{const index=categories.findIndex(([,items])=>items.some(([,candidateApp,candidateKey])=>candidateApp===app&&candidateKey===key));if(index<0)return false;showCategory(index,{{app,key}});const tab=[...workspaceNav.querySelectorAll('.workspace-tab')].find(t=>t.dataset.app===app&&t.dataset.workspace===key);tab?.focus();return Boolean(tab);}};
categoryTabs.forEach((tab,index)=>tab.addEventListener('click',()=>showCategory(index)));workspaceNav.addEventListener('click',event=>{{const tab=event.target.closest('.workspace-tab');if(tab)openWorkspace(tab);}});bindTabKeys(document.querySelector('.category-nav'),'.category-tab');bindTabKeys(workspaceNav,'.workspace-tab');showCategory(0);
}})();</script></body></html>'''
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(page, encoding="utf-8")
    return {"ok": True, "output": str(out_path.resolve()), "bytes": out_path.stat().st_size,
            "workspace_count": sum(len(items) for _, items in CATEGORIES), "category_count": len(CATEGORIES),
            "iframes": 0, "embedded_workspaces": [str(creator_path.resolve()), str(studio_path.resolve())]}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--creator", type=Path, help="GDK Creator HTML; use --generate-creator for a clean generic build")
    parser.add_argument("--generate-creator", action="store_true", help="Build a generic Creator workspace temporarily")
    parser.add_argument("--project-dir", type=Path, help="Generate Creator workspace data from one project")
    parser.add_argument("--studio", type=Path, default=Path(__file__).resolve().parents[1] / "studio" / "modules" / "regular_workspace.html")
    parser.add_argument("--out", required=True, type=Path, help="single merged dashboard HTML")
    parser.add_argument("--title", default="Creator Studio")
    parser.add_argument("--claude-page", action="store_true", help="Also make saving and yes/no questions work when the file is used as a page inside the Claude app")
    args = parser.parse_args()
    generated = args.generate_creator or args.project_dir is not None
    if bool(args.creator) == generated:
        parser.error("provide exactly one of --creator, --generate-creator, or --project-dir")
    if not args.studio.is_file():
        parser.error(f"workspace source does not exist: {args.studio}")
    if args.creator:
        if not args.creator.is_file():
            parser.error(f"Creator source does not exist: {args.creator}")
        result = build(args.creator, args.studio, args.out, args.title)
    else:
        from gdk_creator import build_creator_html
        with tempfile.TemporaryDirectory(prefix="creator_studio_") as temp:
            temp_path = Path(temp)
            creator_path = temp_path / "creator_workspace.html"
            source_project = args.project_dir or temp_path
            build_creator_html(source_project, creator_path, include_project_glbs=args.project_dir is not None, title=args.title)
            result = build(creator_path, args.studio, args.out, args.title)
    if args.claude_page:
        page, extra = args.out.read_text(encoding="utf-8"), (Path(__file__).parent / "studio_ui" / "claude_page.html").read_text(encoding="utf-8")
        args.out.write_text(page.replace("</title>", "</title>" + extra, 1), encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
