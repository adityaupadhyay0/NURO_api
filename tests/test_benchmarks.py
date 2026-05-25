import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from core.database import Base, GlobalBenchmark
from services.benchmark_service import BenchmarkService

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
            scroll_stop_rate=70.0, purchase_intent=60.0, clarity_score=80.0,
            viral_potential=50.0, winning_probability=65.0
        ),
        GlobalBenchmark(
            industry="Global", platform="All", media_type="video",
            scroll_stop_rate=50.0, purchase_intent=40.0, clarity_score=70.0,
            viral_potential=40.0, winning_probability=50.0
        ),
        GlobalBenchmark(
            industry="SaaS", platform="All", media_type="url",
            scroll_stop_rate=40.0, purchase_intent=50.0, clarity_score=90.0,
            viral_potential=20.0, winning_probability=60.0
        )
    ]
    session.add_all(benchmarks)
    session.commit()

    yield session
    session.close()

def test_benchmark_exact_match(db_session):
    service = BenchmarkService(db_session)
    bench = service.get_benchmark("D2C", "Meta", "video")
    assert bench is not None
    assert bench.industry == "D2C"
    assert bench.scroll_stop_rate == 70.0

def test_benchmark_fallback_to_global(db_session):
    service = BenchmarkService(db_session)
    # No exact match for Info Products/TikTok/video, should fallback to Global/All/video (step 4 in logic)
    # Actually step 2 is Platform+Media, step 3 is Industry+Media
    # In my seeded test data:
    # Global/All/video matches media_type="video" and industry="Global"
    bench = service.get_benchmark("Info Products", "TikTok", "video")
    assert bench is not None
    assert bench.industry == "Global"
    assert bench.scroll_stop_rate == 50.0

def test_benchmark_fallback_to_industry(db_session):
    service = BenchmarkService(db_session)
    # SaaS/LinkedIn/url -> SaaS/All/url exists in my test data as Industry+Media?
    # Wait, my logic step 3 is industry+media.
    bench = service.get_benchmark("SaaS", "LinkedIn", "url")
    assert bench is not None
    assert bench.industry == "SaaS"
    assert bench.scroll_stop_rate == 40.0

def test_rating_calculation(db_session):
    service = BenchmarkService(db_session)
    # Elite: > 20%
    assert service.calculate_rating(100, 70) == "Elite"
    # Above Average: 5% to 20%
    assert service.calculate_rating(80, 70) == "Above Average"
    # Average: +/- 5%
    assert service.calculate_rating(72, 70) == "Average"
    assert service.calculate_rating(68, 70) == "Average"
    # Below Average: -5% to -20%
    assert service.calculate_rating(60, 70) == "Below Average"
    # At Risk: < -20%
    assert service.calculate_rating(50, 70) == "At Risk"

def test_performance_report(db_session):
    service = BenchmarkService(db_session)
    results = {
        "marketing_kpis": {
            "ScrollStopRate": [85.0, 85.0],
            "PurchaseIntent": [75.0, 75.0],
            "Clarity": [95.0, 95.0],
            "ViralPotential": [65.0, 65.0]
        },
        "winning_probability": 80.0
    }
    audience = {"industry": "D2C", "platform": "Meta"}
    report = service.get_performance_report(results, audience, "video")

    # 85/70 = 1.214... so > 20% -> Elite
    assert report["ratings"]["ScrollStopRate"] == "Elite"
    assert report["ratings"]["PurchaseIntent"] == "Elite" # 75 vs 60 (25%)
    assert report["benchmark_context"]["industry"] == "D2C"
    assert report["comparisons"]["ScrollStopRate"]["current"] == 85.0
    assert report["comparisons"]["ScrollStopRate"]["benchmark"] == 70.0
    assert report["comparisons"]["ScrollStopRate"]["variance"] == 15.0
