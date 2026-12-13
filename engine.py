"""Sentinel AI detection engine: transparent rules + optional ML model, blended into a 0-100 score."""
import os, re
from urllib.parse import urlparse

A = "['’]"
RULES = [  # (regex, points, label, why)
 (r"urgent|immediately|within \d+ ?(hours?|hrs?|mins?|minutes?)|last chance|act now|expires? (today|soon)|turant|\babhi\b|तुरंत|तत्काल|તાત્કાલિક", 18, "Urgent pressure", "Scammers rush you so you don’t stop to check."),
 (r"\botp\b|\bpin\b|\bcvv\b|password|passcode|card number|ओटीपी|ઓટીપી", 22, "Asks for secrets", "Real banks and apps never ask you to share an OTP, PIN or CVV."),
 (r"account (has been |is |will be )?(blocked|suspended|restricted|closed|locked)|\bkyc\b|pan (card )?(update|expired)|aadhaar (update|link)|account band|खाता बंद|ખાતું બંધ", 20, "Account threat or KYC", "KYC and blocked-account alerts are a top phishing trick."),
 (r"you(" + A + r"ve| have)? won|lottery|lucky draw|prize|cashback|reward|gift card|free (gift|iphone)|congratulations|\bjeet\b|इनाम|ઇનામ", 18, "Prize or reward bait", "Unexpected prizes are used to get your money or details."),
 (r"(pay|send|transfer|deposit)[^.\n]{0,30}(fee|charge|amount|₹|rs\.?|inr)|processing fee|customs fee|registration fee", 16, "Asks for money upfront", "Genuine prizes and parcels don’t need an advance fee."),
 (r"arrest|legal action|police|court|\bcbi\b|customs|warrant|digital arrest|kat jayega|कट जाएगा", 14, "Threat or penalty", "Fear of arrest or disconnection is a pressure tactic."),
 (r"work from home|part[- ]time job|earn (₹|rs\.?)?\s?\d|per day|like and earn|telegram", 12, "Job or earning offer", "Easy daily income for simple tasks is a common scam."),
 (r"(package|parcel|courier|delivery)[^.\n]{0,40}(held|failed|pending|address|fee)", 12, "Delivery problem", "Fake courier notices lead to fee or data theft."),
 (r"dear (customer|user|sir|member)|valued customer", 6, "Generic greeting", "Real services usually use your name."),
 (r"click (here|the link|below)|verify (now|your)|login (now|here)|update (now|your)", 10, "Pushes you to click", "Be careful with links that ask you to act."),
 (r"do not tell|don" + A + r"t tell|keep (this )?(secret|confidential)", 10, "Asks for secrecy", "Scammers isolate you so no one can warn you."),
]
OFFICIAL = {"paypal": ["paypal.com"], "sbi": ["sbi.co.in", "onlinesbi.sbi"], "hdfc": ["hdfcbank.com"], "icici": ["icicibank.com"],
 "axis": ["axisbank.com"], "paytm": ["paytm.com"], "phonepe": ["phonepe.com"], "amazon": ["amazon.in", "amazon.com"],
 "flipkart": ["flipkart.com"], "google": ["google.com", "google.co.in"], "microsoft": ["microsoft.com"], "apple": ["apple.com"],
 "netflix": ["netflix.com"], "irctc": ["irctc.co.in"], "uidai": ["uidai.gov.in"], "incometax": ["incometax.gov.in"], "indiapost": ["indiapost.gov.in"]}
SHORTENERS = {"bit.ly", "tinyurl.com", "t.co", "goo.gl", "cutt.ly", "rb.gy", "is.gd", "shorturl.at"}
BAD_TLDS = {"xyz", "top", "click", "live", "icu", "buzz", "tk", "ml", "cf", "gq", "work", "rest", "cyou", "monster"}
URL_RE = re.compile(r"((https?://|www\.)[^\s<>\"]+|\b[a-z0-9-]+(\.[a-z0-9-]+)*\.(com|in|net|org|co|xyz|top|click|live|icu|buzz|tk|ml|cf|gq|work|rest|cyou|monster|me|ly|gl|app|info|biz|ru|cn)(/[^\s]*)?)", re.I)
NEXT = {
 "High": ["Don’t click any link, call back, or reply.", "Never share an OTP, PIN or CVV.", "If you already did, call your bank and the cyber fraud helpline 1930 right away.", "Report at cybercrime.gov.in, then block and delete the message."],
 "Medium": ["Don’t use the link. Open the official app or type the website yourself.", "Call the organisation on the number printed on your card or bill.", "Ask someone you trust before paying anything."],
 "Low": ["No strong scam signs found, but stay careful.", "Don’t share OTPs or PINs with anyone.", "If anything feels wrong, check on the official app or website."],
}
_model = None
MODEL_PATH = os.path.join(os.path.dirname(__file__), "model.joblib")

