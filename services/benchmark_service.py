import logging
from sqlalchemy.orm import Session
from core.database import GlobalBenchmark
import numpy as np

logger = logging.getLogger(__name__)

class BenchmarkService:
    def __init__(self, db: Session = None):
        self.db = db

    def _get_benchmark(self, industry: str, platform: str, media_type: str, kpi_name: str):
        """Hierarchical fallback matching for benchmarks."""
        # 1. Exact Match
        res = self.db.query(GlobalBenchmark).filter_by(
            industry=industry, platform=platform, media_type=media_type, kpi_name=kpi_name
        ).first()
        if res: return res, "Exact"

        # 2. Platform + Media Match (Industry Agnostic)
        res = self.db.query(GlobalBenchmark).filter_by(
            platform=platform, media_type=media_type, kpi_name=kpi_name
        ).first()
        if res: return res, f"Platform ({platform})"

        # 3. Industry + Media Match (Platform Agnostic)
        res = self.db.query(GlobalBenchmark).filter_by(
            industry=industry, media_type=media_type, kpi_name=kpi_name
        ).first()
        if res: return res, f"Industry ({industry})"

        # 4. Global Media Average
        res = self.db.query(GlobalBenchmark).filter_by(
            industry="Global", platform="Global", media_type=media_type, kpi_name=kpi_name
        ).first()
        if res: return res, "Global Average"

        return None, None

    def get_performance_report(self, results: dict, industry: str, platform: str, media_type: str):
        """Generates a performance report comparing results against benchmarks."""
        if not self.db:
            logger.error("Database session not provided to BenchmarkService")
            return None

        report = {
            "ratings": {},
            "benchmarks": {},
            "variance": {},
            "context": {}
        }

        kpis_to_compare = ["ScrollStopRate", "PurchaseIntent", "Clarity", "ViralPotential"]

        for kpi in kpis_to_compare:
            if kpi not in results["marketing_kpis"]:
                continue

            current_val = np.mean(results["marketing_kpis"][kpi])
            benchmark_obj, match_type = self._get_benchmark(industry, platform, media_type, kpi)

            if benchmark_obj:
                benchmark_val = benchmark_obj.value
                variance = ((current_val - benchmark_val) / benchmark_val) * 100

                # Rating Logic
                if variance > 20: rating = "Elite"
                elif variance > 5: rating = "Above Average"
                elif variance > -5: rating = "Average"
                elif variance > -20: rating = "Below Average"
                else: rating = "At Risk"

                report["ratings"][kpi] = rating
                report["benchmarks"][kpi] = benchmark_val
                report["variance"][kpi] = round(variance, 2)
                report["context"][kpi] = match_type

                # Keep track of matched context for summary
                report["context"]["matched_industry"] = industry
                report["context"]["matched_platform"] = platform

        return report
