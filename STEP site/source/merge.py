#!/usr/bin/env python3
"""Merge index.html + program.html into one site file.

Keeps ONE header/utility bar/footer, puts each page's content into its own
<div class="route">, and swaps them with a tiny hash router. Each page's
inline script is wrapped in an IIFE so their local names cannot collide.
Also emits a single-file version with CSS/JS/images inlined.
"""
import base64, pathlib, re, sys

root = pathlib.Path(".")

PAGES = [
    ("home",    "index.html",   "Home"),
    ("week",    "this-week.html", "This Week"),
    ("gc",      "gc.html",      "STEP GC"),
    ("program", "program.html", "Program"),
    ("groups",  "groups.html",  "STEP Groups"),
    ("myteam",  "my-team.html", "My Team's Work"),
    ("capstone","capstone.html","Capstone"),
    ("trainers","trainers.html","Trainers"),
    ("calendar","calendar.html","Calendar"),
]

def read(f):
    return (root / f).read_text()

def between(s, start_marker, end_marker):
    a = s.index(start_marker)
    b = s.index(end_marker, a)
    return s[a:b]

def page_parts(src):
    """Return (content_html, inline_scripts) for one page."""
    body = between(src, "<body>", "</body>")[len("<body>"):]
    # content = everything after the header block, before the footer
    after_header = body[body.index("</header>") + len("</header>"):]
    content = after_header[:after_header.index("<footer")]
    # inline scripts that sit after the footer
    tail = after_header[after_header.index("<footer"):]
    scripts = re.findall(r"<script>(.*?)</script>", tail, re.S)
    return content.strip(), scripts

home_src, prog_src = read(PAGES[0][1]), read(PAGES[1][1])

# shared chrome, taken from the home page
utility = between(home_src, '<div class="utility-bar">', "<!-- ===== Header")
header  = between(home_src, '<header class="site-header light">', "<!-- ===== Hero")
footer  = between(home_src, "<footer", "</body>")
footer  = footer[:footer.rindex("</footer>") + len("</footer>")]

# rewrite the nav so the two built pages route in-page, and mark the rest
def fix_nav(h):
    h = h.replace('<a href="index.html" class="active">', '<a href="#home" data-route="home">')
    h = h.replace('<a href="index.html">',   '<a href="#home" data-route="home">')
    h = h.replace('<a href="program.html">', '<a href="#program" data-route="program">')
    h = h.replace('<a href="program.html" class="active">', '<a href="#program" data-route="program">')
    h = h.replace('<a href="my-team.html" class="active">', '<a href="#myteam" data-route="myteam">')
    h = h.replace('<a href="my-team.html">', '<a href="#myteam" data-route="myteam">')
    h = h.replace('href="capstone.html#capstone-deck"', 'href="#capstone-deck"')
    h = h.replace('href="capstone.html#capstone"', 'href="#capstone"')
    h = h.replace('<a href="capstone.html" class="active"', '<a href="#capstone" data-route="capstone"')
    h = h.replace('<a href="capstone.html"', '<a href="#capstone" data-route="capstone"')
    h = h.replace('<a href="this-week.html" class="active">', '<a href="#week" data-route="week">')
    h = h.replace('<a href="groups.html" class="active">', '<a href="#groups" data-route="groups">')
    h = h.replace('<a href="groups.html">', '<a href="#groups" data-route="groups">')
    h = h.replace('href="trainers.html#trainers-mentors"', 'href="#trainers-mentors"')
    h = h.replace('href="trainers.html#trainers-panel"', 'href="#trainers-panel"')
    h = h.replace('href="trainers.html#trainers"', 'href="#trainers"')
    h = h.replace('<a href="trainers.html" class="active"', '<a href="#trainers" data-route="trainers"')
    h = h.replace('<a href="trainers.html"', '<a href="#trainers" data-route="trainers"')
    h = h.replace('<a href="this-week.html">', '<a href="#week" data-route="week">')
    h = h.replace('<a href="gc.html" class="active">', '<a href="#gc" data-route="gc">')
    h = h.replace('<a href="gc.html">', '<a href="#gc" data-route="gc">')
    h = h.replace('<a href="mail.html" class="nav-mail"', '<a href="#mail" data-route="mail" class="nav-mail"')
    return h

