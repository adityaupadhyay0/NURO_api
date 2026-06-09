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

    # Seed test data
    benchmarks = [
        GlobalBenchmark(
            industry="D2C", platform="Meta", media_type="video",
            avg_scroll_stop_rate=70.0, avg_purchase_intent=60.0,
            avg_clarity=80.0, avg_viral_potential=50.0,
            avg_winning_probability=65.0
        ),
        GlobalBenchmark(
            industry="Global", platform="Meta", media_type="video",
            avg_scroll_stop_rate=60.0, avg_purchase_intent=50.0,
            avg_clarity=75.0, avg_viral_potential=40.0,
            avg_winning_probability=55.0
        ),
        GlobalBenchmark(
            industry="D2C", platform="Global", media_type="video",
            avg_scroll_stop_rate=65.0, avg_purchase_intent=55.0,
            avg_clarity=78.0, avg_viral_potential=45.0,
            avg_winning_probability=60.0
        ),
        GlobalBenchmark(
            industry="Global", platform="Global", media_type="video",
            avg_scroll_stop_rate=50.0, avg_purchase_intent=40.0,
            avg_clarity=70.0, avg_viral_potential=30.0,
            avg_winning_probability=45.0
        )
    ]
    session.add_all(benchmarks)
    session.commit()
    yield session
    session.close()

def test_benchmark_exact_match(db_session):
    service = BenchmarkService(db_session)
    benchmark, match_type = service.get_benchmark("D2C", "Meta", "video")
    assert match_type == "Exact Match"
    assert benchmark.industry == "D2C"
    assert benchmark.platform == "Meta"

def test_benchmark_platform_fallback(db_session):
    service = BenchmarkService(db_session)
    # SaaS on Meta doesn't exist, should fallback to Platform Average (Global/Meta/video)
    benchmark, match_type = service.get_benchmark("SaaS", "Meta", "video")
    assert match_type == "Platform Average"
    assert benchmark.industry == "Global"
    assert benchmark.platform == "Meta"

def test_benchmark_industry_fallback(db_session):
    service = BenchmarkService(db_session)
    # D2C on TikTok doesn't exist, should fallback to Industry Average (D2C/Global/video)
    benchmark, match_type = service.get_benchmark("D2C", "TikTok", "video")
    assert match_type == "Industry Average"
    assert benchmark.industry == "D2C"
    assert benchmark.platform == "Global"

def test_benchmark_global_fallback(db_session):
    service = BenchmarkService(db_session)
    # SaaS on TikTok doesn't exist, should fallback to Global Media Average (Global/Global/video)
    benchmark, match_type = service.get_benchmark("SaaS", "TikTok", "video")
    assert match_type == "Global Media Average"
    assert benchmark.industry == "Global"
    assert benchmark.platform == "Global"

def test_calculate_performance_report(db_session):
    service = BenchmarkService(db_session)
    kpis = {
        "ScrollStopRate": [85.0, 90.0], # Average 87.5 (+25% vs 70.0) -> Elite
        "PurchaseIntent": [66.0],      # 66.0 (+10% vs 60.0) -> Above Average
        "Clarity": [80.0],             # 80.0 (0% vs 80.0) -> Average
        "ViralPotential": [45.0],      # 45.0 (-10% vs 50.0) -> Below Average
        "WinningProbability": 40.0     # 40.0 (-38.46% vs 65.0) -> At Risk
    }
    report = service.calculate_performance_report(kpis, "D2C", "Meta", "video")

    assert report["context"]["match_type"] == "Exact Match"
    assert report["comparisons"]["ScrollStopRate"]["rating"] == "Elite"
    assert report["comparisons"]["PurchaseIntent"]["rating"] == "Above Average"
    assert report["comparisons"]["Clarity"]["rating"] == "Average"
    assert report["comparisons"]["ViralPotential"]["rating"] == "Below Average"
    assert report["comparisons"]["WinningProbability"]["rating"] == "At Risk"

    assert report["comparisons"]["ScrollStopRate"]["variance_pct"] == 25.0
