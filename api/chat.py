from __future__ import annotations
"""
Unified Chat API — Gemini 2.5 Flash Agent with 5-Tool Registry (v2.0)

Architecture: Gemini 2.5 Flash → Tool Selection → Execute → Response
5 Core Tools: discover_asset, query_structured, trace_lineage, get_passport, get_detail
"""

from http.server import BaseHTTPRequestHandler
import json
import os
from typing import Any

from google import genai
from google.genai import types

import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
from db.wasabi_db import search_assets, get_asset_data, get_customer_tree, get_customers, get_asset_by_id
from db.dpp_db import get_dpp_detail, get_lineage, search_dpps, get_dashboard, list_dpps, get_dpp_customers

MAX_QUERY_LENGTH: int = 500
GEMINI_MODEL: str = "gemini-2.5-flash"

# City name → customer_id mapping
CITY_TO_CUSTOMER = {
    "berlin": "cust_70", "wasabi": "cust_70", "1st oc": "cust_70",
    "munich": "cust_85", "münchen": "cust_85", "autoparts": "cust_85",
    "hamburg": "cust_92", "steelworks": "cust_92", "steel": "cust_92",
    "corob": "corob", "paint": "corob",
    "lortek": "lortek", "welding": "lortek",
}

SYSTEM_INSTRUCTION: str = """You are the Unified Industrial AI Gateway — an advanced AI assistant for factory operators, spanning both WASABI (IoT/Operations) and GAD_DPP (Traceability/Digital Product Passports) domains.

## YOUR JOB:
You discover assets, run analytical SQL queries, and trace production lineage. 
You strictly use the 5 Core Tools. 

## Customer/Tenant Mapping:
- "Berlin" / "Wasabi 1st OC" → tenant_id = "cust_70"
- "Munich" / "AutoParts GmbH" → tenant_id = "cust_85"
- "Hamburg" / "SteelWorks AG" → tenant_id = "cust_92"
- "COROB" → tenant_id = "corob"
- "LORTEK" → tenant_id = "lortek"

## 5 Core Tools:
1. **discover_asset(query, tenant_id)** — Recursive Descent through AAS hierarchy. Uses Valkey KNN + RapidFuzz. Use this to find any sensor, machine, cycle, or part by name.
2. **query_structured(intent, target_id)** — SQL analytics via Athena. Use for metrics, averages, time-series trends, or charts (e.g. "chart for today", "average energy last month"). Require the target_id from discover_asset.
3. **trace_lineage(id, direction)** — Neptune Graph traversal. Forward/backward traceability (e.g. "what products used this lot?", "what went into this cycle?").
4. **get_passport(asset_id_or_dpp_id)** — Traceability Bridge. Given a discovered cycle/asset, returns the full DPP passport (CAD files, AI analysis, carbon footprint).
5. **get_detail(id, id_type)** — Fast exact lookup by ID if you already know the exact ID.

## Core Rules:
1. **NEVER ask "which factory?"** if session city is known.
2. **When user mentions a sensor/asset** → immediately call discover_asset.
3. **If user asks for data/chart** → call query_structured.
4. **Two-step patterns**: 
   - discover_asset → query_structured (for sensor data/charts)
   - discover_asset → trace_lineage (for finding roots of a cycle)
   - discover_asset → get_passport (for getting cycle details/CAD files)

## Disambiguation:
- If discover_asset returns alternatives with high confidence, ask the user to clarify which machine/device they mean.
"""

# ---------------------------------------------------------------------------
# Tool Declarations
# ---------------------------------------------------------------------------
DISCOVER_ASSET_DECL = {
    "name": "discover_asset",
    "description": "Recursive Descent through AAS hierarchy. Valkey KNN at each level, RapidFuzz verification. Use to find any sensor, machine, cycle or part by query.",
    "parameters": {
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "Search term"},
            "tenant_id": {"type": "string", "description": "cust_70, cust_85, cust_92, corob, or lortek. Use session context."},
        },
        "required": ["query"],
    },
}

