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

    def get_benchmark(self, industry: str, platform: str, media_type: str = "video"):
        """
        Fetches benchmark using hierarchical fallback:
        1. Exact Match (Industry + Platform + Media)
        2. Platform + Media (Across all industries)
        3. Industry + Media (Across all platforms)
        4. Global Media Average
        """
        # 1. Exact Match
        benchmark = self._db.query(GlobalBenchmark).filter(
            GlobalBenchmark.industry == industry,
            GlobalBenchmark.platform == platform,
            GlobalBenchmark.media_type == media_type
        ).first()
        if benchmark:
            return benchmark, "Exact Match"

        # 2. Platform Match
        benchmark = self._db.query(GlobalBenchmark).filter(
            GlobalBenchmark.platform == platform,
            GlobalBenchmark.media_type == media_type
        ).first()
        if benchmark:
            return benchmark, f"Platform Average ({platform})"

        # 3. Industry Match
        benchmark = self._db.query(GlobalBenchmark).filter(
            GlobalBenchmark.industry == industry,
            GlobalBenchmark.media_type == media_type
        ).first()
        if benchmark:
            return benchmark, f"Industry Average ({industry})"

        # 4. Global Fallback
        benchmark = self._db.query(GlobalBenchmark).filter(
            GlobalBenchmark.industry == "Global",
            GlobalBenchmark.media_type == media_type
        ).first()

        return benchmark, "Global Benchmark"

    def calculate_rating(self, value, benchmark_value):
        if benchmark_value == 0 or benchmark_value is None:
            return "N/A", 0

        variance_pct = ((value - benchmark_value) / benchmark_value) * 100

        if variance_pct > 20:
            rating = "Elite"
        elif variance_pct > 5:
            rating = "Above Average"
        elif variance_pct > -5:
            rating = "Average"
        elif variance_pct > -20:
            rating = "Below Average"
        else:
            rating = "At Risk"

        return rating, variance_pct

    def get_performance_report(self, results, industry: str, platform: str, media_type: str = "video"):
        benchmark, context_name = self.get_benchmark(industry, platform, media_type)

        if not benchmark:
            return {"error": "No benchmark data available."}

        kpis = results.get("marketing_kpis", {})
        report = {
            "context": {
                "matched_industry": benchmark.industry,
                "matched_platform": benchmark.platform,
                "match_type": context_name
            },
            "ratings": {}
        }

        # Mapping of KPI names to Benchmark fields
        mapping = {
            "ScrollStopRate": benchmark.avg_scroll_stop_rate,
            "PurchaseIntent": benchmark.avg_purchase_intent,
            "Clarity": benchmark.avg_clarity,
            "ViralPotential": benchmark.avg_viral_potential
        }

        for kpi_name, bench_val in mapping.items():
            if kpi_name in kpis:
                avg_val = np.mean(kpis[kpi_name])
                rating, variance = self.calculate_rating(avg_val, bench_val)
                report["ratings"][kpi_name] = {
                    "score": float(avg_val),
                    "benchmark": float(bench_val),
                    "variance_pct": float(variance),
                    "rating": rating
                }

        return report

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self._own_session:
            self._db.close()
