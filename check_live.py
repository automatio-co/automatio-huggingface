"""Runs the Space on this computer and calls it like a visitor. Keys come from files and are never printed."""
import os, sys, pathlib, subprocess, time
os.chdir(pathlib.Path(__file__).parent / "space"); sys.path.insert(0, ".")
home = pathlib.Path.home() / ".config/automatio"
data, task = (home/"key-data").read_text().strip(), (home/"key-task").read_text().strip()
from gradio_client import Client
import app
app.demo.queue().launch(server_port=7871, prevent_thread_lock=True, quiet=True)
c = Client("http://127.0.0.1:7871", verbose=False)
rows = c.predict(data, "Tallinn old town", "", api_name="/search"); print("search", len(rows["data"]), rows["data"][0][:2])
t, text = c.predict(data, "https://example.com", api_name="/read_page"); print("read", t, len(text))
p = c.predict(data, "https://example.com", "mobile", False, api_name="/screenshot"); print("shot", os.path.getsize(p["path"] if isinstance(p, dict) else p))
for bad in ("", "aut_wrong"):
    try: c.predict(bad, "tea", "", api_name="/search"); print("NO ERROR")
    except Exception as e: print("refusal:", str(e)[:200])
state, answer = c.predict(task, "What is 17 times 3? Answer with the number only.", api_name="/run_task"); print("task", state.split(" Task id")[0], "|", answer)
from tool import AutomatioTaskTool
from smolagents import load_tool
AutomatioTaskTool().save("/tmp/b-smol-tool")
os.environ["AUTOMATIO_API_KEY"] = task
print("smolagents:", AutomatioTaskTool()("What is the capital of Estonia? One word."))
