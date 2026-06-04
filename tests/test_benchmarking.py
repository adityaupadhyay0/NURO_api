from services.benchmark_service import BenchmarkService
import numpy as np
import pytest
from core.database import SessionLocal, GlobalBenchmark, AnalysisTask, Campaign

@pytest.fixture
def db():
    session = SessionLocal()
    yield session
    session.close()

def test_benchmark_hierarchical_fallback(db):
    service = BenchmarkService(db_session=db)

    # D2C on Meta (Exact Match)
    benchmark = service._find_benchmark("D2C", "Meta", "video")
    assert benchmark.industry == "D2C"
    assert benchmark.platform == "Meta"

    # Test Fallback Logic:
    # SaaS on TikTok -> Matches TikTok/video (Info Products/TikTok/video)
    benchmark = service._find_benchmark("SaaS", "TikTok", "video")
    assert benchmark.platform == "TikTok"
    assert benchmark.industry == "Info Products"

    # RealEstate on LinkedIn -> Matches LinkedIn/video (SaaS/LinkedIn/video)
    benchmark = service._find_benchmark("RealEstate", "LinkedIn", "video")
    assert benchmark.platform == "LinkedIn"
    assert benchmark.industry == "SaaS"

    # RealEstate on YouTube -> Matches Global/video
    benchmark = service._find_benchmark("RealEstate", "YouTube", "video")
    assert benchmark.industry == "Global"

def test_variance_calculation():
    service = BenchmarkService()

    # Elite: > 20%
    res = service._calculate_variance(100, 50)
    assert res["rating"] == "Elite"
    assert res["variance_pct"] == 100.0

    # Above Average: > 5%
    res = service._calculate_variance(55, 50)
    assert res["rating"] == "Above Average"

    # Average: +/- 5%
    res = service._calculate_variance(51, 50)
    assert res["rating"] == "Average"

    # Below Average: < -5%
    res = service._calculate_variance(45, 50)
    assert res["rating"] == "Below Average"

    # At Risk: < -20%
    res = service._calculate_variance(30, 50)
    assert res["rating"] == "At Risk"

def test_performance_report_generation(db):
    service = BenchmarkService(db_session=db)

    task_results = {
        "marketing_kpis": {
            "ScrollStopRate": [40],
            "PurchaseIntent": [25],
            "Clarity": [85],
            "ViralPotential": [20]
        },
        "winning_probability": 50.0
    }
    audience_params = {"industry": "D2C", "platform": "Meta"}

    report = service.get_performance_report(task_results, audience_params, "video")

    assert report is not None
    assert "comparisons" in report
    assert report["context"]["matched_industry"] == "D2C"
    assert "ScrollStopRate" in report["comparisons"]
    assert report["comparisons"]["ScrollStopRate"]["actual"] == 40.0
