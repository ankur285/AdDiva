"""How HeyGen failures are classified. HTTP is mocked; nothing is rendered."""
import pytest

from pipeline import video_generator as vg


class FakeResponse:
    def __init__(self, status, body):
        self.status_code = status
        self.ok = status < 400
        self._body = body
        self.text = str(body)

    def json(self):
        return self._body

    def raise_for_status(self):
        if not self.ok:
            raise RuntimeError(f"HTTP {self.status_code}")


@pytest.fixture(autouse=True)
def fake_key(monkeypatch):
    monkeypatch.setenv("HEYGEN_API_KEY", "test-key")


def render_with(monkeypatch, post, status=None):
    monkeypatch.setattr(vg.requests, "post", lambda *a, **k: post)
    if status is not None:
        monkeypatch.setattr(vg.requests, "get", lambda *a, **k: status)
    return vg.generate_video("hi", "avatar", "voice", poll_interval=0)


@pytest.mark.parametrize("status", [401, 402, 403])
def test_rejected_start_is_an_account_problem(monkeypatch, status):
    with pytest.raises(vg.VideoUnavailableError):
        render_with(monkeypatch, FakeResponse(status, {"error": "nope"}))


def test_insufficient_credit_during_render_is_an_account_problem(monkeypatch):
    started = FakeResponse(200, {"data": {"video_id": "v1"}})
    failed = FakeResponse(200, {"data": {"status": "failed", "failure_code": "MOVIO_PAYMENT_INSUFFICIENT_CREDIT",
                                         "failure_message": "Insufficient credit."}})
    with pytest.raises(vg.VideoUnavailableError, match="INSUFFICIENT_CREDIT"):
        render_with(monkeypatch, started, failed)


def test_other_render_failure_is_not_an_account_problem(monkeypatch):
    started = FakeResponse(200, {"data": {"video_id": "v1"}})
    failed = FakeResponse(200, {"data": {"status": "failed", "failure_code": "AVATAR_NOT_FOUND",
                                         "failure_message": "Bad avatar."}})
    with pytest.raises(RuntimeError, match="AVATAR_NOT_FOUND") as err:
        render_with(monkeypatch, started, failed)
    assert not isinstance(err.value, vg.VideoUnavailableError)


def test_completed_render_returns_url(monkeypatch):
    started = FakeResponse(200, {"data": {"video_id": "v1"}})
    done = FakeResponse(200, {"data": {"status": "completed", "video_url": "https://x/v.mp4"}})
    assert render_with(monkeypatch, started, done) == "https://x/v.mp4"


def test_vertical_video_fills_the_frame(monkeypatch):
    sent = {}

    def fake_post(url, json=None, headers=None):
        sent.update(json)
        return FakeResponse(200, {"data": {"video_id": "v1"}})

    monkeypatch.setattr(vg.requests, "post", fake_post)
    monkeypatch.setattr(vg.requests, "get", lambda *a, **k: FakeResponse(200, {"data": {"status": "completed", "video_url": "u"}}))
    vg.generate_video("hi", "avatar", "voice", poll_interval=0)
    assert sent["aspect_ratio"] == "9:16"
    assert sent["fit"] == "cover"
