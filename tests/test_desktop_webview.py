from __future__ import annotations

import importlib.util
from types import SimpleNamespace

import pytest

from desktop.webview import (
    LocalNavigationPolicy,
    WINDOW_TITLE,
    run_webview,
)


def test_pywebview_dependency_is_available() -> None:
    assert importlib.util.find_spec("webview") is not None


class FakeEvent:
    def __init__(self) -> None:
        self.handlers = []

    def __iadd__(self, handler):
        self.handlers.append(handler)
        return self


class FakeWindow:
    def __init__(self) -> None:
        self.events = SimpleNamespace(
            loaded=FakeEvent(),
            navigation=FakeEvent(),
        )
        self.scripts: list[str] = []

    def evaluate_js(self, script: str) -> None:
        self.scripts.append(script)


class FakeWebView:
    def __init__(self) -> None:
        self.settings: dict[str, bool] = {}
        self.window = FakeWindow()
        self.window_arguments = None
        self.start_arguments = None

    def create_window(self, title: str, **kwargs):
        self.window_arguments = (title, kwargs)
        return self.window

    def start(self, **kwargs) -> None:
        self.start_arguments = kwargs
        for handler in self.window.events.loaded.handlers:
            handler()


def test_webview_module_and_window_start_parameters() -> None:
    fake = FakeWebView()

    run_webview("http://127.0.0.1:43127", webview_module=fake)

    title, arguments = fake.window_arguments
    assert title == WINDOW_TITLE
    assert arguments["url"] == "http://127.0.0.1:43127"
    assert arguments["width"] == 1280
    assert arguments["height"] == 800
    assert fake.start_arguments == {
        "gui": "edgechromium",
        "debug": False,
        "private_mode": True,
    }
    assert fake.settings["ALLOW_DOWNLOADS"] is False
    assert fake.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] is False
    assert "window.open = () => null" in fake.window.scripts[0]


def test_navigation_is_limited_to_current_loopback_port() -> None:
    fake = FakeWebView()
    run_webview("http://127.0.0.1:43127", webview_module=fake)
    guard = fake.window.events.navigation.handlers[0]

    assert guard("http://127.0.0.1:43127/practice") is True
    assert guard("http://127.0.0.1:43128/practice") is False
    assert guard("https://127.0.0.1:43127/practice") is False
    assert guard("https://example.com") is False


@pytest.mark.parametrize(
    "url",
    (
        "http://localhost:43127",
        "https://127.0.0.1:43127",
        "http://127.0.0.1",
    ),
)
def test_initial_url_must_be_current_loopback_endpoint(url: str) -> None:
    with pytest.raises(ValueError):
        LocalNavigationPolicy.from_url(url)
