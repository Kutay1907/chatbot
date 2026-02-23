from __future__ import annotations
"""
DPP Mock Database — ~700 Digital Product Passport Records.

Simulates production cycles with route steps, input lots,
quality metrics, sustainability data, file references, and lineage.
"""

import hashlib
import random
from datetime import datetime, timedelta, timezone
from typing import Any

from .shared import make_embedding, embed_query, hybrid_score

# ---------------------------------------------------------------------------
# Manufacturer Definitions
# ---------------------------------------------------------------------------
DPP_CUSTOMERS: list[dict[str, Any]] = [
    {
        "id": "corob",
        "name": "COROB Paint Systems",
        "facility": "COROB Plant Modena",
        "country": "IT",
        "address": "Via dell'Industria 15, 41122 Modena",
        "lines": [
            {
                "name": "Mixing Line A",
                "machines": ["Mixer-M3", "Mixer-M5"],
                "products": [
                    {"id": "PAINT-MIX-500ML", "name": "Industrial Paint Mix 500ml"},
                    {"id": "PAINT-MIX-1L", "name": "Industrial Paint Mix 1L"},
                    {"id": "LACQUER-CLEAR", "name": "Clear Lacquer Coat"},
                ],
                "route_template": [
                    {"step_name": "Raw Material Loading", "duration_range": [8, 15], "machine_suffix": "Loader"},
                    {"step_name": "Mixing & Dispersion", "duration_range": [20, 35], "machine_suffix": None},
                    {"step_name": "Quality Control & Packaging", "duration_range": [5, 12], "machine_suffix": "QC-Station"},
                ],
            },
            {
                "name": "Tinting Line B",
                "machines": ["Tinter-T1", "Tinter-T2", "Tinter-T3"],
                "products": [
                    {"id": "TINT-RED-RAL3020", "name": "RAL 3020 Traffic Red Tint"},
                    {"id": "TINT-BLUE-RAL5015", "name": "RAL 5015 Sky Blue Tint"},
                ],
                "route_template": [
                    {"step_name": "Pigment Dosing", "duration_range": [5, 10], "machine_suffix": "Doser"},
                    {"step_name": "High-Speed Mixing", "duration_range": [15, 25], "machine_suffix": None},
                    {"step_name": "Color Matching & QC", "duration_range": [8, 15], "machine_suffix": "Spectro"},
                    {"step_name": "Filling & Capping", "duration_range": [3, 8], "machine_suffix": "Filler"},
                ],
            },
        ],
    },
    {
        "id": "lortek",
        "name": "LORTEK Research Center",
        "facility": "LORTEK Ordizia Plant",
        "country": "ES",
        "address": "Arranomendia Kalea 4A, 20240 Ordizia",
        "lines": [
            {
                "name": "Welding Line 1",
                "machines": ["Welder-W1", "Welder-W2"],
                "products": [
                    {"id": "WELD-JOINT-A", "name": "Structural Weld Joint Type A"},
                    {"id": "WELD-JOINT-B", "name": "Structural Weld Joint Type B"},
                ],
                "route_template": [
                    {"step_name": "Material Preparation", "duration_range": [10, 20], "machine_suffix": "Prep"},
                    {"step_name": "Welding Process", "duration_range": [30, 90], "machine_suffix": None},
                    {"step_name": "Post-Weld Inspection", "duration_range": [15, 30], "machine_suffix": "NDT"},
                ],
            },
            {
                "name": "Additive Manufacturing",
                "machines": ["SLM-Printer-1", "DED-Cell-1"],
                "products": [
                    {"id": "AM-BRACKET-TI", "name": "Titanium Bracket (AM)"},
                    {"id": "AM-NOZZLE-IN718", "name": "Inconel 718 Nozzle (AM)"},
                ],
                "route_template": [
                    {"step_name": "Powder Loading & Sieving", "duration_range": [15, 30], "machine_suffix": "Sieve"},
                    {"step_name": "Build Process", "duration_range": [120, 480], "machine_suffix": None},
                    {"step_name": "Heat Treatment", "duration_range": [60, 180], "machine_suffix": "Furnace"},
                    {"step_name": "Surface Finishing & Inspection", "duration_range": [30, 60], "machine_suffix": "CMM"},
                ],
            },
        ],
    },
]

