import pytest
from services.benchmark_service import BenchmarkService
from core.database import SessionLocal, GlobalBenchmark, Base, engine
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Setup in-memory database for testing
TEST_DB_URL = "sqlite:///:memory:"
test_engine = create_engine(TEST_DB_URL)
TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

@pytest.fixture
def db_session():
    Base.metadata.create_all(bind=test_engine)
    db = TestSessionLocal()
    try:
        # Seed test data
        benchmarks = [
            # Exact Match
            GlobalBenchmark(industry="D2C", platform="Meta", media_type="video", kpi_name="ScrollStopRate", benchmark_value=60.0),
            # Platform + Media Fallback
            GlobalBenchmark(industry="Global", platform="TikTok", media_type="video", kpi_name="ScrollStopRate", benchmark_value=70.0),
            # Industry + Media Fallback
            GlobalBenchmark(industry="SaaS", platform="Global", media_type="video", kpi_name="ScrollStopRate", benchmark_value=50.0),
            # Global Average
            GlobalBenchmark(industry="Global", platform="Global", media_type="video", kpi_name="ScrollStopRate", benchmark_value=40.0),
        ]
        db.add_all(benchmarks)
        db.commit()
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=test_engine)

def test_hierarchical_matching(db_session):
    service = BenchmarkService(db=db_session)

    # 1. Test Exact Match
    val, match = service.get_benchmark("D2C", "Meta", "video", "ScrollStopRate")
    assert val == 60.0
    assert match == "exact"

    # 2. Test Platform + Media Fallback
    val, match = service.get_benchmark("D2C", "TikTok", "video", "ScrollStopRate")
    assert val == 70.0
    assert match == "platform_media"

    # 3. Test Industry + Media Fallback
    val, match = service.get_benchmark("SaaS", "Meta", "video", "ScrollStopRate")
    assert val == 50.0
    assert match == "industry_media"

    # 4. Test Global Average
    val, match = service.get_benchmark("Other", "Other", "video", "ScrollStopRate")
    assert val == 40.0
    assert match == "global_media"

def test_rating_assignment():
    service = BenchmarkService() # We don't need DB for internal method test

    assert service._assign_rating(25) == "Elite"
    assert service._assign_rating(10) == "Above Average"
    assert service._assign_rating(0) == "Average"
    assert service._assign_rating(-10) == "Below Average"
    assert service._assign_rating(-25) == "At Risk"

def test_performance_report_generation(db_session):
    service = BenchmarkService(db=db_session)
    results = {
        "winning_probability": 80.0,
        "marketing_kpis": {
            "ScrollStopRate": [75.0, 85.0] # Avg 80.0
        }
    }

    # Add winning probability benchmark
    db_session.add(GlobalBenchmark(industry="Global", platform="Global", media_type="video", kpi_name="WinningProbability", benchmark_value=50.0))
    db_session.commit()

    report = service.get_performance_report(results, "D2C", "Meta", "video")

    # ScrollStopRate: Val 80, Bench 60 -> Variance 33.3% -> Elite
    assert report["ratings"]["ScrollStopRate"] == "Elite"
    assert report["benchmarks"]["ScrollStopRate"]["variance_pct"] == pytest.approx(33.33, 0.01)

    # WinningProbability: Val 80, Bench 50 -> Variance 60% -> Elite
    assert report["ratings"]["WinningProbability"] == "Elite"
