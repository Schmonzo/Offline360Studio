"""Authenticated test client using the same session exchange as the browser."""


def authorized_client(application):
    client = application.test_client()
    response = client.get("/api/session")
    assert response.status_code == 200
    client.environ_base["HTTP_X_OFFLINE360_TOKEN"] = response.get_json()["token"]
    return client
