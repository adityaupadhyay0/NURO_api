from sqlalchemy.orm import Session
from core.database import GlobalBenchmark, SessionLocal
import numpy as np
import logging

logger = logging.getLogger(__name__)

class BenchmarkService:
    def __init__(self, db: Session = None):
        self.db = db
        self._own_session = False
        if self.db is None:
            self.db = SessionLocal()
            self._own_session = True

    def get_benchmark(self, industry, platform, media_type, kpi_name):
        """Hierarchical fallback logic for benchmark retrieval."""
        # 1. Exact Match
        bench = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.industry == industry,
            GlobalBenchmark.platform == platform,
            GlobalBenchmark.media_type == media_type,
            GlobalBenchmark.kpi_name == kpi_name
        ).first()
        if bench: return bench.benchmark_value

        # 2. Segment Match (Platform + Media)
        bench = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.platform == platform,
            GlobalBenchmark.media_type == media_type,
            GlobalBenchmark.kpi_name == kpi_name
        ).first()
        if bench: return bench.benchmark_value

        # 3. Industry Match (Industry + Media)
        bench = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.industry == industry,
            GlobalBenchmark.media_type == media_type,
            GlobalBenchmark.kpi_name == kpi_name
        ).first()
        if bench: return bench.benchmark_value

        # 4. Global Average (Media)
        bench = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.industry == None,
            GlobalBenchmark.platform == None,
            GlobalBenchmark.media_type == media_type,
            GlobalBenchmark.kpi_name == kpi_name
        ).first()
        if bench: return bench.benchmark_value

        return None

    def calculate_rating(self, actual, benchmark):
        """Assigns a performance rating based on variance from benchmark."""
        if benchmark == 0 or benchmark is None:
            return "N/A"

        variance = (actual - benchmark) / benchmark

        if variance > 0.20:
            return "Elite"
        elif variance > 0.05:
            return "Above Average"
        elif variance >= -0.05:
            return "Average"
        elif variance >= -0.20:
            return "Below Average"
        else:
            return "At Risk"

    def get_performance_report(self, results, audience_params, media_type):
        """Compares predicted results against global benchmarks and returns a report."""
        industry = audience_params.get("industry")
        platform = audience_params.get("platform")

        report = {
            "segments": {
                "industry": industry,
                "platform": platform,
                "media_type": media_type
            },
            "comparisons": {}
        }

        # We benchmark the primary marketing KPIs
        target_kpis = ["ScrollStopRate", "PurchaseIntent", "Clarity", "ViralPotential"]

        for kpi in target_kpis:
            if kpi not in results.get("marketing_kpis", {}):
                continue

            # Aggregate the KPI values (mean)
            actual_values = results["marketing_kpis"][kpi]
            avg_actual = np.mean(actual_values) if actual_values else 0

            benchmark_val = self.get_benchmark(industry, platform, media_type, kpi)

            report["comparisons"][kpi] = {
                "actual": round(float(avg_actual), 2),
                "benchmark": float(benchmark_val) if benchmark_val is not None else None,
                "variance_pct": round(float((avg_actual - benchmark_val) / benchmark_val * 100), 2) if benchmark_val else 0,
                "rating": self.calculate_rating(avg_actual, benchmark_val)
            }

        return report

    def close(self):
        if self._own_session and self.db:
            self.db.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
