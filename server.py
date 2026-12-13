#!/usr/bin/env python3
"""Untitled Skills — local browser for your Claude skills. Rescans skill folders on every request, so
installed/removed skills show up without restarting. Stdlib only.
Run: python3 server.py [port]   ->  http://127.0.0.1:8765"""
import hashlib, json, os, re, subprocess, sys, threading, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).parent
HOME = Path.home()
ROOTS = [  # (label, path)
    ("global", HOME / ".claude" / "skills"),
    ("project", HERE.parent / ".claude" / "skills"),
    ("plugin", HOME / ".claude" / "plugins" / "cache"),
]
SKIP = {".trash", "node_modules", ".git"}
DATA = Path(os.environ.get("UNTITLED_SKILLS_DATA", HERE)); DATA.mkdir(parents=True, exist_ok=True)
STARS_FILE = DATA / "stars_cache.json"
STARS_TTL = 24 * 3600
_lock = threading.Lock(); _fetching = False

def load_json(p, default):
    try: return json.loads(Path(p).read_text())
    except Exception: return default

def source_maps():
    """folder-name -> 'owner/repo' from the skills installer lock file, plus
    extra_sources.json (skills copied by hand) and plugin marketplaces."""
    lock = load_json(HOME / ".agents" / ".skill-lock.json", {}).get("skills", {})
    by_folder = {}
    for k, v in lock.items():
        src = v.get("source")
        if not src: continue
        by_folder[k] = src
        sp = v.get("skillPath", "")
        if sp.endswith("SKILL.md") and "/" in sp: by_folder.setdefault(sp.split("/")[-2], src)
    for repo, names in load_json(HERE / "extra_sources.json", {}).items():
        for n in names: by_folder.setdefault(n, repo)
    mk = {k: v.get("source", {}).get("repo") for k, v in
          load_json(HOME / ".claude" / "plugins" / "known_marketplaces.json", {}).items()}
    return by_folder, mk

def fetch_stars(repo):
    try:
        out = subprocess.run(["gh", "api", f"repos/{repo}", "--jq", ".stargazers_count"],
                             capture_output=True, text=True, timeout=20)
        if out.returncode == 0 and out.stdout.strip().isdigit(): return int(out.stdout.strip())
    except Exception: pass
    try:
        req = urllib.request.Request(f"https://api.github.com/repos/{repo}", headers={"User-Agent": "skills-browser"})
        return int(json.load(urllib.request.urlopen(req, timeout=15))["stargazers_count"])
    except Exception: return None

def refresh_stars(repos):
    global _fetching
    with _lock:
        if _fetching: return
        _fetching = True
    def work():
        global _fetching
        try:
            cache = load_json(STARS_FILE, {})
            for r in repos:
                n = fetch_stars(r)
                # on failure keep any old value and retry in ~1h instead of every request
                cache[r] = {"stars": n if n is not None else cache.get(r, {}).get("stars"),
                            "ts": time.time() if n is not None else time.time() - STARS_TTL + 3600}
                STARS_FILE.write_text(json.dumps(cache, indent=1))
        finally:
            _fetching = False
    threading.Thread(target=work, daemon=True).start()

CATEGORIES = [  # (name, comma-separated phrases); word-boundary match, name hits weigh more
 ("Product research & analytics", "product research,user research,ux research,interview,usability,persona,product discovery,jobs-to-be-done,jtbd,product analytics,product-led,retention,churn,pmf,product-market fit,a/b test,ab test,experiment,prioritization,rice,product manager,product management,prd,user stor,roadmap,customer discovery,survey,competitive,market research,saturation"),
 ("Marketing, SEO & growth", "marketing,seo,aeo,copywriting,cro,conversion,landing page,email sequence,cold email,campaign,paid ads,social media,content strategy,brand voice,growth,launch,funnel,newsletter,linkedin,twitter,referral,lead gen,demand gen,webinar,storybrand,audience"),
 ("Executive, strategy & sales", "ceo,cfo,cmo,cto,coo,ciso,chro,cpo,cro-,board,founder,executive,c-suite,fundraising,investor,negotiation,sales,deal,revenue operations,go-to-market,strategy,m&a,okr,culture,chief of staff,boardroom"),
 ("Finance & business ops", "finance,financial,month-end,budget,forecast,accounting,finops,procurement,vendor,support ops,sla,valuation,stock,unit economics,saas metrics,pricing,p&l,erlang,operations"),
 ("Compliance, security & risk", "compliance,gdpr,soc 2,soc2,iso 27001,iso27001,iso 13485,hipaa,fda,mdr,audit,security,vulnerab,threat,pentest,penetration,privacy,nis2,dora,cmmc,eu ai act,incident response,secrets,oauth,risk management,regulatory,qms,capa"),
 ("Frontend, design & UI/UX", "frontend,front-end,ui design,ux design,design system,css,tailwind,react,component,animation,figma,layout,typography,accessibility,a11y,visual design,logo,brand identity,slides,screenshot,hig,interface,microinteraction,gesture,landing"),
 ("Mobile & apps", "mobile,ios,android,expo,react native,swiftui,swift,app store,flutter,eas"),
 ("Backend, APIs & data", "backend,api design,database,sql,schema,postgres,data engineer,etl,graphql,rest api,microservice,mcp server,stripe,snowflake,data quality,data science,analytics engineering"),
 ("DevOps, cloud & infra", "devops,docker,kubernetes,helm,terraform,aws,azure,gcp,cloud architect,ci/cd,deploy,infrastructure,observability,slo,monitoring,vercel,sre,chaos,runbook,sandbox"),
 ("Code quality, testing & review", "testing,tdd,playwright,qa,code review,refactor,clean code,debugg,lint,coverage,tech debt,technical debt,commit,pull request,pr review,architecture,design pattern,legacy code,test suite,verification"),
 ("AI, agents & LLM", "agent,llm,prompt,rag,langchain,langgraph,deep agents,eval,claude,anthropic,memory,autoresearch,swarm,orchestrat,machine learning,ml engineer,computer vision,reinforcement learning,skill"),
 ("Research, writing & docs", "literature,summariz,document,docs,writing,pdf,docx,xlsx,pptx,markdown,readme,report,knowledge,wiki,notebook,book,deep research,fact-check,editing"),
 ("Video, media & creative", "video,animatic,shot,camera,image,audio,music,media,creative,game,cinematic"),
 ("Project & team management", "scrum,agile,sprint,jira,confluence,atlassian,project management,team,meeting,standup,handoff,workflow,planning,okr"),
]
STOP = set("a an and are as at be but by for from has have how i if in into is it its of on or that the this to use used using when with you your will can not do does".split())

