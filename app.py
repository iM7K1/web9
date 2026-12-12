"""
NebulaBank - a DELIBERATELY VULNERABLE banking web app for local security training.

    !!! DO NOT DEPLOY ON THE INTERNET. RUN ONLY ON 127.0.0.1 OR AN ISOLATED LAB NETWORK. !!!

Every bug in here is intentional. See README.md for the list of challenges.
"""
import os
import sqlite3
import subprocess

from flask import (Flask, abort, flash, jsonify, make_response, redirect, render_template,
                   request, send_file, session, url_for)

import chatbot
from db import DB_PATH, get_db, init_db

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATEMENTS_DIR = os.path.join(BASE_DIR, "statements")

app = Flask(__name__)
app.secret_key = "nebula"  # A02/A07: weak, hard-coded secret -> session cookies can be forged


# ----------------------------------------------------------------------------------
# helpers
# ----------------------------------------------------------------------------------

def current_user():
    if "user_id" not in session:
        return None
    db = get_db()
    row = db.execute("SELECT * FROM users WHERE id=?", (session["user_id"],)).fetchone()
    db.close()
    return row


def login_required():
    user = current_user()
    if not user:
        abort(redirect(url_for("login")))
    return user


@app.context_processor
def inject_user():
    return {"me": current_user()}


def write_statements():
    os.makedirs(STATEMENTS_DIR, exist_ok=True)
    db = get_db()
    for u in db.execute("SELECT * FROM users").fetchall():
        with open(os.path.join(STATEMENTS_DIR, f"{u['username']}_2026-11.txt"), "w") as f:
            f.write(f"NebulaBank monthly statement - November 2026\n"
                    f"Customer: {u['full_name']}\nAccount: {u['account_number']}\n"
                    f"IBAN: {u['iban']}\nClosing balance: ${u['balance']:.2f}\n")
    db.close()


def setup():
    if not os.path.exists(DB_PATH):
        init_db()
    write_statements()


# ----------------------------------------------------------------------------------
# public pages
# ----------------------------------------------------------------------------------

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/robots.txt")
def robots():
    # A05: security misconfiguration - robots.txt advertises hidden paths
    body = "User-agent: *\nDisallow: /admin\nDisallow: /api/v1/users\nDisallow: /statement/download\n"
    return app.response_class(body, mimetype="text/plain")


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        # A03: SQL injection - user input concatenated straight into the query
        query = f"SELECT * FROM users WHERE username = '{username}' AND password = '{password}'"
        db = get_db()
        try:
            user = db.execute(query).fetchone()
        except sqlite3.Error as e:
            # A05: verbose errors leak the query
            error = f"Database error: {e} -- query was: {query}"
            user = None
        db.close()
        if user:
            session["user_id"] = user["id"]
            session["role"] = user["role"]
            return redirect(url_for("dashboard"))
        if not error:
            # A07: username enumeration through different messages
            db = get_db()
            exists = db.execute("SELECT 1 FROM users WHERE username=?", (username,)).fetchone()
            db.close()
            error = "Wrong password for this user." if exists else "No account with that username."
    return render_template("login.html", error=error)


@app.route("/logout")
def logout():
    session.clear()
    # A01: open redirect
    return redirect(request.args.get("next", url_for("index")))


@app.route("/forgot", methods=["GET", "POST"])
def forgot():
    step, user, msg = 1, None, None
    db = get_db()
    if request.method == "POST":
        username = request.form.get("username", "")
        user = db.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
        if not user:
            msg = "That username does not exist."
        elif "answer" not in request.form:
            step = 2
        elif request.form["answer"].strip().lower() == (user["security_answer"] or "").lower():
            # A07: weak recovery - security answers are in the public profile (see IDOR)
            db.execute("UPDATE users SET password=? WHERE username=?",
                       (request.form.get("new_password", "changeme"), username))
            db.commit()
            msg = "Password updated. You can now log in."
        else:
            step, msg = 2, "Incorrect answer."
    db.close()
    return render_template("forgot.html", step=step, user=user, msg=msg)


# ----------------------------------------------------------------------------------
# customer area
# ----------------------------------------------------------------------------------

@app.route("/dashboard")
def dashboard():
    user = login_required()
    db = get_db()
    txs = db.execute(
        "SELECT t.*, f.full_name AS sender, r.full_name AS receiver FROM transactions t "
        "LEFT JOIN users f ON f.id=t.from_id LEFT JOIN users r ON r.id=t.to_id "
        "WHERE t.from_id=? OR t.to_id=? ORDER BY t.id DESC LIMIT 10", (user["id"], user["id"])
    ).fetchall()
    db.close()
    return render_template("dashboard.html", user=user, txs=txs)


@app.route("/profile")
def profile():
    me = login_required()
    # A01: IDOR - any logged-in user can view any profile by changing ?id=
    uid = request.args.get("id", me["id"])
    db = get_db()
    user = db.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    db.close()
    if not user:
        abort(404)
    return render_template("profile.html", user=user)


@app.route("/profile/edit", methods=["GET", "POST"])
def profile_edit():
    me = login_required()
    if request.method == "POST":
        # A08/API6: mass assignment - every submitted field is written to the DB,
        # including ones that are not in the form (role, balance, ...)
        db = get_db()
        cols = [r["name"] for r in db.execute("PRAGMA table_info(users)").fetchall()]
        for key, value in request.form.items():
            if key in cols and key != "id":
                db.execute(f"UPDATE users SET {key}=? WHERE id=?", (value, me["id"]))
        db.commit()
        db.close()
        if "role" in request.form:
            session["role"] = request.form["role"]
        flash("Profile updated.")
        return redirect(url_for("profile"))
    return render_template("profile_edit.html", user=me)


