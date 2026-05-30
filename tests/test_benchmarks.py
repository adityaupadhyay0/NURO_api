import pytest
from services.benchmark_service import BenchmarkService
from core.database import SessionLocal, GlobalBenchmark

@pytest.fixture
def bench_service():
    return BenchmarkService()

def test_benchmark_hierarchical_lookup(bench_service):
    # Test Exact Match (Meta D2C Video ScrollStopRate is 72.5)
    val = bench_service.get_benchmark("D2C", "Meta", "video", "ScrollStopRate")
    assert val == 72.5

    # Test Fallback to Global (Non-existent segment)
    val = bench_service.get_benchmark("NicheIndustry", "UnknownPlatform", "video", "ScrollStopRate")
    assert val == 60.0

def test_performance_rating_logic(bench_service):
    # Benchmark is 60.0

    # Elite: > 20% (60 * 1.2 = 72)
    assert bench_service.calculate_rating(75, 60) == "Elite"

    # Above Average: > 5% (60 * 1.05 = 63)
    assert bench_service.calculate_rating(65, 60) == "Above Average"

    # Average: +/- 5%
    assert bench_service.calculate_rating(60, 60) == "Average"
    assert bench_service.calculate_rating(58, 60) == "Average"

    # Below Average: <-5% (60 * 0.95 = 57)
    assert bench_service.calculate_rating(55, 60) == "Below Average"

    # At Risk: <-20% (60 * 0.8 = 48)
    assert bench_service.calculate_rating(40, 60) == "At Risk"

def test_get_performance_report(bench_service):
    mock_results = {
        "marketing_kpis": {
            "ScrollStopRate": [75, 80, 70], # Mean = 75
            "PurchaseIntent": [50, 50, 50]  # Mean = 50
        }
    }
    params = {"industry": "D2C", "platform": "Meta"}

    report = bench_service.get_performance_report(mock_results, params, "video")

    assert "ScrollStopRate" in report["comparisons"]
    assert report["comparisons"]["ScrollStopRate"]["actual"] == 75.0
    assert report["comparisons"]["ScrollStopRate"]["benchmark"] == 72.5
    assert report["comparisons"]["ScrollStopRate"]["rating"] == "Average" # 75 is only ~3.4% above 72.5

    assert "PurchaseIntent" in report["comparisons"]
    assert report["comparisons"]["PurchaseIntent"]["benchmark"] == 68.0
    assert report["comparisons"]["PurchaseIntent"]["rating"] == "At Risk" # 50 is ~26% below 68
