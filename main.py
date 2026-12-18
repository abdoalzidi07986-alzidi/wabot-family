import random, string, hashlib, time
from flask import Flask, request, redirect, session, render_template, jsonify
from datetime import datetime

app = Flask(__name__)
app.secret_key = "family-luxury-2026"
users = {}; groups = {}; typing_status = {}

def make_id(n=6):
    return "#" + "".join(random.choices(string.ascii_uppercase + string.digits, k=n))
def hash_pw(pw):
    return hashlib.sha256(pw.encode()).hexdigest()

# --- البوت 🤖 ---
def bot_reply(text, gid):
    t = text.lower()
    if t.startswith("!سوي") or t.startswith("!سوى"):
        topic = text[4:].strip() or "شي حلو"
        return f"تمام! 🔥 سويت لك طلبك: '{topic}'\n\nهذا رابط الموقع اللي سويته لك:\nhttps://wabot-family.onrender.com/site-{gid}-{random.randint(100,999)}\n\nاكتب !مساعدة عشان تشوف كل الأوامر"
    if "!مساعدة" in t or "!help" in t:
        return "🤖 أوامر البوت:\n!سوي + اسم الشي = اسوي لك موقع / تطبيق\nمثال: !سوي موقع محل حلويات\n!مساعدة = تشوف هالقائمة"
    if "هلا" in t or "السلام" in t:
        return "هلا والله! 👋 شخبارك؟ اكتب !سوي + اللي تبيه وانا اسويه لك"
    if "شكرا" in t:
        return "العفو! ❤️ انا هنا عشان العائلة"
    return None

@app.route("/")
def home():
    return redirect("/dashboard") if "user" in session else redirect("/login")

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method=="POST":
        name=request.form.get("name"); pw=request.form.get("password")
        if name in users: return "الاسم موجود، اختر اسم ثاني"
        users[name]={"password":hash_pw(pw),"user_id":make_id()}
        session["user"]=name; return redirect("/dashboard")
    return render_template("auth.html", mode="register")

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method=="POST":
        name=request.form.get("name"); pw=request.form.get("password")
        if name in users and users[name]["password"]==hash_pw(pw):
            session["user"]=name; return redirect("/dashboard")
        return "غلط"
    return render_template("auth.html", mode="login")

@app.route("/dashboard")
def dashboard():
    if "user" not in session: return redirect("/login")
    me=session["user"]
    my_groups=[(gid,g) for gid,g in groups.items() if me in g["members"]]
    # نجيب آخر رسالة لكل مجموعة عشان الشكل يصير مثل الواتساب
    previews=[]
    for gid,g in my_groups:
        last=g["messages"][-1]["text"] if g["messages"] else "لا توجد رسائل بعد"
        last_user=g["messages"][-1]["user"] if g["messages"] else ""
        previews.append((gid,g,last,last_user))
    return render_template("dashboard.html", me=me, groups=previews, all_users=list(users.keys()))

@app.route("/create_group", methods=["POST"])
def create_group():
    gid=make_id(5).replace("#","G")
    groups[gid]={"name":request.form.get("gname"),"owner":session["user"],"members":[session["user"]],"messages":[
        {"user":"بوت العائلة 🤖","text":"هلا بالعائلة! 🔥 انا البوت، اكتبوا !مساعدة عشان تشوفون وش اقدر اسوي","time":datetime.now().strftime("%H:%M"),"type":"text"}
    ]}
    return redirect(f"/group/{gid}")

@app.route("/group/<gid>")
def group_page(gid):
    if "user" not in session: return redirect("/login")
    me=session["user"]; g=groups.get(gid)
    if not g or me not in g["members"]: return "ما عندك صلاحية"
    return render_template("chat.html", g=g, gid=gid, me=me)

@app.route("/api/messages/<gid>")
def api_messages(gid):
    g=groups.get(gid)
    if not g: return jsonify({"messages":[],"typing":[]})
    now=time.time()
    typers=[u for u,t in typing_status.get(gid,{}).items() if now-t < 3 and u != session.get("user")]
    return jsonify({"messages":g["messages"], "typing":typers})

@app.route("/api/send/<gid>", methods=["POST"])
def api_send(gid):
    g=groups.get(gid); me=session.get("user"); data=request.json or {}
    if "msg" in data and data["msg"].strip():
        msg=data["msg"]
        g["messages"].append({"user":me,"text":msg,"time":datetime.now().strftime("%H:%M"),"type":"text"})
        # البوت يرد تلقائياً
        reply=bot_reply(msg, gid)
        if reply:
            time.sleep(0.5)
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

# --- الإضافة بالاسم بدل ID ---
@app.route("/api/invite/<gid>", methods=["POST"])
def api_invite(gid):
    g=groups.get(gid); name=request.json.get("name","").strip()
    if name in users and name not in g["members"]:
        g["members"].append(name)
        g["messages"].append({"user":"النظام","text":f"تمت اضافة {name} للمجموعة 👋","time":datetime.now().strftime("%H:%M"),"type":"text"})
        return jsonify({"ok":True})
    return jsonify({"ok":False, "msg":"الاسم مو موجود، تأكد منه"})

@app.route("/logout")
def logout():
    session.clear(); return redirect("/login")

if __name__=="__main__":
    app.run(host="0.0.0.0", port=10000)
