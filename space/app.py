"""Automatio on Hugging Face Spaces. The visitor uses their own API key."""

import time

import gradio as gr

from automatio_client import KEYS_URL, Automatio, AutomatioError, task_text

MAX_WAIT = 15 * 60


def client(key):
    try:
        return Automatio(key, source="huggingface")
    except AutomatioError as error:
        raise gr.Error(str(error), print_exception=False) from None


def filled(text, name):
    if not (text or "").strip():
        raise gr.Error(f"Fill in: {name}.", print_exception=False)
    return text.strip()


def refused(error):
    return gr.Error(str(error), print_exception=False)


def run_task(key, goal):
    """Give a task to an Automatio agent and wait for its answer."""
    automatio = client(key)
    goal = filled(goal, "the task")
    try:
        job = automatio.start_task(goal)
        started = time.monotonic()
        while True:
            task = automatio.get_task(job)
            seconds = int(time.monotonic() - started)
            spent = task.get("creditsSpent") or 0
            if task.get("status") != "running":
                yield f"{task['status']} after {seconds} s, {spent} credits. Task id: {job}", task_text(task, job)
                return
            if seconds > MAX_WAIT:
                yield f"Still running after {seconds} s. The task goes on in Automatio. Task id: {job}", ""
                return
            yield f"Working, {seconds} s, {spent} credits so far. Task id: {job}", ""
            time.sleep(4)
    except AutomatioError as error:
        raise refused(error) from None


def search(key, query, country):
    """Search the web."""
    try:
        found = client(key).search(filled(query, "the search"), (country or "").strip())
    except AutomatioError as error:
        raise refused(error) from None
    return [[r.get("title") or "", r.get("url") or "", r.get("description") or ""] for r in found]


def read_page(key, url):
    """Read a web page as Markdown."""
    try:
        page = client(key).read_page(filled(url, "the address"))
    except AutomatioError as error:
        raise refused(error) from None
    return page.get("title") or "", page.get("content") or ""


def screenshot(key, url, device, full_page):
    """Take a screenshot of a web page."""
    try:
        return client(key).screenshot(filled(url, "the address"), device, full_page).get("screenshotUrl")
    except AutomatioError as error:
        raise refused(error) from None


with gr.Blocks(title="Automatio Agent", analytics_enabled=False) as demo:
    gr.Markdown(
        "# Automatio Agent\n"
        "Give an AI agent a task in plain words and read its answer here. "
        f"You need your own [Automatio API key]({KEYS_URL}); an account is free to start, with 1,000 credits and no card. "
        "For tasks, allow agent runs for the key."
    )
    key = gr.Textbox(
        label="Automatio API key",
        type="password",
        placeholder="aut_...",
        info="Used for your calls only. This Space does not store it.",
    )
    with gr.Tab("Run a task"):
        goal = gr.Textbox(
            label="Task",
            lines=4,
            placeholder="Find three quiet cafes in Tallinn with power sockets. For each, give the address, the opening hours and the page you read it on.",
        )
        go = gr.Button("Run", variant="primary")
        state = gr.Textbox(label="State", interactive=False)
        gr.Markdown("Answer")
        answer = gr.Markdown(container=True, min_height=120)
        go.click(run_task, [key, goal], [state, answer], concurrency_limit=20)
    with gr.Tab("Search the web"):
        query = gr.Textbox(label="Search")
        country = gr.Textbox(label="Country (two letters, may stay empty)", max_length=2)
        find = gr.Button("Search", variant="primary")
        results = gr.Dataframe(headers=["Title", "Address", "Text"], wrap=True, interactive=False)
        find.click(search, [key, query, country], results, concurrency_limit=20)
    with gr.Tab("Read a page"):
        page_url = gr.Textbox(label="Address", placeholder="https://example.com")
        read = gr.Button("Read", variant="primary")
        title = gr.Textbox(label="Title", interactive=False)
        content = gr.Textbox(label="Text (Markdown)", lines=16, interactive=False)
        read.click(read_page, [key, page_url], [title, content], concurrency_limit=20)
    with gr.Tab("Take a screenshot"):
        shot_url = gr.Textbox(label="Address", placeholder="https://example.com")
        device = gr.Radio(["desktop", "tablet", "mobile"], value="desktop", label="Device")
        full = gr.Checkbox(label="The whole page")
        shoot = gr.Button("Take it", variant="primary")
        picture = gr.Image(label="Screenshot", interactive=False)
        shoot.click(screenshot, [key, shot_url, device, full], picture, concurrency_limit=20)
    gr.Markdown(
        "Calls spend credits of your account. A search or a page costs 1 credit, a screenshot 2; a task costs what the agent uses. "
        "[Website](https://automatio.ai) · [Prices](https://automatio.ai/pricing) · [API](https://automatio.ai/api-docs) · [Privacy](https://automatio.ai/privacy)"
    )

if __name__ == "__main__":
    demo.queue(max_size=100).launch()