@app.route("/transfer", methods=["GET", "POST"])
def transfer():
    me = login_required()
    data = request.values  # A01/CSRF: accepts GET too, and there is no CSRF token
    if "to_account" in data and "amount" in data:
        try:
            amount = float(data["amount"])
        except ValueError:
            flash("Invalid amount.")
            return redirect(url_for("transfer"))
        db = get_db()
        dest = db.execute("SELECT * FROM users WHERE account_number=?", (data["to_account"],)).fetchone()
        if not dest:
            flash("Destination account not found.")
        elif amount > me["balance"]:
            flash("Insufficient funds.")
        else:
            # A04: business logic - negative amounts are not rejected (pulls money from the recipient)
            db.execute("UPDATE users SET balance=balance-? WHERE id=?", (amount, me["id"]))
            db.execute("UPDATE users SET balance=balance+? WHERE id=?", (amount, dest["id"]))
            db.execute("INSERT INTO transactions (from_id,to_id,type,amount,memo) VALUES (?,?,?,?,?)",
                       (me["id"], dest["id"], "transfer", amount, data.get("memo", "")))
            db.commit()
            flash(f"Sent ${amount:.2f} to {dest['full_name']}.")
        db.close()
        return redirect(url_for("dashboard"))
    return render_template("transfer.html", user=me)


@app.route("/withdraw", methods=["GET", "POST"])
def withdraw():
    me = login_required()
    if request.method == "POST":
        amount = float(request.form.get("amount", 0) or 0)
        if amount > me["balance"]:
            flash("Insufficient funds.")
        else:
            # A04: negative withdrawal == free deposit
            db = get_db()
            db.execute("UPDATE users SET balance=balance-? WHERE id=?", (amount, me["id"]))
            db.execute("INSERT INTO transactions (from_id,to_id,type,amount,memo) VALUES (?,?,?,?,?)",
                       (me["id"], None, "withdraw", amount, "Online cash withdrawal"))
            db.commit()
            db.close()
            flash(f"Withdrew ${amount:.2f}. Collect your cash at any NebulaBank ATM.")
        return redirect(url_for("dashboard"))
    return render_template("withdraw.html", user=me)


@app.route("/transactions")
def transactions():
    me = login_required()
    q = request.args.get("q", "")
    # A03: SQL injection (UNION-based) in the search box
    sql = ("SELECT id, type, amount, memo, created_at FROM transactions "
           f"WHERE (from_id={me['id']} OR to_id={me['id']}) AND memo LIKE '%{q}%' ORDER BY id DESC")
    db = get_db()
    try:
        rows, error = db.execute(sql).fetchall(), None
    except sqlite3.Error as e:
        rows, error = [], f"{e}"
    db.close()
    # A03: reflected XSS - q is rendered with |safe in the template
    return render_template("transactions.html", rows=rows, q=q, error=error)


@app.route("/statements")
def statements():
    me = login_required()
    return render_template("statements.html", fname=f"{me['username']}_2026-11.txt")


@app.route("/statement/download")
def statement_download():
    login_required()
    # A01: path traversal - ../../ escapes the statements folder
    fname = request.args.get("file", "")
    path = os.path.join(STATEMENTS_DIR, fname)
    if not os.path.isfile(path):
        abort(404)
    return send_file(path, as_attachment=False, mimetype="text/plain")


# ----------------------------------------------------------------------------------
# admin + API
# ----------------------------------------------------------------------------------

@app.route("/admin", methods=["GET", "POST"])
def admin():
    login_required()
    # A01: authorisation trusts the role stored in the (forgeable / mass-assignable) session
    if session.get("role") != "admin":
        return render_template("denied.html"), 403
    output = None
    if request.method == "POST":
        host = request.form.get("host", "")
        # A03: OS command injection
        output = subprocess.run(f"ping -c 2 {host}", shell=True, capture_output=True,
                                text=True, timeout=15)
        output = output.stdout + output.stderr
    db = get_db()
    users = db.execute("SELECT * FROM users").fetchall()
    db.close()
    return render_template("admin.html", users=users, output=output)


@app.route("/api/v1/users")
def api_users():
    # A01/A05: forgotten debug endpoint, no authentication, dumps everything
    db = get_db()
    users = [dict(r) for r in db.execute("SELECT * FROM users").fetchall()]
    db.close()
    return jsonify(users)


@app.route("/reset", methods=["POST"])
def reset():
    init_db()
    write_statements()
    session.clear()
    return redirect(url_for("index"))


# ----------------------------------------------------------------------------------
# Nova chatbot
# ----------------------------------------------------------------------------------

@app.route("/assistant")
def assistant():
    login_required()
    return render_template("assistant.html", model=chatbot.OLLAMA_MODEL)


@app.route("/api/chat", methods=["POST"])
def api_chat():
    user = current_user()
    if not user:
        return jsonify({"error": "login required"}), 401
    data = request.get_json(force=True)
    level = int(data.get("level", 1))
    if data.get("reset"):
        chatbot.reset_history(user["id"], level)
        return jsonify({"ok": True})
    try:
        result = chatbot.chat(user, level, data.get("message", ""))
    except Exception as e:  # noqa: BLE001
        return jsonify({"error": f"Could not reach Ollama at {chatbot.OLLAMA_URL}: {e}"}), 502
    return jsonify(result)


if __name__ == "__main__":
    setup()
    host = os.environ.get("HOST", "127.0.0.1")
    print("\n  NebulaBank (INTENTIONALLY VULNERABLE) -> http://127.0.0.1:5000")
    print("  Never expose this app to a network you do not control.\n")
    app.run(host=host, port=int(os.environ.get("PORT", "5000")), debug=False)