# ---------------------------------------------------------------------------
# Materials & Operators
# ---------------------------------------------------------------------------
MATERIALS = [
    {"id": "MAT-TIO2", "name": "Titanium Dioxide", "type": "pigment", "supplier": "Kronos Worldwide", "country": "DE", "hazardous": False},
    {"id": "MAT-RESIN-AC", "name": "Acrylic Resin", "type": "binder", "supplier": "BASF", "country": "DE", "hazardous": False},
    {"id": "MAT-SOLVENT-BU", "name": "Butyl Acetate", "type": "solvent", "supplier": "Eastman Chemical", "country": "US", "hazardous": True},
    {"id": "MAT-PIGMENT-FE", "name": "Iron Oxide Red", "type": "pigment", "supplier": "Lanxess", "country": "DE", "hazardous": False},
    {"id": "MAT-PIGMENT-BL", "name": "Phthalocyanine Blue", "type": "pigment", "supplier": "Sun Chemical", "country": "US", "hazardous": False},
    {"id": "MAT-WIRE-SS316", "name": "SS316L Welding Wire", "type": "filler metal", "supplier": "Lincoln Electric", "country": "US", "hazardous": False},
    {"id": "MAT-POWDER-TI64", "name": "Ti-6Al-4V Powder", "type": "AM powder", "supplier": "AP&C", "country": "CA", "hazardous": False},
    {"id": "MAT-POWDER-IN718", "name": "Inconel 718 Powder", "type": "AM powder", "supplier": "Carpenter Additive", "country": "US", "hazardous": False},
    {"id": "MAT-GAS-ARGON", "name": "Argon Shield Gas", "type": "shielding gas", "supplier": "Linde", "country": "DE", "hazardous": False},
    {"id": "MAT-ADDITIVE", "name": "Flow Modifier XP-100", "type": "additive", "supplier": "BYK Chemie", "country": "DE", "hazardous": False},
]

OPERATORS = [
    {"id": "OP-0042", "name": "Marco Rossi", "role": "Senior Mixer Operator"},
    {"id": "OP-0056", "name": "Elena Bianchi", "role": "QC Inspector"},
    {"id": "OP-0063", "name": "Giovanni Conti", "role": "Tinting Specialist"},
    {"id": "OP-0078", "name": "Luis García", "role": "Welding Specialist"},
    {"id": "OP-0091", "name": "Aitor Etxeberria", "role": "AM Technician"},
    {"id": "OP-0103", "name": "Sofia Moreno", "role": "Line Supervisor"},
    {"id": "OP-0115", "name": "Marta Fernández", "role": "NDT Inspector"},
    {"id": "OP-0127", "name": "Paolo Guerrero", "role": "Heat Treatment Operator"},
]

ANOMALY_TYPES = [
    "crack_detected", "porosity", "color_deviation", "viscosity_out_of_range",
    "contamination", "dimensional_deviation", "surface_roughness", "incomplete_fusion",
]

# ---------------------------------------------------------------------------
# DPP Record Generation
# ---------------------------------------------------------------------------

