import json

from backend.services.bandit_analyzer import BanditAnalyzer


analyzer = BanditAnalyzer()

results = analyzer.analyze("backend")

print(json.dumps(results, indent=2))