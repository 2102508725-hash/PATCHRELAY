
def test_duplicate_cancellation_does_not_restore_twice(client):
    reservation = client.post(
        "/reservations",
        json={"quantity": 2}
    ).json()

    reservation_id = reservation["reservation_id"]

    first_cancel = client.delete(
        f"/reservations/{reservation_id}"
    )

    assert first_cancel.status_code == 200
    assert first_cancel.json()["available_units"] == 5

    second_cancel = client.delete(
        f"/reservations/{reservation_id}"
    )

    assert second_cancel.status_code == 409
    assert client.get("/inventory").json()["available_units"] == 5


def test_two_different_cancellations(client):
    first = client.post(
        "/reservations",
        json={"quantity": 2}
    ).json()

    second = client.post(
        "/reservations",
        json={"quantity": 1}
    ).json()

    client.delete(f"/reservations/{first['reservation_id']}")
    client.delete(f"/reservations/{second['reservation_id']}")

    assert client.get("/inventory").json()["available_units"] == 5