def _generate_all_dpps() -> dict[str, list[dict]]:
    """Generate ~700 DPP records across all manufacturers."""
    all_dpps: dict[str, list[dict]] = {}

    for customer in DPP_CUSTOMERS:
        cid = customer["id"]
        rng = random.Random(f"dpp_{cid}_gen_v2")
        records: list[dict] = []
        dpp_counter = 0

        # Generate 6 months of data
        base_date = datetime(2026, 2, 20, tzinfo=timezone.utc)

        for line in customer["lines"]:
            # ~150-200 cycles per line
            num_cycles = rng.randint(150, 200)

            for ci in range(num_cycles):
                dpp_counter += 1
                product = rng.choice(line["products"])
                machine = rng.choice(line["machines"])
                operator = rng.choice(OPERATORS)

                # Random date in last 6 months
                days_ago = rng.randint(0, 180)
                hours = rng.randint(6, 22)
                mins = rng.randint(0, 59)
                prod_date = base_date - timedelta(days=days_ago, hours=24 - hours, minutes=60 - mins)

                dpp_id = f"DPP-2026-{cid.upper()}-{dpp_counter:05d}"
                batch_id = f"BATCH-{prod_date.strftime('%Y%m%d')}-{chr(65 + ci % 26)}"

                # Is this an anomaly? ~5% chance
                is_anomaly = rng.random() < 0.05
                cam_score = round(rng.uniform(0.7, 0.95), 2) if is_anomaly else round(rng.uniform(0.02, 0.35), 2)

                # Route steps
                route_steps = []
                for si, step_tmpl in enumerate(line["route_template"]):
                    duration = round(rng.uniform(*step_tmpl["duration_range"]), 1)
                    step_machine = f"{step_tmpl['machine_suffix']}-1" if step_tmpl["machine_suffix"] else machine

                    # Input lots (first step gets materials)
                    input_lots = []
                    if si == 0:
                        num_lots = rng.randint(1, 3)
                        available = list(MATERIALS)
                        rng.shuffle(available)
                        for li in range(min(num_lots, len(available))):
                            mat = available[li]
                            input_lots.append({
                                "lot_id": f"LOT-{mat['id']}-{prod_date.strftime('%Y')}-{chr(65 + rng.randint(0, 25))}",
                                "material": mat["name"],
                                "material_id": mat["id"],
                                "quantity_kg": round(rng.uniform(0.05, 5.0), 3),
                                "supplier": mat["supplier"],
                                "country": mat["country"],
                                "hazardous": mat["hazardous"],
                            })

                    route_steps.append({
                        "step_id": f"RS-{si + 1:03d}",
                        "step_name": step_tmpl["step_name"],
                        "sequence": si + 1,
                        "duration_sec": duration,
                        "machine": step_machine,
                        "parameters": {
                            "temperature": round(rng.uniform(18, 45), 1),
                            "humidity": round(rng.uniform(30, 65), 1),
                        },
                        "input_lots": input_lots,
                    })

                total_cycle_time = sum(s["duration_sec"] for s in route_steps)

                # Energy & sustainability
                energy_kwh = round(rng.uniform(1.5, 25.0), 1)
                carbon = round(energy_kwh * rng.uniform(0.3, 0.6), 1)

                record = {
                    "dpp_id": dpp_id,
                    "product_id": product["id"],
                    "product_name": product["name"],
                    "batch_id": batch_id,
                    "serial_number": f"SN-{dpp_counter:05d}",
                    "gtin": f"401234500{dpp_counter:04d}",
                    "customer_id": cid,
                    "manufacturer": {
                        "name": customer["name"],
                        "facility": customer["facility"],
                        "country": customer["country"],
                        "address": customer["address"],
                    },
                    "production": {
                        "date": prod_date.isoformat(),
                        "line": line["name"],
                        "machine": machine,
                        "operator_id": operator["id"],
                        "operator_name": operator["name"],
                        "cycle_id": f"CYCLE-{prod_date.strftime('%Y%m%d')}-{dpp_counter:03d}",
                        "cycle_time_sec": round(total_cycle_time, 1),
                        "status": "failed" if (is_anomaly and rng.random() < 0.3) else "completed",
                    },
                    "route_steps": route_steps,
                    "quality": {
                        "cam_score": cam_score,
                        "anomaly_detected": is_anomaly,
                        "anomaly_type": rng.choice(ANOMALY_TYPES) if is_anomaly else None,
                        "inspection_result": "fail" if (is_anomaly and rng.random() < 0.4) else "pass",
                        "defects": [rng.choice(ANOMALY_TYPES)] if is_anomaly else [],
                    },
                    "sustainability": {
                        "energy_kwh": energy_kwh,
                        "carbon_footprint_kg": carbon,
                        "water_usage_liters": round(rng.uniform(0.1, 5.0), 1),
                        "waste_kg": round(rng.uniform(0.005, 0.5), 3),
                        "recycled_content_pct": round(rng.uniform(5, 40), 1),
                    },
                    "files": [
                        {"type": "cad", "name": f"{machine.lower()}_layout.step", "url": f"s3://dpp-files/cad/{machine.lower()}.step", "size_mb": round(rng.uniform(2, 30), 1)},
                        {"type": "inspection", "name": f"qc_report_{dpp_counter:05d}.pdf", "url": f"s3://dpp-files/reports/qc_{dpp_counter:05d}.pdf", "size_mb": round(rng.uniform(0.2, 3.0), 1)},
                    ],
                    "compliance": {
                        "eu_espr": True,
                        "reach": True,
                        "iso_9001": True,
                        "certifications": ["CE", "ISO 14001"],
                    },
                    "lineage": {
                        "upstream_dpps": [],
                        "downstream_dpps": [],
                        "related_lots": [],
                    },
                }

                # Collect lot IDs for lineage
                for step in route_steps:
                    for lot in step["input_lots"]:
                        record["lineage"]["related_lots"].append(lot["lot_id"])

                records.append(record)

        # Build lineage links: connect sequential DPPs from same product
        product_groups: dict[str, list[dict]] = {}
        for r in records:
            pid = r["product_id"]
            product_groups.setdefault(pid, []).append(r)

        for pid, group in product_groups.items():
            group.sort(key=lambda x: x["production"]["date"])
            for i in range(1, len(group)):
                group[i]["lineage"]["upstream_dpps"].append(group[i - 1]["dpp_id"])
                group[i - 1]["lineage"]["downstream_dpps"].append(group[i]["dpp_id"])

        all_dpps[cid] = records

    return all_dpps


