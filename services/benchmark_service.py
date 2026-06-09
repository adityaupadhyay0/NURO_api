from sqlalchemy.orm import Session
from core.database import GlobalBenchmark
import logging

logger = logging.getLogger(__name__)

class BenchmarkService:
    def __init__(self, db: Session):
        self.db = db

    def get_benchmark(self, industry: str, platform: str, media_type: str):
        """
        Fetches the most relevant benchmark with hierarchical fallback.
        1. Exact Match (Industry + Platform + Media)
        2. Platform + Media Average
        3. Industry + Media Average
        4. Global Media Average
        """
        # 1. Exact Match
        benchmark = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.industry == industry,
            GlobalBenchmark.platform == platform,
            GlobalBenchmark.media_type == media_type
        ).first()
        if benchmark:
            return benchmark, "Exact Match"

        # 2. Platform + Media
        benchmark = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.platform == platform,
            GlobalBenchmark.media_type == media_type,
            GlobalBenchmark.industry == "Global"
        ).first()
        if benchmark:
            return benchmark, "Platform Average"

        # 3. Industry + Media
        benchmark = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.industry == industry,
            GlobalBenchmark.media_type == media_type,
            GlobalBenchmark.platform == "Global"
        ).first()
        if benchmark:
            return benchmark, "Industry Average"

        # 4. Global Media Average
        benchmark = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.industry == "Global",
            GlobalBenchmark.platform == "Global",
            GlobalBenchmark.media_type == media_type
        ).first()
        if benchmark:
            return benchmark, "Global Media Average"

        return None, "No Benchmark Found"

    def calculate_performance_report(self, kpis: dict, industry: str, platform: str, media_type: str):
        benchmark, match_type = self.get_benchmark(industry, platform, media_type)
        if not benchmark:
            return None

        report = {
            "context": {
                "matched_industry": benchmark.industry,
                "matched_platform": benchmark.platform,
                "match_type": match_type
            },
            "comparisons": {}
        }

        # Mapping internal keys to benchmark keys
        mapping = {
            "ScrollStopRate": benchmark.avg_scroll_stop_rate,
            "PurchaseIntent": benchmark.avg_purchase_intent,
            "Clarity": benchmark.avg_clarity,
            "ViralPotential": benchmark.avg_viral_potential,
            "WinningProbability": benchmark.avg_winning_probability
        }

        for kpi_name, bench_val in mapping.items():
            if kpi_name in kpis and bench_val:
                # Handle both list (timeline) and scalar
                val = kpis[kpi_name]
                if isinstance(val, list):
                    avg_val = sum(val) / len(val) if val else 0
                else:
                    avg_val = val

                variance_pct = ((avg_val - bench_val) / bench_val) * 100 if bench_val != 0 else 0
                rating = self._get_rating(variance_pct)

                report["comparisons"][kpi_name] = {
                    "actual": avg_val,
                    "benchmark": bench_val,
                    "variance_pct": round(variance_pct, 2),
                    "rating": rating
                }

        return report

    def _get_rating(self, variance_pct):
        if variance_pct > 20: return "Elite"
        if variance_pct > 5: return "Above Average"
        if variance_pct > -5: return "Average"
        if variance_pct > -20: return "Below Average"
        return "At Risk"
