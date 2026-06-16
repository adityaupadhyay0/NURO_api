import pytest
from services.benchmark_service import BenchmarkService
from core.database import SessionLocal, GlobalBenchmark, init_db
import numpy as np

@pytest.fixture(scope="module")
def db():
    # Ensure DB is initialized with benchmarks
    init_db()
    session = SessionLocal()
    yield session
    session.close()

def test_hierarchical_matching_exact(db):
    service = BenchmarkService(db_session=db)
    # Exact match for Meta/D2C/video should exist from seed
    bench = service._find_benchmark("D2C", "Meta", "video")
    assert bench is not None
    assert bench.industry == "D2C"
    assert bench.platform == "Meta"

def test_hierarchical_matching_fallback_platform(db):
    service = BenchmarkService(db_session=db)
    # SaaS/Meta/video doesn't exist, should fallback to Platform (Meta) + Media (video)
    # In our seeds, Meta/video is D2C.
    bench = service._find_benchmark("SaaS", "Meta", "video")
    assert bench is not None
    assert bench.platform == "Meta"
    assert bench.industry == "D2C"

def test_hierarchical_matching_fallback_global(db):
    service = BenchmarkService(db_session=db)
    # Unknown/Unknown/video should fallback to Global Media Average (first video match)
    bench = service._find_benchmark("Unknown", "Unknown", "video")
    assert bench is not None
    assert bench.media_type == "video"

def test_rating_assignment():
    service = BenchmarkService()
    assert service._assign_rating(25) == "Elite"
    assert service._assign_rating(10) == "Above Average"
    assert service._assign_rating(2) == "Average"
    assert service._assign_rating(-2) == "Average"
    assert service._assign_rating(-10) == "Below Average"
    assert service._assign_rating(-25) == "At Risk"

def test_get_performance_report(db):
    service = BenchmarkService(db_session=db)
    # Mock task results
    mock_results = {
        "marketing_kpis": {
            "ScrollStopRate": [30.0], # vs 25.5 (+17.6%) -> Above Average
            "PurchaseIntent": [15.0], # vs 12.0 (+25%) -> Elite
            "Clarity": [85.0],        # vs 85.0 (0%) -> Average
            "ViralPotential": [3.0]    # vs 4.5 (-33.3%) -> At Risk
        },
        "winning_probability": 70.0    # vs 65.0 (+7.6%) -> Above Average
    }

    report = service.get_performance_report(mock_results, "D2C", "Meta", "video")

    assert "ratings" in report
    assert "variances" in report
    assert report["ratings"]["ScrollStopRate"] == "Above Average"
    assert report["ratings"]["PurchaseIntent"] == "Elite"
    assert report["ratings"]["Clarity"] == "Average"
    assert report["ratings"]["ViralPotential"] == "At Risk"
    assert report["ratings"]["WinningProbability"] == "Above Average"

    assert report["variances"]["ScrollStopRate"] == 17.6
    assert report["context"]["matched_industry"] == "D2C"