def load_model(path=MODEL_PATH):
    global _model
    try:
        import joblib
        _model = joblib.load(path)
    except Exception:
        _model = None
    return _model is not None

def ml_percent(text):
    if _model is None:
        return None
    return round(float(_model.predict_proba([text])[0][1]) * 100)

def url_flags(u):
    out = []
    try:
        p = urlparse(u if re.match(r"https?://", u, re.I) else "http://" + u)
        host = (p.hostname or "").lower()
    except ValueError:
        return out
    labels = host.split(".")
    add = lambda pts, label, why: out.append({"pts": pts, "label": label, "why": why, "kind": "url"})
    if re.fullmatch(r"\d{1,3}(\.\d{1,3}){3}", host): add(25, "Link uses an IP address", "Real brands use a proper domain name.")
    if host in SHORTENERS: add(12, "Shortened link", "The real destination is hidden.")
    if "xn--" in host: add(20, "Look-alike characters in domain", "Punycode can imitate a real brand.")
    if "@" in re.sub(r"^https?://", "", u, flags=re.I).split("/")[0]: add(20, "Hidden “@” in the link", "Everything before “@” is ignored by the browser.")
    if labels[-1] in BAD_TLDS: add(15, f"Unusual domain ending (.{labels[-1]})", "Cheap endings are often used by scam sites.")
    if re.match(r"http://", u, re.I): add(8, "Not using HTTPS", "The connection is not encrypted.")
    if len(labels) >= 5: add(10, "Many sub-domains", "Long chains hide the real site name.")
    if host.count("-") >= 2: add(8, "Hyphen-heavy domain", "Scam domains stack words with hyphens.")
    if len(u) > 100: add(6, "Very long link", "Long links can hide the real target.")
    norm = host.replace("0", "o").replace("1", "l").replace("3", "e").replace("5", "s").replace("rn", "m")
    tokens = re.split(r"[.\-]", norm)
    for brand, sites in OFFICIAL.items():
        if any(t == brand or (len(brand) >= 5 and brand in t) for t in tokens) and not any(host == d or host.endswith("." + d) for d in sites):
            add(30, f"Pretends to be {brand}", f"The domain uses the brand name but is not its official site ({sites[0]}).")
            break
    return out

def analyze(text):
    flags, spans = [], []
    for rx, pts, label, why in RULES:
        hit = False
        for m in re.finditer(rx, text, re.I):
            if m.end() > m.start():
                hit = True
                spans.append((m.start(), m.end(), 1))
        if hit:
            flags.append({"pts": pts, "label": label, "why": why, "kind": "text"})
    urls = []
    for m in URL_RE.finditer(text):
        u = m.group(0).rstrip(").,;")
        urls.append(u)
        spans.append((m.start(), m.start() + len(u), 2))
        flags.extend(url_flags(u))
    rules = min(100, sum(f["pts"] for f in flags))
    ml = ml_percent(text)
    if ml is None: score = rules
    elif rules == 0: score = min(24, round(0.3 * ml))  # ML alone can never push a message above Low
    else: score = max(rules, round(0.6 * rules + 0.4 * ml))
    level = "Low" if score < 25 else "Medium" if score < 55 else "High"
    spans.sort(key=lambda s: (s[0], -s[2]))
    segs, pos = [], 0
    for s, e, k in spans:
        if s < pos: continue
        if s > pos: segs.append({"t": text[pos:s], "k": 0})
        segs.append({"t": text[s:e], "k": k}); pos = e
    if pos < len(text): segs.append({"t": text[pos:], "k": 0})
    return {"score": score, "level": level, "rules_score": rules, "ml_percent": ml, "flags": flags, "segments": segs, "urls": urls, "next_steps": NEXT[level]}
