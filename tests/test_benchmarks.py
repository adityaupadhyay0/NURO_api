import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from core.database import Base, GlobalBenchmark
from services.benchmark_service import BenchmarkService

@pytest.fixture
def db():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()

    # Seed benchmarks
    benchmarks = [
        GlobalBenchmark(
            industry="D2C", platform="Meta", media_type="video",
            scroll_stop_rate=70.0, purchase_intent=60.0, clarity_score=80.0,
            brand_recall=70.0, viral_potential=50.0, winning_probability=65.0
        ),
        GlobalBenchmark(
            industry="Global", platform="Global", media_type="video",
            scroll_stop_rate=50.0, purchase_intent=50.0, clarity_score=70.0,
            brand_recall=60.0, viral_potential=40.0, winning_probability=55.0
        )
    ]
    session.add_all(benchmarks)
    session.commit()
    yield session
    session.close()

def test_exact_match(db):
    service = BenchmarkService(db)
    results = {
        "marketing_kpis": {
            "ScrollStopRate": [70.0],
            "PurchaseIntent": [60.0],
            "Clarity": [80.0],
            "BrandRecall": [70.0],
            "ViralPotential": [50.0]
        },
        "winning_probability": 65.0
    }
    report = service.get_performance_report("D2C", "Meta", "video", results)

    assert report["benchmark_context"]["industry"] == "D2C"
    assert report["ratings"]["ScrollStopRate"] == "Average"
    assert report["ratings"]["WinningProbability"] == "Average"

def test_fallback_to_global(db):
    service = BenchmarkService(db)
    results = {
        "marketing_kpis": {
            "ScrollStopRate": [65.0], # +30% vs Global 50.0
            "PurchaseIntent": [35.0], # -30% vs Global 50.0
        }
    }
    # Industry/Platform that doesn't exist
    report = service.get_performance_report("Tech", "Twitter", "video", results)

    assert report["benchmark_context"]["industry"] == "Global"
    assert report["ratings"]["ScrollStopRate"] == "Elite"
    assert report["ratings"]["PurchaseIntent"] == "At Risk"

def test_rating_logic(db):
    service = BenchmarkService(db)

    assert service._assign_rating(100, 70) == "Elite"         # +42%
    assert service._assign_rating(75, 70) == "Above Average"  # +7%
    assert service._assign_rating(70, 70) == "Average"        # 0%
    assert service._assign_rating(60, 70) == "Below Average"  # -14%
    assert service._assign_rating(50, 70) == "At Risk"        # -28%
