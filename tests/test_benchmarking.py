import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from core.database import Base, GlobalBenchmark
from services.benchmark_service import BenchmarkService

# Use in-memory SQLite for testing
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

@pytest.fixture
def db():
    Base.metadata.create_all(bind=engine)
    db_session = TestingSessionLocal()

    # Seed test benchmarks
    benchmarks = [
        GlobalBenchmark(
            industry="D2C", platform="Meta", media_type="video",
            kpi_content={"ScrollStopRate": 40.0, "PurchaseIntent": 20.0}
        ),
        GlobalBenchmark(
            industry="Global", platform="Global", media_type="Global",
            kpi_content={"ScrollStopRate": 30.0, "PurchaseIntent": 15.0}
        ),
        GlobalBenchmark(
            industry="SaaS", platform="LinkedIn", media_type="video",
            kpi_content={"ScrollStopRate": 25.0, "PurchaseIntent": 10.0}
        )
    ]
    db_session.add_all(benchmarks)
    db_session.commit()

    yield db_session

    db_session.close()
    Base.metadata.drop_all(bind=engine)

def test_benchmark_hierarchical_lookup(db):
    service = BenchmarkService()

    # 1. Exact Match
    bench, match_type = service.get_benchmark(db, "D2C", "Meta", "video")
    assert bench.industry == "D2C"
    assert "Exact Match" in match_type

    # 2. Platform Fallback (Platform exists but different industry)
    bench, match_type = service.get_benchmark(db, "UnknownIndustry", "Meta", "video")
    assert bench.platform == "Meta"
    assert "Platform Average" in match_type

    # 3. Industry Fallback (Industry exists but different platform)
    bench, match_type = service.get_benchmark(db, "SaaS", "UnknownPlatform", "video")
    assert bench.industry == "SaaS"
    assert "Industry Average" in match_type

    # 4. Global Fallback
    bench, match_type = service.get_benchmark(db, "Unknown", "Unknown", "unknown")
    assert bench.industry == "Global"
    assert "Global Media Average" in match_type

def test_rating_logic():
    service = BenchmarkService()

    # Elite (>20%)
    var, rating = service.calculate_rating(50, 40) # +25%
    assert rating == "Elite"
    assert var == 25.0

    # Above Average (>5%)
    var, rating = service.calculate_rating(44, 40) # +10%
    assert rating == "Above Average"

    # Average (+/- 5%)
    var, rating = service.calculate_rating(41, 40) # +2.5%
    assert rating == "Average"
    var, rating = service.calculate_rating(39, 40) # -2.5%
    assert rating == "Average"

    # Below Average (<-5%)
    var, rating = service.calculate_rating(35, 40) # -12.5%
    assert rating == "Below Average"

    # At Risk (<-20%)
    var, rating = service.calculate_rating(30, 40) # -25%
    assert rating == "At Risk"

def test_performance_report_generation(db):
    service = BenchmarkService()
    kpis = {
        "ScrollStopRate": [45.0, 55.0], # Mean = 50.0 (+25% vs 40.0)
        "PurchaseIntent": 10.0          # -50% vs 20.0
    }

    report = service.get_performance_report(db, kpis, "D2C", "Meta", "video")

    assert "ratings" in report
    assert report["ratings"]["ScrollStopRate"]["rating"] == "Elite"
    assert report["ratings"]["PurchaseIntent"]["rating"] == "At Risk"
    assert report["context"]["matched_industry"] == "D2C"
