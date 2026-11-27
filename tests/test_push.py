import importlib.util
import os
import sys
import time as real_time
import types
import unittest
import urllib.error
from email.message import Message
from typing import Any
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


class FakeClock:
    def __init__(self, now=1000.0):
        self.now = now
        self.sleeps = []

    def time(self):
        return self.now

    def sleep(self, seconds):
        self.sleeps.append(seconds)


class FakeResponse:
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def read(self):
        return b"{}"


def load_addon() -> tuple[Any, Any]:
    aqt = types.ModuleType("aqt")
    hooks = types.ModuleType("aqt.gui_hooks")
    for name in (
        "state_did_change",
        "reviewer_did_answer_card",
        "profile_did_open",
        "profile_will_close",
        "sync_did_finish",
        "main_window_did_init",
    ):
        setattr(hooks, name, [])
    setattr(aqt, "gui_hooks", hooks)
    manager = types.SimpleNamespace(
        configs={}, getConfig=lambda name: manager.configs.get(name, {})
    )
    setattr(aqt, "mw", types.SimpleNamespace(col=None, addonManager=manager))
    sys.modules["aqt"] = aqt
    sys.modules["aqt.gui_hooks"] = hooks

    spec = importlib.util.spec_from_file_location(
        "anki_addon_under_test", os.path.join(ROOT, "__init__.py")
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    with mock.patch("atexit.register"):
        spec.loader.exec_module(module)
    return module, manager


class PushTests(unittest.TestCase):
    def setUp(self):
        self.addon, self.manager = load_addon()
        self.clock = FakeClock()
        self.addon.time = self.clock
        self.manager.configs[self.addon.__name__] = {
            "apiUrl": "http://example.invalid/api/anki",
            "token": "test-token",
            "minSecondsBetweenPushes": 30,
        }
        self.addon._collect = lambda status="online": {
            "v": 1,
            "presence": {"status": status},
            "today": 0,
        }
        self.addon._last_push = 0.0
        self.addon._pushing = False

    def tearDown(self):
        sys.modules.pop("aqt", None)
        sys.modules.pop("aqt.gui_hooks", None)
        sys.modules.pop("anki_addon_under_test", None)

    def _wait_for(self, predicate, timeout=1.0):
        deadline = real_time.monotonic() + timeout
        while real_time.monotonic() < deadline:
            if predicate():
                return
            real_time.sleep(0.005)
        self.fail("condition not met before timeout")

    def test_non_forced_push_honors_configured_min_interval(self):
        posts = []

        def fake_post(url, token, payload):
            posts.append(self.clock.now)

        self.addon._post = fake_post

        self.addon.push(force=False)
        self._wait_for(lambda: len(posts) == 1 and not self.addon._pushing)

        self.clock.now += 10
        self.addon.push(force=False)
        self.assertEqual(len(posts), 1)

        self.clock.now += 25
        self.addon.push(force=False)
        self._wait_for(lambda: len(posts) == 2)

    def test_post_retries_transient_network_failure_then_succeeds(self):
        calls = []

        def flaky(request, timeout=None):
            calls.append(request)
            if len(calls) < 3:
                raise urllib.error.URLError("connection refused")
            return FakeResponse()

        with mock.patch.object(self.addon.urllib.request, "urlopen", side_effect=flaky):
            self.addon._post("http://example.invalid/api/anki", "tok", {"v": 1})

        self.assertEqual(len(calls), 3)
        self.assertEqual(self.clock.sleeps, [1, 2])


    def test_post_does_not_retry_unauthorized_response(self):
        calls = []

        def deny(request, timeout=None):
            calls.append(request)
            headers = Message()
            headers["Content-Type"] = "text/plain"
            raise urllib.error.HTTPError(
                "http://example.invalid/api/anki", 401, "unauthorized", headers, None
            )

        with mock.patch.object(self.addon.urllib.request, "urlopen", side_effect=deny):
            with self.assertRaises(urllib.error.HTTPError) as caught:
                self.addon._post("http://example.invalid/api/anki", "tok", {"v": 1})
            caught.exception.close()

        self.assertEqual(len(calls), 1)
        self.assertEqual(self.clock.sleeps, [])

    def test_invalid_min_interval_falls_back_to_default(self):
        self.manager.configs[self.addon.__name__]["minSecondsBetweenPushes"] = "oops"
        posts = []
        self.addon._post = lambda url, token, payload: posts.append(self.clock.now)

        self.addon.push(force=False)
        self._wait_for(lambda: len(posts) == 1 and not self.addon._pushing)

        self.clock.now += 10
        self.addon.push(force=False)
        self.assertEqual(len(posts), 1)

        self.clock.now += 10
        self.addon.push(force=False)
        self._wait_for(lambda: len(posts) == 2)

    def test_forced_push_ignores_throttle(self):
        posts = []
        self.addon._post = lambda url, token, payload: posts.append(self.clock.now)

        self.addon.push(force=True)
        self._wait_for(lambda: len(posts) == 1 and not self.addon._pushing)
        self.addon.push(force=True)
        self._wait_for(lambda: len(posts) == 2)


if __name__ == "__main__":
    unittest.main()
