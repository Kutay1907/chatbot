from __future__ import annotations
"""
Wasabi Mock Database — 5000 Assets, 3 Customers.

Generates a deterministic, realistic IoT asset hierarchy:
  Customer → Plant → Device → Sensor

Each asset has a pre-computed mock embedding for hybrid scoring.
"""

import hashlib
import math
import random
import statistics
from datetime import datetime, timedelta, timezone
from typing import Any

from .shared import make_embedding, embed_query, hybrid_score, HYBRID_THRESHOLD

# ---------------------------------------------------------------------------
# Customer Definitions
# ---------------------------------------------------------------------------
CUSTOMERS: list[dict[str, Any]] = [
    {
        "id": "cust_70",
        "name": "Wasabi 1st OC",
        "city": "Berlin",
        "country": "DE",
        "plants": [
            {"name": "Energy Plant Berlin", "code": "EPB"},
            {"name": "Logistics Center Berlin", "code": "LCB"},
        ],
    },
    {
        "id": "cust_85",
        "name": "AutoParts GmbH",
        "city": "Munich",
        "country": "DE",
        "plants": [
            {"name": "Stamping Line Munich", "code": "SLM"},
            {"name": "Paint Shop Munich", "code": "PSM"},
            {"name": "Assembly Hall Munich", "code": "AHM"},
        ],
    },
    {
        "id": "cust_92",
        "name": "SteelWorks AG",
        "city": "Hamburg",
        "country": "DE",
        "plants": [
            {"name": "Blast Furnace Alpha", "code": "BFA"},
            {"name": "Rolling Mill 1", "code": "RM1"},
            {"name": "Rolling Mill 2", "code": "RM2"},
            {"name": "Heat Treatment Center", "code": "HTC"},
            {"name": "Quality Lab Hamburg", "code": "QLH"},
        ],
    },
]

# ---------------------------------------------------------------------------
# Device & Sensor Templates
# ---------------------------------------------------------------------------
DEVICE_TEMPLATES: list[dict[str, Any]] = [
    {"name": "Cooling Water System", "code": "CWS"},
    {"name": "Hydraulic Press", "code": "HYP"},
    {"name": "Conveyor Belt", "code": "CVB"},
    {"name": "Welding Robot", "code": "WLR"},
    {"name": "CNC Mill", "code": "CNC"},
    {"name": "Lathe Machine", "code": "LTH"},
    {"name": "Grinding Machine", "code": "GRD"},
    {"name": "Injection Molding", "code": "IJM"},
    {"name": "Air Compressor", "code": "CMP"},
    {"name": "Industrial Boiler", "code": "BLR"},
    {"name": "Chiller Unit", "code": "CHL"},
    {"name": "Power Transformer", "code": "TRF"},
    {"name": "Motor Drive", "code": "MTD"},
    {"name": "PLC Controller", "code": "PLC"},
    {"name": "SCADA Gateway", "code": "SCA"},
    {"name": "Paint Spray Robot", "code": "PSR"},
    {"name": "Furnace Module", "code": "FNM"},
    {"name": "Quench Tank", "code": "QNT"},
    {"name": "Rolling Stand", "code": "RST"},
    {"name": "Inspection Camera", "code": "ICM"},
]

SENSOR_TEMPLATES: list[tuple[str, str, list[float]]] = [
    ("temperature", "°C", [20, 120]),
    ("pressure", "bar", [1, 250]),
    ("flow rate", "L/min", [5, 200]),
    ("vibration", "mm/s", [0, 15]),
    ("current", "A", [0, 400]),
    ("voltage", "V", [200, 480]),
    ("power consumption", "kW", [0, 500]),
    ("speed", "RPM", [0, 3000]),
    ("humidity", "%", [20, 90]),
    ("level", "%", [0, 100]),
    ("energy consumed", "kWh", [0, 1000]),
    ("torque", "Nm", [0, 500]),
    ("position", "mm", [0, 1000]),
    ("force", "kN", [0, 5000]),
    ("efficiency", "%", [50, 100]),
    ("outlet temperature", "°C", [15, 40]),
    ("inlet temperature", "°C", [8, 25]),
    ("oil temperature", "°C", [30, 65]),
    ("bearing temperature", "°C", [30, 90]),
    ("power factor", "", [0.75, 0.99]),
    ("frequency", "Hz", [49, 51]),
    ("THD", "%", [0, 8]),
    ("OEE", "%", [60, 95]),
    ("availability", "%", [75, 100]),
    ("reject rate", "%", [0, 8]),
    ("cycle time", "sec", [8, 120]),
]

# ---------------------------------------------------------------------------
# Asset Generation (deterministic)
# ---------------------------------------------------------------------------
_sk_counter: int = 0


