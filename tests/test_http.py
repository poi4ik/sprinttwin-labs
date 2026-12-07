import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sprinttwin.api import build


@pytest.fixture
def client(tmp_path):
    engine = create_engine("sqlite:///"+str(tmp_path/"test.sqlite"))
    with TestClient(build(engine)) as c:
        yield c
    engine.dispose()


def headers(role):
    return {"X-Role":role,"X-Actor":"ivan"}


def test_http_contract(client):
    assert client.get("/health").json()["status"] == "ok"
    base = "/projects"
    assert client.post(base,json={"name":" "},headers=headers("owner")).status_code == 422
    assert client.post(base,json={"name":"A"},headers=headers("developer")).status_code == 403
    created = client.post(base,json={"name":"A"},headers=headers("owner"))
    assert created.status_code == 201
    p = base+"/"+created.json()["id"]
    assert client.get(p,headers=headers("master")).status_code == 200
    assert client.get(p+"/tasks/missing",headers=headers("master")).status_code == 404
    assert "sprinttwin_http_requests_total" in client.get("/metrics").text


def test_http_sprint_flow(client):
    owner, master, dev = (headers(r) for r in ["owner","master","developer"])
    pid = client.post("/projects",json={"name":"API"},headers=owner).json()["id"]
    p = "/projects/"+pid
    t = client.post(p+"/tasks",json={"title":"Test","points":5},headers=owner).json()["id"]
    s = client.post(p+"/sprints",json={"goal":"G","start":"2025-01-01","end":"2025-01-15","team":3},headers=master).json()["id"]
    url = p+"/sprints/"+s
    assert client.put(url+"/tasks/"+t,headers=master).json()["plan"] == 5
    card = p+"/tasks/"+t
    assert client.patch(card+"/status",json={"status":"Done","version":2},headers=dev).status_code == 409
    assert client.patch(card+"/status",json={"status":"In Progress","version":2},headers=dev).status_code == 200
    assert len(client.get(card+"/history",headers=dev).json()) == 1
    assert client.post(url+"/forecast",headers=owner).json()["quality"] == "insufficient"
    assert client.delete(url+"/tasks/"+t,headers=master).json()["plan"] == 0
    assert client.get(p+"/tasks",headers=owner).json()[0]["sprint_id"] is None
    assert client.post(url+"/close",json={"closed":"2025-01-11"},headers=master).json()["actual"] == 0

