import pytest
from services.benchmark_service import BenchmarkService
from core.database import GlobalBenchmark, SessionLocal, init_db
import os

@pytest.fixture(scope="module")
def db_session():
    # Ensure DB is initialized and seeded
    init_db()
    db = SessionLocal()
    yield db
    db.close()

def test_hierarchical_fallback(db_session):
    with BenchmarkService(db=db_session) as svc:
        # 1. Exact Match (Meta D2C)
        bench = svc._find_benchmark("D2C", "Meta", "video")
        assert bench.industry == "D2C"
        assert bench.platform == "Meta"

        # 2. Platform + Media Fallback (Meta, but different industry)
        bench = svc._find_benchmark("Luxury", "Meta", "video")
        assert bench.industry == "D2C" # Matches the only Meta video benchmark we have
        assert bench.platform == "Meta"

        # 3. Platform + Media Fallback (Preferred over Industry mismatch)
        bench = svc._find_benchmark("SaaS", "TikTok", "video")
        assert bench.platform == "TikTok"
        assert bench.industry == "Info Products" # Matches TikTok benchmark

        # 4. Global Fallback
        bench = svc._find_benchmark("Unknown", "Unknown", "video")
        assert bench.industry == "Global"
        assert bench.platform == "Global"

def test_rating_logic():
    svc = BenchmarkService()

    assert svc._get_rating(25) == "Elite"
    assert svc._get_rating(10) == "Above Average"
    assert svc._get_rating(0) == "Average"
    assert svc._get_rating(-10) == "Below Average"
    assert svc._get_rating(-30) == "At Risk"

def test_get_performance_report(db_session):
    with BenchmarkService(db=db_session) as svc:
        results = {
            "marketing_kpis": {
                "ScrollStopRate": [30.0, 30.0], # Benchmark is 24.5 for Meta D2C
                "PurchaseIntent": [10.0, 10.0], # Benchmark is 12.2
                "Clarity": [90.0, 90.0],        # Benchmark is 85.0
                "ViralPotential": [15.0, 15.0]  # Benchmark is 15.5
            },
            "winning_probability": 70.0        # Benchmark is 65.0
        }
        context = {"industry": "D2C", "platform": "Meta", "media_type": "video"}

        enriched = svc.get_performance_report(results, context)

        assert "benchmark_report" in enriched
        report = enriched["benchmark_report"]

        # SSR: (30 - 24.5) / 24.5 * 100 = 22.4% -> Elite
        assert report["ratings"]["ScrollStopRate"]["rating"] == "Elite"

        # PI: (10 - 12.2) / 12.2 * 100 = -18.0% -> Below Average
        assert report["ratings"]["PurchaseIntent"]["rating"] == "Below Average"

        # WinningProb: (70 - 65) / 65 * 100 = 7.7% -> Above Average
        assert report["ratings"]["WinningProbability"]["rating"] == "Above Average"
