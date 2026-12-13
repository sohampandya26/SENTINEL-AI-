import re, pytest, engine
from app import create_app

SCAM = "URGENT: Your SBI account will be blocked today. Update KYC now at http://sbi-kyc-update.top/login and enter your OTP"

@pytest.fixture
def c(tmp_path):
    a = create_app(str(tmp_path / "t.db")); a.config["TESTING"] = True; return a.test_client()

def tok(c):
    c.get("/"); 
    with c.session_transaction() as s: return s["csrf"]

def reg(c, email="a@x.com"):
    return c.post("/register", data={"email": email, "password": "password1", "csrf_token": tok(c)})

def test_engine_levels():
    assert engine.analyze(SCAM)["level"] == "High"
    assert engine.analyze("Your Zomato order is out for delivery. Track it in the app.")["level"] == "Low"
    assert any("Pretends" in f["label"] for f in engine.analyze("login at paypa1-secure.com")["flags"])
    assert engine.analyze("https://www.sbi.co.in/web")["level"] == "Low"

def test_csrf_required(c):
    assert c.post("/api/scan", json={"text": "hi"}).status_code == 400

def test_scan_validation_and_guest(c):
    h = {"X-CSRF-Token": tok(c)}
    assert c.post("/api/scan", json={"text": ""}, headers=h).status_code == 400
    r = c.post("/api/scan", json={"text": SCAM}, headers=h).get_json()
    assert r["level"] == "High" and r["saved"] is False
    assert c.get("/api/history").status_code == 401

def test_register_history_crud_export_admin(c):
    assert reg(c).status_code == 302
    h = {"X-CSRF-Token": tok(c)}
    assert c.post("/api/scan", json={"text": SCAM}, headers=h).get_json()["saved"] is True
    c.post("/api/scan", json={"text": "=cmd|' /C calc'!A0 hello"}, headers=h)
    d = c.get("/api/history").get_json(); assert d["total"] == 2
    assert c.get("/api/history?level=High").get_json()["total"] == 1
    assert c.get("/api/history?q=%25").get_json()["total"] == 0
    assert "'=cmd" in c.get("/api/history.csv").get_data(as_text=True)
    assert c.get("/admin").status_code == 200
    sid = d["items"][0]["id"]
    assert c.delete(f"/api/history/{sid}", headers=h).status_code == 200
    assert c.delete(f"/api/history/{sid}", headers=h).status_code == 404

def test_roles_and_auth(c):
    reg(c, "admin@x.com"); c.post("/logout", data={"csrf_token": tok(c)})
    reg(c, "user@x.com"); assert c.get("/admin").status_code == 403
    c.post("/logout", data={"csrf_token": tok(c)})
    bad = c.post("/login", data={"email": "user@x.com", "password": "wrong", "csrf_token": tok(c)}); assert bad.status_code == 400
    assert reg(c, "user@x.com").status_code == 400

def test_health_quiz_static(c):
    assert c.get("/healthz").get_data(as_text=True) == "ok"
    assert c.get("/quiz").status_code == 200
    assert len(c.get("/static/quiz.json").get_json()) == 8

def test_public_pages(c):
    for p in ["/trends", "/about", "/help", "/", "/quiz", "/login", "/register"]:
        assert c.get(p).status_code == 200, p
