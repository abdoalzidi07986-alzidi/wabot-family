import os, requests, random, string, hashlib, time
from flask import Flask, request, redirect, session, render_template, jsonify
from datetime import datetime

app = Flask(__name__)
app.secret_key = "family-chat-2026-clean"
users = {}
groups = {}
typing_status = {}
sites = {}
GEMINI_KEY = os.environ.get("GEMINI_API_KEY", "")

def call_gemini(prompt, want_html=False):
    if not GEMINI_KEY:
        return "⚠️ ما فيه Key في Render"
    models = ["gemini-3.5-flash-lite", "gemini-2.0-flash", "gemini-2.5-flash-lite", "gemini-2.0-flash-lite"]
    for model in models:
        try:
            if want_html:
                full_prompt = f"سوي موقع HTML كامل في ملف واحد، مع CSS و JavaScript داخل نفس الملف، جميل وعصري وبالعربي و RTL. لا تكتب أي شرح، اكتب كود HTML فقط، بدون ```. مهم جدا: الموضوع بالضبط هو: {prompt}. لا تغير الموضوع أبدا. اسم الموقع يجب أن يكون عن {prompt} فقط. كل المنتجات والصور والعناوين يجب أن تكون عن {prompt} فقط. استخدم صور من Unsplash مناسبة للموضوع."
            else:
                full_prompt = f"انت بوت العائلة، تتكلم بالعامية العمانية، مرح. رد على هذا: {prompt}"
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={GEMINI_KEY}"
            r = requests.post(url, json={"contents": [{"parts": [{"text": full_prompt}]}]}, timeout=30)
            data = r.json()
            if "error" in data:
                if data['error'].get('code') in [503, 404, 429]:
                    continue
                return f"❌ خطأ: {data['error'].get('message')}"
            text = data["candidates"][0]["content"]["parts"][0]["text"]
            text = text.replace("```html","").replace("```","").strip()
            return text
        except:
            continue
    return "⏳ Google مضغوط الحين، كل الموديلات مشغولة، جرب بعد دقيقة"

def fake_bot_help():
    return """🤖 أوامر البوت:

📂 أوامر بـ / :
/sawi + شي = اسوي لك موقع حقيقي يفتح!
مثال: /sawi موقع محل حلويات
/joke = نكتة عمانية
/help = هذي القائمة (بوت وهمي)

💬 استفسار بـ ! :
! + سؤالك = Gemini يرد عليك
مثال: ! وش عاصمة عمان؟"""

def bot_reply(text):
    if not text.startswith("/") and not text.startswith("!"):
        return None
    if text.strip() in ["/مساعدة", "/help", "/مساعده"]:
        return fake_bot_help()
    if text.startswith("/sawi") or text.startswith("/سوي"):
        topic = text.replace("/sawi","").replace("/سوي","").strip() or "موقع جميل"
        html_code = call_gemini(topic, want_html=True)
        if html_code.startswith("⏳") or html_code.startswith("❌") or html_code.startswith("⚠️"):
            return html_code
        site_id = "".join(random.choices(string.ascii_letters + string.digits, k=8))
        sites[site_id] = html_code
        base = os.environ.get("RENDER_EXTERNAL_URL", "https://wabot-family.onrender.com")
        link = f"{base}/site/{site_id}"
        return f"🔥 تم! سويت لك موقع حقيقي عن: {topic}\n\nاضغط هنا عشان تفتحه:\n{link}\n\nاذا ما فتح، انسخ الرابط والصقه في المتصفح"
    if text.startswith("/joke") or text.startswith("/نكتة"):
        return call_gemini("قول نكتة عمانية مضحكة قصيرة")
    if text.startswith("!"):
        q = text[1:].strip()
        if not q:
            return "اكتب سؤالك بعد !"
        return call_gemini(q)
    if text.startswith("/"):
        return "❓ أمر مو معروف، اكتب /مساعدة"
    return None

def make_id(n=6):
    return "#" + "".join(random.choices(string.ascii_uppercase + string.digits, k=n))
def hash_pw(pw):
    return hashlib.sha256(pw.encode()).hexdigest()

@app.route("/")
def home():
    return redirect("/dashboard") if "user" in session else redirect("/login")

