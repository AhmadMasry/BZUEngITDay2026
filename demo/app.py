import sqlite3
from flask import Flask, request, redirect, render_template

app = Flask(__name__)

def get_db():
    db = sqlite3.connect("items.db")
    db.execute("CREATE TABLE IF NOT EXISTS items (id INTEGER PRIMARY KEY, name TEXT)")
    return db

@app.route("/")
def index():
    items = get_db().execute("SELECT * FROM items").fetchall()
    return render_template("index.html", items=items)

@app.route("/add", methods=["POST"])
def add():
    db = get_db()
    db.execute("INSERT INTO items (name) VALUES (?)", (request.form["name"],))
    db.commit()
    return redirect("/")

if __name__ == "__main__":
    app.run(debug=True)
