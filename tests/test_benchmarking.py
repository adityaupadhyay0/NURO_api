import pytest
from services.benchmark_service import BenchmarkService
from core.database import SessionLocal, GlobalBenchmark, init_db
import os

@pytest.fixture(scope="module")
def db_session():
    # Use a temporary test database
    os.environ["DB_PATH"] = "sqlite:///test_benchmarks.db"
    init_db()
    db = SessionLocal()
    yield db
    db.close()
    if os.path.exists("test_benchmarks.db"):
        os.remove("test_benchmarks.db")

def test_hierarchical_matching_exact(db_session):
    svc = BenchmarkService(db=db_session)
    # D2C Meta Video is seeded in init_db
    benchmark = svc._find_hierarchical_benchmark("ScrollStopRate", "D2C", "Meta", "video")
    assert benchmark is not None
    assert benchmark.industry == "D2C"
    assert benchmark.platform == "Meta"
    assert benchmark.value == 32.5

def test_hierarchical_matching_platform_fallback(db_session):
    svc = BenchmarkService(db=db_session)
    # Unknown Industry, but Meta platform exists as Global default if we had one.
    # Actually our seeds have Global/Global/video/ScrollStopRate = 25.0
    # Let's check fallback to Global Industry
    benchmark = svc._find_hierarchical_benchmark("ScrollStopRate", "UnknownIndustry", "Meta", "video")
    # In my current seed, I don't have (Global, Meta, video). I have (Global, Global, video).
    # Step 2 in _find_hierarchical_benchmark looks for (Global, platform, media_type)
    # Let's add one to be sure
    db_session.add(GlobalBenchmark(industry="Global", platform="Meta", media_type="video", kpi_name="ScrollStopRate", value=30.0))
    db_session.commit()

    benchmark = svc._find_hierarchical_benchmark("ScrollStopRate", "UnknownIndustry", "Meta", "video")
    assert benchmark.industry == "Global"
    assert benchmark.platform == "Meta"
    assert benchmark.value == 30.0

def test_hierarchical_matching_global_fallback(db_session):
    svc = BenchmarkService(db=db_session)
    benchmark = svc._find_hierarchical_benchmark("ScrollStopRate", "Unknown", "Unknown", "video")
    assert benchmark.industry == "Global"
    assert benchmark.platform == "Global"
    assert benchmark.value == 25.0

def test_rating_assignment():
    svc = BenchmarkService()
    assert svc._assign_rating(25) == "Elite"
    assert svc._assign_rating(10) == "Above Average"
    assert svc._assign_rating(0) == "Average"
    assert svc._assign_rating(-10) == "Below Average"
    assert svc._assign_rating(-25) == "At Risk"

def test_get_performance_report(db_session):
    svc = BenchmarkService(db=db_session)
    results = {
        "marketing_kpis": {
            "ScrollStopRate": [40.0, 40.0], # Mean 40.0. Benchmark D2C/Meta is 32.5. Var = (40-32.5)/32.5 = 23% -> Elite
            "PurchaseIntent": [10.0, 10.0], # Mean 10.0. Benchmark D2C/Meta is 18.2. Var = (10-18.2)/18.2 = -45% -> At Risk
        }
    }
    report = svc.get_performance_report(results, "D2C", "Meta", "video")
    assert report["ratings"]["ScrollStopRate"] == "Elite"
    assert report["ratings"]["PurchaseIntent"] == "At Risk"
    assert report["context"]["matched_industry"] == "D2C"
    assert report["context"]["matched_platform"] == "Meta"
