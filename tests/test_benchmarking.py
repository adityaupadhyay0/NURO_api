import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from core.database import Base, GlobalBenchmark
from services.benchmark_service import BenchmarkService

# Use in-memory SQLite for testing
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

@pytest.fixture
def db_session():
    engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()

    # Seed test benchmarks
    benchmarks = [
        GlobalBenchmark(
            industry="D2C", platform="Meta", media_type="video",
            scroll_stop_rate=0.45, purchase_intent=0.35, clarity_score=0.75,
            viral_potential=0.25, winning_probability=0.40
        ),
        GlobalBenchmark(
            industry="SaaS", platform="LinkedIn", media_type="video",
            scroll_stop_rate=0.35, purchase_intent=0.25, clarity_score=0.85,
            viral_potential=0.15, winning_probability=0.30
        ),
        GlobalBenchmark(
            industry="Global", platform="Global", media_type="video",
            scroll_stop_rate=0.40, purchase_intent=0.30, clarity_score=0.70,
            viral_potential=0.20, winning_probability=0.35
        )
    ]
    db.add_all(benchmarks)
    db.commit()

    yield db
    db.close()
    Base.metadata.drop_all(bind=engine)

def test_exact_match(db_session):
    with BenchmarkService(db=db_session) as service:
        kpis = {"ScrollStopRate": 50.0, "PurchaseIntent": 40.0}
        report = service.get_performance_report(kpis, "D2C", "Meta", "video")

        assert report is not None
        assert report["context"]["matched_industry"] == "D2C"
        assert report["ratings"]["ScrollStopRate"]["rating"] == "Above Average" # (50/45 - 1) = 11%
        assert report["ratings"]["PurchaseIntent"]["rating"] == "Above Average" # (40/35 - 1) = 14%

def test_fallback_to_global(db_session):
    with BenchmarkService(db=db_session) as service:
        kpis = {"ScrollStopRate": 20.0}
        # Unknown industry/platform
        report = service.get_performance_report(kpis, "Unknown", "Unknown", "video")

        assert report is not None
        assert report["context"]["matched_industry"] == "Global"
        # Global scroll stop is 0.40 (40.0). Actual is 20.0. Variance is -50%
        assert report["ratings"]["ScrollStopRate"]["rating"] == "At Risk"

def test_elite_rating(db_session):
    with BenchmarkService(db=db_session) as service:
        kpis = {"ScrollStopRate": 60.0} # 60 vs 45 is +33%
        report = service.get_performance_report(kpis, "D2C", "Meta", "video")
        assert report["ratings"]["ScrollStopRate"]["rating"] == "Elite"

def test_average_rating(db_session):
    with BenchmarkService(db=db_session) as service:
        kpis = {"ScrollStopRate": 44.0} # 44 vs 45 is -2.2%
        report = service.get_performance_report(kpis, "D2C", "Meta", "video")
        assert report["ratings"]["ScrollStopRate"]["rating"] == "Average"
