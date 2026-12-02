
def test_initial_inventory(client):
    response = client.get("/inventory")
    assert response.status_code == 200
    assert response.json()["available_units"] == 5


def test_create_reservation(client):
    response = client.post(
        "/reservations",
        json={"quantity": 2}
    )

    assert response.status_code == 200
    assert response.json()["available_units"] == 3


def test_cancel_reservation(client):
    reservation = client.post(
        "/reservations",
        json={"quantity": 2}
    ).json()

    reservation_id = reservation["reservation_id"]

    response = client.delete(
        f"/reservations/{reservation_id}"
    )

    assert response.status_code == 200
    assert response.json()["available_units"] == 5


def test_zero_quantity_rejected(client):
    response = client.post(
        "/reservations",
        json={"quantity": 0}
    )

    assert response.status_code == 422
    assert client.get("/inventory").json()["available_units"] == 5


def test_over_capacity_rejected(client):
    response = client.post(
        "/reservations",
        json={"quantity": 6}
    )

    assert response.status_code == 400
    assert client.get("/inventory").json()["available_units"] == 5
