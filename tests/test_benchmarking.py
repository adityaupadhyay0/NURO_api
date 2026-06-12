from services.benchmark_service import BenchmarkService
import json

def test_benchmark_matching():
    with BenchmarkService() as service:
        # 1. Exact Match (D2C, Meta, video)
        bench, match_type = service.get_benchmark("D2C", "Meta", "video")
        print(f"Match 1: {bench.industry} | {bench.platform} | {match_type}")
        assert match_type == "Exact Match"

        # 2. Platform Match (SaaS, Meta, video) -> Should fall back to Platform + Media (Global or first matching platform)
        bench, match_type = service.get_benchmark("SaaS", "Meta", "video")
        print(f"Match 2: {bench.industry} | {bench.platform} | {match_type}")
        assert match_type == "Platform + Media Match"

        # 3. Industry Match (D2C, YouTube, video)
        bench, match_type = service.get_benchmark("D2C", "YouTube", "video")
        print(f"Match 3: {bench.industry} | {bench.platform} | {match_type}")
        assert match_type == "Industry + Media Match"

        # 4. Global Fallback (SaaS, YouTube, video)
        bench, match_type = service.get_benchmark("SaaS", "YouTube", "video")
        print(f"Match 4: {bench.industry} | {bench.platform} | {match_type}")
        assert match_type == "Global Media Average"

def test_performance_report():
    mock_results = {
        "winning_probability": 75.0,
        "marketing_kpis": {
            "ScrollStopRate": [80, 85, 90], # Avg 85
            "PurchaseIntent": [60, 65, 70], # Avg 65
            "Clarity": [90, 95, 100],      # Avg 95
            "ViralPotential": [50, 55, 60]   # Avg 55
        }
    }
    with BenchmarkService() as service:
        report = service.calculate_performance_report(mock_results, "D2C", "Meta", "video")
        print(f"Report: {json.dumps(report, indent=2)}")
        assert report["ratings"]["ScrollStopRate"] in ["Elite", "Above Average"]

if __name__ == "__main__":
    test_benchmark_matching()
    test_performance_report()
