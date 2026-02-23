from __future__ import annotations
"""Wasabi API — Serverless handler for Wasabi asset operations."""

import json
from http.server import BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

# Relative imports for Vercel serverless
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
from db.wasabi_db import (
    get_customers,
    get_customer_tree,
    get_customer_assets,
    search_assets,
    get_asset_by_id,
    get_asset_data,
)
from db.shared import success_response, error_response

# Valid customer IDs
VALID_CUSTOMERS = {"cust_70", "cust_85", "cust_92"}


# ---------------------------------------------------------------------------
# Action Handlers (OCP: add new actions by registering, not modifying)
# ---------------------------------------------------------------------------

def _handle_customers(params, body):
    data = get_customers()
    return success_response(data, "wasabi", total_count=len(data))


def _handle_tree(params, body):
    cid = params.get("customer_id", [""])[0]
    if cid not in VALID_CUSTOMERS:
        return error_response(f"Invalid customer_id: {cid}", 403)
    data = get_customer_tree(cid)
    return success_response(data, "wasabi", customer_id=cid)


def _handle_search(params, body):
    cid = body.get("customer_id") or params.get("customer_id", [""])[0]
    query = body.get("query") or params.get("query", [""])[0]
    if not cid or cid not in VALID_CUSTOMERS:
        return error_response(f"Invalid customer_id: {cid}", 403)
    if not query:
        return error_response("Missing 'query' parameter", 400)
    data = search_assets(query, cid)
    return success_response(data, "wasabi", customer_id=cid)


def _handle_asset(params, body):
    asset_id = params.get("id", [""])[0]
    if not asset_id:
        return error_response("Missing 'id' parameter", 400)
    data = get_asset_by_id(asset_id)
    if not data:
        return error_response(f"Asset '{asset_id}' not found", 404)
    return success_response(data, "wasabi")


def _handle_data(params, body):
    asset_id = params.get("id", [""])[0]
    time_range = params.get("range", ["today"])[0]
    if not asset_id:
        return error_response("Missing 'id' parameter", 400)
    data = get_asset_data(asset_id, time_range)
    if "error" in data:
        return error_response(data["error"], 404)
    return success_response(data, "wasabi")


# Action registry (OCP)
ACTION_HANDLERS = {
    "customers": _handle_customers,
    "tree": _handle_tree,
    "search": _handle_search,
    "asset": _handle_asset,
    "data": _handle_data,
}


# ---------------------------------------------------------------------------
# Vercel Handler
# ---------------------------------------------------------------------------

class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        params = parse_qs(urlparse(self.path).query)
        action = params.get("action", [""])[0]
        self._route(action, params, {})

    def do_POST(self):
        content_length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(content_length)) if content_length > 0 else {}
        params = parse_qs(urlparse(self.path).query)
        action = body.get("action") or params.get("action", [""])[0]
        self._route(action, params, body)

    def do_OPTIONS(self):
        self._respond(200, {})

    def _route(self, action: str, params: dict, body: dict):
        handler_fn = ACTION_HANDLERS.get(action)
        if not handler_fn:
            self._respond(400, error_response(f"Unknown action: '{action}'. Valid: {list(ACTION_HANDLERS.keys())}", 400))
            return
        try:
            result = handler_fn(params, body)
            code = result.get("code", 200) if not result.get("success", True) else 200
            self._respond(code, result)
        except Exception as e:
            self._respond(500, error_response(f"Internal error: {str(e)}", 500))

    def _respond(self, code: int, data: dict):
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        self.wfile.write(json.dumps(data, default=str).encode())
