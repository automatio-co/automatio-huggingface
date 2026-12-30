# Automatio on Hugging Face

Source of the Space [automatio/agent](https://huggingface.co/spaces/automatio/agent): a Gradio page where a visitor uses their own Automatio API key to run a task, search the web, read a page or take a screenshot. `space/tool.py` is the same task as a [smolagents](https://github.com/huggingface/smolagents) tool.

```bash
pip install gradio -r space/requirements.txt
cd space && python app.py
```

`check_live.py` and `check_tool.py` call the live API and need keys; they spend credits.

[automatio.ai](https://automatio.ai) · [API](https://automatio.ai/api-docs) · MIT
