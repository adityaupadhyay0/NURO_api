import pytest
from core.database import Base, GlobalBenchmark, SessionLocal, engine
from services.benchmark_service import BenchmarkService
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Setup in-memory SQLite for testing
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"
test_engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

@pytest.fixture
def db_session():
    Base.metadata.create_all(bind=test_engine)
    db = TestingSessionLocal()

    # Seed test benchmarks
    benchmarks = [
        GlobalBenchmark(industry="D2C", platform="Meta", media_type="video", scroll_stop_rate=60.0, purchase_intent=40.0, clarity=80.0, viral_potential=50.0),
        GlobalBenchmark(industry=None, platform="Meta", media_type="video", scroll_stop_rate=50.0, purchase_intent=30.0, clarity=80.0, viral_potential=40.0),
        GlobalBenchmark(industry=None, platform=None, media_type="video", scroll_stop_rate=40.0, purchase_intent=20.0, clarity=70.0, viral_potential=30.0)
    ]
    db.add_all(benchmarks)
    db.commit()

    yield db

    db.close()
    Base.metadata.drop_all(bind=test_engine)

def test_hierarchical_matching_exact(db_session):
    service = BenchmarkService(db=db_session)
    params = {"industry": "D2C", "platform": "Meta"}
    bench = service._find_benchmark("D2C", "Meta", "video")

    assert bench.industry == "D2C"
    assert bench.platform == "Meta"
    assert bench.scroll_stop_rate == 60.0

def test_hierarchical_matching_platform_fallback(db_session):
    service = BenchmarkService(db=db_session)
    # SaaS on Meta (SaaS not in DB, should fallback to Meta average)
    bench = service._find_benchmark("SaaS", "Meta", "video")

    assert bench.industry is None
    assert bench.platform == "Meta"
    assert bench.scroll_stop_rate == 50.0

def test_hierarchical_matching_global_fallback(db_session):
    service = BenchmarkService(db=db_session)
    # SaaS on TikTok (Neither in DB, should fallback to Global Media average)
    bench = service._find_benchmark("SaaS", "TikTok", "video")

    assert bench.industry is None
    assert bench.platform is None
    assert bench.scroll_stop_rate == 40.0

def test_rating_logic():
    service = BenchmarkService(db=None) # DB not needed for _assign_rating

    assert service._assign_rating(25) == "Elite"
    assert service._assign_rating(10) == "Above Average"
    assert service._assign_rating(0) == "Average"
    assert service._assign_rating(-10) == "Below Average"
    assert service._assign_rating(-25) == "At Risk"

def test_get_performance_report(db_session):
    service = BenchmarkService(db=db_session)
    results = {
        "marketing_kpis": {
            "ScrollStopRate": [75.0], # +25% vs 60.0 -> Elite
            "PurchaseIntent": [42.0], # +5% vs 40.0 -> Average
            "Clarity": [70.0],        # -12.5% vs 80.0 -> Below Average
            "ViralPotential": [30.0]  # -40% vs 50.0 -> At Risk
        }
    }
    params = {"industry": "D2C", "platform": "Meta"}

    report = service.get_performance_report(results, params, "video")

    assert report["ratings"]["ScrollStopRate"] == "Elite"
    assert report["ratings"]["PurchaseIntent"] == "Average"
    assert report["ratings"]["Clarity"] == "Below Average"
    assert report["ratings"]["ViralPotential"] == "At Risk"
    assert report["variances"]["ScrollStopRate"] == 25.0
