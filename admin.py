"""Администратор панели: китоб қўшиш, таҳрирлаш, ўчириш."""
from flask import Blueprint, flash, redirect, render_template, request, url_for
from auth import admin_required
from book_validation import validate_book
from db import get_db, log_action
from shop import find_book

bp = Blueprint("admin", __name__, url_prefix="/admin")
FIELDS = ("title", "author", "category", "description", "price", "stock")


@bp.route("/")
@admin_required
def panel():
    books = get_db().execute("SELECT * FROM books ORDER BY id").fetchall()
    return render_template("admin.html", books=books)


def save_book(book_id=None):
    data = {name: request.form.get(name, "").strip() for name in FIELDS}
    errors = validate_book(data["title"], data["author"], data["price"], data["stock"])
    if errors:
        for error in errors:
            flash(error)
        return render_template("book_form.html", book=data), 400
    values = [data[name] for name in FIELDS]
    db = get_db()
    if book_id is None:
        book_id = db.execute(
            "INSERT INTO books (title, author, category, description, price, stock) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            values,
        ).lastrowid
    else:
        db.execute(
            "UPDATE books SET title = ?, author = ?, category = ?, description = ?, "
            "price = ?, stock = ? WHERE id = ?",
            values + [book_id],
        )
    db.commit()
    log_action(f"book_saved:{book_id}")
    flash("Китоб сақланди")
    return redirect(url_for("admin.panel"))


@bp.route("/add", methods=["GET", "POST"])
@admin_required
def add():
    if request.method == "POST":
        return save_book()
    return render_template("book_form.html", book={})


@bp.route("/edit/<int:book_id>", methods=["GET", "POST"])
@admin_required
def edit(book_id):
    book = find_book(book_id)
    if request.method == "POST":
        return save_book(book_id)
    return render_template("book_form.html", book=book)


@bp.route("/delete/<int:book_id>", methods=["POST"])
@admin_required
def delete(book_id):
    find_book(book_id)
    db = get_db()
    db.execute("DELETE FROM books WHERE id = ?", (book_id,))
    db.commit()
    log_action(f"book_deleted:{book_id}")
    flash("Китоб ўчирилди")
    return redirect(url_for("admin.panel"))
