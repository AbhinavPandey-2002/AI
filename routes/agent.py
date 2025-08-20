# developer/routes/agent.py
from flask import Blueprint, request, jsonify
from slib.logging_module import get_logger
from agents.nl_agent import NLAgent

logger = get_logger(__name__)
agent_bp = Blueprint("agent", __name__)
agent = NLAgent()

@agent_bp.route("/query", methods=["POST"])
def agent_query():
    body = request.get_json() or {}
    q = body.get("query") or body.get("q") or body.get("text")
    if not q:
        return jsonify({"error": "Provide 'query' in JSON body"}), 400
    logger.info("Agent received query: %s", q)
    res = agent.run(q)
    return jsonify(res), 200
