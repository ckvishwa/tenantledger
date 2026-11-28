from conftest import ADMIN_EMAIL, ADMIN_PASSWORD


def test_app_starts_and_shows_banner(client):
    assert client.get("/health").get_json() == {"status": "ok"}
    assert "DO NOT DEPLOY" in client.get("/").get_json()["notice"]


def test_login_returns_a_token_that_works(client):
    response = client.post("/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD})
    assert response.status_code == 200
    token = response.get_json()["token"]

    me = client.get("/users/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.get_json()["email"] == ADMIN_EMAIL


def test_invoice_crud(client, auth_headers):
    created = client.post("/invoices", json={"customer_name": "Globex", "amount": 12500}, headers=auth_headers)
    assert created.status_code == 201
    invoice = created.get_json()
    assert invoice["invoice_number"] == "INV-001"

    url = f"/invoices/{invoice['id']}"
    assert client.get(url, headers=auth_headers).get_json()["customer_name"] == "Globex"
    assert [i["id"] for i in client.get("/invoices", headers=auth_headers).get_json()] == [invoice["id"]]

    updated = client.patch(url, json={"status": "sent", "notes": "net 30"}, headers=auth_headers)
    assert updated.get_json()["status"] == "sent"

    assert client.delete(url, headers=auth_headers).status_code == 204
    assert client.get(url, headers=auth_headers).status_code == 404


def test_search_and_csv_export(client, auth_headers):
    client.post("/invoices", json={"customer_name": "Initech", "amount": 900}, headers=auth_headers)
    client.post("/invoices", json={"customer_name": "Umbrella", "amount": 400}, headers=auth_headers)

    found = client.get("/invoices/search?q=init", headers=auth_headers).get_json()
    assert [i["customer_name"] for i in found] == ["Initech"]

    csv_text = client.get("/invoices/export.csv", headers=auth_headers).get_data(as_text=True)
    assert csv_text.splitlines()[0].startswith("invoice_number,customer_name")
    assert len(csv_text.splitlines()) == 3
