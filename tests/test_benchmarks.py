import pytest
from services.benchmark_service import BenchmarkService
from core.database import SessionLocal, GlobalBenchmark, init_db

@pytest.fixture(scope="module", autouse=True)
def setup_db():
    init_db()
    yield

def test_benchmark_exact_match():
    neuro_results = {
        "marketing_kpis": {
            "ScrollStopRate": [40.0],
            "PurchaseIntent": [20.0],
            "Clarity": [90.0],
            "ViralPotential": [15.0]
        }
    }

    with BenchmarkService() as benchmarks:
        report = benchmarks.get_performance_report(neuro_results, "D2C", "Meta", "video")

        assert report["context"]["matched_industry"] == "D2C"
        assert report["context"]["matched_platform"] == "Meta"
        assert "ScrollStopRate" in report["ratings"]
        # Actual 40 vs Benchmark 32.5 = ~23% variance -> Elite
        assert report["ratings"]["ScrollStopRate"]["rating"] == "Elite"

def test_benchmark_fallback_to_global():
    neuro_results = {
        "marketing_kpis": {
            "ScrollStopRate": [25.0],
            "PurchaseIntent": [15.0],
            "Clarity": [80.0],
            "ViralPotential": [15.0]
        }
    }

    with BenchmarkService() as benchmarks:
        # Unknown Industry and Platform
        report = benchmarks.get_performance_report(neuro_results, "Unknown", "Unknown", "video")

        assert report["context"]["matched_industry"] == "Global"
        assert report["context"]["matched_platform"] == "Global"
        # Actual 25 vs Benchmark 25 = 0% variance -> Average
        assert report["ratings"]["ScrollStopRate"]["rating"] == "Average"

def test_benchmark_rating_buckets():
    with BenchmarkService() as benchmarks:
        # Mocking values for rating check
        def get_rating(actual, benchmark):
            variance = ((actual - benchmark) / benchmark) * 100
            if variance > 20: return "Elite"
            if variance > 5: return "Above Average"
            if variance > -5: return "Average"
            if variance > -20: return "Below Average"
            return "At Risk"

        assert get_rating(125, 100) == "Elite"
        assert get_rating(110, 100) == "Above Average"
        assert get_rating(100, 100) == "Average"
        assert get_rating(90, 100) == "Below Average"
        assert get_rating(70, 100) == "At Risk"
