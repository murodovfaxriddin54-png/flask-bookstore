import pytest
from book_validation import normalize_query, validate_book, validate_password


def test_validate_password_rules():
    assert validate_password("1234567") is not None
    assert validate_password("abcdefgh") is not None
    assert validate_password("12345678") is not None
    assert validate_password("Parol123") is None


def test_validate_book_rules():
    assert validate_book("Kitob", "Muallif", "10000", "5") == []
    assert len(validate_book("", "", "-5", "-1")) >= 3


def test_normalize_query():
    assert normalize_query(None) == ""
    assert normalize_query("  Navoiy  ") == "Navoiy"
    assert len(normalize_query("a" * 200)) == 100


def test_index_and_catalog(client):
    res = client.get("/")
    assert res.status_code == 200
    assert "Ўткан кунлар".encode("utf-8") in res.data

    res = client.get("/catalog?q=Navoiy")
    assert res.status_code == 200
    res = client.get("/catalog?q=Navoiy")
    assert res.status_code == 200
    assert "Хамса".encode("utf-8") in res.data


def test_register_login_and_cart(client):
    res = client.post(
        "/register",
        data={
            "full_name": "Ali Valiyev",
            "email": "ali@example.com",
            "phone": "+998901234567",
            "password": "Password1",
        },
        follow_redirects=True,
    )
    assert res.status_code == 200

    res = client.post(
        "/login",
        data={"email": "ali@example.com", "password": "Password1"},
        follow_redirects=True,
    )
    assert res.status_code == 200

    res = client.post("/cart/add/1", follow_redirects=True)
    assert res.status_code == 200
    assert "Ўткан кунлар".encode("utf-8") in res.data


def test_admin_requires_admin_role(client):
    client.post(
        "/register",
        data={
            "full_name": "Oddiy User",
            "email": "user@example.com",
            "phone": "+998901112233",
            "password": "Password1",
        },
    )
    client.post("/login", data={"email": "user@example.com", "password": "Password1"})
    res = client.get("/admin/")
    assert res.status_code == 403