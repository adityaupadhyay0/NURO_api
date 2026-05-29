import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from core.database import Base, GlobalBenchmark
from services.benchmark_service import BenchmarkService
import numpy as np

# Setup in-memory database for testing
@pytest.fixture
def db_session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()

    # Seed test benchmarks
    benchmarks = [
        GlobalBenchmark(
            industry="D2C", platform="Meta", media_type="video",
            scroll_stop_rate=60.0, purchase_intent=40.0, clarity_score=80.0,
            viral_potential=50.0, winning_probability=55.0
        ),
        GlobalBenchmark(
            industry="Global", platform="Global", media_type="video",
            scroll_stop_rate=50.0, purchase_intent=30.0, clarity_score=70.0,
            viral_potential=40.0, winning_probability=45.0
        )
    ]
    session.add_all(benchmarks)
    session.commit()
    yield session
    session.close()

def test_hierarchical_fallback(db_session):
    svc = BenchmarkService(db_session)

    # 1. Exact Match
    bench, match_type = svc.get_benchmark("D2C", "Meta", "video")
    assert match_type == "Exact Match"
    assert bench.industry == "D2C"

    # 2. Global Fallback
    bench, match_type = svc.get_benchmark("SaaS", "TikTok", "video")
    assert match_type == "Global Media Fallback"
    assert bench.industry == "Global"

def test_performance_rating_calculation(db_session):
    svc = BenchmarkService(db_session)

    # Mock results (Elite performance)
    results = {
        "marketing_kpis": {
            "ScrollStopRate": [80.0, 85.0], # Mean ~82.5 (>+20% of 60)
            "PurchaseIntent": [55.0, 60.0], # Mean ~57.5 (>+20% of 40)
            "Clarity": [90.0, 95.0],
            "ViralPotential": [70.0, 75.0]
        },
        "winning_probability": 75.0
    }

    report = svc.get_performance_report(results, "D2C", "Meta", "video")

    assert report["ratings"]["Scroll-Stop Rate"] == "Elite"
    assert report["ratings"]["Purchase Intent"] == "Elite"
    assert report["variances"]["Scroll-Stop Rate"] > 20

    # Mock results (Below Average)
    results_bad = {
        "marketing_kpis": {
            "ScrollStopRate": [55.0], # ~55 (vs 60) -> -8.3%
            "PurchaseIntent": [35.0],
            "Clarity": [70.0],
            "ViralPotential": [40.0]
        },
        "winning_probability": 40.0
    }
    report_bad = svc.get_performance_report(results_bad, "D2C", "Meta", "video")
    assert report_bad["ratings"]["Scroll-Stop Rate"] == "Below Average"

def test_rating_logic():
    svc = BenchmarkService(None)
    assert svc._assign_rating(0.25) == "Elite"
    assert svc._assign_rating(0.10) == "Above Average"
    assert svc._assign_rating(0.02) == "Average"
    assert svc._assign_rating(-0.10) == "Below Average"
    assert svc._assign_rating(-0.30) == "At Risk"
