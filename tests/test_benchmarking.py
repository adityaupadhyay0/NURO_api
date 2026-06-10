import pytest
from services.benchmark_service import BenchmarkService
from core.database import SessionLocal, GlobalBenchmark, init_db
import numpy as np

@pytest.fixture(scope="module")
def db():
    init_db()
    db = SessionLocal()
    yield db
    db.close()

def test_hierarchical_matching(db):
    service = BenchmarkService(db)

    # Mock results
    results = {
        "marketing_kpis": {
            "ScrollStopRate": [70, 75, 80], # Mean = 75
            "PurchaseIntent": [50, 55, 60], # Mean = 55
            "Clarity": [85, 90, 95],        # Mean = 90
            "ViralPotential": [60, 65, 70]  # Mean = 65
        }
    }

    # 1. Exact Match: Meta - D2C - Video
    # Benchmarks: SSR: 65, PI: 45, Clarity: 80, VP: 50
    report = service.get_performance_report(results, "D2C", "Meta", "video")

    assert report["context"]["matched_industry"] == "D2C"
    assert report["context"]["matched_platform"] == "Meta"

    # SSR: (75-65)/65 = 15.3% -> Above Average
    assert report["ratings"]["ScrollStopRate"]["rating"] == "Above Average"
    assert report["ratings"]["ScrollStopRate"]["variance_pct"] == 15.4 # rounded

    # PI: (55-45)/45 = 22.2% -> Elite
    assert report["ratings"]["PurchaseIntent"]["rating"] == "Elite"

def test_fallback_logic(db):
    service = BenchmarkService(db)
    results = {
        "marketing_kpis": {
            "ScrollStopRate": [60],
            "PurchaseIntent": [40],
            "Clarity": [80],
            "ViralPotential": [45]
        }
    }

    # Fallback to Platform Average (e.g., Unknown Industry on TikTok)
    report = service.get_performance_report(results, "Unknown", "TikTok", "video")
    assert report["context"]["matched_industry"] == "Platform Average"
    assert report["context"]["matched_platform"] == "TikTok"

    # Fallback to Global (Unknown Platform and Industry)
    report = service.get_performance_report(results, "Unknown", "Unknown", "video")
    assert report["context"]["matched_industry"] == "Global"
    assert report["context"]["matched_platform"] == "Global"

def test_rating_assignment():
    service = BenchmarkService(None)
    assert service._get_rating(25) == "Elite"
    assert service._get_rating(10) == "Above Average"
    assert service._get_rating(0) == "Average"
    assert service._get_rating(-10) == "Below Average"
    assert service._get_rating(-30) == "At Risk"
