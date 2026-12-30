# Automatio on Hugging Face

Source of the Space [automatio/agent](https://huggingface.co/spaces/automatio/agent): one static page where a visitor uses their own Automatio API key to run a task, search the web, read a page or take a screenshot. The browser calls the Automatio API itself. `space/tool.py` is the same task as a [smolagents](https://github.com/huggingface/smolagents) tool.

```bash
python -m http.server -d space 8000
```

`check_tool.py` runs the tool against the live API; it needs a key and spends credits.

[automatio.ai](https://automatio.ai) · [API](https://automatio.ai/api-docs) · MIT