def tokens(s):
    return [t for t in re.findall(r"[a-z0-9][a-z0-9+/#.-]*", s.lower()) if t not in STOP]

def parse(path):
    try:
        txt = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    fm, body = {}, txt
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n?(.*)", txt, re.S)
    if m:
        body = m.group(2)
        key = None
        for line in m.group(1).splitlines():
            km = re.match(r"^([A-Za-z_-]+):\s*(.*)$", line)
            if km:
                key = km.group(1).lower()
                v = km.group(2).strip()
                if v in (">", "|", ">-", "|-"): v = ""
                fm[key] = v.strip("\"'")
            elif key and line.startswith((" ", "\t")):
                fm[key] = (fm[key] + " " + line.strip()).strip()
    desc = fm.get("description", "")
    if not desc:
        for l in body.splitlines():
            if l.strip() and not l.startswith("#"):
                desc = l.strip(); break
    return fm, desc

def categorize(name, desc, tags):
    n = name.lower().replace("-", " ")
    d = (desc[:400] + " " + tags).lower()
    best, score = "Other", 0
    for cat, phrases in CATEGORIES:
        sc = 0
        for p in phrases.split(","):
            pat = r"(?<![a-z0-9])" + re.escape(p) + (r"" if p.endswith(("-", "stor", "summariz", "debugg", "vulnerab", "orchestrat")) else r"(?![a-z0-9])")
            if re.search(pat, n): sc += 4
            if re.search(pat, d): sc += 1
        if sc > score: best, score = cat, sc
    return best

def scan():
    skills, seen = {}, {}
    by_folder, mk = source_maps()
    for label, root in ROOTS:
        if not root.is_dir(): continue
        for dp, dns, fns in os.walk(root, followlinks=True):
            dns[:] = [d for d in dns if d not in SKIP and not d.startswith(".")]
            if "SKILL.md" not in fns: 
                continue
            p = Path(dp) / "SKILL.md"
            r = parse(p)
            if not r: continue
            fm, desc = r
            name = fm.get("name") or Path(dp).name
            key = (label if label == "plugin" else "user", name)
            if label != "plugin" and name in seen: continue
            if label == "plugin" and name in seen: continue
            seen[name] = 1
            tags = fm.get("tags", "")
            rp = p.resolve()
            repo = None
            if label == "plugin":
                repo = mk.get(Path(dp).relative_to(root).parts[0])
            else:
                repo = by_folder.get(Path(dp).name) or by_folder.get(name)
            skills[name] = {
                "name": name, "description": desc, "source": label,
                "category": categorize(name, desc, tags),
                "tags": [t.strip() for t in tags.strip("[]").split(",") if t.strip()],
                "path": str(rp.parent), "mtime": int(p.stat().st_mtime), "repo": repo,
            }
            dns[:] = []  # don't descend into skill folders
    return sorted(skills.values(), key=lambda s: s["name"].lower())

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def send(self, code, ctype, data):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.end_headers(); self.wfile.write(data)
    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ("/", "/index.html"):
            self.send(200, "text/html; charset=utf-8", (HERE / "index.html").read_bytes())
        elif path == "/api/skills":
            s = scan()
            cache = load_json(STARS_FILE, {})
            now = time.time()
            stale = sorted({x["repo"] for x in s if x["repo"] and now - cache.get(x["repo"], {}).get("ts", 0) > STARS_TTL})
            if stale: refresh_stars(stale)
            for x in s:
                x["stars"] = cache.get(x["repo"], {}).get("stars") if x["repo"] else None
            ver = hashlib.md5(json.dumps([(x["name"], x["mtime"], x["source"], x["stars"]) for x in s]).encode()).hexdigest()
            self.send(200, "application/json", json.dumps({"version": ver, "skills": s, "pendingStars": len(stale)}).encode())
        else:
            self.send(404, "text/plain", b"not found")

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    srv = ThreadingHTTPServer(("127.0.0.1", port), H)   # port 0 = pick a free one
    print(f"Skills browser: http://127.0.0.1:{srv.server_address[1]}", flush=True)
    srv.serve_forever()
