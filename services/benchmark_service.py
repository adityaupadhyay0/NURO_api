from sqlalchemy.orm import Session
from core.database import GlobalBenchmark
import numpy as np
import logging

logger = logging.getLogger(__name__)

class BenchmarkService:
    def __init__(self, db: Session):
        self.db = db

    def get_benchmark(self, industry: str, platform: str, media_type: str):
        """Hierarchical fallback matching system for benchmarks."""

        # 1. Exact Match
        benchmark = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.industry == industry,
            GlobalBenchmark.platform == platform,
            GlobalBenchmark.media_type == media_type
        ).first()
        if benchmark: return benchmark, "Exact Match"

        # 2. Platform + Media Match
        benchmark = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.platform == platform,
            GlobalBenchmark.media_type == media_type
        ).first()
        if benchmark: return benchmark, "Platform+Media Fallback"

        # 3. Industry + Media Match
        benchmark = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.industry == industry,
            GlobalBenchmark.media_type == media_type
        ).first()
        if benchmark: return benchmark, "Industry+Media Fallback"

        # 4. Global Media Type Fallback
        benchmark = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.industry == "Global",
            GlobalBenchmark.media_type == media_type
        ).first()
        if benchmark: return benchmark, "Global Media Fallback"

        # 5. Absolute Fallback
        benchmark = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.industry == "Global"
        ).first()
        return benchmark, "Default Global Fallback"

    def get_performance_report(self, results: dict, industry: str, platform: str, media_type: str):
        """Calculates performance ratings based on variance from benchmarks."""
        benchmark, match_type = self.get_benchmark(industry, platform, media_type)

        if not benchmark:
            return {"error": "No benchmark found", "match_type": "None"}

        # Extract averages from results
        kpis = results.get("marketing_kpis", {})
        actuals = {
            "scroll_stop_rate": np.mean(kpis.get("ScrollStopRate", [0])),
            "purchase_intent": np.mean(kpis.get("PurchaseIntent", [0])),
            "clarity_score": np.mean(kpis.get("Clarity", [0])),
            "viral_potential": np.mean(kpis.get("ViralPotential", [0])),
            "winning_probability": results.get("winning_probability", 0)
        }

        report = {
            "match_type": match_type,
            "benchmark_context": {
                "industry": benchmark.industry,
                "platform": benchmark.platform,
                "media_type": benchmark.media_type
            },
            "ratings": {},
            "variances": {}
        }

        # Comparison Logic
        metrics_map = {
            "Scroll-Stop Rate": ("scroll_stop_rate", actuals["scroll_stop_rate"]),
            "Purchase Intent": ("purchase_intent", actuals["purchase_intent"]),
            "Clarity Score": ("clarity_score", actuals["clarity_score"]),
            "Viral Potential": ("viral_potential", actuals["viral_potential"]),
            "Winning Probability": ("winning_probability", actuals["winning_probability"])
        }

        for label, (attr, actual) in metrics_map.items():
            bench_val = getattr(benchmark, attr)
            variance = ((actual - bench_val) / bench_val) if bench_val != 0 else 0

            report["variances"][label] = round(variance * 100, 2)
            report["ratings"][label] = self._assign_rating(variance)

        return report

    def _assign_rating(self, variance):
        """
        'Elite' (>+20%)
        'Above Average' (>+5%)
        'Average' (+/-5%)
        'Below Average' (<-5%)
        'At Risk' (<-20%)
        """
        if variance > 0.20: return "Elite"
        if variance > 0.05: return "Above Average"
        if variance >= -0.05: return "Average"
        if variance >= -0.20: return "Below Average"
        return "At Risk"
