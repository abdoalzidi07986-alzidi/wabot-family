import random, string, hashlib
from flask import Flask, request, redirect, session, render_template_string
from datetime import datetime

app = Flask(__name__)
app.secret_key = "family-chat-secret-2026"

# تخزين مؤقت - يشتغل تمام للتجربة
users = {}  # username -> {password, user_id, name}
users_by_id = {} # user_id -> username
groups = {} # group_id -> {name, owner, members:[usernames], messages:[]}

def make_id(n=6):
    return "#" + "".join(random.choices(string.ascii_uppercase + string.digits, k=n))

def hash_pw(pw):
    return hashlib.sha256(pw.encode()).hexdigest()

# ---------- الصفحة الرئيسية ----------
HOME = """
<h2 style="text-align:center">💬 تطبيق دردشة العائلة</h2>
<p style="text-align:center"><a href="/register">تسجيل جديد</a> | <a href="/login">تسجيل دخول</a></p>
"""

@app.route("/")
def home():
    if "user" in session:
        return redirect("/dashboard")
    return HOME

# ---------- تسجيل جديد ----------
@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name")
        pw = request.form.get("password")
        if name in users:
            return "الاسم موجود، اختر اسم ثاني <a href='/register'>رجوع</a>"
        # 3. نعطيه ID عشوائي
        uid = make_id()
        while uid in users_by_id:
            uid = make_id()
        users[name] = {"password": hash_pw(pw), "user_id": uid}
        users_by_id[uid] = name
        session["user"] = name
        return redirect("/dashboard")
    return """
    <h2>تسجيل جديد</h2>
    <form method="post">
      الاسم: <input name="name" required><br><br>
      كلمة السر: <input type="password" name="password" required><br><br>
      <button>سجل</button>
    </form>
    """

# ---------- دخول ----------
@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        name = request.form.get("name")
        pw = request.form.get("password")
        if name in users and users[name]["password"] == hash_pw(pw):
            session["user"] = name
            return redirect("/dashboard")
        return "الاسم او كلمة السر غلط <a href='/login'>حاول مرة ثانية</a>"
    return """
    <h2>تسجيل دخول</h2>
    <form method="post">
      الاسم: <input name="name" required><br><br>
      كلمة السر: <input type="password" name="password" required><br><br>
      <button>دخول</button>
    </form>
    """

# ---------- لوحة التحكم ----------
@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect("/login")
    me = session["user"]
    my_id = users[me]["user_id"]
    my_groups = [ (gid,g) for gid,g in groups.items() if me in g["members"] ]
    html = f"<h2>هلا {me} 👋</h2><h3>الـ ID مالك: <b>{my_id}</b> - انسخه وارسله للي تبي يدعوك</h3>"
    html += "<h3>مجموعاتك:</h3>"
    for gid,g in my_groups:
        html += f"<p><a href='/group/{gid}'>{g['name']}</a> - {len(g['members'])} عضو</p>"
    html += """
    <hr><h3>انشاء مجموعة جديدة</h3>
    <form action="/create_group" method="post">
      اسم المجموعة: <input name="gname" required> <button>انشاء</button>
    </form>
    <br><a href="/logout">خروج</a>
    """
    return html

# ---------- انشاء مجموعة ----------
@app.route("/create_group", methods=["POST"])
def create_group():
    if "user" not in session:
        return redirect("/login")
    gname = request.form.get("gname")
    gid = make_id(5).replace("#","G")
    groups[gid] = {"name": gname, "owner": session["user"], "members":[session["user"]], "messages":[]}
    return redirect(f"/group/{gid}")

# ---------- داخل المجموعة ----------
@app.route("/group/<gid>", methods=["GET","POST"])
def group_page(gid):
    if "user" not in session:
        return redirect("/login")
    me = session["user"]
    g = groups.get(gid)
    if not g or me not in g["members"]:
        return "ما عندك صلاحية تدخل هالمجموعة <a href='/dashboard'>رجوع</a>"
    if request.method == "POST":
        # دعوة شخص عن طريق ID
        invite_id = request.form.get("invite_id","").strip().upper()
        if not invite_id.startswith("#"):
            invite_id = "#" + invite_id
        if invite_id in users_by_id:
            invited = users_by_id[invite_id]
            if invited not in g["members"]:
                g["members"].append(invited)
                g["messages"].append({"user":"النظام","text":f"تمت اضافة {invited} للمجموعة","time":datetime.now().strftime("%H:%M")})
            return redirect(f"/group/{gid}")
        else:
            return "ID غلط، تأكد منه <a href='/group/"+gid+"'>رجوع</a>"
        # ارسال رسالة
    if request.args.get("msg"):
        g["messages"].append({"user":me,"text":request.args.get("msg"),"time":datetime.now().strftime("%H:%M")})
        return redirect(f"/group/{gid}")

    msgs = "".join([f"<p><b>{m['user']}:</b> {m['text']} <small>{m['time']}</small></p>" for m in g["messages"]])
    return f"""
    <h2>مجموعة: {g['name']}</h2>
    <p>الاعضاء: {', '.join(g['members'])}</p>
    <hr><div>{msgs if msgs else 'لا توجد رسائل بعد'}</div><hr>
    <form><input name="msg" placeholder="اكتب رسالتك..." required> <button>ارسال</button></form>
    <hr><h3>دعوة شخص بالـ ID</h3>
    <form method="post">ID الشخص: <input name="invite_id" placeholder="#X7K9P2" required> <button>دعوة</button></form>
    <br><a href="/dashboard">رجوع للوحة</a>
    """

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)
