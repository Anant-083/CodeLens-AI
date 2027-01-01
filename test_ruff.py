import json

from backend.services.ruff_analyzer import RuffAnalyzer


analyzer = RuffAnalyzer()

results = analyzer.analyze("backend")

print(json.dumps(results, indent=2))