
"""
import sys
from config import Config
#from langchain_community.chat_models import ChatAnthropic  # Gemini chat model
from langchain_anthropic import ChatAnthropic
from langchain.agents import initialize_agent, Tool
from langchain.prompts import PromptTemplate
from langchain.chains import LLMChain

# Get word from terminal argument
if len(sys.argv) < 2:
    print("Usage: python ai_agent.py <word>")
    exit(1)

word = sys.argv[1]

# Initialize Gemini chat model using your config
model = ChatAnthropic(
    model=Config.GEMINI_MODEL,
    temperature=Config.GEMINI_TEMPERATURE,
    max_tokens=Config.GEMINI_MAX_TOKENS,
    api_key=Config.GOOGLE_API_KEY
)

# Create a chain to define words
prompt = PromptTemplate(
    input_variables=["word"],
    template="Define the word '{word}' concisely."
)
define_chain = LLMChain(llm=model, prompt=prompt)

# Wrap chain as a tool
define_tool = Tool(
    name="DefineWord",
    func=define_chain.run,
    description="Use this tool to get the definition of a word."
)

# Initialize an agent with the tool
agent = initialize_agent(
    tools=[define_tool],
    llm=model,
    agent="zero-shot-react-description",
    verbose=True
)

# Run agent with user word
result = agent.run(word)
print(f"\nAgent Result:\n{result}")
"""

"""
import os
import sys
from config import Config
from langchain_anthropic import ChatAnthropic
from langchain.agents import initialize_agent, Tool
from langchain.prompts import PromptTemplate
from langchain.chains import LLMChain

# Ensure environment variables are loaded
# Gemini API key should be in Config.GOOGLE_API_KEY

# Get word from terminal argument
if len(sys.argv) < 2:
    print("Usage: python ai_agents.py <word>")
    sys.exit(1)

word = sys.argv[1]

# Initialize Gemini (Anthropic) chat model
model = ChatAnthropic(
    model=Config.GEMINI_MODEL,
    temperature=Config.GEMINI_TEMPERATURE,
    max_tokens=Config.GEMINI_MAX_TOKENS,
    anthropic_api_key=Config.GOOGLE_API_KEY,  # Gemini API key
    stream=False
)

# Create a chain to define words
prompt = PromptTemplate(
    input_variables=["word"],
    template="Define the word '{word}' concisely."
)
define_chain = LLMChain(llm=model, prompt=prompt)

# Wrap chain as a tool
define_tool = Tool(
    name="DefineWord",
    func=define_chain.run,
    description="Use this tool to get the definition of a word."
)

# Initialize an agent with the tool
agent = initialize_agent(
    tools=[define_tool],
    llm=model,
    agent="zero-shot-react-description",
    verbose=True
)

# Run agent with the user-provided word
result = agent.run(word)
print(f"\nAgent Result:\n{result}")
"""

"""

# ai_agents.py
import sys
from dotenv import load_dotenv
load_dotenv()              # ensure .env loaded if present

from config import Config   # uses your existing Config class
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.prompts import PromptTemplate
from langchain.chains import LLMChain
from langchain.agents import initialize_agent, Tool

# get terminal arg
if len(sys.argv) < 2:
    print("Usage: python ai_agents.py <word>")
    sys.exit(1)
word = sys.argv[1]

# Init Gemini model via LangChain's Google GenAI adapter
model = ChatGoogleGenerativeAI(
    model=Config.GEMINI_MODEL,
    temperature=Config.GEMINI_TEMPERATURE,
    max_tokens=Config.GEMINI_MAX_TOKENS,
    google_api_key=Config.GOOGLE_API_KEY,  # reads from your config
)

# Create a small chain that defines the word
prompt = PromptTemplate(input_variables=["word"],
                        template="Define the word '{word}' concisely.")
define_chain = LLMChain(llm=model, prompt=prompt)

# Wrap the chain as a Tool for the agent
define_tool = Tool(
    name="DefineWord",
    func=define_chain.run,
    description="Returns a concise definition for a given word."
)

# Initialize a LangChain agent that can call the tool
agent = initialize_agent(
    tools=[define_tool],
    llm=model,
    agent="zero-shot-react-description",
    verbose=True
)

# Run the agent on the provided word
result = agent.run(word)
print("\nAgent Result:\n", result)
"""

import sys
from typing import Any, Dict
from dotenv import load_dotenv
load_dotenv()

