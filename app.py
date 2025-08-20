from dotenv import load_dotenv
load_dotenv()

import os
from flask import Flask, jsonify
from flask_cors import CORS
from config import Config
from slib.logging_module import get_logger
from routes.chat import chat_bp
from routes.health import health_bp

from routes.agent import agent_bp


logger = get_logger(__name__)
app = Flask(__name__)

app.register_blueprint(agent_bp, url_prefix="/agent")

logger.info(
    "CONFIG: GOOGLE_API_KEY present=%s, GEMINI_MODEL=%s, OPENAI_API_KEY present=%s",
    bool(Config.GOOGLE_API_KEY),
    Config.GEMINI_MODEL,
    bool(os.getenv("OPENAI_API_KEY")),
)

CORS(
    app,
    origins=["*"],
    methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization", "X-Requested-With"],
)

app.register_blueprint(chat_bp, url_prefix="/chat")
app.register_blueprint(health_bp, url_prefix="/health")


@app.route("/")
def home():
    logger.info("Home accessed")
    return jsonify({"message": "Welcome to Semipi Real Estate Service"}), 200


if __name__ == "__main__":
    logger.info(f"Running on {Config.FLASK_HOST}:{Config.FLASK_PORT} (debug={Config.FLASK_DEBUG})")
    app.run(
        host=Config.FLASK_HOST,
        port=Config.FLASK_PORT,
        debug=Config.FLASK_DEBUG,
        threaded=True,
    )

