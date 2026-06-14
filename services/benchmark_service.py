import logging
from sqlalchemy.orm import Session
from core.database import GlobalBenchmark, SessionLocal
import numpy as np

logger = logging.getLogger(__name__)

class BenchmarkService:
    def __init__(self, db: Session = None):
        self.db = db or SessionLocal()
        self._should_close = db is None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self._should_close:
            self.db.close()

    def get_performance_report(self, results: dict, industry: str, platform: str, media_type: str):
        """
        Generates a comparative performance report against global benchmarks.
        """
        kpis = results.get("marketing_kpis", {})
        report = {
            "ratings": {},
            "benchmarks": {},
            "context": {
                "industry": industry,
                "platform": platform,
                "media_type": media_type
            }
        }

        for kpi_name, values in kpis.items():
            avg_val = np.mean(values)
            benchmark = self._find_benchmark(kpi_name, industry, platform, media_type)

            if benchmark:
                variance = ((avg_val - benchmark) / benchmark) * 100 if benchmark != 0 else 0
                rating = self._assign_rating(variance)

                report["ratings"][kpi_name] = {
                    "score": float(avg_val),
                    "benchmark": float(benchmark),
                    "variance_pct": float(variance),
                    "rating": rating
                }
                report["benchmarks"][kpi_name] = float(benchmark)

        # Matched context for transparency
        matched_context = self._get_matched_context(industry, platform, media_type)
        report["context"]["matched_industry"] = matched_context["industry"]
        report["context"]["matched_platform"] = matched_context["platform"]

        return report

    def _find_benchmark(self, kpi_name, industry, platform, media_type):
        """
        Hierarchical fallback matching:
        1. Exact Match (Industry + Platform + Media)
        2. Platform + Media (Across all industries)
        3. Industry + Media (Across all platforms)
        4. Global Media Average
        """
        # 1. Exact
        res = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.kpi_name == kpi_name,
            GlobalBenchmark.industry == industry,
            GlobalBenchmark.platform == platform,
            GlobalBenchmark.media_type == media_type
        ).first()
        if res: return res.value

        # 2. Platform + Media
        res = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.kpi_name == kpi_name,
            GlobalBenchmark.platform == platform,
            GlobalBenchmark.media_type == media_type
        ).first()
        if res: return res.value

        # 3. Industry + Media
        res = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.kpi_name == kpi_name,
            GlobalBenchmark.industry == industry,
            GlobalBenchmark.media_type == media_type
        ).first()
        if res: return res.value

        # 4. Global Fallback
        res = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.kpi_name == kpi_name,
            GlobalBenchmark.industry == "Global",
            GlobalBenchmark.platform == "Global",
            GlobalBenchmark.media_type == media_type
        ).first()

        return res.value if res else None

    def _get_matched_context(self, industry, platform, media_type):
        # Helper to identify which benchmark was actually used
        # (This logic mirrors _find_benchmark but returns the context)

        # Test just for ScrollStopRate as proxy
        kpi = "ScrollStopRate"

        if self.db.query(GlobalBenchmark).filter_by(kpi_name=kpi, industry=industry, platform=platform, media_type=media_type).first():
            return {"industry": industry, "platform": platform}

        res = self.db.query(GlobalBenchmark).filter_by(kpi_name=kpi, platform=platform, media_type=media_type).first()
        if res: return {"industry": res.industry, "platform": platform}

        res = self.db.query(GlobalBenchmark).filter_by(kpi_name=kpi, industry=industry, media_type=media_type).first()
        if res: return {"industry": industry, "platform": res.platform}

        return {"industry": "Global", "platform": "Global"}

    def _assign_rating(self, variance):
        if variance > 20: return "Elite"
        if variance > 5: return "Above Average"
        if variance > -5: return "Average"
        if variance > -20: return "Below Average"
        return "At Risk"