def _next_sk() -> str:
    global _sk_counter
    _sk_counter += 1
    return f"fk_{1771407023000 + _sk_counter}"


def _generate_all_assets() -> dict[str, list[dict[str, Any]]]:
    """Generate 5000 assets across all customers deterministically."""
    global _sk_counter
    _sk_counter = 0

    # Target: ~5000 total.  Distribute proportionally:
    #   cust_70: 2 plants → ~800   (avg ~400/plant)
    #   cust_85: 3 plants → ~1700  (avg ~567/plant)
    #   cust_92: 5 plants → ~2500  (avg ~500/plant)
    plant_targets = {
        "cust_70": [400, 400],
        "cust_85": [560, 570, 570],
        "cust_92": [500, 500, 500, 500, 500],
    }

    all_assets: dict[str, list[dict]] = {}

    for customer in CUSTOMERS:
        cid = customer["id"]
        rng = random.Random(f"wasabi_{cid}_gen_v2")
        customer_assets: list[dict] = []
        targets = plant_targets[cid]

        for pi, plant_def in enumerate(customer["plants"]):
            target_for_plant = targets[pi]
            plant_sk = _next_sk()

            plant = {
                "sk": plant_sk,
                "asset_id": plant_sk,
                "asset_name": plant_def["name"],
                "asset_type": "L",
                "asset_code": plant_def["code"],
                "lsi": "0",
                "parent_name": "(root)",
                "customer_id": cid,
                "state": 1,
            }
            customer_assets.append(plant)

            # Decide how many devices for this plant
            # We need ~target_for_plant sensors total, so devices × sensors/device ≈ target
            # Use 10-15 devices, 8-18 sensors/device
            num_devices = rng.randint(8, 14)
            sensors_per_device_base = max(5, target_for_plant // num_devices)

            device_count = 0
            sensor_total = 0

            device_templates_shuffled = list(DEVICE_TEMPLATES)
            rng.shuffle(device_templates_shuffled)

            for di in range(num_devices):
                tmpl = device_templates_shuffled[di % len(device_templates_shuffled)]
                suffix = f" {di + 1}" if di >= len(device_templates_shuffled) else ""
                device_sk = _next_sk()
                device_name = f"{tmpl['name']}{suffix}"

                device = {
                    "sk": device_sk,
                    "asset_id": device_sk,
                    "asset_name": device_name,
                    "asset_type": "EA",
                    "asset_code": f"{tmpl['code']}{di + 1:02d}",
                    "lsi": plant_sk,
                    "parent_name": plant_def["name"],
                    "customer_id": cid,
                    "state": 1,
                }
                customer_assets.append(device)
                device_count += 1

                # Sensors for this device
                remaining_target = target_for_plant - sensor_total - (num_devices - di - 1) * 5
                num_sensors = min(
                    rng.randint(
                        max(5, sensors_per_device_base - 3),
                        sensors_per_device_base + 5,
                    ),
                    max(5, remaining_target),
                )
                if di == num_devices - 1:
                    # Last device: fill remainder
                    num_sensors = max(5, target_for_plant - sensor_total)

                sensor_templates_shuffled = list(SENSOR_TEMPLATES)
                rng.shuffle(sensor_templates_shuffled)

                for si in range(num_sensors):
                    st = sensor_templates_shuffled[si % len(sensor_templates_shuffled)]
                    sensor_suffix = f" {si // len(sensor_templates_shuffled) + 1}" if si >= len(sensor_templates_shuffled) else ""
                    sensor_sk = _next_sk()

                    sensor = {
                        "sk": sensor_sk,
                        "asset_id": sensor_sk,
                        "asset_name": f"{st[0]}{sensor_suffix}",
                        "asset_type": "EAC",
                        "asset_code": f"{tmpl['code']}{di + 1:02d}_{si:02d}",
                        "lsi": device_sk,
                        "parent_name": device_name,
                        "customer_id": cid,
                        "unit": st[1],
                        "dtype": "float",
                        "range": list(st[2]),
                        "state": 1,
                    }
                    customer_assets.append(sensor)
                    sensor_total += 1

        all_assets[cid] = customer_assets

    return all_assets


# ---------------------------------------------------------------------------
# Initialize — generate once at import time
# ---------------------------------------------------------------------------
_CUSTOMER_ASSETS: dict[str, list[dict]] = _generate_all_assets()

# Pre-compute embeddings
for _cid, _assets in _CUSTOMER_ASSETS.items():
    for _a in _assets:
        _a["embedding"] = make_embedding(_a["asset_name"])

# Build lookup indexes
_ALL_FLAT: list[dict] = []
_BY_SK: dict[str, dict] = {}
for _cid, _assets in _CUSTOMER_ASSETS.items():
    for _a in _assets:
        _ALL_FLAT.append(_a)
        _BY_SK[_a["sk"]] = _a


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def get_customers() -> list[dict]:
    """Return list of customers with asset counts."""
    result = []
    for c in CUSTOMERS:
        cid = c["id"]
        assets = _CUSTOMER_ASSETS.get(cid, [])
        plants = sum(1 for a in assets if a["asset_type"] == "L")
        devices = sum(1 for a in assets if a["asset_type"] == "EA")
        sensors = sum(1 for a in assets if a["asset_type"] == "EAC")
        result.append({
            "id": cid,
            "name": c["name"],
            "city": c["city"],
            "country": c["country"],
            "total_assets": len(assets),
            "plants": plants,
            "devices": devices,
            "sensors": sensors,
        })
    return result


def get_customer_tree(customer_id: str) -> dict:
    """Return hierarchical tree for a customer."""
    assets = _CUSTOMER_ASSETS.get(customer_id, [])
    if not assets:
        return {"plants": []}

    plants_list = [a for a in assets if a["asset_type"] == "L"]
    tree_plants = []

    for plant in plants_list:
        devices = [a for a in assets if a["lsi"] == plant["sk"] and a["asset_type"] == "EA"]
        tree_devices = []

        for device in devices:
            sensors = [a for a in assets if a["lsi"] == device["sk"] and a["asset_type"] == "EAC"]
            tree_devices.append({
                "sk": device["sk"],
                "name": device["asset_name"],
                "code": device["asset_code"],
                "sensor_count": len(sensors),
                "sensors": [
                    {
                        "sk": s["sk"],
                        "name": s["asset_name"],
                        "code": s["asset_code"],
                        "unit": s.get("unit", ""),
                    }
                    for s in sensors
                ],
            })

        tree_plants.append({
            "sk": plant["sk"],
            "name": plant["asset_name"],
            "code": plant["asset_code"],
            "device_count": len(tree_devices),
            "total_sensors": sum(d["sensor_count"] for d in tree_devices),
            "devices": tree_devices,
        })

    return {"plants": tree_plants}


def get_customer_assets(customer_id: str) -> list[dict]:
    """Flat list of all assets for a customer."""
    return _CUSTOMER_ASSETS.get(customer_id, [])


def search_assets(query: str, customer_id: str) -> dict:
    """
    Recursive 3-level hybrid search within a customer's assets.

    Level 1: Plant  (lsi="0")
    Level 2: Device (lsi=best_plant.sk)
    Level 3: Sensor (lsi=best_device.sk)
    """
    assets = _CUSTOMER_ASSETS.get(customer_id, [])
    if not assets:
        return {"found": False, "query": query, "message": "No assets for customer"}

    query_vec = embed_query(query)
    levels: list[dict] = []

    # Level 1: Plants
    plants = [a for a in assets if a["lsi"] == "0"]
    l1 = _score_level(query, query_vec, plants, 1, "Plant")
    levels.append(l1)
    if not l1["selected"]:
        return _no_match(query, levels)

    # Level 2: Devices
    devices = [a for a in assets if a["lsi"] == l1["selected"]["sk"]]
    l2 = _score_level(query, query_vec, devices, 2, "Device")
    levels.append(l2)
    if not l2["selected"]:
        return _no_match(query, levels)

    # Level 3: Sensors
    sensors = [a for a in assets if a["lsi"] == l2["selected"]["sk"]]
    l3 = _score_level(query, query_vec, sensors, 3, "Sensor")
    levels.append(l3)
    if not l3["selected"]:
        return _no_match(query, levels)

    path = " > ".join([
        l1["selected"]["asset_name"],
        l2["selected"]["asset_name"],
        l3["selected"]["asset_name"],
    ])
    confidence = l3["selected"]["score_detail"]["total"]

    return {
        "found": True,
        "query": query,
        "threshold": HYBRID_THRESHOLD,
        "levels": levels,
        "path": path,
        "confidence": round(confidence, 4),
        "selected": {
            "asset_id": l3["selected"]["sk"],
            "sk": l3["selected"]["sk"],
            "asset_name": l3["selected"]["asset_name"],
            "asset_type": l3["selected"]["asset_type"],
            "unit": l3["selected"].get("unit", ""),
            "parent_name": l3["selected"].get("parent_name", ""),
            "score": round(confidence * 100, 1),
        },
    }


def get_asset_by_id(asset_id: str) -> dict | None:
    """Exact lookup by sk."""
    return _BY_SK.get(asset_id)


def get_asset_data(
    asset_id: str,
    time_range: str = "today",
    output_type: str = "stats",
) -> dict:
    """Generate mock time-series data for a sensor."""
    asset = _BY_SK.get(asset_id)
    if not asset:
        return {"error": f"Asset '{asset_id}' not found"}

    now = datetime.now(timezone.utc)
    start, end = _resolve_time_range(now, time_range)
    values, timestamps = _generate_time_series(asset, start, end)
    stats = _compute_stats(values)
    chart_labels, chart_values = _downsample(timestamps, values, max_points=100)

    return {
        "asset_info": {
            "asset_id": asset["sk"],
            "asset_name": asset["asset_name"],
            "unit": asset.get("unit", ""),
            "parent_name": asset.get("parent_name", ""),
            "range": asset.get("range", [0, 100]),
        },
        "time_range": time_range,
        "data_points": len(values),
        "stats": stats,
        "chart_data": {
            "labels": [t.strftime("%Y-%m-%d %H:%M") for t in chart_labels],
            "values": [round(v, 2) for v in chart_values],
            "label": f"{asset['asset_name']} ({asset.get('unit', '')})",
        },
    }


# ---------------------------------------------------------------------------
# Internal Helpers
# ---------------------------------------------------------------------------

def _score_level(query, query_vec, candidates, level_num, level_name):
    if not candidates:
        return {"level": level_num, "name": level_name, "candidates": [], "selected": None, "auto_selected": False}

    if len(candidates) == 1:
        c = candidates[0]
        sd = hybrid_score(query, query_vec, c["asset_name"], c["embedding"])
        scored = {"sk": c["sk"], "asset_name": c["asset_name"], "asset_type": c["asset_type"],
                  "unit": c.get("unit", ""), "parent_name": c.get("parent_name", ""), "score_detail": sd}
        return {"level": level_num, "name": level_name, "candidates": [scored], "selected": scored, "auto_selected": True}

    scored_list = []
    for c in candidates:
        sd = hybrid_score(query, query_vec, c["asset_name"], c["embedding"])
        scored_list.append({
            "sk": c["sk"], "asset_name": c["asset_name"], "asset_type": c["asset_type"],
            "unit": c.get("unit", ""), "parent_name": c.get("parent_name", ""), "score_detail": sd,
        })
    scored_list.sort(key=lambda x: x["score_detail"]["total"], reverse=True)
    best = scored_list[0]
    return {
        "level": level_num, "name": level_name,
        "candidates": scored_list[:10],  # top 10 for UI
        "selected": best,
        "auto_selected": False,
        "below_threshold": best["score_detail"]["total"] < HYBRID_THRESHOLD,
    }


def _no_match(query, levels):
    return {"found": False, "query": query, "threshold": HYBRID_THRESHOLD, "levels": levels,
            "path": None, "confidence": 0, "selected": None, "message": f"No match for '{query}'"}


def _resolve_time_range(now, time_range):
    ranges = {
        "today": (now.replace(hour=0, minute=0, second=0, microsecond=0), now),
        "yesterday": ((now - timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0),
                      now.replace(hour=0, minute=0, second=0, microsecond=0)),
        "last_24h": (now - timedelta(hours=24), now),
        "this_week": (now - timedelta(days=now.weekday()), now),
        "last_7_days": (now - timedelta(days=7), now),
        "this_month": (now.replace(day=1, hour=0, minute=0, second=0, microsecond=0), now),
        "last_30_days": (now - timedelta(days=30), now),
    }
    return ranges.get(time_range, ranges["today"])


def _generate_time_series(asset, start, end, interval_minutes=10):
    seed_str = f"{asset['sk']}_{start.strftime('%Y%m%d')}"
    seed = int(hashlib.md5(seed_str.encode()).hexdigest()[:8], 16)
    rng = random.Random(seed)
    low, high = asset.get("range", [0, 100])
    mid = (low + high) / 2
    amplitude = (high - low) / 2
    values, timestamps = [], []
    current = start
    while current <= end:
        hour_frac = current.hour + current.minute / 60
        daily_cycle = math.sin((hour_frac - 6) * math.pi / 12) * amplitude * 0.3
        noise = rng.gauss(0, amplitude * 0.1)
        value = max(low, min(high, mid + daily_cycle + noise))
        values.append(round(value, 2))
        timestamps.append(current)
        current += timedelta(minutes=interval_minutes)
    return values, timestamps


def _compute_stats(values):
    if not values:
        return {"count": 0, "min": 0, "max": 0, "avg": 0, "median": 0, "std": 0}
    return {
        "count": len(values),
        "min": round(min(values), 2),
        "max": round(max(values), 2),
        "avg": round(statistics.mean(values), 2),
        "median": round(statistics.median(values), 2),
        "std": round(statistics.stdev(values), 2) if len(values) > 1 else 0,
    }


def _downsample(timestamps, values, max_points=100):
    if len(values) <= max_points:
        return timestamps, values
    step = len(values) / max_points
    indices = [int(i * step) for i in range(max_points)]
    return [timestamps[i] for i in indices], [values[i] for i in indices]
