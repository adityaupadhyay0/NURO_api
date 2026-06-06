import pytest
from services.benchmark_service import BenchmarkService
from core.database import SessionLocal, init_db, GlobalBenchmark

@pytest.fixture(scope="module")
def db():
    # Ensure DB is initialized and seeded
    init_db()
    session = SessionLocal()
    yield session
    session.close()

def test_hierarchical_fallback_exact(db):
    svc = BenchmarkService(db)
    bench, match_type = svc.get_benchmark("D2C", "Meta", "video")
    assert match_type == "Exact Match"
    assert bench.industry == "D2C"
    assert bench.platform == "Meta"

def test_hierarchical_fallback_platform(db):
    svc = BenchmarkService(db)
    # "NonExistent" industry should fallback to Platform match if Meta exists in global benchmarks
    bench, match_type = svc.get_benchmark("NonExistent", "Meta", "video")
    assert "Platform Match" in match_type
    assert bench.platform == "Meta"

def test_hierarchical_fallback_industry(db):
    svc = BenchmarkService(db)
    # "D2C" on "NonExistent" platform should fallback to Industry match if D2C exists
    bench, match_type = svc.get_benchmark("D2C", "NonExistent", "video")
    assert "Industry Match" in match_type
    assert bench.industry == "D2C"

def test_hierarchical_fallback_global(db):
    svc = BenchmarkService(db)
    bench, match_type = svc.get_benchmark("Unknown", "Unknown", "video")
    assert match_type == "Global Average"
    assert bench.industry == "Global"

def test_rating_calculation(db):
    svc = BenchmarkService(db)
    # Benchmark is 65.0 (D2C/Meta)

    # Elite: > 20% improvement (65 * 1.21 = 78.65)
    rating, var = svc.calculate_rating(80.0, 65.0)
    assert rating == "Elite"

    # Above Average: > 5% improvement (65 * 1.06 = 68.9)
    rating, var = svc.calculate_rating(70.0, 65.0)
    assert rating == "Above Average"

    # Average: +/- 5% (65 * 0.96 = 62.4)
    rating, var = svc.calculate_rating(64.0, 65.0)
    assert rating == "Average"

    # Below Average: > -20% (65 * 0.81 = 52.65)
    rating, var = svc.calculate_rating(55.0, 65.0)
    assert rating == "Below Average"

    # At Risk: < -20% (65 * 0.79 = 51.35)
    rating, var = svc.calculate_rating(40.0, 65.0)
    assert rating == "At Risk"

def test_performance_report_generation(db):
    svc = BenchmarkService(db)
    mock_results = {
        "marketing_kpis": {
            "ScrollStopRate": [70.0, 75.0, 80.0], # Avg: 75.0
            "PurchaseIntent": [40.0, 45.0, 50.0], # Avg: 45.0
            "Clarity": [90.0, 90.0, 90.0],        # Avg: 90.0
            "ViralPotential": [50.0, 50.0, 50.0]  # Avg: 50.0
        },
        "winning_probability": 60.0
    }
    params = {"industry": "D2C", "platform": "Meta"}

    report = svc.get_performance_report(mock_results, params)

    assert "ratings" in report
    assert "benchmarks" in report
    assert report["context"]["match_type"] == "Exact Match"

    # ScrollStopRate benchmark for D2C/Meta is 65.0. Actual is 75.0.
    # Variance = (75-65)/65 = 15.38% -> Above Average
    assert report["ratings"]["ScrollStopRate"]["rating"] == "Above Average"
    assert report["ratings"]["ScrollStopRate"]["variance_pct"] == 15.38
