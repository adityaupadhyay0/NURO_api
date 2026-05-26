import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from core.database import Base, GlobalBenchmark
from services.benchmark_service import BenchmarkService

# Setup in-memory SQLite for testing
@pytest.fixture
def db_session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()

    # Seed test data
    benchmarks = [
        GlobalBenchmark(industry="D2C", platform="Meta", media_type="video", kpi_name="ScrollStopRate", benchmark_value=25.0),
        GlobalBenchmark(industry="SaaS", platform="LinkedIn", media_type="url", kpi_name="Clarity", benchmark_value=90.0),
        GlobalBenchmark(industry="Global", platform="Global", media_type="video", kpi_name="ScrollStopRate", benchmark_value=20.0),
    ]
    session.add_all(benchmarks)
    session.commit()

    yield session
    session.close()

def test_benchmark_lookup_exact(db_session):
    service = BenchmarkService(db_session)
    val = service.get_benchmark_value("D2C", "Meta", "video", "ScrollStopRate")
    assert val == 25.0

def test_benchmark_lookup_fallback_platform(db_session):
    service = BenchmarkService(db_session)
    # No exact match for B2B/Meta/video, should fallback to Meta/video (from the D2C/Meta seed)
    val = service.get_benchmark_value("B2B", "Meta", "video", "ScrollStopRate")
    assert val == 25.0

def test_benchmark_lookup_fallback_industry(db_session):
    service = BenchmarkService(db_session)
    # No exact match for D2C/TikTok/video, should fallback to D2C/video (from the D2C/Meta seed)
    val = service.get_benchmark_value("D2C", "TikTok", "video", "ScrollStopRate")
    assert val == 25.0

def test_benchmark_lookup_fallback_global(db_session):
    service = BenchmarkService(db_session)
    # No match for UnknownIndustry/UnknownPlatform/video, should fallback to Global/Global/video
    val = service.get_benchmark_value("UnknownIndustry", "UnknownPlatform", "video", "ScrollStopRate")
    assert val == 20.0

def test_benchmark_lookup_hard_fallback(db_session):
    service = BenchmarkService(db_session)
    # No match at all for audio
    val = service.get_benchmark_value("Any", "Any", "audio", "Any")
    assert val == 15.0

def test_calculate_rating(db_session):
    service = BenchmarkService(db_session)
    # Benchmark is 25.0
    assert service.calculate_rating(35.0, 25.0) == "Elite"         # +40% > 20%
    assert service.calculate_rating(31.0, 25.0) == "Elite"         # +24% > 20%
    assert service.calculate_rating(27.0, 25.0) == "Above Average" # +8% > 5%
    assert service.calculate_rating(25.0, 25.0) == "Average"       # 0%
    assert service.calculate_rating(22.0, 25.0) == "Below Average" # -12% < -5%
    assert service.calculate_rating(15.0, 25.0) == "At Risk"       # -40% < -20%

def test_get_performance_report(db_session):
    service = BenchmarkService(db_session)
    results = {
        "marketing_kpis": {
            "ScrollStopRate": [30.1, 31.0], # Avg 30.55
            "Clarity": [85.0, 85.0]         # Avg 85.0
        }
    }

    # Test for D2C Meta (Exact match for SSR=25.0)
    audience_params = {"industry": "D2C", "platform": "Meta"}
    report = service.get_performance_report(results, audience_params, "video")

    assert "ScrollStopRate" in report["comparisons"]
    # 30.55 vs 25.0 = +22.2% -> "Elite"
    assert report["comparisons"]["ScrollStopRate"]["rating"] == "Elite"

    # Test for SaaS LinkedIn (Exact match for Clarity=90.0)
    audience_params_saas = {"industry": "SaaS", "platform": "LinkedIn"}
    report_saas = service.get_performance_report(results, audience_params_saas, "url")

    assert "Clarity" in report_saas["comparisons"]
    # 85.0 vs 90.0 = -5.5% -> "Below Average"
    assert report_saas["comparisons"]["Clarity"]["rating"] == "Below Average"
