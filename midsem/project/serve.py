"""Starts the app. run.bat uses this instead of calling Streamlit directly.

It starts the window watcher first, so that closing the run window stops the server even when
no browser was ever opened. After that it hands over to Streamlit exactly as `streamlit run` would.
"""
import logging
import sys
from pathlib import Path

import window_watch



class _QuietResets(logging.Filter):
    """Windows prints a long traceback when a browser tab is closed abruptly. It is harmless, so it is dropped."""

    def filter(self, record: logging.LogRecord) -> bool:
        exc = record.exc_info[1] if record.exc_info else None
        return not isinstance(exc, (ConnectionResetError, ConnectionAbortedError))


class _NoStoreHome:
    """Sends Cache-Control: no-store with the home page, so a restarted app never shows an old page from the cache."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope.get("path") not in ("/", "/index.html"):
            await self.app(scope, receive, send)
            return

        async def send_no_store(message):
            if message["type"] == "http.response.start":
                headers = [(k, v) for k, v in message.get("headers", []) if k.lower() != b"cache-control"]
                headers.append((b"cache-control", b"no-store"))
                message = {**message, "headers": headers}
            await send(message)

        await self.app(scope, receive, send_no_store)


def _add_no_store_home() -> None:
    """Adds the middleware above to Streamlit's own stack. If Streamlit changes shape, the app still starts."""
    try:
        from starlette.middleware import Middleware
        from streamlit.web.server.starlette import starlette_app

        original = starlette_app.create_streamlit_middleware

        def with_no_store():
            return [*original(), Middleware(_NoStoreHome)]

        starlette_app.create_streamlit_middleware = with_no_store
    except Exception:
        logging.getLogger(__name__).warning("Could not set Cache-Control: no-store on the home page.")


APP = str(Path(__file__).resolve().with_name("app.py"))


def main() -> None:
    logging.getLogger("asyncio").addFilter(_QuietResets())
    _add_no_store_home()
    window_watch.start_if_enabled()      # once: this file runs once per server process
    from streamlit.web import cli

    sys.argv = ["streamlit", "run", APP, *sys.argv[1:]]
    cli.main(prog_name="streamlit")


if __name__ == "__main__":
    main()
