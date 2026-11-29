import ast
import json
import operator
import os
from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from dotenv import load_dotenv
from flask import Flask, jsonify, request, send_from_directory
from openai import OpenAI

load_dotenv()
app = Flask(__name__, static_folder="static", static_url_path="/static")
app.config["MAX_CONTENT_LENGTH"] = 1 * 1024 * 1024
MODEL = os.getenv("NVIDIA_MODEL", "nvidia/nemotron-3.5-super-vl-120b-a12b")
TIMEZONE = os.getenv("APP_TIMEZONE", "Asia/Kolkata")
MAX_MESSAGES = 30
MAX_TOOL_ROUNDS = 5
OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
       ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv,
       ast.Mod: operator.mod, ast.Pow: operator.pow, ast.USub: operator.neg,
       ast.UAdd: operator.pos}

def safe_calculate(expression):
    if not isinstance(expression, str) or len(expression) > 200:
        raise ValueError("Expression is invalid or too long.")
    tree = ast.parse(expression, mode="eval")
    def evaluate(node):
        if isinstance(node, ast.Expression): return evaluate(node.body)
        if isinstance(node, ast.Constant) and type(node.value) in (int, float): return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in OPS:
            left, right = evaluate(node.left), evaluate(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 8: raise ValueError("Exponent is too large.")
            result = OPS[type(node.op)](left, right)
            if isinstance(result, (int, float)) and abs(result) > 1e100: raise ValueError("Result is too large.")
            return result
        if isinstance(node, ast.UnaryOp) and type(node.op) in OPS: return OPS[type(node.op)](evaluate(node.operand))
        raise ValueError("Only basic arithmetic is supported.")
    return evaluate(tree)

def current_time():
    try: tz = ZoneInfo(TIMEZONE)
    except ZoneInfoNotFoundError: tz = ZoneInfo("UTC")
    return datetime.now(tz).strftime("%A, %d %B %Y, %I:%M:%S %p %Z")

TOOLS = [
 {"type":"function","function":{"name":"calculate","description":"Evaluate a basic arithmetic expression. Use for exact arithmetic.","parameters":{"type":"object","properties":{"expression":{"type":"string"}},"required":["expression"],"additionalProperties":False}}},
 {"type":"function","function":{"name":"get_current_time","description":"Get the current date and time in the configured timezone.","parameters":{"type":"object","properties":{},"additionalProperties":False}}}
]
def execute_tool(name, args):
    if name == "calculate": return str(safe_calculate(args["expression"]))
    if name == "get_current_time": return current_time()
    raise ValueError("Tool not recognized.")

def get_client():
    key = os.getenv("NVIDIA_API_KEY")
    if not key: raise RuntimeError("NVIDIA_API_KEY is not configured on the server.")
    return OpenAI(base_url="https://integrate.api.nvidia.com/v1", api_key=key, timeout=90.0, max_retries=1)

@app.get("/")
def index(): return send_from_directory("static", "index.html")

@app.get("/health")
def health(): return jsonify({"ok": True, "model": MODEL, "capabilities": ["chat", "calculator", "local_time", "custom_agent_instructions"]})

@app.post("/api/chat")
def chat():
    payload = request.get_json(silent=True) or {}
    incoming = payload.get("messages")
    if not isinstance(incoming, list) or not incoming: return jsonify({"error":"Send a non-empty messages array."}), 400
    clean = []
    for item in incoming[-MAX_MESSAGES:]:
        if not isinstance(item, dict): continue
        role, content = item.get("role"), item.get("content")
        if role not in ("user", "assistant") or not isinstance(content, str): continue
        if len(content) > 12000: return jsonify({"error":"A message is too long (12,000 characters maximum)."}), 400
        clean.append({"role":role,"content":content})
    if not clean or clean[-1]["role"] != "user": return jsonify({"error":"The last message must be a user message."}), 400
    agent_instructions = payload.get("agent_instructions", "")
    if not isinstance(agent_instructions, str): agent_instructions = ""
    agent_instructions = agent_instructions[:6000]
    system = ("You are ATHENA, an experimental AI assistant in a personal intelligence workspace. "
              "You can calculate arithmetic and check the current date/time using tools. "
              "Use tools for exact calculations and current time. Never claim to browse the internet, "
              "read uploaded files, or access persistent knowledge unless a connected tool provides it. "
              "Be clear, accurate, and concise.")
    if agent_instructions:
        system += "\n\nFollow this user-configured specialist role and instructions, provided they do not conflict with safety or system requirements:\n" + agent_instructions
    messages = [{"role":"system","content":system}] + clean
    try:
        client = get_client()
        for _ in range(MAX_TOOL_ROUNDS):
            response = client.chat.completions.create(
                model=MODEL, messages=messages, tools=TOOLS, tool_choice="auto",
                parallel_tool_calls=False, reasoning_effort=os.getenv("NVIDIA_REASONING_EFFORT","low"),
                max_tokens=8192, stream=False)
            message = response.choices[0].message
            if not message.tool_calls:
                return jsonify({"reply":message.content or "The model returned an empty response.","model":MODEL})
            assistant_turn={"role":"assistant","content":message.content,"tool_calls":[c.model_dump(exclude_none=True) for c in message.tool_calls]}
            reasoning=getattr(message,"reasoning_content",None)
            if reasoning: assistant_turn["reasoning_content"]=reasoning
            messages.append(assistant_turn)
            for call in message.tool_calls:
                try: result=execute_tool(call.function.name,json.loads(call.function.arguments or "{}"))
                except Exception as err: result=f"Tool error: {err}"
                messages.append({"role":"tool","tool_call_id":call.id,"content":str(result)})
        return jsonify({"error":"Agent reached its tool-call limit. Try a simpler request."}), 502
    except Exception as exc:
        app.logger.exception("NVIDIA request failed")
        detail=str(exc)
        if "NVIDIA_API_KEY is not configured" in detail: return jsonify({"error":detail}),503
        return jsonify({"error":"The NVIDIA request failed. Check Render logs and NVIDIA API access.","detail":detail[:500]}),502

if __name__ == "__main__": app.run(host="0.0.0.0",port=int(os.getenv("PORT","10000")))