header = fix_nav(header)
footer = fix_nav(footer).replace('<a class="brand" href="index.html"', '<a class="brand" href="#home"')
header = header.replace('<a class="brand" href="index.html"', '<a class="brand" href="#home" data-route="home"')

# Links between the built pages become hash routes. This runs over the markup AND
# over each page's script, because several of these links are written by JS templates.
LINKS = [
    ('href="program.html#selection"', 'href="#program-selection"'),
    ('href="program.html#calendar"',  'href="#program-calendar"'),
    ('href="my-team.html#submit"',    'href="#myteam-submit"'),
    ('href="my-team.html"',           'href="#myteam"'),
    ('href="program.html"',           'href="#program"'),
    ('href="capstone.html#capstone-deck"', 'href="#capstone-deck"'),
    ('href="capstone.html#capstone"', 'href="#capstone"'),
    ('href="capstone.html"',          'href="#capstone"'),
    ('href="this-week.html"',         'href="#week"'),
    ('href="gc.html"',                'href="#gc"'),
    ('href="calendar.html"',          'href="#calendar"'),
    ('href="trainers.html"',          'href="#trainers"'),
    ('href="groups.html"',            'href="#groups"'),
    ('href="index.html"',             'href="#home"'),
]
def fix_links(t):
    for old, new in LINKS:
        t = t.replace(old, new)
    return t

routes, scripts = [], []
for key, fname, _label in PAGES:
    content, scr = page_parts(read(fname))
    is_home = (key == "home")
    hidden_attr = "" if is_home else " hidden"
    routes.append(f'<div class="route" id="route-{key}" data-route="{key}"{hidden_attr}>\n{fix_links(content)}\n</div>')
    scripts += [f"/* ---- {fname} ---- */\ntry {{\n(function(){{\n{fix_links(x.strip())}\n}})();\n}} catch(e) {{ console.error('[STEP] Error in {fname} script:', e); }}" for x in scr]