# ---------------------------------------------------------------------------
# Initialize
# ---------------------------------------------------------------------------
_DPP_DATA: dict[str, list[dict]] = _generate_all_dpps()

# Build indexes
_DPP_BY_ID: dict[str, dict] = {}
for _cid, _records in _DPP_DATA.items():
    for _r in _records:
        _DPP_BY_ID[_r["dpp_id"]] = _r

# Pre-compute embeddings for search
_DPP_EMBEDDINGS: dict[str, list[float]] = {}
for _cid, _records in _DPP_DATA.items():
    for _r in _records:
        search_text = f"{_r['product_name']} {_r['production']['line']} {_r['production']['machine']}"
        _DPP_EMBEDDINGS[_r["dpp_id"]] = make_embedding(search_text)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def get_dpp_customers() -> list[dict]:
    """Return DPP manufacturers with stats."""
    result = []
    for c in DPP_CUSTOMERS:
        cid = c["id"]
        records = _DPP_DATA.get(cid, [])
        pass_count = sum(1 for r in records if r["quality"]["inspection_result"] == "pass")
        anomaly_count = sum(1 for r in records if r["quality"]["anomaly_detected"])
        avg_energy = round(sum(r["sustainability"]["energy_kwh"] for r in records) / max(len(records), 1), 1)
        result.append({
            "id": cid,
            "name": c["name"],
            "facility": c["facility"],
            "country": c["country"],
            "total_dpps": len(records),
            "pass_rate": round(pass_count / max(len(records), 1) * 100, 1),
            "avg_energy_kwh": avg_energy,
            "anomaly_count": anomaly_count,
            "lines": len(c["lines"]),
        })
    return result


def get_dashboard(customer: str) -> dict:
    """Dashboard stats for a manufacturer."""
    records = _DPP_DATA.get(customer, [])
    if not records:
        return {"error": "Customer not found"}

    pass_count = sum(1 for r in records if r["quality"]["inspection_result"] == "pass")
    fail_count = sum(1 for r in records if r["quality"]["inspection_result"] == "fail")
    anomaly_count = sum(1 for r in records if r["quality"]["anomaly_detected"])
    total_energy = sum(r["sustainability"]["energy_kwh"] for r in records)
    total_carbon = sum(r["sustainability"]["carbon_footprint_kg"] for r in records)

    # By product breakdown
    by_product: dict[str, dict] = {}
    for r in records:
        pid = r["product_id"]
        if pid not in by_product:
            by_product[pid] = {"name": r["product_name"], "count": 0, "pass": 0, "anomalies": 0}
        by_product[pid]["count"] += 1
        if r["quality"]["inspection_result"] == "pass":
            by_product[pid]["pass"] += 1
        if r["quality"]["anomaly_detected"]:
            by_product[pid]["anomalies"] += 1

    return {
        "total_dpps": len(records),
        "pass_count": pass_count,
        "fail_count": fail_count,
        "pass_rate": round(pass_count / max(len(records), 1) * 100, 1),
        "anomaly_count": anomaly_count,
        "avg_energy_kwh": round(total_energy / max(len(records), 1), 1),
        "total_carbon_kg": round(total_carbon, 1),
        "by_product": list(by_product.values()),
    }


