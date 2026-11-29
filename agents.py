"""Lightweight multi-agent council. App owns scheduling, retries and synthesis."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from uuid import uuid4
from datetime import datetime, timezone
from collections import deque
from threading import Lock
from providers import complete

AGENTS = [
 {"id":"strategist","name":"Strategist","role":"Planning and decomposition","icon":"compass",
  "instruction":"You are ATHENA's Strategist. Decompose the request into goals, assumptions, constraints, milestones and decision points. Do not invent facts."},
 {"id":"analyst","name":"Analyst","role":"Research-minded analysis","icon":"search",
  "instruction":"You are ATHENA's Analyst. Analyze the question carefully, distinguish established facts from assumptions, identify missing evidence and propose ways to verify it. You do NOT have live web access; never fabricate sources."},
 {"id":"engineer","name":"Engineer","role":"Technical and implementation design","icon":"code-2",
  "instruction":"You are ATHENA's Engineer. Focus on technical feasibility, architecture, implementation steps, edge cases and operational constraints. Be concrete."},
 {"id":"critic","name":"Critic","role":"Independent review and risk analysis","icon":"shield-check",
  "instruction":"You are ATHENA's independent Critic. Challenge assumptions, identify errors, risks, omissions and alternative interpretations. Do not merely agree."},
]
_trace_lock = Lock()
_traces = deque(maxlen=100)

def trace(run_id, agent, status, detail=""):
    item={"run_id":run_id,"agent":agent,"status":status,"detail":detail[:500],
          "timestamp":datetime.now(timezone.utc).isoformat()}
    with _trace_lock: _traces.appendleft(item)

def get_traces(limit=50):
    with _trace_lock: return list(_traces)[:limit]

def run_council(task, provider="nvidia", model=None, selected=None):
    if not isinstance(task,str) or not task.strip() or len(task)>12000:
        raise ValueError("Task must contain 1–12,000 characters.")
    run_id=str(uuid4())
    chosen=[a for a in AGENTS if not selected or a["id"] in selected]
    if len(chosen)<2: raise ValueError("Select at least two specialist agents.")
    outputs=[]
    def invoke(agent):
        trace(run_id,agent["id"],"running","Specialist analysis started")
        result=complete([
          {"role":"system","content":agent["instruction"]},
          {"role":"user","content":"Analyze this task independently. Return a concise, structured contribution.\n\nTASK:\n"+task}
        ],provider=provider,model=model,temperature=0.2,max_tokens=2200)
        trace(run_id,agent["id"],"completed",result["model"])
        return {"agent_id":agent["id"],"agent":agent["name"],"role":agent["role"],"content":result["content"],"provider":result["provider"],"model":result["model"]}
    with ThreadPoolExecutor(max_workers=min(4,len(chosen))) as pool:
        futures={pool.submit(invoke,a):a for a in chosen}
        for future in as_completed(futures):
            agent=futures[future]
            try: outputs.append(future.result())
            except Exception as exc:
                trace(run_id,agent["id"],"failed",str(exc))
                outputs.append({"agent_id":agent["id"],"agent":agent["name"],"role":agent["role"],"error":str(exc)})
    successful=[x for x in outputs if "content" in x]
    if len(successful)<2:
        trace(run_id,"council","failed","Fewer than two agents completed.")
        raise RuntimeError("The council could not obtain two successful specialist responses.")
    trace(run_id,"athena-core","synthesizing","Combining specialist outputs")
    combined="\n\n".join(f"## {x['agent']} — {x['role']}\n{x['content']}" for x in successful)
    synthesis=complete([
      {"role":"system","content":"You are ATHENA, the council chair. Synthesize specialist contributions into one accurate, useful answer. Resolve contradictions explicitly, distinguish facts from assumptions, include risks and next actions. Do not claim web research or external verification."},
      {"role":"user","content":"ORIGINAL TASK:\n"+task+"\n\nSPECIALIST CONTRIBUTIONS:\n"+combined}
    ],provider=provider,model=model,temperature=0.2,max_tokens=5000)
    trace(run_id,"athena-core","completed",synthesis["model"])
    return {"run_id":run_id,"reply":synthesis["content"],"provider":provider,"model":synthesis["model"],
            "agents":outputs,"trace":get_traces(100)[:40]}
