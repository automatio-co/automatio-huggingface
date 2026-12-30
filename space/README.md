---
title: Automatio Agent
emoji: 🔎
colorFrom: gray
colorTo: blue
sdk: gradio
sdk_version: 6.34.0
app_file: app.py
pinned: true
license: mit
short_description: Give an AI agent a task, or search and read the web
tags:
  - agent
  - tool
  - smolagents
---

# Automatio Agent

Give an [Automatio](https://automatio.ai) agent a task in plain words and read its answer here. Three smaller tools search the web, read a page and take a screenshot.

You need your own API key. An account is free to start, with 1,000 credits and no card: make a key at [automatio.ai/integrations](https://automatio.ai/integrations?tab=api-keys). For tasks, allow agent runs for the key.

**Your key:** it is sent to this Space for each call and from here to automatio.ai. The code does not store it or write it to a log. You can read the code in the Files tab, or duplicate the Space and use your own copy.

## As a tool in smolagents

```python
from smolagents import CodeAgent, InferenceClientModel, load_tool

# Reads the environment variable AUTOMATIO_API_KEY. Read tool.py before you trust it.
automatio = load_tool("automatio/agent", trust_remote_code=True)

agent = CodeAgent(tools=[automatio], model=InferenceClientModel())
agent.run("Which three heat pump makers led the German market in 2025? Name your sources.")
```

The tool runs on your computer and calls automatio.ai directly, not through this Space.

[Website](https://automatio.ai) · [API](https://automatio.ai/api-docs) · [Integrations](https://automatio.ai/docs/integrations) · [Privacy](https://automatio.ai/privacy)
