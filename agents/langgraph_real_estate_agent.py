"""
import sys
import os

# Add project root (Desktop/developer) to Python path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from real_estate_predictor import RealEstatePredictor

import json
import logging
from typing import Dict, Any, List, Optional

#from real_estate_predictor import RealEstatePredictor
#from ..real_estate_predictor import RealEstatePredictor
#from real_estate_predictor import RealEstatePredictor
#from developer.real_estate_predictor import RealEstatePredictor


logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

try:
    from langgraph import Graph, Node  
    LANGGRAPH_AVAILABLE = True
except Exception:
    LANGGRAPH_AVAILABLE = False


def validate_params_for_adjusted(params: Dict[str, Any]) -> Optional[List[str]]:
    required = ["base_price", "inflation_rate", "demand_index", "competition_factor"]
    missing = [k for k in required if k not in params]
    return missing if missing else None


def normalize_params(params: Dict[str, Any]) -> Dict[str, float]:
    out: Dict[str, float] = {}
    for k, v in params.items():
        fv = float(v)
        if k in ("inflation_rate", "demand_index", "competition_factor") and abs(fv) > 1:
            fv = fv / 100.0
        out[k] = float(fv)
    return out


def compute_adjusted(predictor: RealEstatePredictor, params: Dict[str, float]) -> float:
    return predictor.predict_adjusted_price(
        base_price=params["base_price"],
        inflation_rate=params["inflation_rate"],
        demand_index=params["demand_index"],
        competition_factor=params["competition_factor"],
    )


def compute_forecast(predictor: RealEstatePredictor, current_price: float, growth_rate: float, years: int) -> List[float]:
    if abs(growth_rate) > 1:
        growth_rate = growth_rate / 100.0
    return predictor.forecast_price_trend(current_price=current_price, growth_rate=growth_rate, years=years)


class LangGraphRealEstateAgent:
    def __init__(self):
        self.predictor = RealEstatePredictor()
        if LANGGRAPH_AVAILABLE:
            try:
                self.graph = self._build_graph()
            except Exception:
                logger.exception("Failed to build LangGraph graph; falling back to pipeline")
                self.graph = None
        else:
            self.graph = None

    def _build_graph(self):
        g = Graph(name="real_estate_agent_graph")
        input_node = Node("input", func=lambda d: d)

        def node_validate(d):
            params = d.get("params") or {k: v for k, v in d.items() if k not in ("intent", "action")}
            missing = validate_params_for_adjusted(params)
            if missing:
                raise ValueError(f"missing fields: {missing}")
            return {"params": params}

        validate_node = Node("validate", func=node_validate)

        def node_normalize(d):
            params = d["params"]
            return {"params": normalize_params(params)}

        normalize_node = Node("normalize", func=node_normalize)

        def node_adjusted(d):
            params = d["params"]
            adj = compute_adjusted(self.predictor, params)
            return {"adjusted_price": float(adj), "params": params}

        adjusted_node = Node("adjusted", func=node_adjusted)

        def node_forecast(d):
            params = d.get("params") or {}
            growth = float(params.get("growth_rate", 0.0))
            years = int(params.get("years", 0))
            forecast = compute_forecast(self.predictor, float(d["adjusted_price"]), growth, years)
            return {"forecast": forecast, "adjusted_price": float(d["adjusted_price"])}

        forecast_node = Node("forecast", func=node_forecast)

        def node_output(d):
            out = {"status": "ok"}
            if "forecast" in d:
                out.update({"adjusted_price": d.get("adjusted_price"), "forecast": d.get("forecast")})
            else:
                out.update({"adjusted_price": d.get("adjusted_price")})
            return out

        output_node = Node("output", func=node_output)
        g.add_node(input_node)
        g.add_node(validate_node)
        g.add_node(normalize_node)
        g.add_node(adjusted_node)
        g.add_node(forecast_node)
        g.add_node(output_node)
        g.add_edge(input_node, validate_node)
        g.add_edge(validate_node, normalize_node)
        g.add_edge(normalize_node, adjusted_node)
        g.add_edge(adjusted_node, forecast_node)
        g.add_edge(forecast_node, output_node)
        return g

    def _pipeline_forecast_from_base(self, request: Dict[str, Any]) -> Dict[str, Any]:
        params = request.get("params") or {k: v for k, v in request.items() if k not in ("intent", "action")}
        missing = validate_params_for_adjusted(params)
        if missing:
            return {"status": "error", "missing_fields": missing}
        norm = normalize_params(params)
        adjusted = compute_adjusted(self.predictor, norm)
        growth = float(params.get("growth_rate", 0.0))
        years = int(params.get("years", 0))
        if abs(growth) > 1:
            growth = growth / 100.0
        forecast = compute_forecast(self.predictor, float(adjusted), growth, years)
        return {"status": "ok", "adjusted_price": float(adjusted), "forecast": forecast}

    def handle(self, request: Dict[str, Any]) -> Dict[str, Any]:
        intent = (request.get("intent") or request.get("action") or "").strip().lower()
        if intent in ("adjusted_price", "predict_adjusted_price"):
            params = request.get("params") or request
            missing = validate_params_for_adjusted(params)
            if missing:
                return {"status": "error", "missing_fields": missing}
            norm = normalize_params(params)
            adj = compute_adjusted(self.predictor, norm)
            return {"status": "ok", "adjusted_price": float(adj)}
        if intent in ("forecast_from_base", "forecast_price_from_base"):
            if self.graph:
                try:
                    res = self.graph.run(request)
                    return res
                except Exception:
                    logger.exception("LangGraph run failed, falling back to pipeline")
            return self._pipeline_forecast_from_base(request)
        if intent in ("forecast", "forecast_price"):
            params = request.get("params") or request
            missing = [k for k in ("current_price", "growth_rate", "years") if k not in params]
            if missing:
                return {"status": "error", "missing_fields": missing}
            growth = float(params["growth_rate"])
            if abs(growth) > 1:
                growth = growth / 100.0
            forecast = self.predictor.forecast_price_trend(float(params["current_price"]), growth, int(params["years"]))
            return {"status": "ok", "forecast": forecast}
        return {"status": "error", "error": "unknown intent"}


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("-j", "--json", help="input JSON string")
    parser.add_argument("-f", "--file", help="json file path")
    args = parser.parse_args()
    if args.json:
        req = json.loads(args.json)
    elif args.file:
        with open(args.file, "r", encoding="utf-8") as fh:
            req = json.load(fh)
    else:
        raise SystemExit("Provide -j or -f")
    agent = LangGraphRealEstateAgent()
    out = agent.handle(req)
    print(json.dumps(out, indent=2, ensure_ascii=False))
"""

