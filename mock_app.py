from fastapi import FastAPI, UploadFile, File, BackgroundTasks, HTTPException, Depends, status, Request
from pydantic import BaseModel
import os
import uuid
import json
import logging
from datetime import datetime, UTC
from core.database import SessionLocal, AnalysisTask, Campaign, MarketingResult, User
from core.auth import get_db, require_marketer, require_viewer
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

# Configure Logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

app = FastAPI(title="NeuroMark Pro 10x MOCK API")

class AnalysisResponse(BaseModel):
    task_id: str
    status: str

@app.post("/auth/token")
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends()):
    return {"access_token": "mock_token", "token_type": "bearer"}

@app.post("/analyze", response_model=AnalysisResponse)
async def analyze_media(
    background_tasks: BackgroundTasks,
    media_type: str,
    industry: str = "D2C",
    platform: str = "Meta",
    db: Session = Depends(get_db)
):
    task_id = str(uuid.uuid4())
    # Create a completed task immediately with benchmark data
    results = {
        "winning_probability": 82.5,
        "marketing_kpis": {
            "ScrollStopRate": [70, 80, 75],
            "PurchaseIntent": [50, 60, 55],
            "Clarity": [80, 90, 85],
            "ViralPotential": [60, 70, 65]
        },
        "timestamps": [0, 1, 2],
        "benchmark_report": {
            "context": {"industry": industry, "platform": platform, "media_type": media_type},
            "benchmarks": {
                "ScrollStopRate": {"variance_pct": 15.4},
                "PurchaseIntent": {"variance_pct": 22.2},
                "Clarity": {"variance_pct": 0.0},
                "ViralPotential": {"variance_pct": -10.0}
            },
            "ratings": {
                "ScrollStopRate": "Above Average",
                "PurchaseIntent": "Elite",
                "Clarity": "Average",
                "ViralPotential": "Below Average"
            }
        }
    }

    # Campaign lookup or creation
    campaign = db.query(Campaign).filter(Campaign.name == "Default Campaign").first()
    if not campaign:
        campaign = Campaign(name="Default Campaign")
        db.add(campaign)
        db.commit()
        db.refresh(campaign)

    new_task = AnalysisTask(
        id=task_id,
        campaign_id=campaign.id,
        media_type=media_type,
        status="completed",
        results=results,
        audience_industry=industry,
        audience_platform=platform,
        ai_advice=json.dumps({"neuro_intelligence": "Mock Advice", "creative_strategy": "Mock Strategy", "media_buying_plan": "Mock Plan"})
    )
    db.add(new_task)
    db.commit()
    return AnalysisResponse(task_id=task_id, status="completed")

@app.get("/results/{task_id}")
async def get_results(task_id: str, db: Session = Depends(get_db)):
    task = db.query(AnalysisTask).filter(AnalysisTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return {
        "task_id": task.id,
        "status": task.status,
        "data": task.results,
        "ai_advice": task.ai_advice
    }

@app.get("/campaigns")
async def get_campaigns(db: Session = Depends(get_db)):
    return [{"id": 1, "name": "Default Campaign", "task_count": 0}]

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
