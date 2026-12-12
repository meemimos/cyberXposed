"""The site's icon set and its micro-animations, in one place.

Every icon is a 24x24 line icon: currentColor, stroke 1.6, round caps and joins. Only the part you act on
(an arrow, a pen, a tick) uses the accent colour (class "a"). build.py injects ICONS into the home page as
window-free JS (`const ICON = {...}`) and CSS into both the home page and assets/chrome.css, so the static
pages share the same icons and motion.

Motion rules: each animation runs once, takes 200-600 ms and moves only the accent part. All of it is off
under html.calm (the "Reduce effects" toggle) and prefers-reduced-motion; the state still changes, nothing moves.

To add an icon: add its inner SVG to SHAPES, then use svg("name") in Python or ICON.name in src/index.html.
"""

GITHUB = ("M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94"
          "-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07"
          "-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27"
          ".68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95"
          ".29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.013 8.013 0 0016 8c0-4.42-3.58-8-8-8z")
SHIELD = "M12 3l7 3v5.5c0 4.3-3 7.7-7 9.5-4-1.8-7-5.2-7-9.5V6z"

SHAPES = {
    # "Correct the record": GitHub mark with a pen badge cut out of its corner (opens a prefilled GitHub issue)
    "fix": (f'<path d="{GITHUB}" transform="translate(1 1)" fill="currentColor" stroke="none"/>'
            '<circle class="cut" cx="17.5" cy="17.5" r="6.2" fill="#0f0f11" stroke="none"/>'
            '<g class="pen"><path class="a" d="M19.5 12.5l3 3-6 6h-3v-3zM17.5 14.5l3 3"/></g>'),
    "share": ('<path d="M5 13v6.5h14V13"/><g class="arr"><path class="a" d="M12 15V4M8 8l4-4 4 4"/></g>'
              '<path class="a tick" d="M8 8.5l3 3 5.5-6.5"/>'),
    "copy": ('<path class="back" d="M16 8V5.5A1.5 1.5 0 0014.5 4h-9A1.5 1.5 0 004 5.5v9A1.5 1.5 0 005.5 16H8"/>'
             '<rect x="8" y="8" width="12" height="12" rx="2.5"/><path class="a tick" d="M11 14l2 2 4-4.5"/>'),
    "ext": ('<path d="M11 5H6a1 1 0 00-1 1v12a1 1 0 001 1h12a1 1 0 001-1v-5"/>'
            '<g class="out"><path class="a" d="M14 4h6v6M20 4l-8 8"/></g>'),
    "next": '<path d="M9 6l6 6-6 6"/>',
    "prev": '<path d="M15 6l-6 6 6 6"/>',
    "search": ('<g class="mag"><circle cx="10.5" cy="10.5" r="6.5"/><circle class="a ring" cx="10.5" cy="10.5" r="6.5"/>'
               '<path class="a" d="M15.5 15.5L20 20"/></g>'),
    "multi": ('<rect x="3" y="7" width="13" height="13" rx="3"/><path d="M8 4h9a3 3 0 013 3v9"/>'
              '<g class="plus"><path class="a" d="M9.5 10.5v6M6.5 13.5h6"/></g>'),
    "fx": ('<path class="ln" d="M4 7h10M4 12h16M4 17h8"/>'
           '<g class="spark"><path class="a" d="M18 3.5l.8 1.7 1.7.8-1.7.8-.8 1.7-.8-1.7-1.7-.8 1.7-.8z"/></g>'),
    "ok": f'<path class="sh" d="{SHIELD}"/><path class="a tk" d="M8.5 12l2.5 2.5 4.5-5"/>',
    "close": '<path d="M7 7l10 10M17 7L7 17"/>',
    "reticle": ('<g class="r1"><circle cx="12" cy="12" r="7"/><path d="M12 2v4M12 18v4M2 12h4M18 12h4"/></g>'
                '<circle class="dot" cx="12" cy="12" r="2.2" fill="#ff3d5e" stroke="none"/>'),
    "archive": ('<rect x="3" y="4" width="18" height="5" rx="1.5"/><path d="M5 9v9.5A1.5 1.5 0 006.5 20h11a1.5 1.5 0 001.5-1.5V9"/>'
                '<path class="a" d="M10 13h4"/>'),
    "no": '<circle cx="12" cy="12" r="9"/><path d="M8.5 8.5l7 7"/>',
    "info": '<circle cx="12" cy="12" r="9"/><path d="M12 11v5.5M12 7.6v.1"/>',
    "rss": '<path d="M5 11a8 8 0 018 8M5 5a14 14 0 0114 14"/><circle class="a" cx="6" cy="18" r="1.4" fill="currentColor"/>',
    "mail": '<rect x="3" y="5.5" width="18" height="13" rx="2.5"/><path class="a" d="M4 7.5l8 6 8-6"/>',
}


def svg(name, cls=""):
    """Inline SVG for an icon. Decorative: the control around it carries the accessible name."""
    c = f"ic ic-{name}" + (f" {cls}" if cls else "")
    return (f'<svg class="{c}" viewBox="0 0 24 24" width="1em" height="1em" aria-hidden="true" focusable="false" '
            'fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">'
            f'{SHAPES[name]}</svg>')


def js():
    """`const ICON = {...}` for src/index.html (the __ICONS__ placeholder)."""
    import json
    return json.dumps({k: svg(k) for k in SHAPES}, ensure_ascii=False)


