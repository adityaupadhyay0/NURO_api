import json
from core.database import SessionLocal, AnalysisTask
import sys

task_id = sys.argv[1]
db = SessionLocal()
task = db.query(AnalysisTask).filter(AnalysisTask.id == task_id).first()

if task:
    mock_results = {
        "timestamps": [0, 1, 2],
        "marketing_kpis": {
            "ScrollStopRate": [70, 75, 80],
            "PurchaseIntent": [50, 55, 60],
            "Clarity": [85, 90, 95],
            "ViralPotential": [40, 45, 50]
        },
        "benchmark_report": {
            "ratings": {
                "ScrollStopRate": {"score": 75.0, "benchmark": 65.0, "variance_pct": 15.3, "rating": "Above Average"},
                "PurchaseIntent": {"score": 55.0, "benchmark": 45.0, "variance_pct": 22.2, "rating": "Elite"},
                "Clarity": {"score": 90.0, "benchmark": 80.0, "variance_pct": 12.5, "rating": "Above Average"},
                "ViralPotential": {"score": 45.0, "benchmark": 50.0, "variance_pct": -10.0, "rating": "Below Average"}
            },
            "context": {
                "industry": "D2C",
                "platform": "Meta",
                "media_type": "url",
                "matched_industry": "D2C",
                "matched_platform": "Meta"
            }
        }
    }
    task.results = mock_results
    task.status = "completed"
    task.ai_advice = json.dumps({"summary": "Mocked for verification"})
    db.commit()
    print(f"Task {task_id} mocked successfully.")
else:
    print(f"Task {task_id} not found.")
db.close()
