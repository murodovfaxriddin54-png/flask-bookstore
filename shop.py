"""Бош саҳифа, каталог, қидирув, сават ва буюртма."""
from flask import (
    Blueprint,
    abort,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from auth import login_required
from book_validation import normalize_query
from db import get_db, log_action

bp = Blueprint("shop", __name__)

_LAT_TO_CYR = {
    "sh": "ш",
    "ch": "ч",
    "o'": "ў",
    "o‘": "ў",
    "g'": "ғ",
    "g‘": "ғ",
    "yo": "ё",
    "yu": "ю",
    "ya": "я",
    "a": "а",
    "b": "б",
    "d": "д",
    "e": "е",
    "f": "ф",
    "g": "г",
    "h": "ҳ",
    "i": "и",
    "j": "ж",
    "k": "к",
    "l": "л",
    "m": "м",
    "n": "н",
    "o": "о",
    "p": "п",
    "q": "қ",
    "r": "р",
    "s": "с",
    "t": "т",
    "u": "у",
    "v": "в",
    "x": "х",
    "y": "й",
    "z": "з",
}


def _to_cyrillic(text: str) -> str:
    s = text.casefold()
    for lat, cyr in sorted(_LAT_TO_CYR.items(), key=lambda x: -len(x[0])):
        s = s.replace(lat, cyr)
    return s


def find_book(book_id):
    book = get_db().execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
    if book is None:
        abort(404)
    return book


def _price_num(book) -> int:
    val = book["price"]
    if isinstance(val, (int, float)):
        return int(val)
    digits = "".join(ch for ch in str(val) if ch.isdigit())
    return int(digits) if digits else 0


@bp.route("/")
def index():
    q = (request.args.get("q") or "").strip()
    sort = (request.args.get("sort") or "").strip()
    min_raw = (request.args.get("min_price") or "").strip()
    max_raw = (request.args.get("max_price") or "").strip()

    min_price = None
    max_price = None

    if min_raw:
        try:
            min_price = max(0, int(min_raw.replace(" ", "")))
        except ValueError:
            min_price = None

    if max_raw:
        try:
            max_price = max(0, int(max_raw.replace(" ", "")))
        except ValueError:
            max_price = None

    if min_price is not None and max_price is not None and min_price > max_price:
        min_price, max_price = max_price, min_price

    rows = get_db().execute("SELECT * FROM books").fetchall()
    books = [dict(row) for row in rows]

    if q:
        q_low = q.lower()
        q_cyr = _to_cyrillic(q)
        books = [
            b
            for b in books
            if q_low in (b.get("title") or "").lower()
            or q_low in (b.get("author") or "").lower()
            or q_cyr in (b.get("title") or "").casefold()
            or q_cyr in (b.get("author") or "").casefold()
        ]

    if min_price is not None:
        books = [b for b in books if _price_num(b) >= min_price]

    if max_price is not None:
        books = [b for b in books if _price_num(b) <= max_price]

    if sort == "price_asc":
        books = sorted(books, key=_price_num)
    elif sort == "price_desc":
        books = sorted(books, key=_price_num, reverse=True)
    elif sort == "title":
        books = sorted(books, key=lambda b: (b.get("title") or "").lower())

    return render_template(
        "index.html",
        books=books,
        q=q,
        sort=sort,
        min_price=min_price if min_price is not None else "",
        max_price=max_price if max_price is not None else "",
    )


@bp.route("/catalog")
def catalog():
    query = normalize_query(request.args.get("q"))
    category = request.args.get("category", "")
    db = get_db()
    sql = "SELECT * FROM books WHERE 1 = 1"
    params = []
    if query:
        cyr_query = _to_cyrillic(query)
        sql += (
            " AND ("
            "instr(casefold(title), casefold(?)) > 0"
            " OR instr(casefold(author), casefold(?)) > 0"
            " OR instr(casefold(title), casefold(?)) > 0"
            " OR instr(casefold(author), casefold(?)) > 0"
            ")"
        )
        params += [query, query, cyr_query, cyr_query]
    if category:
        sql += " AND category = ?"
        params.append(category)
    books = db.execute(sql + " ORDER BY title", params).fetchall()
    categories = [
        row[0] for row in db.execute("SELECT DISTINCT category FROM books ORDER BY category")
    ]
    return render_template(
        "catalog.html", books=books, q=query, category=category, categories=categories
    )


@bp.route("/book/<int:book_id>")
def book_detail(book_id):
    return render_template("book.html", book=find_book(book_id))


@bp.route("/cart/add/<int:book_id>", methods=["POST"])
@login_required
def cart_add(book_id):
    book = find_book(book_id)
    try:
        add_qty = int(request.form.get("quantity", 1))
    except (TypeError, ValueError):
        add_qty = 1
    add_qty = max(1, min(add_qty, 20))

    cart = session.get("cart", {})
    current = cart.get(str(book_id), 0)
    target = current + add_qty

    if book["stock"] <= 0:
        flash("Бу китоб вақтинча тугаган")
    elif target > book["stock"]:
        cart[str(book_id)] = book["stock"]
        session["cart"] = cart
        flash(f"Омбордаги максимум миқдор ({book['stock']} дона) саватга қўшилди")
    else:
        cart[str(book_id)] = target
        session["cart"] = cart
        flash(f"«{book['title']}» саватга қўшилди (+{add_qty})")

    next_url = request.form.get("next", "")
    if next_url.startswith("/") and not next_url.startswith("//"):
        return redirect(next_url)
    return redirect(url_for("shop.cart"))


@bp.route("/cart/remove/<int:book_id>", methods=["POST"])
@login_required
def cart_remove(book_id):
    cart = session.get("cart", {})
    cart.pop(str(book_id), None)
    session["cart"] = cart
    return redirect(url_for("shop.cart"))


def cart_items():
    """Саватни базадаги жорий нархлар билан ҳисоблайди."""
    items, total = [], 0
    for book_id, quantity in session.get("cart", {}).items():
        book = get_db().execute("SELECT * FROM books WHERE id = ?", (int(book_id),)).fetchone()
        if book:
            items.append({"book": book, "quantity": quantity})
            total += book["price"] * quantity
    return items, total


@bp.route("/cart")
@login_required
def cart():
    items, total = cart_items()
    return render_template("cart.html", items=items, total=total)


@bp.route("/checkout", methods=["POST"])
@login_required
def checkout():
    items, total = cart_items()
    address = request.form.get("address", "").strip()
    if not items or not 5 <= len(address) <= 300:
        flash("Сават бўш ёки манзил нотўғри (5–300 белги)")
        return redirect(url_for("shop.cart"))
    db = get_db()
    try:
        with db:  # транзакция: хато бўлса ҳаммаси бекор қилинади
            order_id = db.execute(
                "INSERT INTO orders (user_id, address, total) VALUES (?, ?, ?)",
                (g.user["id"], address, total),
            ).lastrowid
            for item in items:
                book, quantity = item["book"], item["quantity"]
                updated = db.execute(
                    "UPDATE books SET stock = stock - ? WHERE id = ? AND stock >= ?",
                    (quantity, book["id"], quantity),
                )
                if updated.rowcount != 1:
                    raise ValueError(book["title"])
                db.execute(
                    "INSERT INTO order_items (order_id, book_id, title, price, quantity) "
                    "VALUES (?, ?, ?, ?, ?)",
                    (order_id, book["id"], book["title"], book["price"], quantity),
                )
    except ValueError as error:
        flash(f"«{error}» китоби омборда етарли эмас")
        return redirect(url_for("shop.cart"))
    session.pop("cart", None)
    log_action(f"order:{order_id}")
    flash(f"Буюртма №{order_id} қабул қилинди")
    return redirect(url_for("shop.orders"))


@bp.route("/orders")
@login_required
def orders():
    rows = get_db().execute(
        "SELECT * FROM orders WHERE user_id = ? ORDER BY id DESC", (g.user["id"],)
    ).fetchall()
    return render_template("orders.html", orders=rows)