"""

import sys
import os

#  Add project root (Desktop/developer) to Python path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from real_estate_predictor import RealEstatePredictor

import json
import logging
from typing import Dict, Any, List, Optional

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

try:
    from langgraph import Graph, Node
    LANGGRAPH_AVAILABLE = True
except Exception:
    LANGGRAPH_AVAILABLE = False


def validate_params_for_adjusted(params: Dict[str, Any]) -> Optional[List[str]]:
    required = ["base_price", "inflation_rate", "demand_index", "competition_factor"]
    missing = [k for k in required if k not in params]
    return missing if missing else None


def normalize_params(params: Dict[str, Any]) -> Dict[str, float]:
    out: Dict[str, float] = {}
    for k, v in params.items():
        fv = float(v)
        if k in ("inflation_rate", "demand_index", "competition_factor") and abs(fv) > 1:
            fv = fv / 100.0
        out[k] = float(fv)
    return out


def compute_adjusted(predictor: RealEstatePredictor, params: Dict[str, float]) -> float:
    return predictor.predict_adjusted_price(
        base_price=params["base_price"],
        inflation_rate=params["inflation_rate"],
        demand_index=params["demand_index"],
        competition_factor=params["competition_factor"],
    )


def compute_forecast(
    predictor: RealEstatePredictor, current_price: float, growth_rate: float, years: int
) -> List[float]:
    if abs(growth_rate) > 1:
        growth_rate = growth_rate / 100.0
    return predictor.forecast_price_trend(
        current_price=current_price, growth_rate=growth_rate, years=years
    )


class LangGraphRealEstateAgent:
    def __init__(self):
        self.predictor = RealEstatePredictor()
        if LANGGRAPH_AVAILABLE:
            try:
                self.graph = self._build_graph()
            except Exception:
                logger.exception("Failed to build LangGraph graph; falling back to pipeline")
                self.graph = None
        else:
            self.graph = None

    def _build_graph(self):
        g = Graph(name="real_estate_agent_graph")
        input_node = Node("input", func=lambda d: d)

        def node_validate(d):
            params = d.get("params") or {k: v for k, v in d.items() if k not in ("intent", "action")}
            missing = validate_params_for_adjusted(params)
            if missing:
                raise ValueError(f"missing fields: {missing}")
            return {"params": params}

        validate_node = Node("validate", func=node_validate)

        def node_normalize(d):
            params = d["params"]
            return {"params": normalize_params(params)}

        normalize_node = Node("normalize", func=node_normalize)

        def node_adjusted(d):
            params = d["params"]
            adj = compute_adjusted(self.predictor, params)
            return {"adjusted_price": float(adj), "params": params}

        adjusted_node = Node("adjusted", func=node_adjusted)

        def node_forecast(d):
            params = d.get("params") or {}
            growth = float(params.get("growth_rate", 0.0))
            years = int(params.get("years", 0))
            forecast = compute_forecast(self.predictor, float(d["adjusted_price"]), growth, years)
            return {"forecast": forecast, "adjusted_price": float(d["adjusted_price"])}

        forecast_node = Node("forecast", func=node_forecast)

        def node_output(d):
            out = {"status": "ok"}
            if "forecast" in d:
                out.update(
                    {"adjusted_price": d.get("adjusted_price"), "forecast": d.get("forecast")}
                )
            else:
                out.update({"adjusted_price": d.get("adjusted_price")})
            return out

        output_node = Node("output", func=node_output)
        g.add_node(input_node)
        g.add_node(validate_node)
        g.add_node(normalize_node)
        g.add_node(adjusted_node)
        g.add_node(forecast_node)
        g.add_node(output_node)
        g.add_edge(input_node, validate_node)
        g.add_edge(validate_node, normalize_node)
        g.add_edge(normalize_node, adjusted_node)
        g.add_edge(adjusted_node, forecast_node)
        g.add_edge(forecast_node, output_node)
        return g

    def _pipeline_forecast_from_base(self, request: Dict[str, Any]) -> Dict[str, Any]:
        params = request.get("params") or {k: v for k, v in request.items() if k not in ("intent", "action")}
        missing = validate_params_for_adjusted(params)
        if missing:
            return {"status": "error", "missing_fields": missing}
        norm = normalize_params(params)
        adjusted = compute_adjusted(self.predictor, norm)
        growth = float(params.get("growth_rate", 0.0))
        years = int(params.get("years", 0))
        if abs(growth) > 1:
            growth = growth / 100.0
        forecast = compute_forecast(self.predictor, float(adjusted), growth, years)
        return {"status": "ok", "adjusted_price": float(adjusted), "forecast": forecast}

    def handle(self, request: Dict[str, Any]) -> Dict[str, Any]:
        intent = (request.get("intent") or request.get("action") or "").strip().lower()
        if intent in ("adjusted_price", "predict_adjusted_price"):
            params = request.get("params") or request
            missing = validate_params_for_adjusted(params)
            if missing:
                return {"status": "error", "missing_fields": missing}
            norm = normalize_params(params)
            adj = compute_adjusted(self.predictor, norm)
            return {"status": "ok", "adjusted_price": float(adj)}
        if intent in ("forecast_from_base", "forecast_price_from_base"):
            if self.graph:
                try:
                    res = self.graph.run(request)
                    return res
                except Exception:
                    logger.exception("LangGraph run failed, falling back to pipeline")
            return self._pipeline_forecast_from_base(request)
        if intent in ("forecast", "forecast_price"):
            params = request.get("params") or request
            missing = [k for k in ("current_price", "growth_rate", "years") if k not in params]
            if missing:
                return {"status": "error", "missing_fields": missing}
            growth = float(params["growth_rate"])
            if abs(growth) > 1:
                growth = growth / 100.0
            forecast = self.predictor.forecast_price_trend(
                float(params["current_price"]), growth, int(params["years"])
            )
            return {"status": "ok", "forecast": forecast}
        return {"status": "error", "error": "unknown intent"}


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("-j", "--json", help="input JSON string")
    parser.add_argument("-f", "--file", help="json file path")
    args = parser.parse_args()

    if args.json:
        try:
            #  Fix JSON parsing for PowerShell escaping issues
            req = json.loads(args.json)
        except json.JSONDecodeError as e:
            print(" Invalid JSON passed with -j:", e)
            sys.exit(1)
    elif args.file:
        with open(args.file, "r", encoding="utf-8") as fh:
            req = json.load(fh)
    else:
        raise SystemExit("Provide -j or -f")

    agent = LangGraphRealEstateAgent()
    out = agent.handle(req)
    print(json.dumps(out, indent=2, ensure_ascii=False))
"""