# Sort arrows for table headers: a pair of chevrons, the active one in the accent colour (flipped when ascending).
_SORT = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke-width='2.2' "
         "stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M8 10l4-4 4 4' stroke='%238a8a93' opacity='.5'/%3E"
         "%3Cpath d='M8 14l4 4 4-4' stroke='%232ee6f2'/%3E%3C/svg%3E")

CSS = """/* icons (scripts/icons.py) */
.ic{display:inline-block;vertical-align:-.14em;flex:none;fill:none;stroke:currentColor;stroke-width:1.6;stroke-linecap:round;stroke-linejoin:round;overflow:visible}
.ic .a{stroke:var(--cyan)}.ic .cut{fill:var(--ic-bg,#0f0f11)}.ic-reticle .dot{fill:#ff3d5e}
.ic g,.ic path,.ic circle,.ic rect{transform-box:fill-box;transform-origin:center}
.ic .arr,.ic .back,.ic .out,.ic .plus,.ic .spark,.ic .ln,.ic .r1,.ic .tick,.ic .tk,.ic .sh,.ic-next{transition:transform .35s cubic-bezier(.3,1.4,.5,1),opacity .25s,stroke-dashoffset .35s ease}
.ic .tick{stroke-dasharray:14;stroke-dashoffset:14;opacity:0}
:hover>.ic-share .arr,:focus-visible>.ic-share .arr{transform:translateY(-2.5px)}
.go>.ic-share .arr{animation:ic-launch .6s cubic-bezier(.4,0,.2,1)}.go>.ic-share{animation:ic-tray .6s ease}
@keyframes ic-launch{0%{transform:none}35%{transform:translateY(-9px);opacity:0}36%{transform:translateY(7px);opacity:0}100%{transform:none;opacity:1}}
@keyframes ic-tray{0%,100%{transform:none}30%{transform:scale(.88)}55%{transform:scale(1.08)}}
.ok>.ic-share .arr{transform:translateY(-8px);opacity:0;animation:none}.ok>.ic-share .tick{stroke-dashoffset:0;opacity:1;transition-delay:.12s}
.ok>.ic-copy .back{transform:translate(3px,3px);opacity:0}.ok>.ic-copy .tick{stroke-dashoffset:0;opacity:1;transition-delay:.15s}
.ic-fix .pen{transform-origin:20% 80%}
:hover>.ic-fix .pen,:focus-visible>.ic-fix .pen{animation:ic-scrib .6s ease}
@keyframes ic-scrib{0%,100%{transform:none;filter:none}20%{transform:translate(-1px,1px) rotate(-8deg);filter:drop-shadow(1px 0 #ff3d5e) drop-shadow(-1px 0 var(--cyan))}
 45%{transform:translate(1px,0) rotate(6deg);filter:none}70%{transform:translate(0,1px) rotate(-4deg);filter:drop-shadow(-1px 0 #ff3d5e)}}
:hover>.ic-ext .out,:focus-visible>.ic-ext .out,a:hover .ic-ext .out{transform:translate(2px,-2px)}
:hover>.ic-close,:focus-visible>.ic-close{transform:rotate(90deg)}.ic-close{transition:transform .3s ease}
[aria-expanded=true]>.ic-multi .plus{transform:rotate(135deg)}
[aria-expanded=true]>.ic-next.chev,[aria-expanded=true]>.chev{transform:rotate(90deg)}
:hover>.ic-fx .spark{animation:ic-twink .8s ease}[aria-pressed=true]>.ic-fx .spark{opacity:.3;transform:scale(.6)}
[aria-pressed=true]>.ic-fx .ln{transform:scaleX(1.15)}
@keyframes ic-twink{50%{transform:scale(1.4) rotate(45deg)}}
.ic-ok .sh{stroke-dasharray:60;animation:ic-draw .6s ease both}.ic-ok .tk{stroke-dasharray:12;animation:ic-draw .3s ease .5s both}
@keyframes ic-draw{from{stroke-dashoffset:60}to{stroke-dashoffset:0}}
.ic-search .ring{opacity:0}.hit>.ic-search .ring{animation:ic-ping .6s ease-out}.miss>.ic-search .mag{animation:ic-shake .4s ease}
@keyframes ic-ping{0%{transform:scale(1);opacity:1}100%{transform:scale(1.5);opacity:0}}
@keyframes ic-shake{20%,60%{transform:translateX(-2px)}40%,80%{transform:translateX(2px)}}
.ic-reticle .r1{transform:rotate(45deg) scale(.86)}.ic-reticle .dot{animation:ic-beat 1s ease infinite}
@keyframes ic-beat{50%{transform:scale(1.6);opacity:.6}}
th[aria-sort]::after{content:"";display:inline-block;width:.95em;height:.95em;margin-left:4px;vertical-align:-.12em;background:url("SORT") center/contain no-repeat;transition:transform .35s cubic-bezier(.3,1.4,.5,1)}
th[aria-sort=ascending]::after{transform:rotate(180deg)}
html.calm .ic,html.calm .ic *,html.calm th[aria-sort]::after{animation:none!important;transition:none!important}
@media (prefers-reduced-motion:reduce){.ic,.ic *,th[aria-sort]::after{animation:none!important;transition:none!important}}
""".replace("SORT", _SORT)
