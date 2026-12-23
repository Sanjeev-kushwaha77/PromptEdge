"""
Quick manual test: Ollama adapter calls the local Ollama server.

Usage (from backend/):
    python scripts/test_ollama.py
"""

import sys
from pathlib import Path

# Make `app` importable when running this script
BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.providers.ollama_adapter import call_ollama_provider

print("Calling Ollama (llama3.2:1b)...")
response = call_ollama_provider("Say hello in one short sentence.")
print(f"Provider: {response.provider}")
print(f"Model:    {response.model}")
print(f"Content:  {response.content}")