import os
from pathlib import Path

# Load .env if present
env_file = Path(__file__).parent / ".env"
if env_file.exists():
    for line in env_file.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())

from openai import OpenAI
from memory_defense.evaluation.experiments import ExperimentHarness

api_key = os.environ.get("TINKER_API_KEY")
base_url = os.environ.get("TINKER_BASE_URL", "https://tinker.thinkingmachines.dev/services/tinker-prod/oai/api/v1")

if not api_key:
    raise SystemExit("TINKER_API_KEY not found. Set it in .env or export it in your shell.")

client = OpenAI(api_key=api_key, base_url=base_url)

harness = ExperimentHarness(llm_client=client, model="Qwen/Qwen3-8B")
harness.run_ablation(out_path="local_results.json")