@app.route("/site/<site_id>")
def show_site(site_id):
    html = sites.get(site_id)
    if not html:
        return "الموقع مو موجود، يمكن السيرفر طفى، اطلب من البوت يسويه مرة ثانية"
    return html

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name"); pw = request.form.get("password")
        if name in users:
            return "الاسم موجود <a href='/register'>رجوع</a>"
        users[name] = {"password": hash_pw(pw), "user_id": make_id()}
        session["user"] = name
        return redirect("/dashboard")
    return render_template("auth.html", mode="register")

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        name = request.form.get("name"); pw = request.form.get("password")
        if name in users and users[name]["password"] == hash_pw(pw):
            session["user"] = name
            return redirect("/dashboard")
        return "غلط <a href='/login'>حاول مرة ثانية</a>"
    return render_template("auth.html", mode="login")

@app.route("/dashboard")
def dashboard():
    if "user" not in session: return redirect("/login")
    me = session["user"]; previews=[]
    for gid,g in groups.items():
        if me in g["members"]:
            last = g["messages"][-1] if g["messages"] else {"text":"لا توجد رسائل بعد","user":""}
            previews.append((gid,g,last["text"],last["user"]))
    return render_template("dashboard.html", me=me, groups=previews, all_users=list(users.keys()))

@app.route("/create_group", methods=["POST"])
def create_group():
    if "user" not in session: return redirect("/login")
    gid = make_id(5).replace("#","G")
    groups[gid] = {"name": request.form.get("gname"), "owner": session["user"], "members":[session["user"]], "messages":[{"user":"بوت العائلة 🤖","text":"هلا بالعائلة! 🔥 اكتب /sawi موقع حلويات وبيسوي لك موقع حقيقي يفتح!","time":datetime.now().strftime("%H:%M"),"type":"text"}]}
    return redirect(f"/group/{gid}")

@app.route("/group/<gid>")
def group_page(gid):
    if "user" not in session: return redirect("/login")
    me=session["user"]; g=groups.get(gid)
    if not g or me not in g["members"]: return "ما عندك صلاحية <a href='/dashboard'>رجوع</a>"
    return render_template("chat.html", g=g, gid=gid, me=me)

@app.route("/api/messages/<gid>")
def api_messages(gid):
    g=groups.get(gid)
    if not g: return jsonify({"messages":[],"typing":[]})
    now=time.time()
    typers=[u for u,t in typing_status.get(gid,{}).items() if now-t<3 and u!=session.get("user")]
    return jsonify({"messages":g["messages"],"typing":typers})

@app.route("/api/send/<gid>", methods=["POST"])
def api_send(gid):
    g=groups.get(gid); me=session.get("user"); data=request.json or {}
    if "msg" in data and data["msg"].strip():
        msg=data["msg"]
        g["messages"].append({"user":me,"text":msg,"time":datetime.now().strftime("%H:%M"),"type":"text"})
        if msg.startswith("/") or msg.startswith("!"):
            reply = bot_reply(msg)
            if reply:
                g["messages"].append({"user":"بوت العائلة 🤖","text":reply,"time":datetime.now().strftime("%H:%M"),"type":"text"})
    if "voice" in data:
        g["messages"].append({"user":me,"text":data["voice"],"time":datetime.now().strftime("%H:%M"),"type":"voice"})
    return jsonify({"ok":True})

@app.route("/api/typing/<gid>", methods=["POST"])
def api_typing(gid):
    me=session.get("user")
    if gid not in typing_status: typing_status[gid]={}
    typing_status[gid][me]=time.time()
    return jsonify({"ok":True})

@app.route("/api/invite/<gid>", methods=["POST"])
def api_invite(gid):
    g=groups.get(gid); name=request.json.get("name","").strip()
    if name in users and name not in g["members"]:
        g["members"].append(name)
        g["messages"].append({"user":"النظام","text":f"تمت اضافة {name} 👋","time":datetime.now().strftime("%H:%M"),"type":"text"})
        return jsonify({"ok":True})
    return jsonify({"ok":False})

@app.route("/logout")
def logout():
    session.clear(); return redirect("/login")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)
