"""A small client for the Automatio API, on the standard library alone."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
import uuid
from typing import Any, Callable
from urllib.parse import quote

BASE_URL = "https://automatio.ai/api/v1"
KEYS_URL = "https://automatio.ai/integrations?tab=api-keys"
MAX_TRIES = 3
ENDED = ("completed", "failed", "cancelled")


class AutomatioError(Exception):
    """A refused or failed call. The text says what to do about it."""


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args: Any, **kwargs: Any) -> None:
        # The key goes to automatio.ai and nowhere else.
        return None


_opener = urllib.request.build_opener(_NoRedirect)


def _object(raw: bytes) -> dict[str, Any]:
    try:
        body = json.loads(raw)
    except ValueError:
        return {}
    return body if isinstance(body, dict) else {}


def _refusal(status: int, body: dict[str, Any]) -> AutomatioError:
    said = body.get("error")
    remedy = body.get("remedy")
    remedy = remedy if isinstance(remedy, dict) else {}
    parts = [said if isinstance(said, str) else "The call was refused."]
    parts += [remedy[k] for k in ("action", "url") if isinstance(remedy.get(k), str)]
    return AutomatioError(f"Automatio ({status}): " + " ".join(parts))


class Automatio:
    """The calls of one API key."""

    def __init__(self, api_key: str, source: str = "python", timeout: float = 90.0) -> None:
        api_key = (api_key or "").strip()
        if not api_key:
            raise AutomatioError(f"An Automatio API key is missing. Create one at {KEYS_URL}.")
        if not (api_key.isascii() and api_key.isprintable()):
            raise AutomatioError(f"The API key holds a character no key has. Copy it again from {KEYS_URL}.")
        self._key = api_key
        self._source = source
        self._timeout = timeout

    def _call(self, method: str, path: str, body: dict[str, Any] | None = None, repeatable: bool = True) -> dict[str, Any]:
        attempt = 1
        while True:
            request = urllib.request.Request(
                BASE_URL + path,
                method=method,
                data=None if body is None else json.dumps(body).encode(),
                headers={
                    "Authorization": f"Bearer {self._key}",
                    "Accept": "application/json",
                    "Content-Type": "application/json",
                    "User-Agent": f"automatio-{self._source}/1.0",
                },
            )
            wait = float(attempt)
            try:
                with _opener.open(request, timeout=self._timeout) as response:
                    answer = _object(response.read())
                if not answer:
                    raise AutomatioError("Automatio returned an answer in an unexpected shape.")
                return answer
            except urllib.error.HTTPError as error:
                failure = _refusal(error.code, _object(error.read()))
                # A paid call is repeated only when it was refused before it ran.
                again = error.code == 429 or (error.code >= 500 and repeatable)
                if error.code == 429:
                    try:
                        wait = min(max(float(error.headers.get("retry-after", "")), 0.0), 60.0)
                    except ValueError:
                        pass
            except OSError as error:
                failure = AutomatioError(f"Could not reach Automatio: {type(error).__name__}")
                again = repeatable
            if not again or attempt >= MAX_TRIES:
                raise failure
            time.sleep(wait)
            attempt += 1

    def _tool(self, name: str, params: dict[str, Any]) -> dict[str, Any]:
        answer = self._call("POST", f"/tools/{name}", params, repeatable=False)
        data = answer.get("data")
        if answer.get("success") is False or not isinstance(data, dict):
            said = answer.get("error")
            raise AutomatioError(said if isinstance(said, str) else "Automatio returned an answer without data.")
        return data

    def me(self) -> dict[str, Any]:
        """What the key may do. Free."""
        return self._call("GET", "/me")

    def search(self, query: str, country: str = "", language: str = "") -> list[dict[str, Any]]:
        params = {"query": query, "country": country.lower(), "language": language.lower()}
        results = self._tool("web_search", {k: v for k, v in params.items() if v}).get("results")
        return [r for r in results if isinstance(r, dict)] if isinstance(results, list) else []

    def read_page(self, url: str) -> dict[str, Any]:
        return self._tool("web_read_url", {"url": url})

    def screenshot(self, url: str, device: str = "desktop", full_page: bool = False) -> dict[str, Any]:
        return self._tool("web_screenshot", {"url": url, "device": device, "fullPage": full_page})

    def start_task(self, goal: str, conversation_id: str = "") -> str:
        """Start a task and return its id. A repeat after a network failure returns the same task."""
        body = {"goal": goal, "idempotencyKey": f"{self._source}-{uuid.uuid4()}"}
        if conversation_id:
            body["conversationId"] = conversation_id
        job = self._call("POST", "/agent", body).get("jobId")
        if not isinstance(job, str) or not job:
            raise AutomatioError("Automatio returned an answer without a task id.")
        return job

    def get_task(self, job_id: str) -> dict[str, Any]:
        return self._call("GET", f"/agent/{quote(job_id, safe='')}")

    def wait_for_task(
        self,
        job_id: str,
        max_wait: float = 600.0,
        interval: float = 4.0,
        each: Callable[[dict[str, Any]], None] | None = None,
    ) -> dict[str, Any]:
        """Look at a task until it ends, asks something, or ``max_wait`` seconds are over.

        ``each`` gets the task after every look, and may raise to stop waiting.
        """
        end = time.monotonic() + max_wait
        while True:
            task = self.get_task(job_id)
            if each:
                each(task)
            if task.get("status") != "running" or time.monotonic() + interval > end:
                return task
            time.sleep(interval)


def task_text(task: dict[str, Any], job_id: str) -> str:
    """The answer of a task, or a sentence that says why there is none."""
    status = task.get("status")
    result = task.get("result")
    if status == "completed":
        if isinstance(result, str) and result:
            return result
        if task.get("resultWithheld"):
            return f"The answer of task {job_id} is shown only in Automatio, because the task used Google data of the key's owner."
        return "The task ended without a text."
    if status == "awaiting_input":
        return f"The task waits for an answer from you. Open the conversation in Automatio to give it. Task id: {job_id}."
    if status == "running":
        return f"The task is still running. Its id is {job_id}."
    detail = f" {result}" if isinstance(result, str) and result else ""
    return f"The task {status}.{detail}"
