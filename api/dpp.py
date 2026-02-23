from __future__ import annotations
"""DPP API — Serverless handler for Digital Product Passport operations."""

import json
from http.server import BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
from db.dpp_db import (
    get_dpp_customers,
    get_dashboard,
    list_dpps,
    get_dpp_detail,
    get_lineage,
    search_dpps,
)
from db.shared import success_response, error_response

VALID_CUSTOMERS = {"corob", "lortek"}


# ---------------------------------------------------------------------------
# Action Handlers
# ---------------------------------------------------------------------------

def _handle_customers(params, body):
    data = get_dpp_customers()
    return success_response(data, "dpp", total_count=len(data))


def _handle_dashboard(params, body):
    customer = params.get("customer", [""])[0]
    if customer not in VALID_CUSTOMERS:
        return error_response(f"Invalid customer: {customer}", 403)
    data = get_dashboard(customer)
    return success_response(data, "dpp", customer_id=customer)


def _handle_list(params, body):
    customer = params.get("customer", [""])[0]
    if customer not in VALID_CUSTOMERS:
        return error_response(f"Invalid customer: {customer}", 403)
    page = int(params.get("page", ["1"])[0])
    per_page = int(params.get("per_page", ["20"])[0])
    sort = params.get("sort", ["date"])[0]
    filters = {}
    if params.get("anomaly_only", [""])[0] == "true":
        filters["anomaly_only"] = True
    if params.get("product_id", [""])[0]:
        filters["product_id"] = params["product_id"][0]
    if params.get("status", [""])[0]:
        filters["status"] = params["status"][0]
    data = list_dpps(customer, page, per_page, sort, filters or None)
    return success_response(data, "dpp", customer_id=customer, total_count=data["total"])


def _handle_detail(params, body):
    dpp_id = params.get("dpp_id", [""])[0]
    if not dpp_id:
        return error_response("Missing 'dpp_id' parameter", 400)
    data = get_dpp_detail(dpp_id)
    if not data:
        return error_response(f"DPP '{dpp_id}' not found", 404)
    return success_response(data, "dpp")


def _handle_lineage(params, body):
    dpp_id = params.get("dpp_id", [""])[0]
    if not dpp_id:
        return error_response("Missing 'dpp_id' parameter", 400)
    data = get_lineage(dpp_id)
    return success_response(data, "dpp")


def _handle_search(params, body):
    customer = body.get("customer") or params.get("customer", [""])[0]
    query = body.get("query") or params.get("query", [""])[0]
    if not customer or customer not in VALID_CUSTOMERS:
        return error_response(f"Invalid customer: {customer}", 403)
    if not query:
        return error_response("Missing 'query' parameter", 400)
    data = search_dpps(query, customer)
    return success_response(data, "dpp", customer_id=customer, total_count=len(data))


ACTION_HANDLERS = {
    "customers": _handle_customers,
    "dashboard": _handle_dashboard,
    "list": _handle_list,
    "detail": _handle_detail,
    "lineage": _handle_lineage,
    "search": _handle_search,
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
