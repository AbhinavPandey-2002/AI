from __future__ import annotations
import json
import math
from typing import Dict, List, Any, Optional, Union


class RealEstatePredictor:
    def __init__(self):
        
        self.unique_in_locality: Optional[float] = None
        self.locality_future: Optional[str] = None
        self.main_source_in_db: Optional[str] = None
        self.credibility_factors: Dict[str, float] = {}

    
    # 1. predict_adjusted_price
    
    def predict_adjusted_price(
        self,
        base_price: float,
        inflation_rate: float,
        demand_index: float,
        competition_factor: float,
    ) -> float:
        
        adjusted_price = base_price * (1 + inflation_rate + demand_index - competition_factor)
        return float(adjusted_price)

    
    # 2. forecast_price_trend
    
    def forecast_price_trend(self, current_price: float, growth_rate: float, years: int) -> List[float]:
        
        if years <= 0:
            return []
        return [float(current_price * (1 + growth_rate) ** year) for year in range(1, years + 1)]

    
    # 3. generate_stagewise_price_list
    
    def generate_stagewise_price_list(self, base_price: float, growth_rate: float, stages: List[str]) -> Dict[str, float]:
       
        result: Dict[str, float] = {}
        for idx, stage in enumerate(stages):
            price = base_price * (1 + growth_rate) ** idx
            result[stage] = float(price)
        return result

    
    # 4. calculate_expected_revenue
    
    def calculate_expected_revenue(self, stagewise_price_list: Dict[str, float], units_sold_per_stage: Dict[str, int]) -> float:
        
        revenue = 0.0
        for stage, price in stagewise_price_list.items():
            units = units_sold_per_stage.get(stage, 0)
            revenue += price * units
        return float(revenue)

    
    # 5. calculate_normalized_realization_price
    
    def calculate_normalized_realization_price(self, net_cash_received: float, total_saleable_area: float) -> float:
        
        if not total_saleable_area:
            return 0.0
        return float(net_cash_received / total_saleable_area)

    
    # 6. simulate_sales_velocity
    
    def simulate_sales_velocity(self, sales_distribution_by_quarter: Union[List[float], Dict[str, float]], total_units: int) -> Dict[str, float]:
      
        result: Dict[str, float] = {}
        if isinstance(sales_distribution_by_quarter, list):
            for i, pct in enumerate(sales_distribution_by_quarter):
                q = f"Q{i+1}"
                result[q] = (pct * total_units) / 100.0
        else:
            for q, pct in sales_distribution_by_quarter.items():
                result[q] = (pct * total_units) / 100.0
        return {k: float(v) for k, v in result.items()}

    
    # 7. generate_cashflow_timeline
    
    def generate_cashflow_timeline(
        self,
        sales_volume_by_quarter: Dict[str, float],
        payment_received_by_stage: Dict[str, float],
        price_per_unit: float,
        monthly_construction_outflow: float,
    ) -> List[Dict[str, Any]]:
     
        timeline: List[Dict[str, Any]] = []
        for q, units in sales_volume_by_quarter.items():
            payment_pct = payment_received_by_stage.get(q, payment_received_by_stage.get("default", 0.0))
            
            if payment_pct > 1:
                payment_pct = payment_pct / 100.0
            inflow = units * payment_pct * price_per_unit
            outflow = 3.0 * monthly_construction_outflow
            gap = float(inflow - outflow)
            timeline.append({"Quarter": q, "Inflow": float(inflow), "Outflow": float(outflow), "Gap": gap})
        return timeline

    
    # 8. recommend_tower_launch_plan
    
    def recommend_tower_launch_plan(self, inventory_absorption: Dict[str, float], launch_threshold_percent: float) -> Dict[str, Any]:
       
        towers = list(inventory_absorption.keys())
        recommendations = []
        for i, tower in enumerate(towers):
            sold_pct = inventory_absorption.get(tower, 0.0)
            if sold_pct >= launch_threshold_percent:
                if i + 1 < len(towers):
                    recommendations.append({"action": f"Launch {towers[i+1]}", "trigger_tower": tower, "sold_pct": float(sold_pct)})
        return {"recommendations": recommendations, "threshold": float(launch_threshold_percent)}

    
    # 9. predict_delay_risk
    
    def predict_delay_risk(self, actual_sales_rate: float, target_sales_rate: float) -> Dict[str, Any]:
       
        if target_sales_rate <= 0:
            return {"delay_score": 0.0, "reason": "No target defined"}
        delay_factor = (target_sales_rate - actual_sales_rate) / target_sales_rate
        delay_score = max(0.0, min(1.0, delay_factor))
        reason = "Sales below target" if delay_score > 0 else "On track"
        return {"delay_score": float(delay_score), "reason": reason}

    
    # 10. evaluate_payment_schemes
    
    def evaluate_payment_schemes(
        self,
        scheme_structures: Dict[str, List[float]],
        sales_velocity: Union[List[float], Dict[str, float]],
        price_per_unit: float,
    ) -> Dict[str, Any]:
       
    
        if isinstance(sales_velocity, dict):
            periods = list(sales_velocity.keys())
            units_list = [sales_velocity[p] for p in periods]
        else:
            units_list = list(sales_velocity)
            periods = [f"P{i+1}" for i in range(len(units_list))]

        scheme_cashflows: Dict[str, float] = {}
        for name, schedule in scheme_structures.items():
            inflow = 0.0
            
            for i, units in enumerate(units_list):
                pct = schedule[i] if i < len(schedule) else 0.0
                if pct > 1:
                    pct = pct / 100.0
                inflow += units * pct * price_per_unit
            scheme_cashflows[name] = float(inflow)

        best = max(scheme_cashflows.items(), key=lambda x: x[1]) if scheme_cashflows else (None, 0.0)
        return {"best_scheme": best[0], "best_inflow": best[1], "scheme_cashflows": scheme_cashflows}

    
    # 11. generate_total_cost
    
    def generate_total_cost(self, construction_cost_per_sft: float, total_area: float, marketing_budget: float, monthly_salary: float, months: int) -> float:
        
        staff = monthly_salary * months
        total_cost = (construction_cost_per_sft * total_area) + marketing_budget + staff
        return float(total_cost)

    
    # 12. compute_roi_and_margin
    
    def compute_roi_and_margin(self, total_revenue: float, total_cost: float) -> Dict[str, float]:
       
        net_margin = total_revenue - total_cost
        roi = (net_margin / total_cost) if total_cost else 0.0
        net_margin_pct = (net_margin / total_revenue * 100.0) if total_revenue else 0.0
        return {"ROI_percent": float(roi * 100.0), "Net_Margin_percent": float(net_margin_pct)}

    
    # 13. check_alert_triggers
    
    def check_alert_triggers(self, sales_percent: float, cash_gap: float, delay_score: float, min_sales: float = 50.0, gap_threshold: float = 100000.0, delay_threshold: float = 0.3) -> Dict[str, Any]:
        
        alerts: List[str] = []
        actions: List[str] = []
        if sales_percent < min_sales:
            alerts.append(f"Sales below minimum threshold: {sales_percent}% < {min_sales}%")
            actions.append("Increase marketing & offers")
        if cash_gap > gap_threshold:
            alerts.append(f"Cash gap exceeded: {cash_gap} > {gap_threshold}")
            actions.append("Review payment schemes / bridge finance")
        if delay_score > delay_threshold:
            alerts.append(f"Delay risk high: {delay_score} > {delay_threshold}")
            actions.append("Assess schedule acceleration or re-plan")

        return {"alerts": alerts, "actions": actions}


    # Context & credibility helpers
    
    def update_context(self, unique_in_locality: Optional[float] = None, locality_future: Optional[str] = None, main_source_in_db: Optional[str] = None, credibility_factors: Optional[Dict[str, float]] = None) -> None:
        if unique_in_locality is not None:
            self.unique_in_locality = unique_in_locality
        if locality_future is not None:
            self.locality_future = locality_future
        if main_source_in_db is not None:
            self.main_source_in_db = main_source_in_db
        if credibility_factors is not None:
            self.credibility_factors.update(credibility_factors)

    def compute_credibility_score(self) -> float:
        
        if not self.credibility_factors:
            return 0.0
        total = sum(self.credibility_factors.values())
        return float(total / len(self.credibility_factors))

    
    # Utility to return a JSON serializable result
    
    def call(self, method_name: str, params: Dict[str, Any]) -> Any:
      
        if not hasattr(self, method_name):
            raise AttributeError(f"Method {method_name} not found")
        method = getattr(self, method_name)
        return method(**params)



# call methods from terminal

def _load_json_from_args(json_str: Optional[str], file_path: Optional[str]) -> Dict[str, Any]:
    if json_str:
        return json.loads(json_str)
    if file_path:
        with open(file_path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def _pretty_print(result: Any) -> None:
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="RealEstatePredictor CLI. Call methods by name with JSON parameters.")
    parser.add_argument("method", help="Method name to call on RealEstatePredictor (e.g., predict_adjusted_price)")
    parser.add_argument("-j", "--json", help='JSON string of parameters, e.g. \'{"base_price":5000,"inflation_rate":0.05,...}\'')
    parser.add_argument("-f", "--file", help="Path to JSON file containing parameters")
    args = parser.parse_args()

    params = _load_json_from_args(args.json, args.file)
    predictor = RealEstatePredictor()
    try:
        result = predictor.call(args.method, params)
        _pretty_print({"method": args.method, "params": params, "result": result})
    except Exception as e:
        _pretty_print({"method": args.method, "params": params, "error": str(e)})
        raise
