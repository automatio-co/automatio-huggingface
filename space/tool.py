from smolagents import Tool


class AutomatioTaskTool(Tool):
    name = "automatio_run_task"
    description = (
        "Gives a task to a separate Automatio agent and returns its written answer. The agent searches the web, "
        "opens pages and reads them in its own context. Suited to work that takes many searches and pages. "
        "It can take several minutes and spends credits of the key's owner."
    )
    inputs = {
        "goal": {
            "type": "string",
            "description": "What the agent should do, with every fact it needs. It does not see this conversation.",
        }
    }
    output_type = "string"

    def __init__(self, api_key=None, max_wait=600, **kwargs):
        super().__init__(**kwargs)
        self.api_key = api_key
        self.max_wait = max_wait

    def _call(self, method, url, body=None):
        import os
        import time

        import requests

        key = (self.api_key or os.environ.get("AUTOMATIO_API_KEY") or "").strip()
        if not key:
            raise ValueError("Set AUTOMATIO_API_KEY. Create a key at https://automatio.ai/integrations?tab=api-keys")
        for attempt in range(3):
            try:
                # No redirects: the key goes to automatio.ai only.
                answer = requests.request(
                    method, url, json=body, headers={"Authorization": f"Bearer {key}"}, timeout=90, allow_redirects=False
                )
            except requests.RequestException as error:
                if attempt == 2:
                    raise RuntimeError(f"Could not reach Automatio: {type(error).__name__}")
                time.sleep(attempt + 1)
                continue
            try:
                data = answer.json()
            except ValueError:
                data = {}
            if answer.ok and data:
                return data
            if attempt < 2 and (answer.status_code == 429 or answer.status_code >= 500):
                time.sleep(2 * (attempt + 1))
                continue
            remedy = (data.get("remedy") or {}).get("action") or ""
            said = data.get("error") or "The call was refused."
            raise RuntimeError(f"Automatio ({answer.status_code}): {said} {remedy}".strip())

    def forward(self, goal: str) -> str:
        import time
        import uuid

        address = "https://automatio.ai/api/v1/agent"
        # One key for this call: a repeat after a network failure returns the same task.
        job = self._call("POST", address, {"goal": goal, "idempotencyKey": f"smolagents-{uuid.uuid4()}"})["jobId"]
        end = time.monotonic() + self.max_wait
        while True:
            task = self._call("GET", f"{address}/{job}")
            status = task.get("status")
            if status == "completed":
                return task.get("result") or "The task ended without a text."
            if status != "running":
                return f"The task has the status {status}. {task.get('result') or ''}".strip()
            if time.monotonic() > end:
                return f"The task is still running in Automatio. Its id is {job}."
            time.sleep(4)
