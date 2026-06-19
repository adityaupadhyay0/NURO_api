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

    def get_performance_report(self, results: dict, industry: str, platform: str, media_type: str):
        """
        Generates a performance report by comparing neuro-marketing results against hierarchical benchmarks.
        """
        kpis = results.get("marketing_kpis", {})
        if not kpis:
            return None

        report = {
            "ratings": {},
            "benchmarks": {},
            "variance_pct": {},
            "context": {
                "matched_industry": "Global",
                "matched_platform": "Global"
            }
        }

        # KPI names used in DB and results
        kpi_names = ["ScrollStopRate", "PurchaseIntent", "Clarity", "ViralPotential"]

        for kpi in kpi_names:
            if kpi not in kpis:
                continue

            actual_val = np.mean(kpis[kpi])
            benchmark = self._find_hierarchical_benchmark(kpi, industry, platform, media_type)

            if benchmark:
                variance = ((actual_val - benchmark.value) / benchmark.value) * 100 if benchmark.value != 0 else 0
                rating = self._assign_rating(variance)

                report["ratings"][kpi] = rating
                report["benchmarks"][kpi] = benchmark.value
                report["variance_pct"][kpi] = round(variance, 1)

                # Capture the context of the match for the first successful match (usually they match the same hierarchy)
                report["context"]["matched_industry"] = benchmark.industry
                report["context"]["matched_platform"] = benchmark.platform

        return report

    def _find_hierarchical_benchmark(self, kpi_name: str, industry: str, platform: str, media_type: str):
        """
        Hierarchical Fallback: Exact -> Platform+Media -> Industry+Media -> Global Media Average
        """
        # 1. Exact Match
        res = self._db.query(GlobalBenchmark).filter_by(
            industry=industry, platform=platform, media_type=media_type, kpi_name=kpi_name
        ).first()
        if res: return res

        # 2. Platform + Media Match (Industry fallback to Global)
        res = self._db.query(GlobalBenchmark).filter_by(
            industry="Global", platform=platform, media_type=media_type, kpi_name=kpi_name
        ).first()
        if res: return res

        # 3. Industry + Media Match (Platform fallback to Global)
        res = self._db.query(GlobalBenchmark).filter_by(
            industry=industry, platform="Global", media_type=media_type, kpi_name=kpi_name
        ).first()
        if res: return res

        # 4. Global Media Match
        res = self._db.query(GlobalBenchmark).filter_by(
            industry="Global", platform="Global", media_type=media_type, kpi_name=kpi_name
        ).first()
        return res

    def _assign_rating(self, variance: float):
        if variance > 20: return "Elite"
        if variance > 5: return "Above Average"
        if variance < -20: return "At Risk"
        if variance < -5: return "Below Average"
        return "Average"