"""



import sys
import json
from typing import Dict, Any

from langgraph.graph import StateGraph, END

# STATE
class AgentState(Dict[str, Any]):
    pass


# NODES 
def handle_adjusted_price(state: AgentState) -> AgentState:
    params = state["params"]
    base_price = params["base_price"]
    inflation = params.get("inflation_rate", 0)
    demand = params.get("demand_index", 0)
    competition = params.get("competition_factor", 0)

    adjusted_price = base_price * (1 + (inflation + demand - competition) / 100)
    state["result"] = {
        "status": "ok",
        "adjusted_price": adjusted_price
    }
    return state


def handle_forecast_from_base(state: AgentState) -> AgentState:
    params = state["params"]
    base_price = params["base_price"]
    inflation = params.get("inflation_rate", 0)
    demand = params.get("demand_index", 0)
    competition = params.get("competition_factor", 0)
    growth = params.get("growth_rate", 0)
    years = params.get("years", 1)

    # adjusted first
    adjusted_price = base_price * (1 + (inflation + demand - competition) / 100)

    forecast = []
    price = adjusted_price
    for _ in range(years):
        price = price * (1 + growth / 100)
        forecast.append(price)

    state["result"] = {
        "status": "ok",
        "adjusted_price": adjusted_price,
        "forecast": forecast
    }
    return state


# ROUTER 
def router(state: AgentState) -> str:
    intent = state["intent"]
    if intent == "adjusted_price":
        return "adjusted_price"
    elif intent == "forecast_from_base":
        return "forecast_from_base"
    else:
        raise ValueError(f"Unknown intent: {intent}")


# BUILD GRAPH
def build_graph():
    workflow = StateGraph(AgentState)

    workflow.add_node("adjusted_price", handle_adjusted_price)
    workflow.add_node("forecast_from_base", handle_forecast_from_base)

    workflow.set_conditional_entry_point(
        router,
        {
            "adjusted_price": "adjusted_price",
            "forecast_from_base": "forecast_from_base",
        },
    )

    workflow.add_edge("adjusted_price", END)
    workflow.add_edge("forecast_from_base", END)

    return workflow.compile()


# MAIN
if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("-j", "--json", help="JSON input string", required=True)
    args = parser.parse_args()

    try:
        data = json.loads(args.json)
    except json.JSONDecodeError as e:
        print(json.dumps({"status": "error", "message": str(e)}))
        sys.exit(1)

    app = build_graph()
    result = app.invoke(data)
    print(json.dumps(result["result"], indent=2))
"""




