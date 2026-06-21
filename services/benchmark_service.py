from sqlalchemy.orm import Session
from core.database import GlobalBenchmark, SessionLocal
import logging

logger = logging.getLogger(__name__)

class BenchmarkService:
    def __init__(self, db: Session = None):
        self._db = db
        self._internal_session = False
        if self._db is None:
            self._db = SessionLocal()
            self._internal_session = True

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self._internal_session:
            self._db.close()

    def get_benchmark(self, industry: str, platform: str, media_type: str, kpi_name: str):
        """
        Hierarchical matching:
        1. Exact Match (Industry + Platform + Media)
        2. Platform + Media Fallback
        3. Industry + Media Fallback
        4. Global Media Average
        """
        # 1. Exact Match
        res = self._db.query(GlobalBenchmark).filter(
            GlobalBenchmark.industry == industry,
            GlobalBenchmark.platform == platform,
            GlobalBenchmark.media_type == media_type,
            GlobalBenchmark.kpi_name == kpi_name
        ).first()
        if res:
            return res.benchmark_value, "exact"

        # 2. Platform + Media Fallback
        res = self._db.query(GlobalBenchmark).filter(
            GlobalBenchmark.platform == platform,
            GlobalBenchmark.media_type == media_type,
            GlobalBenchmark.industry == "Global",
            GlobalBenchmark.kpi_name == kpi_name
        ).first()
        if res:
            return res.benchmark_value, "platform_media"

        # 3. Industry + Media Fallback
        res = self._db.query(GlobalBenchmark).filter(
            GlobalBenchmark.industry == industry,
            GlobalBenchmark.platform == "Global",
            GlobalBenchmark.media_type == media_type,
            GlobalBenchmark.kpi_name == kpi_name
        ).first()
        if res:
            return res.benchmark_value, "industry_media"

        # 4. Global Media Average
        res = self._db.query(GlobalBenchmark).filter(
            GlobalBenchmark.industry == "Global",
            GlobalBenchmark.platform == "Global",
            GlobalBenchmark.media_type == media_type,
            GlobalBenchmark.kpi_name == kpi_name
        ).first()
        if res:
            return res.benchmark_value, "global_media"

        return None, None

    def get_performance_report(self, results: dict, industry: str, platform: str, media_type: str):
        """Calculates variance and ratings for core KPIs."""
        kpis_to_check = ["ScrollStopRate", "PurchaseIntent", "Clarity", "ViralPotential"]
        report = {
            "benchmarks": {},
            "ratings": {},
            "context": {
                "industry": industry,
                "platform": platform,
                "media_type": media_type
            }
        }

        # Handle Winning Probability specifically (Aggregated)
        if "winning_probability" in results:
            val = results["winning_probability"]
            bench, match_type = self.get_benchmark(industry, platform, media_type, "WinningProbability")
            if bench:
                report["benchmarks"]["WinningProbability"] = {
                    "value": bench,
                    "match_type": match_type,
                    "variance_pct": ((val - bench) / bench) * 100 if bench != 0 else 0
                }
                report["ratings"]["WinningProbability"] = self._assign_rating(report["benchmarks"]["WinningProbability"]["variance_pct"])

        # Handle Time-series KPIs
        for kpi in kpis_to_check:
            if kpi in results.get("marketing_kpis", {}):
                values = results["marketing_kpis"][kpi]
                avg_val = sum(values) / len(values) if values else 0

                bench, match_type = self.get_benchmark(industry, platform, media_type, kpi)
                if bench:
                    variance = ((avg_val - bench) / bench) * 100 if bench != 0 else 0
                    report["benchmarks"][kpi] = {
                        "value": bench,
                        "match_type": match_type,
                        "variance_pct": variance
                    }
                    report["ratings"][kpi] = self._assign_rating(variance)

        return report

    def _assign_rating(self, variance_pct: float):
        """
        Elite (>+20%)
        Above Average (>+5%)
        Average (+/-5%)
        Below Average (<-5%)
        At Risk (<-20%)
        """
        if variance_pct > 20:
            return "Elite"
        elif variance_pct > 5:
            return "Above Average"
        elif variance_pct < -20:
            return "At Risk"
        elif variance_pct < -5:
            return "Below Average"
        else:
            return "Average"
