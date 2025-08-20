import re
import logging
from typing import Dict, Any, Tuple, Optional

from real_estate_predictor import RealEstatePredictor

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)


class NLAgent:
   

    def __init__(self):
        self.predictor = RealEstatePredictor()

   
    def detect_intent(self, text: str) -> str:
        t = text.lower()
        if "forecast" in t or "after" in t and "year" in t or "years" in t:
            return "forecast_price_trend"
        if "adjust" in t or "adjusted price" in t or "current price" in t:
            return "predict_adjusted_price"
        if "stage" in t and "price" in t:
            return "generate_stagewise_price_list"
        if "expected revenue" in t or "revenue" in t:
            return "calculate_expected_revenue"
        
        if "price" in t and ("sq" in t or "sqft" in t or "sq ft" in t or "house" in t):
        
            return "predict_adjusted_price"
        return "unknown"

    
    def _find_all_numbers(self, text: str):
        
        nums = re.findall(r"(-?\d+(?:\.\d+)?%?)", text)
        return nums

    def _parse_percent(self, token: str) -> float:
        
        token = token.strip()
        if token.endswith("%"):
            return float(token[:-1]) / 100.0
        fv = float(token)
        if abs(fv) > 1:
            
            return fv / 100.0
        return fv

    def _extract_named_number(self, text: str, name_words) -> Optional[float]:
        
        for w in name_words:
            m = re.search(w + r"[^\d\-]*(-?\d+(?:\.\d+)?%?)", text, re.I)
            if m:
                return float(self._parse_percent(m.group(1)))
        return None

    
    def build_params_for_predict(self, text: str) -> Dict[str, float]:
        
        defaults = {"base_price": None, "inflation_rate": 0.03, "demand_index": 0.02, "competition_factor": 0.01}

        t = text.lower()
        
        m = re.search(r"(?:₹\s?|inr\s?)?(-?\d{3,}(?:\.\d+)?)", text)
        if m:
            defaults["base_price"] = float(m.group(1))

        m2 = re.search(r"base\s*price[^\d\-]*(-?\d+(?:\.\d+)?%?)", text, re.I)
        if m2:
            defaults["base_price"] = float(m2.group(1))

    
        inf = self._extract_named_number(text, ["inflation", "inflation_rate", "inflation rate"])
        if inf is not None:
            defaults["inflation_rate"] = float(inf)

        
        dem = self._extract_named_number(text, ["demand", "demand_index", "demand index"])
        if dem is not None:
            defaults["demand_index"] = float(dem)

        
        comp = self._extract_named_number(text, ["competition", "competition_factor", "competition factor"])
        if comp is not None:
            defaults["competition_factor"] = float(comp)

        
        m3 = re.search(r"(\d+(?:\.\d+)?)\s*(?:sq\.?ft|sqft|sq ft).*?(-?\d{3,}(?:\.\d+)?)", text, re.I)
        if m3 and defaults["base_price"] is None:
            sqft = float(m3.group(1))
            rate = float(m3.group(2))
            defaults["base_price"] = sqft * rate

        if defaults["base_price"] is None:
            
            defaults["base_price"] = 5000.0

        return defaults

    def build_params_for_forecast(self, text: str, use_current_price: float = None) -> Dict[str, Any]:
        
        growth = self._extract_named_number(text, ["growth", "growth_rate", "growth rate"])
        years = None
        m = re.search(r"(\d+)\s+years?", text, re.I)
        if m:
            years = int(m.group(1))
        else:
            m2 = re.search(r"after\s+(\d+)\s+years?", text, re.I)
            if m2:
                years = int(m2.group(1))

        if growth is None:
            growth = 0.05
        if years is None:
            years = 3

        params = {"current_price": use_current_price if use_current_price is not None else 5000.0, "growth_rate": growth, "years": years}
        return params

    
    def run(self, text: str) -> Dict[str, Any]:
        intent = self.detect_intent(text)
        if intent == "unknown":
            return {"error": "I couldn't detect the intent. Try: 'predict price', 'forecast price for X years', or 'adjusted price'."}

        if intent == "predict_adjusted_price":
            params = self.build_params_for_predict(text)
            res = self.predictor.predict_adjusted_price(
                base_price=params["base_price"],
                inflation_rate=params["inflation_rate"],
                demand_index=params["demand_index"],
                competition_factor=params["competition_factor"],
            )
            return {"intent": intent, "params": params, "result": float(res)}

        if intent == "forecast_price_trend":
            
            predict_params = self.build_params_for_predict(text)
            current_price = self.predictor.predict_adjusted_price(
                base_price=predict_params["base_price"],
                inflation_rate=predict_params["inflation_rate"],
                demand_index=predict_params["demand_index"],
                competition_factor=predict_params["competition_factor"],
            )
            fparams = self.build_params_for_forecast(text, use_current_price=float(current_price))
            forecast = self.predictor.forecast_price_trend(
                current_price=fparams["current_price"],
                growth_rate=fparams["growth_rate"],
                years=int(fparams["years"]),
            )
            return {"intent": intent, "base_used": float(current_price), "forecast": forecast, "params": fparams}

        
        return {"error": f"Intent {intent} not yet implemented"}


if __name__ == "__main__":
    import argparse
    import json
    parser = argparse.ArgumentParser()
    parser.add_argument("-q", "--query", help="natural language query", required=False)
    parser.add_argument("-j", "--json", help='explicit call e.g. {"method":"predict_adjusted_price","params":{...}}')
    args = parser.parse_args()

    agent = NLAgent()
    if args.json:
        call = json.loads(args.json)
        method = call.get("method")
        params = call.get("params", {})
        
        out = {"result": agent.predictor.call(method, params)}
    else:
        if not args.query:
            args.query = input("You: ")
        out = agent.run(args.query)
    print(json.dumps(out, indent=2, ensure_ascii=False))