from config import Config
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.agents import initialize_agent, Tool

def parse_input(text: str) -> Dict[str, Any]:
    text = text.strip()
    parts = [p.strip() for p in text.replace(",", " ").split() if p.strip()]
    out = {}
    for p in parts:
        if "=" in p:
            k, v = p.split("=", 1)
            out[k.strip()] = convert_value(v.strip())
        else:
            if "value" not in out:
                out["value"] = convert_value(p)
    return out

def convert_value(v: str):
    if v.endswith("%"):
        try:
            return float(v[:-1]) / 100.0
        except:
            pass
    try:
        if "." in v:
            return float(v)
        return int(v)
    except:
        pass
    return v

def format_currency(x: float) -> str:
    return "₹{:,.2f}".format(x)

def predict_adjusted_price_tool(user_text: str) -> str:
    args = parse_input(user_text)
    bp = float(args.get("base_price") or 0)
    infl = float(args.get("inflation_rate") or 0)
    dem = float(args.get("demand_index") or 0)
    comp = float(args.get("competition_factor") or 0)
    adjusted = bp * (1 + infl + dem - comp)
    return f"adjusted_price_per_sft: {format_currency(adjusted)}"

def forecast_price_trend_tool(user_text: str) -> str:
    args = parse_input(user_text)
    current = float(args.get("current_price") or 0)
    gr = float(args.get("growth_rate") or 0)
    years = int(args.get("years") or 1)
    prices = [current * ((1 + gr) ** y) for y in range(1, years + 1)]
    return "\n".join([f"Year {i+1}: {format_currency(p)}" for i, p in enumerate(prices)])

def generate_stagewise_price_list_tool(user_text: str) -> str:
    args = parse_input(user_text)
    base = float(args.get("base_price") or 0)
    gr = float(args.get("growth_rate") or 0)
    stages_raw = args.get("stages") or 1
    if isinstance(stages_raw, int):
        stages = [f"stage_{i+1}" for i in range(stages_raw)]
    elif isinstance(stages_raw, str):
        stages = [s.strip() for s in stages_raw.split(",") if s.strip()]
    else:
        stages = list(stages_raw)
    result = {name: format_currency(base * ((1 + gr) ** idx)) for idx, name in enumerate(stages)}
    return "\n".join([f"{k}: {v}" for k, v in result.items()])

def calculate_expected_revenue_tool(user_text: str) -> str:
    args = parse_input(user_text)
    units = args.get("units_sold_per_stage") or args.get("units") or []
    if isinstance(units, str):
        units = [int(u.strip()) for u in units.split(",") if u.strip()]
    sw_text = user_text
    stage_prices = generate_stagewise_price_list_tool(sw_text)
    price_map = {}
    for line in stage_prices.splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            price_map[k.strip()] = float(v.replace("₹", "").replace(",", ""))
    total = sum(price_map[k] * (units[i] if i < len(units) else 0) for i, k in enumerate(price_map))
    return f"expected_revenue: {format_currency(total)}"

tools = [
    Tool(name="predict_adjusted_price", func=predict_adjusted_price_tool,
         description="Compute adjusted price per sft. Input: base_price, inflation_rate, demand_index, competition_factor."),
    Tool(name="forecast_price_trend", func=forecast_price_trend_tool,
         description="Forecast price for given years. Input: current_price, growth_rate, years."),
    Tool(name="generate_stagewise_price_list", func=generate_stagewise_price_list_tool,
         description="Generate price per construction stage. Input: base_price, growth_rate, stages."),
    Tool(name="calculate_expected_revenue", func=calculate_expected_revenue_tool,
         description="Calculate expected revenue from stagewise prices and units. Input: base_price, growth_rate, stages, units_sold_per_stage."),
]

model = ChatGoogleGenerativeAI(
    model=Config.GEMINI_MODEL,
    temperature=Config.GEMINI_TEMPERATURE,
    max_tokens=Config.GEMINI_MAX_TOKENS,
    google_api_key=Config.GOOGLE_API_KEY,
)

agent = initialize_agent(
    tools=tools,
    llm=model,
    agent="zero-shot-react-description",
    verbose=True,
)

if len(sys.argv) < 2:
    print("Usage: python ai_agents.py \"<instruction>\"")
    exit(1)

user_input = " ".join(sys.argv[1:])
print(f"> User input: {user_input}\n")
output = agent.run(user_input)
print("\nAgent Result:\n", output)