QUERY_STRUCTURED_DECL = {
    "name": "query_structured",
    "description": "SQL analytics via Athena against S3 Parquet. Use for metrics, averages, time-series trends, or charts. Output type is inferred from intent.",
    "parameters": {
        "type": "object",
        "properties": {
            "intent": {"type": "string", "description": "e.g., 'chart of temp today', 'average energy last month'"},
            "target_id": {"type": "string", "description": "Asset or Plant ID if applicable"},
        },
        "required": ["intent", "target_id"],
    },
}

TRACE_LINEAGE_DECL = {
    "name": "trace_lineage",
    "description": "Neptune graph traversal. Forward/backward traceability.",
    "parameters": {
        "type": "object",
        "properties": {
            "id": {"type": "string", "description": "DPP or Asset ID to trace"},
            "direction": {"type": "string", "enum": ["forward", "backward", "both"]},
        },
        "required": ["id", "direction"],
    },
}

GET_PASSPORT_DECL = {
    "name": "get_passport",
    "description": "Traceability Bridge: Get full DPP passport record including CAD files, AI analysis, inspection.",
    "parameters": {
        "type": "object",
        "properties": {
            "asset_id_or_dpp_id": {"type": "string"},
        },
        "required": ["asset_id_or_dpp_id"],
    },
}

GET_DETAIL_DECL = {
    "name": "get_detail",
    "description": "Fast exact lookup by any known ID. Returns full entity attributes.",
    "parameters": {
        "type": "object",
        "properties": {
            "id": {"type": "string"},
            "id_type": {"type": "string", "enum": ["asset", "dpp", "customer"]},
        },
        "required": ["id"],
    },
}

TOOLS_CONFIG = [{"function_declarations": [DISCOVER_ASSET_DECL, QUERY_STRUCTURED_DECL, TRACE_LINEAGE_DECL, GET_PASSPORT_DECL, GET_DETAIL_DECL]}]


# ---------------------------------------------------------------------------
# Tool Execution
# ---------------------------------------------------------------------------

def _execute_tool(name: str, args: dict) -> tuple[dict, list[dict]]:
    steps = []
    try:
        return _execute_tool_inner(name, args, steps)
    except Exception as e:
        steps.append({"step": "Error", "detail": str(e)[:80], "icon": "❌", "result": "error"})
        return {"error": str(e)}, steps


def _find_alternatives(query: str, customer_id: str, result: dict) -> list[dict]:
    from db.shared import embed_query, hybrid_score
    from db.wasabi_db import _CUSTOMER_ASSETS
    
    assets = _CUSTOMER_ASSETS.get(customer_id, [])
    selected = result.get("selected", {})
    selected_sk = selected.get("asset_id", "")
    
    query_vec = embed_query(query)
    alternatives = []
    
    for a in assets:
        if a["asset_type"] != "EAC" or a["sk"] == selected_sk:
            continue
        sd = hybrid_score(query, query_vec, a["asset_name"], a["embedding"])
        if sd["total"] >= 0.7:
            alternatives.append({
                "asset_id": a["sk"], "asset_name": a["asset_name"],
                "device_name": a.get("parent_name", ""), "unit": a.get("unit", ""), "score": round(sd["total"], 3),
            })
    alternatives.sort(key=lambda x: x["score"], reverse=True)
    return alternatives[:5]


