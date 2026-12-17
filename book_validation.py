"""Кириш маълумотларини текшириш функциялари (оқ қути тестлаш объекти)."""

PASSWORD_MIN = 8
PASSWORD_MAX = 64
QUERY_MAX = 100


def validate_password(password):
    """Паролни текширади. Хато матнини, тўғри бўлса None қайтаради."""
    if not password:
        return "Парол киритилмаган"
    if len(password) < PASSWORD_MIN:
        return "Парол камида 8 белгидан иборат бўлиши керак"
    if len(password) > PASSWORD_MAX:
        return "Парол 64 белгидан ошмаслиги керак"
    if len(password.encode("utf-8")) > 72:  # bcrypt чеклови
        return "Парол жуда узун (72 байтдан ошди)"
    if not any(ch.isalpha() for ch in password):
        return "Паролда камида битта ҳарф бўлиши керак"
    if not any(ch.isdigit() for ch in password):
        return "Паролда камида битта рақам бўлиши керак"
    return None


def validate_book(title, author, price, stock):
    """Китоб маълумотларини текширади. Хатолар рўйхатини қайтаради."""
    errors = []
    if not title or not title.strip():
        errors.append("Китоб номи киритилмаган")
    elif len(title.strip()) > 200:
        errors.append("Китоб номи 200 белгидан ошмаслиги керак")
    if not author or not author.strip():
        errors.append("Муаллиф киритилмаган")
    try:
        if int(price) <= 0:
            errors.append("Нарх мусбат бўлиши керак")
    except (TypeError, ValueError):
        errors.append("Нарх бутун сон бўлиши керак")
    try:
        if int(stock) < 0:
            errors.append("Омбордаги сон манфий бўлмаслиги керак")
    except (TypeError, ValueError):
        errors.append("Омбордаги сон бутун сон бўлиши керак")
    return errors


def normalize_query(query):
    """Қидирув сўровини тозалайди ва узунлигини чеклайди."""
    if query is None:
        return ""
    query = query.strip()
    if len(query) > QUERY_MAX:
        return query[:QUERY_MAX]
    return query
