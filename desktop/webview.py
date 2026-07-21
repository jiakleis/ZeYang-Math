from __future__ import annotations

from dataclasses import dataclass
from types import ModuleType
from urllib.parse import urlsplit


WINDOW_TITLE = "泽洋初中数学学习系统"


class WebViewUnavailableError(RuntimeError):
    pass


@dataclass(frozen=True, slots=True)
class LocalNavigationPolicy:
    host: str
    port: int

    @classmethod
    def from_url(cls, url: str) -> "LocalNavigationPolicy":
        parsed = urlsplit(url)
        if parsed.scheme != "http" or parsed.hostname != "127.0.0.1":
            raise ValueError("Desktop URL must use the local loopback address")
        if parsed.port is None:
            raise ValueError("Desktop URL must include the backend port")
        return cls(host=parsed.hostname, port=parsed.port)

    @property
    def origin(self) -> str:
        return f"http://{self.host}:{self.port}"

    def allows(self, url: str) -> bool:
        parsed = urlsplit(url)
        try:
            port = parsed.port
        except ValueError:
            return False
        return (
            parsed.scheme == "http"
            and parsed.hostname == self.host
            and port == self.port
        )


def _browser_lockdown_script(origin: str) -> str:
    return f"""
(() => {{
  const allowedOrigin = {origin!r};
  window.open = () => null;
  document.addEventListener('click', (event) => {{
    const anchor = event.target.closest && event.target.closest('a[href]');
    if (!anchor) return;
    let target;
    try {{ target = new URL(anchor.href, window.location.href); }} catch (_) {{
      event.preventDefault();
      return;
    }}
    if (target.origin !== allowedOrigin || anchor.target === '_blank') {{
      event.preventDefault();
    }}
  }}, true);
}})();
"""


def _load_pywebview() -> ModuleType:
    try:
        import webview
    except ImportError as error:
        raise WebViewUnavailableError("桌面窗口组件未安装") from error
    return webview


def run_webview(url: str, *, webview_module: ModuleType | None = None) -> None:
    """Open a blocking local-only desktop window and return after it closes."""
    policy = LocalNavigationPolicy.from_url(url)
    webview = webview_module or _load_pywebview()
    settings = getattr(webview, "settings", None)
    if isinstance(settings, dict):
        settings["ALLOW_DOWNLOADS"] = False
        settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] = False

    window = webview.create_window(
        WINDOW_TITLE,
        url=policy.origin,
        width=1280,
        height=800,
        min_size=(960, 640),
        confirm_close=False,
    )

    def reject_external_navigation(target_url: str) -> bool:
        return policy.allows(target_url)

    navigation_event = getattr(window.events, "navigation", None)
    if navigation_event is not None:
        navigation_event += reject_external_navigation

    def install_browser_lockdown() -> None:
        window.evaluate_js(_browser_lockdown_script(policy.origin))

    window.events.loaded += install_browser_lockdown
    webview.start(gui="edgechromium", debug=False, private_mode=True)
