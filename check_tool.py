import os, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent/"space"))
from tool import AutomatioTaskTool
from smolagents import Tool
code = AutomatioTaskTool().to_dict()["code"]
t = Tool.from_code((pathlib.Path(__file__).parent/"space/tool.py").read_text())
os.environ["AUTOMATIO_API_KEY"] = "aut_wrong"
try: t("x")
except Exception as e: print("refusal:", str(e)[:120])
os.environ["AUTOMATIO_API_KEY"] = (pathlib.Path.home()/".config/automatio/key-task").read_text().strip()
print("smolagents:", t("What is the capital of Estonia? One word."))
