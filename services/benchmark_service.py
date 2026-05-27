from sqlalchemy.orm import Session
from core.database import GlobalBenchmark
import logging

logger = logging.getLogger(__name__)

class BenchmarkService:
    def __init__(self, db: Session):
        self.db = db

    def get_performance_report(self, industry: str, platform: str, media_type: str, results: dict):
        """
        Calculates performance ratings using a hierarchical fallback matching system.
        """
        benchmark = self._find_benchmark(industry, platform, media_type)

        if not benchmark:
            logger.warning(f"No benchmark found for {industry}/{platform}/{media_type}. Using Global defaults.")
            benchmark = self._find_benchmark("Global", "Global", media_type)

        if not benchmark:
             return results # Cannot benchmark

        report = {
            "benchmark_context": {
                "industry": benchmark.industry,
                "platform": benchmark.platform,
                "media_type": benchmark.media_type
            },
            "ratings": {}
        }

        # KPI Mapping (Internal results name -> Benchmark column name)
        kpi_map = {
            "ScrollStopRate": "scroll_stop_rate",
            "PurchaseIntent": "purchase_intent",
            "Clarity": "clarity_score",
            "BrandRecall": "brand_recall",
            "ViralPotential": "viral_potential"
        }

        kpis = results.get("marketing_kpis", {})
        for internal_name, bench_attr in kpi_map.items():
            if internal_name in kpis:
                # Use the average value from the results time-series
                avg_val = sum(kpis[internal_name]) / len(kpis[internal_name])
                bench_val = getattr(benchmark, bench_attr)
                report["ratings"][internal_name] = self._assign_rating(avg_val, bench_val)

        # Winning Probability
        if "winning_probability" in results:
            report["ratings"]["WinningProbability"] = self._assign_rating(
                results["winning_probability"],
                benchmark.winning_probability
            )

        return report

    def _find_benchmark(self, industry: str, platform: str, media_type: str):
        """Hierarchical fallback: Exact -> Platform+Media -> Industry+Media -> Global Media"""
        # 1. Exact Match
        res = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.industry == industry,
            GlobalBenchmark.platform == platform,
            GlobalBenchmark.media_type == media_type
        ).first()
        if res: return res

        # 2. Platform + Media Match
        res = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.platform == platform,
            GlobalBenchmark.media_type == media_type
        ).first()
        if res: return res

        # 3. Industry + Media Match
        res = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.industry == industry,
            GlobalBenchmark.media_type == media_type
        ).first()
        if res: return res

        # 4. Global Media Type Match
        res = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.industry == "Global",
            GlobalBenchmark.media_type == media_type
        ).first()
        return res

    def _assign_rating(self, value: float, benchmark: float):
        """
        Assigns a qualitative rating based on variance from the benchmark.
        Elite: > +20%
        Above Average: > +5%
        Average: +/- 5%
        Below Average: < -5%
        At Risk: < -20%
        """
        if benchmark == 0: return "Average"

        variance = (value - benchmark) / benchmark

        if variance > 0.20: return "Elite"
        if variance > 0.05: return "Above Average"
        if variance >= -0.05: return "Average"
        if variance >= -0.20: return "Below Average"
        return "At Risk"