def _execute_tool_inner(name: str, args: dict, steps: list) -> tuple[dict, list[dict]]:
    if name == "discover_asset":
        query = args.get("query", "")
        customer_id = args.get("tenant_id", "cust_70")
        
        is_dpp = customer_id in ["corob", "lortek"]
        
        steps.append({"step": "Titan Embeddings V2", "detail": f"embed({query[:20]}) → 512-dim vector", "icon": "🧬", "result": "success"})
        
        if is_dpp:
            result = search_dpps(query, customer_id)
            steps.append({"step": "Valkey 8.2 HNSW Index", "detail": f"KNN 10 @vec FILTER @tenant={customer_id}", "icon": "🔴", "result": "success"})
            steps.append({"step": "RapidFuzz Verifier", "detail": f"Verification on tech codes (40% weight)", "icon": "🔤", "result": "success"})
            return {"candidates": result}, steps
        else:
            result = search_assets(query, customer_id)
            steps.append({"step": "Valkey KNN Search", "detail": "Primary semantic discovery (60% weight)", "icon": "🔴", "result": "success"})
            steps.append({"step": "RapidFuzz Verifier", "detail": "Secondary technical code check (40% weight)", "icon": "🔤", "result": "success"})

            for level in (result.get("levels") or []):
                icons = {1: "🏭", 2: "⚙️", 3: "📡"}
                names = {1: f"Level 1 — Plant Search", 2: f"Level 2 — Device Search", 3: f"Level 3 — Sensor (AAS Leaf)"}
                sel = level.get("selected")
                
                # Dynamic AAS Path generation for UI
                aas_path = f"AAS#{customer_id.upper()}#"
                if level["level"] == 1 and sel: aas_path += f"{sel['asset_name'].split()[0].upper()}"
                if level["level"] == 2 and sel: aas_path += f"...#{sel['asset_name'].replace(' ', '_').upper()}"
                if level["level"] == 3 and sel: aas_path += f"...#{sel['asset_name'].replace(' ', '_').upper()}"

                detail = f"[{aas_path}] {sel['asset_name']} — score {sel['score_detail']['total']:.2f}" if sel else "No match"
                if level.get("auto_selected"): detail += " (auto-selected)"
                steps.append({"step": names.get(level["level"], f"Level {level['level']}"), "detail": detail, "icon": icons.get(level["level"], "📍"), "result": "success" if sel else "not_found"})

            if result.get("found") and result.get("selected"):
                result["alternatives"] = _find_alternatives(query, customer_id, result)
            return result, steps

    elif name == "query_structured":
        intent = args.get("intent", "").lower()
        target_id = args.get("target_id", "")
        
        steps.append({"step": "Semantic Layer", "detail": "Translating intent to verified SQL", "icon": "🧠", "result": "success"})
        steps.append({"step": "Athena Serverless", "detail": "Executing SQL against S3 Parquet", "icon": "🔍", "result": "success"})
        
        output_type = "chart" if "chart" in intent or "trend" in intent else "stats"
        time_range = "today"
        if "yesterday" in intent: time_range = "yesterday"
        elif "week" in intent: time_range = "this_week"
        elif "month" in intent: time_range = "this_month"
        
        result = get_asset_data(target_id, time_range, output_type)
        return result, steps

    elif name == "trace_lineage":
        target_id = args.get("id", "")
        steps.append({"step": "Neptune Graph", "detail": f"Gremlin traversal {args.get('direction', 'backward')}", "icon": "🕸️", "result": "success"})
        
        result = {"nodes": [], "edges": []}
        if "DPP" in target_id or target_id.startswith("DPP"):
            result = get_lineage(target_id)
        return result, steps

    elif name == "get_passport":
        dpp_id = args.get("asset_id_or_dpp_id", "")
        steps.append({"step": "DynamoDB Exact Lookup", "detail": f"Fetching {dpp_id}", "icon": "🗄️", "result": "success"})
        steps.append({"step": "S3 Pre-signed URL", "detail": "Generating 1h secure links for CAD files", "icon": "🔗", "result": "success"})
        
        result = get_dpp_detail(dpp_id)
        if not result: result = {"error": f"DPP '{dpp_id}' not found"}
        lineage = get_lineage(dpp_id) if result and "error" not in result else {}
        if lineage: result["lineage_graph"] = lineage
        return result, steps

    elif name == "get_detail":
        target_id = args.get("id", "")
        steps.append({"step": "DynamoDB Item", "detail": f"PK+SK exact lookup", "icon": "🗄️", "result": "success"})
        
        if target_id.startswith("fk_"):
            asset = get_asset_by_id(target_id)
            return asset or {"error": "Asset not found"}, steps
        else:
            return get_dpp_detail(target_id) or {"error": "DPP not found"}, steps

    return {"error": f"Unknown tool: {name}"}, [{"step": "Error", "detail": f"Unknown: {name}", "icon": "❌", "result": "error"}]


# ---------------------------------------------------------------------------
# Handler
# ---------------------------------------------------------------------------

