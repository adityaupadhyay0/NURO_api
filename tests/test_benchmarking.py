import pytest
from services.benchmark_service import BenchmarkService
from core.database import GlobalBenchmark, Base
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

@pytest.fixture(scope="module")
def db_session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()

    # Seed data
    benchmarks = [
        GlobalBenchmark(
            industry="D2C", platform="Meta", media_type="video",
            avg_scroll_stop_rate=60, avg_purchase_intent=40,
            avg_clarity=80, avg_viral_potential=50
        ),
        GlobalBenchmark(
            industry="SaaS", platform="LinkedIn", media_type="video",
            avg_scroll_stop_rate=30, avg_purchase_intent=20,
            avg_clarity=90, avg_viral_potential=10
        ),
        GlobalBenchmark(
            industry="Global", platform="Global", media_type="video",
            avg_scroll_stop_rate=50, avg_purchase_intent=35,
            avg_clarity=75, avg_viral_potential=40
        )
    ]
    session.add_all(benchmarks)
    session.commit()
    yield session
    session.close()

def test_hierarchical_match_exact(db_session):
    service = BenchmarkService(db=db_session)
    bench, match_type = service.get_benchmark("D2C", "Meta", "video")
    assert match_type == "Exact Match"
    assert bench.industry == "D2C"
    assert bench.platform == "Meta"

def test_hierarchical_match_platform_fallback(db_session):
    service = BenchmarkService(db=db_session)
    # Industry 'Unknown' should fallback to Platform 'Meta'
    bench, match_type = service.get_benchmark("Unknown", "Meta", "video")
    assert "Platform Average (Meta)" in match_type
    assert bench.platform == "Meta"

def test_hierarchical_match_global_fallback(db_session):
    service = BenchmarkService(db=db_session)
    bench, match_type = service.get_benchmark("Unknown", "Unknown", "video")
    assert match_type == "Global Benchmark"
    assert bench.industry == "Global"

def test_rating_calculation(db_session):
    service = BenchmarkService(db=db_session)

    # Elite: > 20%
    rating, var = service.calculate_rating(100, 50)
    assert rating == "Elite"
    assert var == 100

    # Above Average: > 5%
    rating, var = service.calculate_rating(55, 50)
    assert rating == "Above Average"
    assert var == 10

    # Average: +/- 5%
    rating, var = service.calculate_rating(51, 50)
    assert rating == "Average"

    # Below Average: < -5%
    rating, var = service.calculate_rating(45, 50)
    assert rating == "Below Average"

    # At Risk: < -20%
    rating, var = service.calculate_rating(30, 50)
    assert rating == "At Risk"

def test_performance_report(db_session):
    service = BenchmarkService(db=db_session)
    results = {
        "marketing_kpis": {
            "ScrollStopRate": [70, 70], # Avg 70 vs Bench 60 (+16.6%) -> Above Average
            "PurchaseIntent": [50, 50], # Avg 50 vs Bench 40 (+25%) -> Elite
        }
    }
    report = service.get_performance_report(results, "D2C", "Meta")

    assert report["ratings"]["ScrollStopRate"]["rating"] == "Above Average"
    assert report["ratings"]["PurchaseIntent"]["rating"] == "Elite"
    assert report["context"]["matched_industry"] == "D2C"