router = """
/* ---------- tiny hash router ---------- */
(function () {
  var routes = [].slice.call(document.querySelectorAll(".route"));
  var links  = [].slice.call(document.querySelectorAll("[data-route]"));
  var titles = { home: "SPRINT-STEP — Turning Filipino Research into Business",
                 program: "Program · SPRINT-STEP",
                 myteam:  "My Team's Work · SPRINT-STEP",
                 capstone: "Capstone · SPRINT-STEP",
                 week:    "This Week · SPRINT-STEP",
                 gc:      "STEP GC · SPRINT-STEP",
                 groups:  "STEP Groups · SPRINT-STEP",
                 trainers: "Trainers · SPRINT-STEP",
                 calendar: "Calendar · SPRINT-STEP" };


  /* ---------- the one "you cannot open this" popup ---------- */
  var NEEDS = { trainers: "mentors, trainers and panelists", mentors: "mentors", panel: "panelists" };
  window.__accessPopup = function (o) {
    o = o || {};
    var old = document.getElementById("acc-pop"); if (old) old.remove();
    var back = document.activeElement;
    var signin = o.kind === "signin";
    var need = o.need || "the STEP team";
    var title = signin ? "Sign in to open this page" : "This page is for " + need;
    var body = signin
      ? "This page is for people in the program. Sign in with your STEP account to continue."
      : "Your account doesn" + String.fromCharCode(39) + "t have access to " + (o.page || "this page") + ". If you think it should, ask the STEP team to check your role.";
    var el = document.createElement("div");
    el.id = "acc-pop"; el.className = "acc-scrim";
    el.innerHTML = '<div class="acc-card" role="alertdialog" aria-modal="true" aria-labelledby="acc-t" aria-describedby="acc-b">'
      + '<div class="acc-lock"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="5" y="11" width="14" height="9" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/></svg></div>'
      + '<h3 id="acc-t"></h3><p id="acc-b"></p><div class="acc-acts"></div></div>';
    el.querySelector("#acc-t").textContent = title;
    el.querySelector("#acc-b").textContent = body;
    var acts = el.querySelector(".acc-acts");
    function close() { el.remove(); document.removeEventListener("keydown", onKey, true); if (back && back.focus) try { back.focus(); } catch (e) {} }
    function onKey(e) { if (e.key === "Escape") { e.stopPropagation(); close(); } }
    var main = document.createElement("button");
    main.type = "button"; main.className = "acc-btn";
    main.textContent = signin ? "Sign in" : "Got it";
    main.onclick = function () { close(); if (signin && window.MOCK && window.MOCK.openAuthModal) window.MOCK.openAuthModal(); };
    acts.appendChild(main);
    if (signin) {
      var nb = document.createElement("button");
      nb.type = "button"; nb.className = "acc-link"; nb.textContent = "Not now"; nb.onclick = close;
      acts.appendChild(nb);
    }
    el.addEventListener("mousedown", function (e) { if (e.target === el) close(); });
    document.addEventListener("keydown", onKey, true);
    document.body.appendChild(el);
    main.focus();
  };

  function signInPending() {
    if (window.__authSettled) return false;
    try {
      for (var i = 0; i < localStorage.length; i++) {
        if (/^sb-.*-auth-token$/.test(localStorage.key(i) || "")) return true;
      }
    } catch (e) {}
    return false;
  }

  function show(name, anchor) {
    if (!titles[name]) name = "home";
    // ── RBAC: block navigation to locked routes ──
    if (window.MOCK && window.MOCK.auth && !window.MOCK.auth.canAccess(name) && signInPending()) {
      /* A refresh starts as a guest for a moment while the saved sign-in is
         read back. Stay on the requested tab and decide once it is known,
         instead of bouncing to Home. */
      window.__pendingRoute = true;
      return;
    }
    var auth = window.MOCK && window.MOCK.auth;
    var subview = (name === "trainers" && anchor && /^(trainers|mentors|panel)$/.test(anchor)) ? anchor : "";
    var denied = auth && (!auth.canAccess(name) || (subview && auth.canView && !auth.canView(subview)));
    if (denied) {
      /* Every locked page answers the same way: the person stays exactly
         where they are and one popup says why. Only a link opened cold, with
         nowhere to stay, falls back to Home. */
      var u = auth.getCurrentUser();
      var guest = !u || u.role === "guest";
      var asked = name, keep = window.__lastHash, cur = "#" + (location.hash || "").replace(/^#/, "");
      var stay = !!keep && keep !== cur;            // they clicked a locked link: put the address back
      var recheck = !!keep && keep === cur;          // their rights changed under them (signed out): go Home quietly
      if (stay) history.replaceState(null, "", keep);
      else { name = "home"; anchor = ""; history.replaceState(null, "", "#home"); }
      if (window.__accessPopup && !recheck) window.__accessPopup(guest ? { kind: "signin" }
        : subview ? { kind: "role", page: { trainers: "Trainers", mentors: "Mentors", panel: "Panel" }[subview], need: NEEDS[subview] }
        : asked === "trainers" ? { kind: "role", page: "Trainers, Mentors and Panel", need: NEEDS.trainers }
        : { kind: "role", page: "that page", need: "the STEP team" });
      if (stay) return;
    }
    // the Capstone form panel is docked to the page; never let it follow you elsewhere
    if (name !== "capstone" && window.__closeSheet) window.__closeSheet();
    routes.forEach(function (r) { r.hidden = (r.dataset.route !== name); });
    links.forEach(function (a) {
      var on = a.dataset.route === name && a.classList.contains("nav-link");
      a.classList.toggle("active", on);
    });
    document.title = titles[name];
    window.__lastHash = "#" + (location.hash || "#" + name).replace(/^#/, "");
    /* STEP GC is one screen: the page itself does not scroll, only its lists */
    document.body.classList.toggle("on-gc", name === "gc");
    document.body.classList.toggle("on-cal", name === "calendar");
    if (name === "calendar" && typeof window.__calFit === "function") window.__calFit();
    if (name === "gc" && typeof window.__gcFit === "function") window.__gcFit();
    document.getElementById("nav").classList.remove("open");
    document.querySelector(".nav-toggle").setAttribute("aria-expanded", "false");
    /* A page is drawn (and its data fetched) the first time it is opened.
       Coming back to it later shows it exactly as it was left — no reload,
       no fetch, no replayed animations. Fresh data comes with a real page
       load: the console's "Refresh everyone's site", a sign-in change, or
       the browser's own refresh. */
    var visited = window.__routeVisited || (window.__routeVisited = {});
    var first = !visited[name];
    visited[name] = true;
    var target = document.getElementById("route-" + name);
    if (first) {
      if (name === "week" && typeof window.__renderThisWeek === "function") window.__renderThisWeek();
      if (name === "myteam" && typeof window.__renderMyTeam === "function") window.__renderMyTeam();
      if (name === "capstone" && typeof window.__renderCapstone === "function") window.__renderCapstone();
      if (name === "trainers" && typeof window.__renderTrainers === "function") window.__renderTrainers();
      if (name === "calendar" && typeof window.__renderCalendar === "function") window.__renderCalendar();
      // play the scroll reveals for the page we just opened
      target.querySelectorAll(".reveal").forEach(function (el) { el.classList.remove("in"); });
      if (window.__stepObserve) window.__stepObserve(target);
    }
    if (anchor) {
      var el = document.getElementById(anchor);
      if (el) { el.scrollIntoView({ behavior: "smooth", block: "start" }); return; }
    }
    window.scrollTo(0, 0);
  }

  function fromHash() {
    var h = (location.hash || "#home").slice(1);          // e.g. "program-selection"
    var name = h.split("-")[0];
    var anchor = h.indexOf("-") > -1 ? h.slice(h.indexOf("-") + 1) : "";
    show(name, anchor);
  }

  window.addEventListener("hashchange", fromHash);
  window.addEventListener("stephub_auth_settled", function () {
    if (window.__pendingRoute) { window.__pendingRoute = false; fromHash(); }
  });
  window.addEventListener("stephub_auth_changed", function () {
    if (window.__pendingRoute) { window.__pendingRoute = false; fromHash(); return; }
    var h = (location.hash || "#home").slice(1);
    var name = h.split("-")[0];
    /* a different account sees different data: every page is drawn afresh when next opened */
    window.__routeVisited = {}; window.__routeVisited[name] = true;
    if (name === "week" && typeof window.__renderThisWeek === "function") window.__renderThisWeek();
    if (name === "myteam" && typeof window.__renderMyTeam === "function") window.__renderMyTeam();
    if (name === "capstone" && typeof window.__renderCapstone === "function") window.__renderCapstone();
    if (name === "trainers" && typeof window.__renderTrainers === "function") window.__renderTrainers();
  });
  fromHash();
})();
"""

