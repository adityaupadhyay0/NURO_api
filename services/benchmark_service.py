from sqlalchemy.orm import Session
from core.database import GlobalBenchmark
import logging

logger = logging.getLogger(__name__)

class BenchmarkService:
    def __init__(self, db: Session):
        self.db = db

    def get_benchmark(self, industry: str, platform: str, media_type: str):
        """
        Hierarchical Fallback Logic:
        1. Exact Match (Industry + Platform + Media)
        2. Platform + Media (General industry)
        3. Industry + Media (General platform)
        4. Global Media Type average
        """
        # 1. Exact Match
        bench = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.industry == industry,
            GlobalBenchmark.platform == platform,
            GlobalBenchmark.media_type == media_type
        ).first()
        if bench:
            logger.info(f"Benchmark found: Exact Match ({industry}, {platform}, {media_type})")
            return bench

        # 2. Platform + Media
        bench = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.platform == platform,
            GlobalBenchmark.media_type == media_type
        ).first()
        if bench:
            logger.info(f"Benchmark found: Platform+Media Fallback ({platform}, {media_type})")
            return bench

        # 3. Industry + Media
        bench = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.industry == industry,
            GlobalBenchmark.media_type == media_type
        ).first()
        if bench:
            logger.info(f"Benchmark found: Industry+Media Fallback ({industry}, {media_type})")
            return bench

        # 4. Global Media Type
        bench = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.media_type == media_type,
            GlobalBenchmark.industry == "Global"
        ).first()
        if bench:
            logger.info(f"Benchmark found: Global Media Type Fallback ({media_type})")
            return bench

        logger.warning(f"No benchmark found for {industry}/{platform}/{media_type}. Using hardcoded baseline.")
        return None

    def calculate_rating(self, value, benchmark_value):
        """
        Performance Rating Tiers:
        - Elite: > 20% above benchmark
        - Above Average: 5% to 20% above benchmark
        - Average: +/- 5% of benchmark
        - Below Average: 5% to 20% below benchmark
        - At Risk: > 20% below benchmark
        """
        if benchmark_value == 0:
            return "Average"

        variance = (value - benchmark_value) / benchmark_value

        if variance > 0.20:
            return "Elite"
        elif variance > 0.05:
            return "Above Average"
        elif variance > -0.05:
            return "Average"
        elif variance > -0.20:
            return "Below Average"
        else:
            return "At Risk"

    def get_performance_report(self, results: dict, audience_params: dict, media_type: str):
        industry = audience_params.get("industry", "Global")
        platform = audience_params.get("platform", "All")

        benchmark = self.get_benchmark(industry, platform, media_type)

        if not benchmark:
            return {"status": "no_benchmark_available"}

        # Aggregated KPI results
        kpis = results.get("marketing_kpis", {})
        winning_prob = results.get("winning_probability", 0)

        def avg(lst):
            return sum(lst) / len(lst) if lst else 0

        current_metrics = {
            "ScrollStopRate": avg(kpis.get("ScrollStopRate", [])),
            "PurchaseIntent": avg(kpis.get("PurchaseIntent", [])),
            "ClarityScore": avg(kpis.get("Clarity", [])),
            "ViralPotential": avg(kpis.get("ViralPotential", [])),
            "WinningProbability": winning_prob
        }

        bench_metrics = {
            "ScrollStopRate": benchmark.scroll_stop_rate,
            "PurchaseIntent": benchmark.purchase_intent,
            "ClarityScore": benchmark.clarity_score,
            "ViralPotential": benchmark.viral_potential,
            "WinningProbability": benchmark.winning_probability
        }

        report = {
            "benchmark_context": {
                "industry": benchmark.industry,
                "platform": benchmark.platform,
                "media_type": benchmark.media_type
            },
            "ratings": {},
            "comparisons": {}
        }

        for key, val in current_metrics.items():
            bench_val = bench_metrics.get(key, 0)
            report["ratings"][key] = self.calculate_rating(val, bench_val)
            report["comparisons"][key] = {
                "current": round(val, 2),
                "benchmark": round(bench_val, 2),
                "variance": round(val - bench_val, 2)
            }

        return report
