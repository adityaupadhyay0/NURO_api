import logging
from sqlalchemy.orm import Session
from core.database import GlobalBenchmark
import numpy as np

logger = logging.getLogger(__name__)

class BenchmarkService:
    def __init__(self, db: Session):
        self.db = db

    def get_performance_report(self, results, industry, platform, media_type):
        """
        Calculates a performance report by comparing current results to global benchmarks.
        Uses hierarchical matching: (Industry+Platform+Media) -> (Platform+Media) -> (Industry+Media) -> Global Default.
        """
        logger.info(f"Generating performance report for {industry}/{platform}/{media_type}")

        # KPIs we benchmark
        kpis = ["ScrollStopRate", "PurchaseIntent", "Clarity", "ViralPotential"]

        # Defensive check: ensure marketing_kpis exists and contains required keys
        if "marketing_kpis" not in results:
            logger.error("Results missing 'marketing_kpis' key.")
            return {"ratings": {}, "context": {}, "error": "Missing marketing KPIs"}

        report = {
            "ratings": {},
            "context": {
                "matched_industry": industry,
                "matched_platform": platform,
                "matched_media_type": media_type
            }
        }

        # Determine the best overall context once to ensure UI consistency
        # We check for the existence of ANY KPI at each level to set the report context
        best_context = {"industry": industry, "platform": platform}

        test_kpi = kpis[0]
        # 1. Exact Match Check
        if not self.db.query(GlobalBenchmark).filter_by(industry=industry, platform=platform, media_type=media_type, kpi_name=test_kpi).first():
            # 2. Platform Fallback Check
            if self.db.query(GlobalBenchmark).filter_by(platform=platform, media_type=media_type, kpi_name=test_kpi).first():
                best_context = {"industry": "Platform Average", "platform": platform}
            # 3. Industry Fallback Check
            elif self.db.query(GlobalBenchmark).filter_by(industry=industry, media_type=media_type, kpi_name=test_kpi).first():
                best_context = {"industry": industry, "platform": "Industry Average"}
            # 4. Global Fallback
            else:
                best_context = {"industry": "Global", "platform": "Global"}

        report["context"]["matched_industry"] = best_context["industry"]
        report["context"]["matched_platform"] = best_context["platform"]

        for kpi in kpis:
            if kpi not in results["marketing_kpis"]:
                logger.warning(f"KPI {kpi} missing from results.")
                continue

            # Fetch benchmark based on determined best context
            benchmark = self.db.query(GlobalBenchmark).filter(
                GlobalBenchmark.industry == (industry if best_context["industry"] not in ["Platform Average", "Global"] else best_context["industry"]),
                GlobalBenchmark.platform == (platform if best_context["platform"] not in ["Industry Average", "Global"] else best_context["platform"]),
                GlobalBenchmark.media_type == media_type,
                GlobalBenchmark.kpi_name == kpi
            ).first()

            # Final fallback to Global if the "best context" specifically for this KPI still fails
            if not benchmark:
                benchmark = self.db.query(GlobalBenchmark).filter_by(industry="Global", platform="Global", media_type=media_type, kpi_name=kpi).first()

            if benchmark:
                current_val = np.mean(results["marketing_kpis"][kpi])

                # Defensive check: Division by zero
                if benchmark.benchmark_value == 0:
                    variance_pct = 0.0
                else:
                    variance_pct = ((current_val - benchmark.benchmark_value) / benchmark.benchmark_value) * 100

                rating = self._get_rating(variance_pct)

                report["ratings"][kpi] = {
                    "current": round(float(current_val), 1),
                    "benchmark": benchmark.benchmark_value,
                    "variance_pct": round(variance_pct, 1),
                    "rating": rating
                }
            else:
                logger.warning(f"No benchmark found for KPI: {kpi}")

        return report

    def _get_rating(self, variance):
        """Ratings based on variance from benchmark."""
        if variance > 20: return "Elite"
        if variance > 5: return "Above Average"
        if variance > -5: return "Average"
        if variance > -20: return "Below Average"
        return "At Risk"
