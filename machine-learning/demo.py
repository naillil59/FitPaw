"""Run: python demo.py   -- prints a sample seven-day plan."""
import json
from pathlib import Path
from generator import generate_workout

request = json.loads(Path(__file__).with_name("example_request.json").read_text())
print(json.dumps(generate_workout(request), indent=2))
