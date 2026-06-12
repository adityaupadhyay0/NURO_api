import logging
from core.database import SessionLocal, GlobalBenchmark
from sqlalchemy import or_

logger = logging.getLogger(__name__)

class BenchmarkService:
    def __init__(self, db_session=None):
        self.db = db_session if db_session else SessionLocal()
        self._external_session = db_session is not None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if not self._external_session:
            self.db.close()

    def get_benchmark(self, industry, platform, media_type):
        """
        Hierarchical matching for market context:
        1. Exact Match (Industry + Platform + Media)
        2. Platform + Media Match
        3. Industry + Media Match
        4. Global Media Average
        """
        # 1. Exact Match
        bench = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.industry == industry,
            GlobalBenchmark.platform == platform,
            GlobalBenchmark.media_type == media_type
        ).first()
        if bench: return bench, "Exact Match"

        # 2. Platform + Media Match (Generic Industry)
        bench = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.platform == platform,
            GlobalBenchmark.media_type == media_type
        ).first()
        if bench: return bench, "Platform + Media Match"

        # 3. Industry + Media Match (Generic Platform)
        bench = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.industry == industry,
            GlobalBenchmark.media_type == media_type
        ).first()
        if bench: return bench, "Industry + Media Match"

        # 4. Global Media Average
        bench = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.industry == "Global",
            GlobalBenchmark.media_type == media_type
        ).first()
        if bench: return bench, "Global Media Average"

        # 5. Ultimate Fallback (First available)
        return self.db.query(GlobalBenchmark).first(), "Global Fallback"

    def calculate_performance_report(self, task_results, industry, platform, media_type):
        """Calculates ratings and variance against benchmarks."""
        benchmark, match_type = self.get_benchmark(industry, platform, media_type)
        if not benchmark:
            return None

        report = {
            "context": {
                "matched_industry": benchmark.industry,
                "matched_platform": benchmark.platform,
                "match_type": match_type
            },
            "benchmarks": {},
            "ratings": {},
            "variances": {}
        }

        # KPI Mapping for comparison
        kpi_map = {
            "ScrollStopRate": benchmark.avg_scroll_stop_rate,
            "PurchaseIntent": benchmark.avg_purchase_intent,
            "Clarity": benchmark.avg_clarity_score,
            "ViralPotential": benchmark.avg_viral_potential,
            "WinningProbability": benchmark.avg_winning_probability
        }

        for kpi, bench_val in kpi_map.items():
            if kpi == "WinningProbability":
                actual_val = task_results.get("winning_probability", 0)
            else:
                kpi_series = task_results.get("marketing_kpis", {}).get(kpi, [])
                actual_val = sum(kpi_series) / len(kpi_series) if kpi_series else 0

            variance_pct = ((actual_val - bench_val) / bench_val * 100) if bench_val else 0

            report["benchmarks"][kpi] = bench_val
            report["variances"][kpi] = variance_pct
            report["ratings"][kpi] = self._assign_rating(variance_pct)

        return report

    def _assign_rating(self, variance):
        if variance > 20: return "Elite"
        if variance > 5: return "Above Average"
        if variance > -5: return "Average"
        if variance > -20: return "Below Average"
        return "At Risk"