# one shared IntersectionObserver, exposed so the router can re-run it
observer = """
/* ---------- scroll reveal (shared by both pages) ---------- */
(function () {
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (reduce || !("IntersectionObserver" in window)) {
    window.__stepObserve = function (scope) {
      (scope || document).querySelectorAll(".reveal").forEach(function (el) { el.classList.add("in"); });
    };
    window.__stepObserve(document);
    return;
  }
  var io = new IntersectionObserver(function (entries) {
    entries.forEach(function (e) {
      if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); }
    });
  }, { rootMargin: "0px 0px -8% 0px", threshold: 0.08 });
  window.__stepObserve = function (scope) {
    (scope || document).querySelectorAll(".reveal:not(.in)").forEach(function (el) { io.observe(el); });
  };
  window.__stepObserve(document);
})();
"""

# strip each page's own IntersectionObserver — the shared one above replaces it.
# Matches the comment line + the observer + the .forEach(...observe...) line, nothing else.
OBS = re.compile(
    r"[ \t]*(?://[^\n]*[Rr]eveal on scroll[^\n]*|/\* -+ reveal on scroll -+ \*/)\n"
    r"\s*const io = new IntersectionObserver\(.*?"
    r"document\.querySelectorAll\(\"\.reveal\"\)\.forEach\(el => io\.observe\(el\)\);",
    re.S)
stripped = []
for s in scripts:
    out, n = OBS.subn("", s)
    if n != 1:
        raise SystemExit("merge.py: expected exactly one observer block per page script, got %d" % n)
    stripped.append(out)
scripts = stripped

# tag nav links (inside <nav> only) so just those get the active class
nav_block = header[header.index("<nav"):header.index("</nav>")]
tagged = nav_block.replace('<a href="#home" data-route="home">',
                           '<a class="nav-link" href="#home" data-route="home">')
tagged = tagged.replace('<a href="#program" data-route="program">',
                        '<a class="nav-link" href="#program" data-route="program">')
tagged = tagged.replace('<a href="#myteam" data-route="myteam">',
                        '<a class="nav-link" href="#myteam" data-route="myteam">')