import sys
import json
from typing import Dict, Any, TypedDict

from langgraph.graph import StateGraph, END


# STATE 
class AgentState(TypedDict, total=False):
    intent: str
    params: Dict[str, Any]
    result: Dict[str, Any]


# NODES 
def handle_adjusted_price(state: AgentState) -> AgentState:
    params = state.get("params")
    if not params:
        state["result"] = {"status": "error", "message": "Missing params"}
        return state

    base_price = params.get("base_price")
    if base_price is None:
        state["result"] = {"status": "error", "message": "Missing base_price"}
        return state

    inflation = params.get("inflation_rate", 0)
    demand = params.get("demand_index", 0)
    competition = params.get("competition_factor", 0)

    adjusted_price = base_price * (1 + (inflation + demand - competition) / 100)
    state["result"] = {
        "status": "ok",
        "adjusted_price": adjusted_price
    }
    return state


def handle_forecast_from_base(state: AgentState) -> AgentState:
    params = state.get("params")
    if not params:
        state["result"] = {"status": "error", "message": "Missing params"}
        return state

    base_price = params.get("base_price")
    if base_price is None:
        state["result"] = {"status": "error", "message": "Missing base_price"}
        return state

    inflation = params.get("inflation_rate", 0)
    demand = params.get("demand_index", 0)
    competition = params.get("competition_factor", 0)
    growth = params.get("growth_rate", 0)
    years = params.get("years", 1)

    # adjusted first
    adjusted_price = base_price * (1 + (inflation + demand - competition) / 100)

    forecast = []
    price = adjusted_price
    for _ in range(years):
        price = price * (1 + growth / 100)
        forecast.append(price)

    state["result"] = {
        "status": "ok",
        "adjusted_price": adjusted_price,
        "forecast": forecast
    }
    return state


# ROUTER
def router(state: AgentState) -> str:
    intent = state.get("intent")
    if intent == "adjusted_price":
        return "adjusted_price"
    elif intent == "forecast_from_base":
        return "forecast_from_base"
    else:
        raise ValueError(f"Unknown or missing intent: {intent}")


# BUILD GRAPH
def build_graph():
    workflow = StateGraph(AgentState)

    workflow.add_node("adjusted_price", handle_adjusted_price)
    workflow.add_node("forecast_from_base", handle_forecast_from_base)

    workflow.set_conditional_entry_point(
        router,
        {
            "adjusted_price": "adjusted_price",
            "forecast_from_base": "forecast_from_base",
        },
    )

    workflow.add_edge("adjusted_price", END)
    workflow.add_edge("forecast_from_base", END)

    return workflow.compile()


# MAIN 
if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("-j", "--json", help="JSON input string", required=True)
    args = parser.parse_args()

    try:
        data = json.loads(args.json)
    except json.JSONDecodeError as e:
        print(json.dumps({"status": "error", "message": str(e)}))
        sys.exit(1)

    try:
        app = build_graph()
        result = app.invoke(data)
        print(json.dumps(result.get("result", {}), indent=2))
    except Exception as e:
        print(json.dumps({"status": "error", "message": str(e)}))
        sys.exit(1)


