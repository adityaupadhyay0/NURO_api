from core.database import SessionLocal, GlobalBenchmark
import numpy as np
import logging

logger = logging.getLogger(__name__)

class BenchmarkService:
    def __init__(self, db_session=None):
        self.db = db_session if db_session else SessionLocal()
        self.should_close = db_session is None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.should_close:
            self.db.close()

    def get_performance_report(self, task_results: dict, industry: str, platform: str, media_type: str) -> dict:
        """
        Generates a comparison report against global benchmarks.
        Implements hierarchical fallback matching.
        """
        kpis = task_results.get("marketing_kpis", {})
        if not kpis:
            return {"error": "No marketing KPIs found in results."}

        # Average current results
        current_metrics = {
            "ScrollStopRate": np.mean(kpis.get("ScrollStopRate", [0])),
            "PurchaseIntent": np.mean(kpis.get("PurchaseIntent", [0])),
            "Clarity": np.mean(kpis.get("Clarity", [0])),
            "ViralPotential": np.mean(kpis.get("ViralPotential", [0])),
            "WinningProbability": task_results.get("winning_probability", 0)
        }

        # Hierarchical Match
        benchmark = self._find_benchmark(industry, platform, media_type)
        if not benchmark:
            return {"error": f"No benchmark found for {industry}/{platform}/{media_type}"}

        report = {
            "ratings": {},
            "variances": {},
            "context": {
                "matched_industry": benchmark.industry,
                "matched_platform": benchmark.platform,
                "matched_media": benchmark.media_type
            }
        }

        # KPI Mapping (Internal -> DB)
        mapping = {
            "ScrollStopRate": "scroll_stop_rate",
            "PurchaseIntent": "purchase_intent",
            "Clarity": "clarity_score",
            "ViralPotential": "viral_potential",
            "WinningProbability": "winning_probability"
        }

        for kpi_key, db_field in mapping.items():
            bench_val = getattr(benchmark, db_field)
            curr_val = current_metrics[kpi_key]

            variance_pct = 0
            if bench_val > 0:
                 variance_pct = ((curr_val - bench_val) / bench_val) * 100

            report["variances"][kpi_key] = round(variance_pct, 1)
            report["ratings"][kpi_key] = self._assign_rating(variance_pct)

        return report

    def _find_benchmark(self, industry, platform, media_type):
        """
        Fallback Logic:
        1. Exact Match (Industry + Platform + Media)
        2. Platform + Media (Ignore Industry)
        3. Industry + Media (Ignore Platform)
        4. Global Media Average (Any match for media type)
        """
        # 1. Exact Match
        res = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.industry == industry,
            GlobalBenchmark.platform == platform,
            GlobalBenchmark.media_type == media_type
        ).first()
        if res: return res

        # 2. Platform + Media
        res = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.platform == platform,
            GlobalBenchmark.media_type == media_type
        ).first()
        if res: return res

        # 3. Industry + Media
        res = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.industry == industry,
            GlobalBenchmark.media_type == media_type
        ).first()
        if res: return res

        # 4. Global Media Average
        res = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.media_type == media_type
        ).first()
        return res

    def _assign_rating(self, variance_pct: float) -> str:
        """
        Rating Thresholds:
        Elite: > +20%
        Above Average: > +5%
        Average: +/- 5%
        Below Average: < -5%
        At Risk: < -20%
        """
        if variance_pct > 20: return "Elite"
        if variance_pct > 5: return "Above Average"
        if variance_pct >= -5: return "Average"
        if variance_pct >= -20: return "Below Average"
        return "At Risk"
