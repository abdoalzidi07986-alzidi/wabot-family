import os, requests, random, string, hashlib, time
from flask import Flask, request, redirect, session, render_template, jsonify
from datetime import datetime

app = Flask(__name__)
app.secret_key = "family-chat-2026-clean"

users = {}
groups = {}
typing_status = {}

# ========== البوت الوحيد - مربوط بـ Gemini ==========
GEMINI_KEY = os.environ.get("GEMINI_API_KEY", "")

def call_ai(prompt):
    if not GEMINI_KEY:
        return "⚠️ ما فيه Key في Render. حط GEMINI_API_KEY في Environment"
    try:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={GEMINI_KEY}"
        r = requests.post(url, json={
            "contents": [{"parts": [{"text": f"انت بوت العائلة في تطبيق دردشة، تتكلم بالعامية العمانية، مرح، وتساعد العائلة. رد على هذا: {prompt}"}]}]
        }, timeout=25)
        data = r.json()
        if "error" in data:
            return f"❌ خطأ من Google: {data['error'].get('code')} - {data['error'].get('message')}"
        return data["candidates"][0]["content"]["parts"][0]["text"]
    except Exception as e:
        return f"❌ خطأ في الكود: {e}"

def bot_reply(text):
    t = text.strip().lower()
    if t.startswith("!سوي"):
        topic = text[4:].strip() or "شي حلو"
        ai = call_ai(f"سوي لي فكرة موقع او تطبيق عن: {topic}، اشرحها باختصار وحماس للعائلة")
        return f"تمام! 🔥 سويت لك طلبك: {topic}\n\n{ai}"
    if "!مساعدة" in t or "!help" in t:
        return "🤖 أوامر البوت:\n!سوي + اللي تبيه = اسوي لك فكرة موقع / تطبيق\nمثال: !سوي موقع محل حلويات\nوغير كذا اسألني أي سؤال عادي وانا اجاوبك"
    return call_ai(text)

# ========== مساعدات ==========
def make_id(n=6):
    return "#" + "".join(random.choices(string.ascii_uppercase + string.digits, k=n))

def hash_pw(pw):
    return hashlib.sha256(pw.encode()).hexdigest()

@app.route("/")
def home():
    return redirect("/dashboard") if "user" in session else redirect("/login")

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name")
        pw = request.form.get("password")
        if name in users:
            return "الاسم موجود، اختر اسم ثاني <a href='/register'>رجوع</a>"
        users[name] = {"password": hash_pw(pw), "user_id": make_id()}
        session["user"] = name
        return redirect("/dashboard")
    return render_template("auth.html", mode="register")

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        name = request.form.get("name")
        pw = request.form.get("password")
        if name in users and users[name]["password"] == hash_pw(pw):
            session["user"] = name
            return redirect("/dashboard")
        return "الاسم او كلمة السر غلط <a href='/login'>حاول مرة ثانية</a>"
    return render_template("auth.html", mode="login")

@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect("/login")
    me = session["user"]
    previews = []
    for gid, g in groups.items():
        if me in g["members"]:
            last = g["messages"][-1] if g["messages"] else {"text": "لا توجد رسائل بعد", "user": ""}
            previews.append((gid, g, last["text"], last["user"]))
    return render_template("dashboard.html", me=me, groups=previews, all_users=list(users.keys()))

@app.route("/create_group", methods=["POST"])
def create_group():
    if "user" not in session:
        return redirect("/login")
    gid = make_id(5).replace("#", "G")
    groups[gid] = {
        "name": request.form.get("gname"),
        "owner": session["user"],
        "members": [session["user"]],
        "messages": [
            {"user": "بوت العائلة 🤖", "text": "هلا بالعائلة! 🔥 انا البوت الحقيقي مربوط بـ Gemini. اكتبوا !مساعدة عشان تشوفون وش اقدر اسوي", "time": datetime.now().strftime("%H:%M"), "type": "text"}
        ]
    }
    return redirect(f"/group/{gid}")

@app.route("/group/<gid>")
def group_page(gid):
    if "user" not in session:
        return redirect("/login")
    me = session["user"]
    g = groups.get(gid)
    if not g or me not in g["members"]:
        return "ما عندك صلاحية <a href='/dashboard'>رجوع</a>"
    return render_template("chat.html", g=g, gid=gid, me=me)

@app.route("/api/messages/<gid>")
def api_messages(gid):
    g = groups.get(gid)
    if not g:
        return jsonify({"messages": [], "typing": []})
    now = time.time()
    typers = [u for u, t in typing_status.get(gid, {}).items() if now - t < 3 and u != session.get("user")]
    return jsonify({"messages": g["messages"], "typing": typers})

@app.route("/api/send/<gid>", methods=["POST"])
def api_send(gid):
    g = groups.get(gid)
    me = session.get("user")
    data = request.json or {}
    if "msg" in data and data["msg"].strip():
        msg = data["msg"]
        g["messages"].append({"user": me, "text": msg, "time": datetime.now().strftime("%H:%M"), "type": "text"})
        if msg.startswith("!") or msg.startswith("يا بوت") or "بوت" in msg.lower():
            reply = bot_reply(msg)
            g["messages"].append({"user": "بوت العائلة 🤖", "text": reply, "time": datetime.now().strftime("%H:%M"), "type": "text"})
    if "voice" in data:
        g["messages"].append({"user": me, "text": data["voice"], "time": datetime.now().strftime("%H:%M"), "type": "voice"})
    return jsonify({"ok": True})

@app.route("/api/typing/<gid>", methods=["POST"])
def api_typing(gid):
    me = session.get("user")
    if gid not in typing_status:
        typing_status[gid] = {}
    typing_status[gid][me] = time.time()
    return jsonify({"ok": True})

@app.route("/api/invite/<gid>", methods=["POST"])
def api_invite(gid):
    g = groups.get(gid)
    name = request.json.get("name", "").strip()
    if name in users and name not in g["members"]:
        g["members"].append(name)
        g["messages"].append({"user": "النظام", "text": f"تمت اضافة {name} للمجموعة 👋", "time": datetime.now().strftime("%H:%M"), "type": "text"})
        return jsonify({"ok": True})
    return jsonify({"ok": False})

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)
