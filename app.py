import csv, io, os, re, sqlite3
from datetime import date, timedelta
from flask import Flask, Response, g, jsonify, request

def create_app(db_path=None, admin_key=None):
    app = Flask(__name__, static_folder="static")
    path = db_path or os.getenv("DB_PATH", "events.db")
    key = admin_key or os.getenv("ADMIN_KEY", "admin123")

    def db():
        if "db" not in g:
            g.db = sqlite3.connect(path); g.db.row_factory = sqlite3.Row
            g.db.execute("PRAGMA foreign_keys=ON")
        return g.db

    @app.teardown_appcontext
    def close(_):
        if "db" in g: g.db.close()

    def q(sql, *a): return [dict(r) for r in db().execute(sql, a)]
    def err(msg, code=400): return jsonify(error=msg), code
    def admin(): return request.headers.get("X-Admin-Key") == key
    def body():
        d = request.get_json(silent=True)
        return {k: str(v).strip() for k, v in d.items()} if isinstance(d, dict) else {}

    with app.app_context():
        db().executescript("""
        CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY, title TEXT, category TEXT, day TEXT, venue TEXT, capacity INT);
        CREATE TABLE IF NOT EXISTS regs(id INTEGER PRIMARY KEY, event_id INT REFERENCES events(id) ON DELETE CASCADE,
          name TEXT, usn TEXT, email TEXT, attended INT DEFAULT 0, UNIQUE(event_id,usn), UNIQUE(event_id,email));
        CREATE TABLE IF NOT EXISTS news(id INTEGER PRIMARY KEY, message TEXT, day TEXT);""")
        if not q("SELECT 1 FROM events"):
            seed = [("Code Sprint Hackathon","Technical",10,"Lab Block",60),("Rhythm Cultural Night","Cultural",18,"Main Auditorium",200),
                    ("Inter-College Football","Sports",25,"Sports Ground",80),("Cloud and DevOps Workshop","Workshop",32,"Seminar Hall",40)]
            for t,c,n,v,cap in seed:
                db().execute("INSERT INTO events(title,category,day,venue,capacity) VALUES(?,?,?,?,?)",(t,c,str(date.today()+timedelta(n)),v,cap))
        db().commit()

    @app.get("/")
    def home(): return app.send_static_file("index.html")

    @app.get("/health")
    def health(): q("SELECT 1"); return jsonify(status="ok", version=os.getenv("APP_VERSION","dev"))

    @app.get("/api/events")
    def events():
        return jsonify(q("SELECT e.*, COUNT(r.id) registered, COALESCE(SUM(r.attended),0) attended FROM events e LEFT JOIN regs r ON r.event_id=e.id GROUP BY e.id ORDER BY day"))

    @app.post("/api/events")
    def add_event():
        if not admin(): return err("Wrong admin key", 401)
        d = body()
        try:
            day = date.fromisoformat(d["day"]); cap = int(d["capacity"])
            if cap < 1 or day < date.today() or not all(d[k] for k in ("title","category","venue")): raise ValueError
        except (KeyError, ValueError): return err("Fill every field with a future date and a capacity above 0")
        db().execute("INSERT INTO events(title,category,day,venue,capacity) VALUES(?,?,?,?,?)",(d["title"],d["category"],str(day),d["venue"],cap)); db().commit()
        return jsonify(ok=True), 201

    @app.delete("/api/events/<int:i>")
    def del_event(i):
        if not admin(): return err("Wrong admin key", 401)
        db().execute("DELETE FROM events WHERE id=?",(i,)); db().commit(); return jsonify(ok=True)

    @app.post("/api/events/<int:i>/register")
    def register(i):
        d = body(); name, usn, email = d.get("name",""), d.get("usn","").upper(), d.get("email","").lower()
        if not (name and usn and re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email)): return err("Enter your name, USN and a valid email")
        con = db(); con.execute("BEGIN IMMEDIATE")  # lock so capacity cannot be exceeded
        e = q("SELECT capacity, day, (SELECT COUNT(*) FROM regs WHERE event_id=?) n FROM events WHERE id=?", i, i)
        if not e: return err("Event not found", 404)
        if e[0]["day"] < str(date.today()): return err("Registration is closed", 409)
        if e[0]["n"] >= e[0]["capacity"]: return err("This event is full", 409)
        try: con.execute("INSERT INTO regs(event_id,name,usn,email) VALUES(?,?,?,?)",(i,name,usn,email)); con.commit()
        except sqlite3.IntegrityError: return err("You are already registered for this event", 409)
        return jsonify(ok=True), 201

    @app.get("/api/events/<int:i>/participants")
    def participants(i):
        if not admin(): return err("Wrong admin key", 401)
        rows = q("SELECT id,name,usn,email,attended FROM regs WHERE event_id=?", i)
        if request.args.get("format") != "csv": return jsonify(rows)
        out = io.StringIO(); w = csv.writer(out); w.writerow(["name","usn","email","attended"])
        safe = lambda s: "'"+s if s[:1] in "=+-@" else s
        for r in rows: w.writerow([safe(r["name"]),safe(r["usn"]),safe(r["email"]),r["attended"]])
        return Response(out.getvalue(), mimetype="text/csv")

    @app.post("/api/regs/<int:i>/attend")
    def attend(i):
        if not admin(): return err("Wrong admin key", 401)
        db().execute("UPDATE regs SET attended=1-attended WHERE id=?",(i,)); db().commit(); return jsonify(ok=True)

    @app.route("/api/news", methods=["GET","POST"])
    def news():
        if request.method == "GET": return jsonify(q("SELECT * FROM news ORDER BY id DESC LIMIT 5"))
        if not admin(): return err("Wrong admin key", 401)
        msg = body().get("message")
        if not msg: return err("Write a message first")
        db().execute("INSERT INTO news(message,day) VALUES(?,?)",(msg,str(date.today()))); db().commit()
        return jsonify(ok=True), 201
    return app

if __name__ == "__main__":
    create_app().run(port=5000)
