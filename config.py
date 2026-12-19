import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
if not OPENROUTER_API_KEY:
    raise ValueError("OPENROUTER_API_KEY not found in .env file")

client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=OPENROUTER_API_KEY,
)

# Model selection for each layer
FIREWALL_MODEL = "openai/gpt-4o-mini"
CORE_AGENT_MODEL = "meta-llama/llama-3.1-8b-instruct"
AUDITOR_MODEL = "openai/gpt-4o-mini"