import pytest
from services.benchmark_service import BenchmarkService
from core.database import SessionLocal, GlobalBenchmark, init_db
import os

@pytest.fixture(scope="module")
def db_session():
    # Ensure DB is initialized and seeded for testing
    init_db()
    db = SessionLocal()
    yield db
    db.close()

def test_hierarchical_fallback_exact(db_session):
    service = BenchmarkService(db=db_session)
    # D2C + Meta + video should be an exact match
    bm = service._find_benchmark("D2C", "Meta", "video")
    assert bm is not None
    assert bm.industry == "D2C"
    assert bm.platform == "Meta"

def test_hierarchical_fallback_platform(db_session):
    service = BenchmarkService(db=db_session)
    # Niche Industry + Meta + video should fallback to Platform match
    bm = service._find_benchmark("Luxury Skincare", "Meta", "video")
    assert bm is not None
    assert bm.platform == "Meta"

def test_hierarchical_fallback_industry(db_session):
    service = BenchmarkService(db=db_session)
    # D2C + Pinterest + video should fallback to Industry match (D2C exists in DB for Meta)
    bm = service._find_benchmark("D2C", "Pinterest", "video")
    assert bm is not None
    assert bm.industry == "D2C"

def test_get_performance_report_logic(db_session):
    service = BenchmarkService(db=db_session)

    mock_results = {
        "marketing_kpis": {
            "ScrollStopRate": [45.0, 55.0], # Mean = 50.0
            "PurchaseIntent": [20.0, 30.0], # Mean = 25.0
            "Clarity": [80.0, 80.0]        # Mean = 80.0
        }
    }
    # For D2C/Meta/video, benchmarks are SSR: 35, PI: 25, Clarity: 75
    # SSR Var: (50-35)/35 = 42.8% -> Elite
    # PI Var: (25-25)/25 = 0% -> Average
    # Clarity Var: (80-75)/75 = 6.6% -> Above Average

    params = {"industry": "D2C", "platform": "Meta"}
    report = service.get_performance_report(mock_results, params, "video")

    assert report is not None
    assert report["comparisons"]["ScrollStopRate"]["rating"] == "Elite"
    assert report["comparisons"]["PurchaseIntent"]["rating"] == "Average"
    assert report["comparisons"]["Clarity"]["rating"] == "Above Average"

def test_rating_logic():
    service = BenchmarkService()
    assert service._get_rating(25) == "Elite"
    assert service._get_rating(10) == "Above Average"
    assert service._get_rating(0) == "Average"
    assert service._get_rating(-10) == "Below Average"
    assert service._get_rating(-25) == "At Risk"
