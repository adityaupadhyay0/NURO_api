import logging
from sqlalchemy.orm import Session
from core.database import GlobalBenchmark, SessionLocal
import numpy as np

logger = logging.getLogger(__name__)

class BenchmarkService:
    def __init__(self, db: Session = None):
        self._db = db
        self._own_session = False
        if self._db is None:
            self._db = SessionLocal()
            self._own_session = True

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self._own_session:
            self._db.close()

    def get_performance_report(self, results, audience_params, media_type):
        """
        Generates a performance report by comparing results against hierarchical benchmarks.
        """
        industry = audience_params.get("industry")
        platform = audience_params.get("platform")

        benchmark = self._find_benchmark(industry, platform, media_type)

        if not benchmark:
            logger.warning(f"No benchmark found for Industry: {industry}, Platform: {platform}, Media: {media_type}")
            return None

        report = {
            "context": {
                "matched_industry": benchmark.industry or "Global Average",
                "matched_platform": benchmark.platform or "Global Average",
                "media_type": benchmark.media_type
            },
            "benchmarks": {
                "ScrollStopRate": benchmark.scroll_stop_rate,
                "PurchaseIntent": benchmark.purchase_intent,
                "Clarity": benchmark.clarity,
                "ViralPotential": benchmark.viral_potential
            },
            "ratings": {},
            "variances": {}
        }

        # Calculate Ratings for each KPI
        kpis_to_check = {
            "ScrollStopRate": np.mean(results["marketing_kpis"]["ScrollStopRate"]),
            "PurchaseIntent": np.mean(results["marketing_kpis"]["PurchaseIntent"]),
            "Clarity": np.mean(results["marketing_kpis"]["Clarity"]),
            "ViralPotential": np.mean(results["marketing_kpis"]["ViralPotential"])
        }

        for kpi, value in kpis_to_check.items():
            bench_val = report["benchmarks"][kpi]
            variance_pct = ((value - bench_val) / bench_val) * 100 if bench_val > 0 else 0

            report["variances"][kpi] = round(variance_pct, 2)
            report["ratings"][kpi] = self._assign_rating(variance_pct)

        return report

    def _find_benchmark(self, industry, platform, media_type):
        """Hierarchical Matcher: Exact -> Platform -> Industry -> Global Average"""
        # 1. Exact Match
        bench = self._db.query(GlobalBenchmark).filter(
            GlobalBenchmark.industry == industry,
            GlobalBenchmark.platform == platform,
            GlobalBenchmark.media_type == media_type
        ).first()
        if bench: return bench

        # 2. Platform + Media Average
        bench = self._db.query(GlobalBenchmark).filter(
            GlobalBenchmark.industry == None,
            GlobalBenchmark.platform == platform,
            GlobalBenchmark.media_type == media_type
        ).first()
        if bench: return bench

        # 3. Industry + Media Average
        bench = self._db.query(GlobalBenchmark).filter(
            GlobalBenchmark.industry == industry,
            GlobalBenchmark.platform == None,
            GlobalBenchmark.media_type == media_type
        ).first()
        if bench: return bench

        # 4. Global Media Average
        bench = self._db.query(GlobalBenchmark).filter(
            GlobalBenchmark.industry == None,
            GlobalBenchmark.platform == None,
            GlobalBenchmark.media_type == media_type
        ).first()

        return bench

    def _assign_rating(self, variance):
        if variance > 20: return "Elite"
        if variance > 5: return "Above Average"
        if variance > -5: return "Average"
        if variance > -20: return "Below Average"
        return "At Risk"