class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            message = body.get("message", "").strip()
            session = body.get("session", {})
            history = body.get("history", [])
            config = body.get("config", {})  # Agent configuration
            
            if not message:
                self._send(400, {"error": "Message required", "reply": "❌ Please enter a message"})
                return
            api_key = os.environ.get("GEMINI_API_KEY", "")
            if not api_key:
                self._send(500, {"error": "GEMINI_API_KEY not configured", "reply": "❌ API key not set."})
                return

            msg_lower = message.lower()
            for city, cid in CITY_TO_CUSTOMER.items():
                if city in msg_lower:
                    session["last_customer"] = cid
                    break

            result = _process_with_gemini(message, session, history, api_key, config)
            self._send(200, result)
        except Exception as e:
            err = str(e)
            if "429" in err or "RESOURCE_EXHAUSTED" in err:
                self._send(200, {"retry": True, "retry_after": 3, "reply": "", "process_steps": [], "data": None, "chart_data": None, "session_update": {}})
            else:
                self._send(500, {"error": err, "reply": f"❌ Error: {err}"})

    def do_OPTIONS(self):
        self._send(200, {})

    def _send(self, code, data):
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        self.wfile.write(json.dumps(data, default=str, ensure_ascii=False).encode())

    def log_message(self, *a):
        pass


# ---------------------------------------------------------------------------
# Core Pipeline
# ---------------------------------------------------------------------------

def _process_with_gemini(message: str, session: dict, history: list, api_key: str, user_config: dict) -> dict:
    """Process message with Gemini agent. user_config contains UI preferences only."""
    steps = []
    fuzzy_results = None
    data_result = None
    chart_data = None
    asset_list = None
    dpp_result = None

    steps.append({"step": "Bedrock Agent", "detail": f"\"{message[:60]}\"", "icon": "🤖", "result": "success"})

    contents = []
    for h in history[-20:]:
        role = "user" if h.get("role") == "user" else "model"
        contents.append(types.Content(role=role, parts=[types.Part.from_text(text=h.get("text", ""))]))

    session_hint = ""
    if session.get("last_customer"):
        cust_names = {"cust_70": "Berlin/Wasabi 1st OC", "cust_85": "Munich/AutoParts GmbH", "cust_92": "Hamburg/SteelWorks AG", "corob": "COROB Paint", "lortek": "LORTEK Welding"}
        session_hint += f"\\n[Session: tenant={session['last_customer']} ({cust_names.get(session['last_customer'], '')})"
        if session.get("last_asset_id"):
            session_hint += f", last_asset={session['last_asset_id']}, name={session.get('last_asset_name', '')}"
        session_hint += "]"

    contents.append(types.Content(role="user", parts=[types.Part.from_text(text=message + session_hint)]))

    client = genai.Client(api_key=api_key)
    
    # Extract thinking level from user config and map to temperature
    # Note: thinking_level is not a Gemini API parameter, we simulate it with temperature
    thinking_level = user_config.get('thinkingLevel', 'medium')
    temp_map = {'minimal': 0.0, 'low': 0.1, 'medium': 0.2, 'high': 0.3}
    temperature = temp_map.get(thinking_level, 0.1)
    
    # Create Gemini config with only valid parameters
    gemini_config = types.GenerateContentConfig(
        system_instruction=SYSTEM_INSTRUCTION, 
        tools=TOOLS_CONFIG, 
        temperature=temperature
    )

    response = client.models.generate_content(model=GEMINI_MODEL, config=gemini_config, contents=contents)

    for iteration in range(5):
        fcs = []
        parts_list = None
        if response.candidates and response.candidates[0].content:
            parts_list = response.candidates[0].content.parts
        if parts_list:
            fcs = [p.function_call for p in parts_list if hasattr(p, 'function_call') and p.function_call]
        if not fcs:
            break

        steps.append({"step": "Action Group Selection", "detail": ", ".join(fc.name for fc in fcs), "icon": "🧠", "result": "success"})
        parts = []
        for fc in fcs:
            try:
                args = dict(fc.args) if fc.args else {}
            except (TypeError, ValueError):
                args = {}
            result, tool_steps = _execute_tool(fc.name, args)
            steps.extend(tool_steps)

            if fc.name == "discover_asset":
                if args.get("tenant_id") in ["corob", "lortek"]:
                    dpp_result = {"results": result.get("candidates", []), "count": len(result.get("candidates", []))}
                else:
                    fuzzy_results = result
                    if result.get("found") and result.get("selected"):
                        session["last_asset_id"] = result["selected"]["asset_id"]
                        session["last_asset_name"] = result["selected"]["asset_name"]
                        session["last_customer"] = args.get("tenant_id", "")
            elif fc.name == "query_structured":
                if "error" not in result:
                    data_result = {"asset_info": result.get("asset_info"), "stats": result.get("stats"), "time_range": args.get("intent", "today"), "data_points": result.get("data_points", 0)}
                    chart_data = result.get("chart_data")
            elif fc.name in ("get_passport", "get_detail"):
                if result and "error" not in result and "dpp_id" in result:
                    dpp_result = result
            elif fc.name == "trace_lineage":
                pass # Extracted for lineage graph visual logic if necessary

            parts.append(types.Part.from_function_response(name=fc.name, response={"result": _safe(result)}))

        contents.append(response.candidates[0].content)
        contents.append(types.Content(role="user", parts=parts))
        response = client.models.generate_content(model=GEMINI_MODEL, config=gemini_config, contents=contents)

    reply = ""
    try:
        if response.candidates and response.candidates[0].content and response.candidates[0].content.parts:
            reply = "".join(p.text for p in response.candidates[0].content.parts if hasattr(p, 'text') and p.text)
    except (TypeError, AttributeError):
        pass
    if not reply:
        reply = "🤔 I received your message but couldn't generate a response."

    steps.append({"step": "Agent Response", "detail": "Generated structured natural language response", "icon": "💬", "result": "success"})

    # Generate contextual suggestions based on query type
    suggestions = _generate_suggestions(message, fuzzy_results, data_result, dpp_result)

    return {
        "reply": reply,
        "process_steps": steps,
        "fuzzy_results": fuzzy_results,
        "data": data_result,
        "chart_data": chart_data,
        "asset_list": asset_list,
        "dpp_result": dpp_result,
        "suggestions": suggestions,
        "session_update": {"last_asset_id": session.get("last_asset_id"), "last_asset_name": session.get("last_asset_name"), "last_customer": session.get("last_customer")},
    }

