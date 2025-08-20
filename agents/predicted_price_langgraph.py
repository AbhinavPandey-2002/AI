import json
import logging
from typing import Dict, Any

from real_estate_predictor import RealEstatePredictor

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)


def node_input(params: Dict[str, Any]) -> Dict[str, Any]:
    return params


def node_validate(params: Dict[str, Any]) -> Dict[str, Any]:
    required = ("base_price", "inflation_rate", "demand_index", "competition_factor")
    for key in required:
        if key not in params:
            raise ValueError(f"missing parameter: {key}")
        try:
            float(params[key])
        except Exception:
            raise ValueError(f"parameter {key} must be numeric")

    inflation = float(params["inflation_rate"])
    if not -1.0 <= inflation <= 1.0:
        raise ValueError("inflation_rate out of expected range (-1..1)")
    return params


def node_normalize(params: Dict[str, Any]) -> Dict[str, float]:
    normalized: Dict[str, float] = {}
    for k, v in params.items():
        fv = float(v)
        if k in ("inflation_rate", "demand_index", "competition_factor") and abs(fv) > 1:
            fv = fv / 100.0
        normalized[k] = float(fv)
    return normalized


def node_compute(params: Dict[str, float]) -> Dict[str, Any]:
    predictor = RealEstatePredictor()
    adjusted = predictor.predict_adjusted_price(
        base_price=params["base_price"],
        inflation_rate=params["inflation_rate"],
        demand_index=params["demand_index"],
        competition_factor=params["competition_factor"],
    )
    return {"adjusted_price": float(adjusted)}


def node_business_rules(computed: Dict[str, Any], input_params: Dict[str, float]) -> Dict[str, Any]:
    adjusted = computed["adjusted_price"]
    notes = []
    base = input_params["base_price"]
    if adjusted > base * 1.2:
        notes.append("Adjusted price > 20% above base — consider market validation.")
    if adjusted < base * 0.9:
        notes.append("Adjusted price < 10% below base — possible discounting opportunity.")
    return {"adjusted_price": adjusted, "notes": notes}


def node_output(final: Dict[str, Any], input_params: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "provider": "RealEstatePredictor",
        "input": input_params,
        "adjusted_price": final["adjusted_price"],
        "notes": final["notes"],
    }


def run_predict_price_agent(params: Dict[str, Any]) -> Dict[str, Any]:
    logger.info("Agent start — input: %s", params)
    inp = node_input(params)
    validated = node_validate(inp)
    normalized = node_normalize(validated)
    computed = node_compute(normalized)
    final = node_business_rules(computed, normalized)
    out = node_output(final, normalized)
    logger.info("Agent done — result: %s", out)
    return out


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Run predict_adjusted_price agent.")
    parser.add_argument("-j", "--json", help="input JSON string")
    parser.add_argument("-f", "--file", help="path to JSON file")
    args = parser.parse_args()

    if args.json:
        params = json.loads(args.json)
    elif args.file:
        with open(args.file, "r", encoding="utf-8") as fh:
            params = json.load(fh)
    else:
        raise SystemExit("Provide -j or -f with JSON inputs")

    result = run_predict_price_agent(params)
    print(json.dumps(result, indent=2, ensure_ascii=False))
