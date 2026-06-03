from core.database import SessionLocal, GlobalBenchmark
import logging
import numpy as np

logger = logging.getLogger(__name__)

class BenchmarkService:
    """Provides Global Performance Benchmarking for neuro-predictions."""

    def __init__(self):
        self.db = None

    def __enter__(self):
        self.db = SessionLocal()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.db:
            self.db.close()

    def get_performance_report(self, neuro_results, industry, platform, media_type):
        """Calculates ratings against global benchmarks using hierarchical fallback."""
        if not self.db:
            self.db = SessionLocal()

        # 1. Hierarchical Fallback Matching
        # Attempt 1: Exact Match (Industry + Platform + Media)
        benchmark = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.industry == industry,
            GlobalBenchmark.platform == platform,
            GlobalBenchmark.media_type == media_type
        ).first()

        match_context = {"matched_industry": industry, "matched_platform": platform}

        # Attempt 2: Platform + Media Average (Industry Fallback)
        if not benchmark:
            benchmark = self.db.query(GlobalBenchmark).filter(
                GlobalBenchmark.platform == platform,
                GlobalBenchmark.media_type == media_type
            ).first()
            match_context = {"matched_industry": "Global", "matched_platform": platform}

        # Attempt 3: Industry + Media Average (Platform Fallback)
        if not benchmark:
            benchmark = self.db.query(GlobalBenchmark).filter(
                GlobalBenchmark.industry == industry,
                GlobalBenchmark.media_type == media_type
            ).first()
            match_context = {"matched_industry": industry, "matched_platform": "Global"}

        # Attempt 4: Global Media Average
        if not benchmark:
            benchmark = self.db.query(GlobalBenchmark).filter(
                GlobalBenchmark.industry == "Global",
                GlobalBenchmark.platform == "Global",
                GlobalBenchmark.media_type == media_type
            ).first()
            match_context = {"matched_industry": "Global", "matched_platform": "Global"}

        if not benchmark:
            logger.warning(f"No benchmark found for {industry}/{platform}/{media_type}. Skipping report.")
            return {}

        # 2. Calculate Ratings and Variances
        kpis = neuro_results.get("marketing_kpis", {})
        report = {"ratings": {}, "context": match_context}

        # Mapping of Internal KPI Keys to Benchmark Columns
        kpi_map = {
            "ScrollStopRate": benchmark.scroll_stop_rate,
            "PurchaseIntent": benchmark.purchase_intent,
            "Clarity": benchmark.clarity_score,
            "ViralPotential": benchmark.viral_potential
        }

        for kpi_name, benchmark_val in kpi_map.items():
            if kpi_name in kpis and benchmark_val:
                actual_val = np.mean(kpis[kpi_name])

                # Variance calculation (Division by zero check)
                if benchmark_val > 0:
                    variance_pct = ((actual_val - benchmark_val) / benchmark_val) * 100
                else:
                    variance_pct = 0

                # Rating Logic
                if variance_pct > 20: rating = "Elite"
                elif variance_pct > 5: rating = "Above Average"
                elif variance_pct > -5: rating = "Average"
                elif variance_pct > -20: rating = "Below Average"
                else: rating = "At Risk"

                report["ratings"][kpi_name] = {
                    "rating": rating,
                    "variance_pct": round(variance_pct, 1),
                    "benchmark_avg": round(benchmark_val, 1),
                    "actual_avg": round(actual_val, 1)
                }

        return report
