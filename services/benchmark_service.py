import logging
import numpy as np
from sqlalchemy.orm import Session
from core.database import GlobalBenchmark

logger = logging.getLogger(__name__)

class BenchmarkService:
    """Service to handle performance marketing benchmarking and comparisons."""

    def __init__(self, db: Session):
        self.db = db

    def get_benchmark_value(self, industry: str, platform: str, media_type: str, kpi_name: str):
        """
        Hierarchical fallback lookup for the most relevant benchmark.
        Logic: Exact Match -> Platform + Media -> Industry + Media -> Global Media average.
        """
        # 1. Exact Match
        res = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.industry == industry,
            GlobalBenchmark.platform == platform,
            GlobalBenchmark.media_type == media_type,
            GlobalBenchmark.kpi_name == kpi_name
        ).first()
        if res: return res.benchmark_value

        # 2. Platform + Media Match (Industry agnostic)
        res = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.platform == platform,
            GlobalBenchmark.media_type == media_type,
            GlobalBenchmark.kpi_name == kpi_name
        ).first()
        if res: return res.benchmark_value

        # 3. Industry + Media Match (Platform agnostic)
        res = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.industry == industry,
            GlobalBenchmark.media_type == media_type,
            GlobalBenchmark.kpi_name == kpi_name
        ).first()
        if res: return res.benchmark_value

        # 4. Global Media Type Average
        res = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.industry == "Global",
            GlobalBenchmark.platform == "Global",
            GlobalBenchmark.media_type == media_type,
            GlobalBenchmark.kpi_name == kpi_name
        ).first()
        if res: return res.benchmark_value

        # 5. Hard Fallback
        return 15.0 # Reasonable baseline for most marketing KPIs

    def calculate_rating(self, value: float, benchmark: float):
        """Assigns a performance rating based on variance from benchmark."""
        if benchmark == 0: return "Average"

        variance = (value - benchmark) / benchmark

        if variance > 0.20: return "Elite"
        if variance > 0.05: return "Above Average"
        if variance > -0.05: return "Average"
        if variance > -0.20: return "Below Average"
        return "At Risk"

    def get_performance_report(self, results: dict, audience_params: dict, media_type: str):
        """
        Compares analysis results against global benchmarks and enriches the report.
        """
        industry = audience_params.get("industry", "Global")
        platform = audience_params.get("platform", "Global")

        marketing_kpis = results.get("marketing_kpis", {})
        benchmark_report = {
            "comparisons": {},
            "market_context": f"Benchmarks based on {industry} on {platform} ({media_type})"
        }

        for kpi_name, values in marketing_kpis.items():
            if not values: continue

            avg_val = np.mean(values)
            benchmark_val = self.get_benchmark_value(industry, platform, media_type, kpi_name)
            rating = self.calculate_rating(avg_val, benchmark_val)

            benchmark_report["comparisons"][kpi_name] = {
                "your_score": round(float(avg_val), 2),
                "benchmark": benchmark_val,
                "rating": rating,
                "variance_pct": round(((avg_val - benchmark_val) / benchmark_val) * 100, 2) if benchmark_val != 0 else 0
            }

        return benchmark_report
