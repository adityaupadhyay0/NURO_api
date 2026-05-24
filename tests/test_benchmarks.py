import pytest
from services.benchmark_service import BenchmarkService
from core.database import GlobalBenchmark, AnalysisTask, Campaign, User, Base
from core.auth import get_db, require_viewer

def test_benchmark_comparison_logic():
    # Setup mock benchmark
    benchmark = GlobalBenchmark(
        industry="D2C",
        platform="Meta",
        media_type="video",
        avg_scroll_stop_rate=60.0,
        avg_purchase_intent=40.0,
        avg_clarity_score=80.0,
        avg_viral_potential=50.0,
        avg_winning_probability=55.0
    )

    # Setup mock results
    task_results = {
        "marketing_kpis": {
            "ScrollStopRate": [70.0, 70.0],
            "PurchaseIntent": [50.0, 50.0],
            "Clarity": [90.0, 90.0],
            "ViralPotential": [60.0, 60.0]
        },
        "winning_probability": 65.0
    }

    comparison = BenchmarkService.compare_to_benchmark(task_results, benchmark)

    assert comparison["deltas"]["ScrollStopRate"] == 10.0
    assert comparison["deltas"]["PurchaseIntent"] == 10.0
    assert comparison["deltas"]["WinningProbability"] == 10.0
    assert comparison["performance_rating"] == "Above Average (Top 15%)"

def test_benchmark_fallback_logic(db_session):
    # Setup benchmarks in DB
    benchmark_meta = GlobalBenchmark(
        industry="Any", platform="Meta", media_type="video",
        avg_scroll_stop_rate=50, avg_purchase_intent=50,
        avg_clarity_score=50, avg_viral_potential=50, avg_winning_probability=50
    )
    db_session.add(benchmark_meta)
    db_session.commit()

    # Mock task
    task = AnalysisTask(
        audience_industry="Unknown",
        audience_platform="Meta",
        media_type="video"
    )

    found = BenchmarkService.get_benchmark_for_task(db_session, task)
    assert found.platform == "Meta"
    assert found.media_type == "video"

def test_benchmark_elite_rating():
    benchmark = GlobalBenchmark(
        avg_winning_probability=50.0,
        avg_scroll_stop_rate=50.0,
        avg_purchase_intent=50.0,
        avg_clarity_score=50.0,
        avg_viral_potential=50.0,
        industry="D2C",
        platform="Meta",
        media_type="video"
    )
    task_results = {
        "marketing_kpis": {"ScrollStopRate": [50]},
        "winning_probability": 70.0
    }
    comparison = BenchmarkService.compare_to_benchmark(task_results, benchmark)
    assert comparison["performance_rating"] == "Elite (Top 1%)"

def test_api_results_benchmarking(db_session):
    from fastapi.testclient import TestClient
    from app import app
    from core.auth import create_access_token
    from datetime import timedelta

    # 1. Setup Data in the provided db_session
    benchmark = GlobalBenchmark(
        industry="D2C", platform="Meta", media_type="video",
        avg_scroll_stop_rate=60.0, avg_purchase_intent=40.0,
        avg_clarity_score=80.0, avg_viral_potential=50.0,
        avg_winning_probability=55.0
    )
    db_session.add(benchmark)

    campaign = Campaign(name="Test Campaign API")
    db_session.add(campaign)
    db_session.flush()

    task = AnalysisTask(
        id="test-task-api",
        campaign_id=campaign.id,
        media_type="video",
        audience_industry="D2C",
        audience_platform="Meta",
        status="completed",
        results={
            "marketing_kpis": {
                "ScrollStopRate": [70.0],
                "PurchaseIntent": [50.0],
                "Clarity": [90.0],
                "ViralPotential": [60.0]
            },
            "winning_probability": 65.0
        }
    )
    db_session.add(task)

    user = User(username="apitestuser", hashed_password="...", role="Viewer")
    db_session.add(user)
    db_session.commit()

    # 2. Test API
    client = TestClient(app)
    token = create_access_token(data={"sub": "apitestuser"}, expires_delta=timedelta(minutes=15))

    # Overriding dependencies for the test
    app.dependency_overrides[require_viewer] = lambda: user
    app.dependency_overrides[get_db] = lambda: db_session

    try:
        response = client.get("/results/test-task-api", headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 200
        data = response.json()
        assert "benchmarking" in data
        assert data["benchmarking"]["deltas"]["WinningProbability"] == 10.0
    finally:
        app.dependency_overrides = {}
