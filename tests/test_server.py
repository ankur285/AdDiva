"""API tests. Every paid call (Firecrawl, Claude, HeyGen) is mocked."""
import time

import pytest
from fastapi.testclient import TestClient

import server
from limits import LimitExceeded, UsageLimiter

BRAND = {"product_name": "Acme", "key_benefits": ["fast"], "brand_primary_color_hex": "#000000"}
SCRIPTS = {"scripts": [{"archetype": "A", "angle": "x", "hook": "h", "body": "b", "cta": "c", "full_script": "h b c"}]}


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "OUTPUTS_DIR", str(tmp_path))
    monkeypatch.setattr(server, "job_limiter", UsageLimiter(per_ip=1, per_day=10))
    monkeypatch.setattr(server, "scrape_site", lambda url: {"url": url, "markdown": "m" * 200})
    monkeypatch.setattr(server, "extract_brand_context", lambda md: BRAND)
    monkeypatch.setattr(server, "generate_scripts", lambda b: SCRIPTS)
    monkeypatch.setattr(server, "video_tripped", False)
    server.jobs.clear()
    return TestClient(server.app)


def wait_for(client, job_id, statuses, timeout=5):
    deadline = time.time() + timeout
    while time.time() < deadline:
        job = client.get(f"/api/jobs/{job_id}").json()
        if job["status"] in statuses:
            return job
        time.sleep(0.05)
    raise AssertionError(f"job never reached {statuses}, last: {job['status']}")


def test_happy_path_returns_brief_and_scripts(client):
    res = client.post("/api/jobs", json={"url": "acme.com"})
    assert res.status_code == 200
    assert res.json()["url"] == "https://acme.com"
    job = wait_for(client, res.json()["job_id"], {"ready_for_video", "error"})
    assert job["status"] == "ready_for_video"
    assert job["brand_context"]["product_name"] == "Acme"
    assert len(job["scripts"]) == 1
    assert "run_dir" not in job


def test_scrape_failure_blames_site_and_gives_run_back(client, monkeypatch):
    def boom(url):
        raise ValueError("blocked")

    monkeypatch.setattr(server, "scrape_site", boom)
    job_id = client.post("/api/jobs", json={"url": "https://acme.com"}).json()["job_id"]
    job = wait_for(client, job_id, {"error"})
    assert job["error"] == server.SITE_ERROR
    assert "blocked" not in job["error"]
    assert client.get("/api/config").json()["runs_remaining"] == 1


def test_ai_failure_blames_us_and_gives_run_back(client, monkeypatch):
    def out_of_credit(md):
        raise RuntimeError("credit balance is too low")

    monkeypatch.setattr(server, "extract_brand_context", out_of_credit)
    job_id = client.post("/api/jobs", json={"url": "acme.com"}).json()["job_id"]
    job = wait_for(client, job_id, {"error"})
    assert job["error"] == server.SERVICE_ERROR
    assert "credit" not in job["error"]
    # The visitor can try again straight away.
    assert client.post("/api/jobs", json={"url": "acme.com"}).status_code == 200


def test_successful_run_is_not_given_back(client):
    job_id = client.post("/api/jobs", json={"url": "acme.com"}).json()["job_id"]
    wait_for(client, job_id, {"ready_for_video"})
    assert client.get("/api/config").json()["runs_remaining"] == 0


def test_video_failure_gives_video_run_back(client, monkeypatch):
    monkeypatch.setattr(server, "VIDEO_ENABLED", True)
    monkeypatch.setattr(server, "video_limiter", UsageLimiter(per_ip=1, per_day=3))
    monkeypatch.setattr(server, "select_avatar", lambda b: {"avatar_id": "a", "voice_id": "v"})

    def heygen_down(*args, **kwargs):
        raise RuntimeError("HeyGen 500")

    monkeypatch.setattr(server, "generate_video", heygen_down)
    job_id = client.post("/api/jobs", json={"url": "acme.com"}).json()["job_id"]
    wait_for(client, job_id, {"ready_for_video"})
    assert client.post(f"/api/jobs/{job_id}/video", json={"script_index": 0}).status_code == 200
    job = wait_for(client, job_id, {"error"})
    assert job["error"] == server.VIDEO_ERROR
    assert server.video_limiter.remaining("testclient") == 1
    # A one-off render failure doesn't switch video off for everyone.
    assert client.get("/api/config").json()["video_enabled"] is True