tagged = tagged.replace('<a href="#capstone" data-route="capstone" aria-haspopup',
                        '<a class="nav-link" href="#capstone" data-route="capstone" aria-haspopup')
tagged = tagged.replace('<a href="#week" data-route="week">',
                        '<a class="nav-link" href="#week" data-route="week">')
tagged = tagged.replace('<a href="#gc" data-route="gc">',
                        '<a class="nav-link" href="#gc" data-route="gc">')
tagged = tagged.replace('<a href="#groups" data-route="groups">',
                        '<a class="nav-link" href="#groups" data-route="groups">')
tagged = tagged.replace('<a href="#trainers" data-route="trainers" aria-haspopup',
                        '<a class="nav-link" href="#trainers" data-route="trainers" aria-haspopup')
tagged = tagged.replace('<button type="button" class="nav-cal"',
                        '<button type="button" class="nav-link nav-cal" data-route="calendar"')
header = header.replace(nav_block, tagged)

page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>SPRINT-STEP — Turning Filipino Research into Business</title>
<meta name="description" content="SPRINT-STEP is a DOST-PCIEERD program run by the Ateneo Intellectual Property Office that turns Filipino research teams into businesses.">
<link rel="icon" href="assets/step-logo.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@62..125,100..900&display=swap">
<link rel="stylesheet" href="stephub-ui.css">
<script>document.documentElement.classList.add("js")</script>
</head>
<body>

{utility.strip()}

{header.strip()}

{chr(10).join(routes)}

{footer.strip()}

<script src="https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2/dist/umd/supabase.min.js"></script>
<script src="supabase-client.js"></script>
<script src="midprogram-data.js"></script>
<script src="myteam-data.js"></script>
<script src="submissions-data.js"></script>
<script src="site-clock.js"></script>
<script src="materials-data.js"></script>
<script src="assignments-data.js"></script>
<script src="announcements-data.js"></script>
<script src="chat-data.js"></script>
<script src="capstone-data.js"></script>
<script src="capstone-docx.js"></script>
<script src="panelplan-data.js"></script>
<script src="panelsheets-data.js"></script>
<script src="scoresheets-data.js"></script>
<script src="mentorreports-data.js"></script>
<script src="panelreports-data.js"></script>
<script src="mentorreport-pdf.js"></script>
<script src="articles-data.js"></script>
<script src="schedule-data.js"></script>
<script src="mock-data.js"></script>
<script src="tech-access.js"></script>
<script src="cal-data.js"></script>
<script src="deck-viewer.js"></script>
<script src="live-refresh.js"></script>
<script>
{observer}
{chr(10).join(scripts)}
{router}
</script>
</body>
</html>
"""

# ---- speed: fewer round trips, nothing loaded before it is needed ----
# 1. the site's own scripts go inside the page: one download instead of ~17,
#    each of which could stall on a slow connection before the page could start
def _inline(m):
    f = pathlib.Path(m.group(1))
    if not f.exists():
        return m.group(0)
    code = f.read_text().replace("</script", "<\\/script")
    return f"<script>/* {f.name} */\n{code}\n</script>"
page = re.sub(r'<script src="([a-z0-9-]+\.js)"></script>', _inline, page)
# 2. open the connections to the script CDN and the database while the page downloads
page = page.replace('<link rel="preconnect" href="https://fonts.googleapis.com">',
    '<link rel="preconnect" href="https://cdn.jsdelivr.net">\n'
    '<link rel="preconnect" href="https://roarebrfugxwdabduebt.supabase.co" crossorigin>\n'
    '<link rel="preconnect" href="https://fonts.googleapis.com">', 1)
# 3. pictures load when they come into view, not all at once on every page
#    (only in the page's HTML; script text is left exactly as written). Only pictures
#    that already have a src and are visible: a hidden <img> that a script fills in
#    and waits on (the STEP Groups crest) would never load if marked lazy.
_parts = re.split(r'(<script\b[\s\S]*?</script>)', page)
page = "".join(x if x.startswith("<script") else re.sub(r'<img (?![^>]*\b(?:loading=|hidden\b))(?=[^>]*\bsrc=)', '<img loading="lazy" decoding="async" ', x)
               for x in _parts)

out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "site.html")
out.write_text(page)
print(out, round(len(page) / 1024), "KB")
