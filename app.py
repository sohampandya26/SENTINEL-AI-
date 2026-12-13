import csv, io, json, os, re, secrets, sqlite3, time
from collections import defaultdict
from functools import wraps
from flask import Flask, Response, abort, g, jsonify, redirect, render_template, request, session, url_for
from werkzeug.middleware.proxy_fix import ProxyFix
from werkzeug.security import check_password_hash, generate_password_hash
import engine

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL, pw_hash TEXT NOT NULL, role TEXT NOT NULL DEFAULT 'user', created REAL NOT NULL);
CREATE TABLE IF NOT EXISTS scans(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, created REAL NOT NULL, score INTEGER NOT NULL, level TEXT NOT NULL, ml INTEGER, text TEXT NOT NULL, flags TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS idx_scans_user ON scans(user_id, created DESC);
"""

def create_app(db_path=None):
    app = Flask(__name__)
    app.config.update(SECRET_KEY=os.environ.get("SECRET_KEY") or secrets.token_hex(32), DATABASE=db_path or os.environ.get("DATABASE", "sentinel.db"),
        SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_SECURE=os.environ.get("SESSION_COOKIE_SECURE") == "1", MAX_CONTENT_LENGTH=64 * 1024)
    if os.environ.get("TRUST_PROXY") == "1": app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
    if not engine.load_model() and os.path.exists("data/train_demo.csv"):
        try:
            import train; train.main(); engine.load_model()
        except Exception: pass  # rules-only mode if training is impossible
    hits = defaultdict(list)

    def db():
        if "db" not in g:
            g.db = sqlite3.connect(app.config["DATABASE"]); g.db.row_factory = sqlite3.Row; g.db.execute("PRAGMA foreign_keys=ON")
        return g.db
    with app.app_context():
        db().execute("PRAGMA journal_mode=WAL"); db().executescript(SCHEMA); db().commit()

    @app.teardown_appcontext
    def close(_):
        d = g.pop("db", None)
        if d: d.close()

    def me():
        uid = session.get("uid")
        return db().execute("SELECT id,email,role FROM users WHERE id=?", (uid,)).fetchone() if uid else None

    def need(role=None, api=False):
        def deco(f):
            @wraps(f)
            def w(*a, **k):
                u = me()
                if not u: return (jsonify(error="Please log in."), 401) if api else redirect(url_for("login"))
                if role and u["role"] != role: abort(403)
                return f(*a, **k)
            return w
        return deco

    @app.before_request
    def csrf():
        session.setdefault("csrf", secrets.token_hex(16))
        if request.method in ("POST", "DELETE"):
            sent = request.headers.get("X-CSRF-Token") or request.form.get("csrf_token", "")
            if not secrets.compare_digest(sent, session["csrf"]): abort(400, "Invalid CSRF token")

    @app.after_request
    def headers(r):
        r.headers["Content-Security-Policy"] = "default-src 'self'; style-src 'self' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; script-src 'self'; frame-ancestors 'none'"
        r.headers["X-Content-Type-Options"] = "nosniff"; r.headers["Referrer-Policy"] = "same-origin"
        return r

    @app.context_processor
    def ctx(): return {"user": me(), "csrf": session.get("csrf", "")}

    @app.errorhandler(400)
    @app.errorhandler(403)
    @app.errorhandler(404)
    def err(e):
        if request.path.startswith("/api/"): return jsonify(error=e.description), e.code
        return render_template("message.html", code=e.code, msg=e.description), e.code

    @app.get("/healthz")
    def healthz(): return "ok"

    @app.get("/about")
    def about(): return render_template("about.html")

    @app.get("/help")
    def help_page(): return render_template("help.html")

    @app.get("/trends")
    def trends():
        lv = {r["level"]: r["n"] for r in db().execute("SELECT level,COUNT(*) n FROM scans GROUP BY level")}
        return render_template("trends.html", lv=lv, total=sum(lv.values()))

    @app.get("/quiz")
    def quiz(): return render_template("quiz.html")

    @app.get("/")
    def scan_page(): return render_template("scan.html")

    @app.route("/register", methods=["GET", "POST"])
    @app.route("/login", methods=["GET", "POST"], endpoint="login")
    def auth():
        reg = request.endpoint == "auth"
        if request.method == "POST":
            email, pw = request.form.get("email", "").strip().lower(), request.form.get("password", "")
            if reg:
                if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email) or len(email) > 120: return render_template("auth.html", reg=reg, error="Enter a valid email address."), 400
                if len(pw) < 8: return render_template("auth.html", reg=reg, error="Use a password with at least 8 characters."), 400
                first = db().execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0
                try:
                    cur = db().execute("INSERT INTO users(email,pw_hash,role,created) VALUES(?,?,?,?)", (email, generate_password_hash(pw), "admin" if first else "user", time.time())); db().commit()
                except sqlite3.IntegrityError: return render_template("auth.html", reg=reg, error="That email is already registered. Log in instead."), 400
                uid = cur.lastrowid
            else:
                u = db().execute("SELECT id,pw_hash FROM users WHERE email=?", (email,)).fetchone()
                if not u or not check_password_hash(u["pw_hash"], pw): return render_template("auth.html", reg=reg, error="Email or password is incorrect."), 400
                uid = u["id"]
            session.clear(); session["uid"] = uid; session["csrf"] = secrets.token_hex(16)
            return redirect(url_for("history_page"))
        return render_template("auth.html", reg=reg, error=None)

    @app.post("/logout")
    def logout(): session.clear(); return redirect(url_for("scan_page"))

    @app.post("/api/scan")
    def api_scan():
        ip, now = request.remote_addr, time.time()
        hits[ip] = [t for t in hits[ip] if now - t < 60]
        if len(hits[ip]) >= 30: return jsonify(error="Too many scans. Wait a minute and try again."), 429
        hits[ip].append(now)
        text = ((request.get_json(silent=True) or {}).get("text") or "").strip()
        if not text: return jsonify(error="Paste a message or link to scan."), 400
        if len(text) > 5000: return jsonify(error="Message is too long. Keep it under 5000 characters."), 400
        r = engine.analyze(text); u = me(); r["saved"] = False
        if u:
            db().execute("INSERT INTO scans(user_id,created,score,level,ml,text,flags) VALUES(?,?,?,?,?,?,?)", (u["id"], now, r["score"], r["level"], r["ml_percent"], text[:500], json.dumps([f["label"] for f in r["flags"]]))); db().commit(); r["saved"] = True
        return jsonify(r)

    @app.get("/history")
    @need()
    def history_page(): return render_template("history.html")

    def query(u):
        q, lv = request.args.get("q", "").strip(), request.args.get("level", "")
        where, args = "user_id=?", [u["id"]]
        if q: where += " AND text LIKE ? ESCAPE '\\'"; args.append("%" + q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%")
        if lv in ("Low", "Medium", "High"): where += " AND level=?"; args.append(lv)
        return where, args

    @app.get("/api/history")
    @need(api=True)
    def api_history():
        u = me(); where, args = query(u)
        page = max(1, request.args.get("page", 1, type=int)); per = 10
        total = db().execute(f"SELECT COUNT(*) FROM scans WHERE {where}", args).fetchone()[0]
        rows = db().execute(f"SELECT id,created,score,level,ml,text FROM scans WHERE {where} ORDER BY created DESC LIMIT ? OFFSET ?", args + [per, (page - 1) * per]).fetchall()
        stats = {r["level"]: r["n"] for r in db().execute("SELECT level,COUNT(*) n FROM scans WHERE user_id=? GROUP BY level", (u["id"],))}
        return jsonify(items=[dict(r) for r in rows], total=total, page=page, pages=max(1, -(-total // per)), stats=stats)

    @app.delete("/api/history/<int:sid>")
    @need(api=True)
    def api_delete(sid):
        c = db().execute("DELETE FROM scans WHERE id=? AND user_id=?", (sid, me()["id"])); db().commit()
        return (jsonify(ok=True), 200) if c.rowcount else (jsonify(error="Scan not found."), 404)

    @app.get("/api/history.csv")
    @need(api=True)
    def export():
        where, args = query(me()); out = io.StringIO(); w = csv.writer(out); w.writerow(["time_utc", "score", "risk", "ml_percent", "message"])
        for r in db().execute(f"SELECT created,score,level,ml,text FROM scans WHERE {where} ORDER BY created DESC", args):
            t = r["text"].replace("\n", " "); t = "'" + t if t[:1] in "=+-@" else t  # block spreadsheet formula injection
            w.writerow([time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(r["created"])), r["score"], r["level"], r["ml"], t])
        return Response(out.getvalue(), mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=sentinel-history.csv"})

    @app.get("/admin")
    @need("admin")
    def admin():
        d = db(); lv = {r["level"]: r["n"] for r in d.execute("SELECT level,COUNT(*) n FROM scans GROUP BY level")}
        recent = d.execute("SELECT s.created,s.score,s.level,s.text,u.email FROM scans s JOIN users u ON u.id=s.user_id ORDER BY s.created DESC LIMIT 10").fetchall()
        return render_template("admin.html", users=d.execute("SELECT COUNT(*) FROM users").fetchone()[0], scans=sum(lv.values()), lv=lv, recent=recent, ml=engine._model is not None, time=time)

    @app.template_filter("ts")
    def ts(v): return time.strftime("%d %b %Y %H:%M", time.gmtime(v)) + " UTC"
    return app

app = create_app()
if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