def test_heygen_account_problem_turns_video_off_with_mvp_message(client, monkeypatch):
    monkeypatch.setattr(server, "VIDEO_ENABLED", True)
    monkeypatch.setattr(server, "video_limiter", UsageLimiter(per_ip=5, per_day=5))
    monkeypatch.setattr(server, "select_avatar", lambda b: {"avatar_id": "a", "voice_id": "v"})

    def no_credit(*args, **kwargs):
        raise server.VideoUnavailableError("MOVIO_PAYMENT_INSUFFICIENT_CREDIT")

    monkeypatch.setattr(server, "generate_video", no_credit)
    job_id = client.post("/api/jobs", json={"url": "acme.com"}).json()["job_id"]
    wait_for(client, job_id, {"ready_for_video"})
    assert client.post(f"/api/jobs/{job_id}/video", json={"script_index": 0}).status_code == 200
    job = wait_for(client, job_id, {"error"})

    assert job["error"] == server.VIDEO_PAUSED_MESSAGE
    assert "MVP" in job["error"]
    assert job["scripts"]  # scripts survive, so the page can keep showing them
    assert server.video_limiter.remaining("testclient") == 5
    config = client.get("/api/config").json()
    assert config["video_enabled"] is False
    assert config["video_paused_message"] == server.VIDEO_PAUSED_MESSAGE
    # Nobody else gets to hit HeyGen until a restart.
    res = client.post(f"/api/jobs/{job_id}/video", json={"script_index": 0})
    assert res.status_code == 503


def test_second_run_from_same_visitor_is_capped(client):
    assert client.post("/api/jobs", json={"url": "acme.com"}).status_code == 200
    res = client.post("/api/jobs", json={"url": "acme.com"})
    assert res.status_code == 429
    assert "live run" in res.json()["detail"]


def test_forwarded_ip_is_used_for_caps(client):
    assert client.post("/api/jobs", json={"url": "acme.com"}, headers={"x-forwarded-for": "1.1.1.1"}).status_code == 200
    assert client.post("/api/jobs", json={"url": "acme.com"}, headers={"x-forwarded-for": "2.2.2.2, 10.0.0.1"}).status_code == 200


@pytest.mark.parametrize("bad", ["", "not a url", "http://localhost:8000", "http://127.0.0.1", "ftp://acme.com"])
def test_bad_urls_rejected_without_using_a_run(client, bad):
    res = client.post("/api/jobs", json={"url": bad})
    assert res.status_code == 422
    assert client.get("/api/config").json()["runs_remaining"] == 1


def test_video_is_refused_when_disabled(client, monkeypatch):
    monkeypatch.setattr(server, "VIDEO_ENABLED", False)
    job_id = client.post("/api/jobs", json={"url": "acme.com"}).json()["job_id"]
    wait_for(client, job_id, {"ready_for_video"})
    res = client.post(f"/api/jobs/{job_id}/video", json={"script_index": 0})
    assert res.status_code == 503
    assert client.get("/api/config").json()["video_enabled"] is False


def test_unknown_job_is_404(client):
    assert client.get("/api/jobs/nope").status_code == 404


def test_daily_cap_and_rollover():
    day = {"v": "2026-12-08"}
    limiter = UsageLimiter(per_ip=5, per_day=2, today=lambda: day["v"])
    limiter.consume("a")
    limiter.consume("b")
    with pytest.raises(LimitExceeded, match="today's limit"):
        limiter.consume("c")
    day["v"] = "2026-12-09"
    limiter.consume("c")
    assert limiter.remaining("c") == 1


def test_refund_gives_back_one_use_and_never_goes_negative():
    limiter = UsageLimiter(per_ip=1, per_day=2, today=lambda: "2026-12-10")
    limiter.consume("a")
    limiter.refund("a")
    assert limiter.remaining("a") == 1
    limiter.refund("a")  # nothing to give back
    limiter.refund("b")
    assert limiter.remaining("a") == 1
    limiter.consume("a")
    limiter.consume("b")
    with pytest.raises(LimitExceeded):
        limiter.consume("c")
