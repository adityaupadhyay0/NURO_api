import pytest
from services.benchmark_service import BenchmarkService
from core.database import SessionLocal, GlobalBenchmark, init_db
import os

@pytest.fixture(scope="module")
def db():
    # Setup
    init_db()
    session = SessionLocal()
    yield session
    # Teardown
    session.close()

def test_benchmark_fallback_logic(db):
    service = BenchmarkService(db)

    # Mock results
    results = {
        "marketing_kpis": {
            "ScrollStopRate": [80.0, 80.0],
            "PurchaseIntent": [70.0, 70.0],
            "Clarity": [90.0, 90.0],
            "ViralPotential": [50.0, 50.0]
        }
    }

    # 1. Test Exact Match (Meta - D2C)
    report = service.get_performance_report(results, "D2C", "Meta", "video")
    assert report["context"]["ScrollStopRate"] == "Exact"
    assert report["ratings"]["ScrollStopRate"] in ["Elite", "Above Average", "Average", "Below Average", "At Risk"]

    # 2. Test Platform Fallback (Meta - Unknown Industry)
    report = service.get_performance_report(results, "UnknownIndustry", "Meta", "video")
    assert report["context"]["ScrollStopRate"] == "Platform (Meta)"

    # 3. Test Global Fallback
    report = service.get_performance_report(results, "Unknown", "Unknown", "video")
    assert report["context"]["ScrollStopRate"] == "Global Average"

def test_rating_assignment(db):
    service = BenchmarkService(db)

    # Exact benchmark for D2C Meta is 75.5 for ScrollStopRate
    # Current is 100 (+32% -> Elite)
    results_elite = {"marketing_kpis": {"ScrollStopRate": [100.0]}}
    report = service.get_performance_report(results_elite, "D2C", "Meta", "video")
    assert report["ratings"]["ScrollStopRate"] == "Elite"

    # Current is 75 (-0.6% -> Average)
    results_avg = {"marketing_kpis": {"ScrollStopRate": [75.0]}}
    report = service.get_performance_report(results_avg, "D2C", "Meta", "video")
    assert report["ratings"]["ScrollStopRate"] == "Average"

    # Current is 40 (-47% -> At Risk)
    results_risk = {"marketing_kpis": {"ScrollStopRate": [40.0]}}
    report = service.get_performance_report(results_risk, "D2C", "Meta", "video")
    assert report["ratings"]["ScrollStopRate"] == "At Risk"
