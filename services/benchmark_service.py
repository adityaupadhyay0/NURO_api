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

    def get_performance_report(self, results: dict, audience_params: dict, media_type: str):
        """
        Compares results against global benchmarks and returns a detailed report.
        """
        industry = audience_params.get("industry", "D2C")
        platform = audience_params.get("platform", "Meta")

        benchmark = self._find_benchmark(industry, platform, media_type)
        if not benchmark:
            logger.warning(f"No benchmark found for {industry}/{platform}/{media_type}")
            return None

        report = {
            "context": {
                "matched_industry": benchmark.industry,
                "matched_platform": benchmark.platform,
                "media_type": benchmark.media_type
            },
            "comparisons": {}
        }

        kpis = results.get("marketing_kpis", {})
        benchmark_values = benchmark.benchmarks

        for kpi_name, benchmark_val in benchmark_values.items():
            if kpi_name in kpis:
                actual_val = np.mean(kpis[kpi_name])
                variance_pct = ((actual_val - benchmark_val) / benchmark_val) * 100 if benchmark_val != 0 else 0

                report["comparisons"][kpi_name] = {
                    "actual": round(float(actual_val), 2),
                    "benchmark": benchmark_val,
                    "variance_pct": round(variance_pct, 2),
                    "rating": self._get_rating(variance_pct)
                }

        return report

    def _find_benchmark(self, industry: str, platform: str, media_type: str):
        """
        Hierarchical Fallback Matching:
        1. Exact Match (Industry + Platform + Media)
        2. Platform Match (Platform + Media, across all industries)
        3. Industry Match (Industry + Media, across all platforms)
        4. Global Media Average
        """
        # 1. Exact Match
        bm = self._db.query(GlobalBenchmark).filter(
            GlobalBenchmark.industry == industry,
            GlobalBenchmark.platform == platform,
            GlobalBenchmark.media_type == media_type
        ).first()
        if bm: return bm

        # 2. Platform Match (Take average/first available)
        bm = self._db.query(GlobalBenchmark).filter(
            GlobalBenchmark.platform == platform,
            GlobalBenchmark.media_type == media_type
        ).first()
        if bm: return bm

        # 3. Industry Match
        bm = self._db.query(GlobalBenchmark).filter(
            GlobalBenchmark.industry == industry,
            GlobalBenchmark.media_type == media_type
        ).first()
        if bm: return bm

        # 4. Global Media Average
        bm = self._db.query(GlobalBenchmark).filter(
            GlobalBenchmark.media_type == media_type
        ).first()

        return bm

    def _get_rating(self, variance: float):
        if variance > 20:
            return "Elite"
        elif variance > 5:
            return "Above Average"
        elif variance > -5:
            return "Average"
        elif variance > -20:
            return "Below Average"
        else:
            return "At Risk"