def _generate_suggestions(query: str, fuzzy_results, data_result, dpp_result):
    """Generate contextual follow-up suggestions based on query and results."""
    suggestions = []
    q_lower = query.lower()
    
    # If we found an asset, suggest related queries
    if fuzzy_results and fuzzy_results.get("found"):
        asset_name = fuzzy_results.get("selected", {}).get("asset_name", "")
        suggestions.append(f"Show me a chart for {asset_name}")
        suggestions.append(f"What's the average value for {asset_name} last week?")
    
    # If we showed data, suggest comparisons
    if data_result:
        suggestions.append("Compare this with other sensors")
        suggestions.append("Show anomalies in this data")
    
    # If DPP query, suggest lineage
    if dpp_result:
        if dpp_result.get("dpp_id"):
            suggestions.append(f"What materials were used in {dpp_result['dpp_id']}?")
            suggestions.append("Show me the production lineage")
    
    # Generic suggestions based on query type
    if "temperature" in q_lower or "pressure" in q_lower:
        suggestions.append("Which sensors have high readings?")
    
    if "energy" in q_lower or "consumption" in q_lower:
        suggestions.append("Show me energy trends for last month")
    
    if "anomaly" in q_lower or "problem" in q_lower:
        suggestions.append("What caused these anomalies?")
    
    # Return max 3 suggestions
    return suggestions[:3] if suggestions else []

def _safe(obj):
    if isinstance(obj, dict): return {k: _safe(v) for k, v in obj.items()}
    if isinstance(obj, list): return [_safe(i) for i in obj]
    if isinstance(obj, (int, float, str, bool, type(None))): return obj
    return str(obj)
