# Import relevant functionality
"""
from langchain.chat_models import init_chat_model
from langchain_tavily import TavilySearch
from langgraph.checkpoint.memory import MemorySaver
from langgraph.prebuilt import create_react_agent

# Create the agent
memory = MemorySaver()
model = init_chat_model("anthropic:claude-3-5-sonnet-latest")
search = TavilySearch(max_results=2)
tools = [search]
agent_executor = create_react_agent(model, tools, checkpointer=memory)

# Use the agent
config = {"configurable": {"thread_id": "abc123"}}

input_message = {
    "role": "user",
    "content": "Hi, I'm Bob and I live in SF.",
}
for step in agent_executor.stream(
    {"messages": [input_message]}, config, stream_mode="values"
):
    step["messages"][-1].pretty_print()

    """

"""

# ai_agent_evaluator.py

# -----------------------
# Imports
from langchain.chat_models import ChatOpenAI
from langchain.chains import LLMChain
from langchain.prompts import PromptTemplate
from langgraph.checkpoint.memory import MemorySaver
from langgraph.prebuilt import create_react_agent
from langchain.agents import Tool

# -----------------------
# Step 1: Set up memory
memory = MemorySaver()

# -----------------------
# Step 2: Initialize OpenAI Chat model
# Make sure your OPENAI_API_KEY is set in environment
model = ChatOpenAI(model_name="gpt-3.5-turbo", temperature=0)

# -----------------------
# Step 3: Define prompt template for defining words
prompt = PromptTemplate(
    input_variables=["word"],
    template="Define the word: {word}"
)

# -----------------------
# Step 4: Create the LLMChain
define_chain = LLMChain(llm=model, prompt=prompt)

# -----------------------
# Step 5: Wrap in a Tool for the agent
define_tool = Tool(
    name="DefineWord",
    func=lambda word: define_chain.run(word),
    description="Use this tool to define a word given by the user."
)

# -----------------------
# Step 6: Create the agent
agent_executor = create_react_agent(
    model,
    tools=[define_tool],
    checkpointer=memory
)

# -----------------------
# Step 7: Get user input from terminal
word = input("Enter a word to define: ")

input_message = {
    "role": "user",
    "content": f"Define the word '{word}'."
}

config = {"configurable": {"thread_id": "eval_001"}}

# -----------------------
# Step 8: Run the agent and print the output
for step in agent_executor.stream(
    {"messages": [input_message]}, config, stream_mode="values"
):
    step["messages"][-1].pretty_print()
"""

"""
import os
import sys
#from config import Config
from langchain_community.chat_models import ChatOpenAI
from langchain.agents import initialize_agent, Tool
from langchain.prompts import PromptTemplate
from langchain.chains import LLMChain

# Ensure OpenAI API key is set
# os.environ["OPENAI_API_KEY"] = "sk-..."  # Already set in env

# Get word from terminal argument
if len(sys.argv) < 2:
    print("Usage: python ai_agent_evaluator.py <word>")
    sys.exit(1)

word = sys.argv[1]

# Initialize OpenAI chat model
#model = ChatOpenAI(model_name="gpt-3.5-turbo", temperature=0, openai_api_key=Config.OPENAI_API_KEY )
model = ChatOpenAI(
    model_name="gpt-3.5-turbo",
    temperature=0,
    openai_api_key=os.environ.get("OPENAI_API_KEY")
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


import sys
from config import Config
from langchain_community.chat_models import ChatAnthropic  # Gemini chat model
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
