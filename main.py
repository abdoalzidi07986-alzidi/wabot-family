import random, string, hashlib
from flask import Flask, request, redirect, session, render_template
from datetime import datetime

app = Flask(__name__)
app.secret_key = "family-luxury-2026"

users = {}
users_by_id = {}
groups = {}

def make_id(n=6):
    return "#" + "".join(random.choices(string.ascii_uppercase + string.digits, k=n))
def hash_pw(pw):
    return hashlib.sha256(pw.encode()).hexdigest()

@app.route("/")
def home():
    return redirect("/dashboard") if "user" in session else redirect("/login")

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method=="POST":
        name=request.form.get("name"); pw=request.form.get("password")
        if name in users: return "الاسم موجود"
        uid=make_id()
        users[name]={"password":hash_pw(pw),"user_id":uid}
        users_by_id[uid]=name
        session["user"]=name
        return redirect("/dashboard")
    return render_template("auth.html", mode="register")

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method=="POST":
        name=request.form.get("name"); pw=request.form.get("password")
        if name in users and users[name]["password"]==hash_pw(pw):
            session["user"]=name
            return redirect("/dashboard")
        return "غلط، حاول مرة ثانية"
    return render_template("auth.html", mode="login")

@app.route("/dashboard")
def dashboard():
    if "user" not in session: return redirect("/login")
    me=session["user"]
    my_groups=[(gid,g) for gid,g in groups.items() if me in g["members"]]
    return render_template("dashboard.html", me=me, my_id=users[me]["user_id"], groups=my_groups)

@app.route("/create_group", methods=["POST"])
def create_group():
    if "user" not in session: return redirect("/login")
    gid=make_id(5).replace("#","G")
    groups[gid]={"name":request.form.get("gname"),"owner":session["user"],"members":[session["user"]],"messages":[]}
    return redirect(f"/group/{gid}")

@app.route("/group/<gid>", methods=["GET","POST"])
def group_page(gid):
    if "user" not in session: return redirect("/login")
    me=session["user"]; g=groups.get(gid)
    if not g or me not in g["members"]: return "ما عندك صلاحية"
    if request.method=="POST":
        if "invite_id" in request.form:
            iid=request.form.get("invite_id").strip().upper()
            if not iid.startswith("#"): iid="#"+iid
            if iid in users_by_id and users_by_id[iid] not in g["members"]:
                g["members"].append(users_by_id[iid])
                g["messages"].append({"user":"النظام","text":f"تمت اضافة {users_by_id[iid]}","time":datetime.now().strftime("%H:%M")})
        elif "msg" in request.form:
            g["messages"].append({"user":me,"text":request.form.get("msg"),"time":datetime.now().strftime("%H:%M")})
        return redirect(f"/group/{gid}")
    return render_template("chat.html", g=g, gid=gid, me=me)

@app.route("/logout")
def logout():
    session.clear(); return redirect("/login")

if __name__=="__main__":
    app.run(host="0.0.0.0", port=10000)
