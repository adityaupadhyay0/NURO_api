import logging
from sqlalchemy.orm import Session
from core.database import GlobalBenchmark
import numpy as np

logger = logging.getLogger(__name__)

class BenchmarkService:
    def __init__(self, db: Session = None):
        self._provided_db = db

    def __enter__(self):
        if self._provided_db is None:
            from core.database import SessionLocal
            self.db = SessionLocal()
        else:
            self.db = self._provided_db
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self._provided_db is None:
            self.db.close()

    def get_performance_report(self, kpis: dict, industry: str, platform: str, media_type: str):
        """
        Calculates performance ratings by comparing actual KPIs against global benchmarks.
        Uses a hierarchical fallback matching system.
        """
        benchmark = self._find_benchmark(industry, platform, media_type)
        if not benchmark:
            logger.warning(f"No benchmark found for {industry}/{platform}/{media_type}")
            return None

        report = {
            "ratings": {},
            "context": {
                "matched_industry": benchmark.industry,
                "matched_platform": benchmark.platform,
                "matched_media": benchmark.media_type
            }
        }

        # Mapping internal keys to benchmark columns
        mapping = {
            "ScrollStopRate": "scroll_stop_rate",
            "PurchaseIntent": "purchase_intent",
            "Clarity": "clarity_score",
            "ViralPotential": "viral_potential",
            "WinningProbability": "winning_probability"
        }

        for kpi_key, benchmark_col in mapping.items():
            if kpi_key in kpis:
                actual_val = np.mean(kpis[kpi_key]) if isinstance(kpis[kpi_key], list) else kpis[kpi_key]
                bench_val = getattr(benchmark, benchmark_col)

                if bench_val and bench_val > 0:
                    variance = (actual_val / (bench_val * 100) - 1) if bench_val < 1 else (actual_val / bench_val - 1)
                    # Adjust bench_val if it was stored as 0.45 instead of 45
                    if bench_val <= 1.0:
                        bench_val_normalized = bench_val * 100
                    else:
                        bench_val_normalized = bench_val

                    variance_pct = ((actual_val / bench_val_normalized) - 1) * 100
                    rating = self._assign_rating(variance_pct)

                    report["ratings"][kpi_key] = {
                        "actual": round(actual_val, 1),
                        "benchmark": round(bench_val_normalized, 1),
                        "variance_pct": round(variance_pct, 1),
                        "rating": rating
                    }

        return report

    def _find_benchmark(self, industry, platform, media_type):
        """Hierarchical fallback: Exact -> Platform+Media -> Industry+Media -> Global Media"""
        # 1. Exact Match
        bench = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.industry == industry,
            GlobalBenchmark.platform == platform,
            GlobalBenchmark.media_type == media_type
        ).first()
        if bench: return bench

        # 2. Platform + Media Match (Generic Industry)
        bench = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.platform == platform,
            GlobalBenchmark.media_type == media_type
        ).first()
        if bench: return bench

        # 3. Industry + Media Match (Generic Platform)
        bench = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.industry == industry,
            GlobalBenchmark.media_type == media_type
        ).first()
        if bench: return bench

        # 4. Global Media Average
        bench = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.industry == "Global",
            GlobalBenchmark.media_type == media_type
        ).first()
        return bench

    def _assign_rating(self, variance_pct):
        if variance_pct > 20: return "Elite"
        if variance_pct > 5: return "Above Average"
        if variance_pct >= -5: return "Average"
        if variance_pct >= -20: return "Below Average"
        return "At Risk"