def list_dpps(
    customer: str,
    page: int = 1,
    per_page: int = 20,
    sort: str = "date",
    filters: dict | None = None,
) -> dict:
    """Paginated DPP list with optional filters."""
    records = list(_DPP_DATA.get(customer, []))
    if not records:
        return {"items": [], "total": 0, "page": 1, "pages": 0}

    # Apply filters
    if filters:
        if filters.get("anomaly_only"):
            records = [r for r in records if r["quality"]["anomaly_detected"]]
        if filters.get("product_id"):
            records = [r for r in records if r["product_id"] == filters["product_id"]]
        if filters.get("status"):
            records = [r for r in records if r["quality"]["inspection_result"] == filters["status"]]

    # Sort
    sort_keys = {
        "date": lambda r: r["production"]["date"],
        "product": lambda r: r["product_name"],
        "cam_score": lambda r: r["quality"]["cam_score"],
        "energy": lambda r: r["sustainability"]["energy_kwh"],
    }
    sort_fn = sort_keys.get(sort, sort_keys["date"])
    records.sort(key=sort_fn, reverse=(sort == "date"))

    # Paginate
    total = len(records)
    pages = max(1, (total + per_page - 1) // per_page)
    page = max(1, min(page, pages))
    start = (page - 1) * per_page
    items = records[start : start + per_page]

    # Slim items for list view
    slim_items = []
    for r in items:
        slim_items.append({
            "dpp_id": r["dpp_id"],
            "product_name": r["product_name"],
            "product_id": r["product_id"],
            "date": r["production"]["date"],
            "machine": r["production"]["machine"],
            "line": r["production"]["line"],
            "status": r["production"]["status"],
            "inspection": r["quality"]["inspection_result"],
            "cam_score": r["quality"]["cam_score"],
            "anomaly": r["quality"]["anomaly_detected"],
            "energy_kwh": r["sustainability"]["energy_kwh"],
            "carbon_kg": r["sustainability"]["carbon_footprint_kg"],
        })

    return {"items": slim_items, "total": total, "page": page, "pages": pages}


def get_dpp_detail(dpp_id: str) -> dict | None:
    """Full DPP record with all sub-data."""
    return _DPP_BY_ID.get(dpp_id)


def get_lineage(dpp_id: str) -> dict:
    """Lineage graph: nodes + edges."""
    record = _DPP_BY_ID.get(dpp_id)
    if not record:
        return {"nodes": [], "edges": []}

    nodes = [{"id": dpp_id, "type": "current", "label": f"{record['product_name']}\n{dpp_id}"}]
    edges = []

    for up_id in record["lineage"]["upstream_dpps"]:
        up = _DPP_BY_ID.get(up_id)
        if up:
            nodes.append({"id": up_id, "type": "upstream", "label": f"{up['product_name']}\n{up_id}"})
            edges.append({"from": up_id, "to": dpp_id, "relation": "produces"})

    for dn_id in record["lineage"]["downstream_dpps"]:
        dn = _DPP_BY_ID.get(dn_id)
        if dn:
            nodes.append({"id": dn_id, "type": "downstream", "label": f"{dn['product_name']}\n{dn_id}"})
            edges.append({"from": dpp_id, "to": dn_id, "relation": "feeds_into"})

    for lot_id in record["lineage"]["related_lots"]:
        nodes.append({"id": lot_id, "type": "lot", "label": lot_id})
        edges.append({"from": lot_id, "to": dpp_id, "relation": "input_material"})

    return {"nodes": nodes, "edges": edges}


def search_dpps(query: str, customer: str) -> list[dict]:
    """Search DPPs by product name, lot ID, operator, DPP ID."""
    records = _DPP_DATA.get(customer, [])
    if not records:
        return []

    q_lower = query.lower()
    results = []

    for r in records:
        # Direct ID match
        if q_lower in r["dpp_id"].lower():
            results.append({"dpp_id": r["dpp_id"], "product_name": r["product_name"],
                           "date": r["production"]["date"], "match_type": "dpp_id", "score": 100})
            continue

        # Lot match
        lot_match = False
        for step in r["route_steps"]:
            for lot in step["input_lots"]:
                if q_lower in lot["lot_id"].lower() or q_lower in lot["material"].lower():
                    results.append({"dpp_id": r["dpp_id"], "product_name": r["product_name"],
                                   "date": r["production"]["date"], "match_type": "lot", "score": 90,
                                   "matched_lot": lot["lot_id"]})
                    lot_match = True
                    break
            if lot_match:
                break
        if lot_match:
            continue

        # Product name / operator fuzzy
        search_text = f"{r['product_name']} {r['production']['operator_name']} {r['production']['machine']}"
        if q_lower in search_text.lower():
            results.append({"dpp_id": r["dpp_id"], "product_name": r["product_name"],
                           "date": r["production"]["date"], "match_type": "text", "score": 80})

    results.sort(key=lambda x: x["score"], reverse=True)
    return results[:20]
