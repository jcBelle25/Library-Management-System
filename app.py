import os
import sqlite3
from contextlib import closing
from html import escape

from flask import Flask, Response, abort, redirect, render_template_string, request, url_for

app = Flask(__name__)
DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "library.db")
COLORS = ["#8c2f39", "#1f5673", "#2f6b4f", "#6a4c93", "#9a5b13"]


def query(sql, args=()):
    with closing(sqlite3.connect(DB)) as con:
        con.row_factory = sqlite3.Row
        with con:
            return con.execute(sql, args).fetchall()


def init_db():
    query("""CREATE TABLE IF NOT EXISTS books (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        author TEXT NOT NULL,
        borrower TEXT)""")
    if not query("SELECT 1 FROM books LIMIT 1"):
        for title, author in [("Noli Me Tangere", "Jose Rizal"),
                              ("El Filibusterismo", "Jose Rizal"),
                              ("Florante at Laura", "Francisco Balagtas")]:
            query("INSERT INTO books (title, author) VALUES (?, ?)", (title, author))


PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Library Management System</title>
<style>
:root{--bg:#f2f0f4;--card:#fff;--ink:#231c28;--line:#d5ccdb;color-scheme:light}
@media (prefers-color-scheme:dark){:root{--bg:#17131a;--card:#231d28;--ink:#eee8f2;--line:#433849;color-scheme:dark}}
*{box-sizing:border-box}
body{margin:0;font:16px/1.5 system-ui,sans-serif;background:var(--bg);color:var(--ink)}
main{max-width:960px;margin:auto;padding:1rem}
form{display:flex;flex-wrap:wrap;gap:.5rem;margin:.5rem 0}
input,button{font:inherit;padding:.5rem;border-radius:6px;border:1px solid var(--line);background:var(--card);color:var(--ink)}
input{flex:1;min-width:120px}
button{cursor:pointer}
.books{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:1rem}
article{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:.75rem}
img{width:100%;border-radius:4px}
h2{font-size:1rem;margin:.5rem 0 0}
</style>
</head>
<body>
<main>
<h1>Library Management System</h1>
<form method="post" action="{{ url_for('add') }}">
  <input name="title" placeholder="Book title" required>
  <input name="author" placeholder="Author" required>
  <button>Add book</button>
</form>
<form>
  <input name="q" value="{{ q }}" placeholder="Search title or author">
  <button>Search</button>
</form>
<div class="books">
{% for b in books %}
  <article>
    <img src="{{ url_for('cover', book_id=b.id) }}" alt="Cover of {{ b.title }}">
    <h2>{{ b.title }}</h2>
    <div>{{ b.author }}</div>
    {% if b.borrower %}
      <p>Borrowed by {{ b.borrower }}</p>
      <form method="post" action="{{ url_for('give_back', book_id=b.id) }}"><button>Return book</button></form>
    {% else %}
      <p>Available</p>
      <form method="post" action="{{ url_for('borrow', book_id=b.id) }}">
        <input name="borrower" placeholder="Borrower name" required>
        <button>Borrow</button>
      </form>
    {% endif %}
    <form method="post" action="{{ url_for('delete', book_id=b.id) }}" onsubmit="return confirm('Delete this book?')"><button>Delete</button></form>
  </article>
{% else %}
  <p>No books found.</p>
{% endfor %}
</div>
</main>
</body>
</html>"""


@app.route("/")
def home():
    q = request.args.get("q", "").strip()
    like = f"%{q}%"
    books = query("SELECT * FROM books WHERE title LIKE ? OR author LIKE ? ORDER BY title", (like, like))
    return render_template_string(PAGE, books=books, q=q)


@app.route("/cover/<int:book_id>.svg")
def cover(book_id):
    found = query("SELECT title FROM books WHERE id = ?", (book_id,))
    if not found:
        abort(404)
    title = found[0]["title"]
    short = title if len(title) <= 22 else title[:21] + "…"
    color = COLORS[book_id % len(COLORS)]
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 260">
<rect width="200" height="260" fill="{color}"/>
<rect x="12" width="4" height="260" fill="#fff" opacity=".4"/>
<path d="M60 90q20-12 40 0q20-12 40 0v60q-20-12-40 0q-20-12-40 0zM100 90v60" fill="none" stroke="#fff" stroke-width="4"/>
<text x="106" y="200" fill="#fff" font-family="serif" font-size="15" text-anchor="middle">{escape(short)}</text>
</svg>"""
    return Response(svg, mimetype="image/svg+xml")


@app.post("/add")
def add():
    title = request.form.get("title", "").strip()
    author = request.form.get("author", "").strip()
    if title and author:
        query("INSERT INTO books (title, author) VALUES (?, ?)", (title, author))
    return redirect(url_for("home"))


@app.post("/borrow/<int:book_id>")
def borrow(book_id):
    name = request.form.get("borrower", "").strip()
    if name:
        query("UPDATE books SET borrower = ? WHERE id = ? AND borrower IS NULL", (name, book_id))
    return redirect(url_for("home"))


@app.post("/return/<int:book_id>")
def give_back(book_id):
    query("UPDATE books SET borrower = NULL WHERE id = ?", (book_id,))
    return redirect(url_for("home"))


@app.post("/delete/<int:book_id>")
def delete(book_id):
    query("DELETE FROM books WHERE id = ?", (book_id,))
    return redirect(url_for("home"))


init_db()

if __name__ == "__main__":
    app.run()
