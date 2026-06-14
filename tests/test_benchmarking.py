import pytest
from services.benchmark_service import BenchmarkService
from core.database import SessionLocal, GlobalBenchmark, init_db
import numpy as np

@pytest.fixture(scope="module")
def db():
    init_db()
    session = SessionLocal()
    yield session
    session.close()

def test_benchmark_exact_match(db):
    service = BenchmarkService(db=db)
    results = {
        "marketing_kpis": {
            "ScrollStopRate": [70.0, 70.0],
            "PurchaseIntent": [50.0, 50.0]
        }
    }

    # Meta D2C exact match
    report = service.get_performance_report(results, "D2C", "Meta", "video")

    assert report["ratings"]["ScrollStopRate"]["benchmark"] == 65.0
    assert report["ratings"]["ScrollStopRate"]["rating"] == "Above Average" # (70-65)/65 = 7.6%
    assert report["context"]["matched_industry"] == "D2C"
    assert report["context"]["matched_platform"] == "Meta"

def test_benchmark_platform_fallback(db):
    service = BenchmarkService(db=db)
    results = {
        "marketing_kpis": {
            "ScrollStopRate": [70.0, 70.0]
        }
    }

    # Non-existent industry on Meta should fallback to Meta (which is seeded with D2C for Meta)
    # Actually, my _find_benchmark logic:
    # 2. Platform + Media (Across all industries) -> This matches the first Meta video benchmark found.

    report = service.get_performance_report(results, "Luxury", "Meta", "video")
    assert report["ratings"]["ScrollStopRate"]["benchmark"] == 65.0
    assert report["context"]["matched_platform"] == "Meta"

def test_benchmark_global_fallback(db):
    service = BenchmarkService(db=db)
    results = {
        "marketing_kpis": {
            "ScrollStopRate": [55.0, 55.0]
        }
    }

    # Unknown everything
    report = service.get_performance_report(results, "Unknown", "Unknown", "video")
    assert report["ratings"]["ScrollStopRate"]["benchmark"] == 50.0
    assert report["ratings"]["ScrollStopRate"]["rating"] == "Above Average" # (55-50)/50 = 10%
    assert report["context"]["matched_industry"] == "Global"

def test_assign_rating():
    service = BenchmarkService()
    assert service._assign_rating(25) == "Elite"
    assert service._assign_rating(10) == "Above Average"
    assert service._assign_rating(0) == "Average"
    assert service._assign_rating(-10) == "Below Average"
    assert service._assign_rating(-25) == "At Risk"
