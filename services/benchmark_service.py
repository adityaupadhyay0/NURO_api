from core.database import SessionLocal, GlobalBenchmark
import logging
import numpy as np

logger = logging.getLogger(__name__)

class BenchmarkService:
    """Service to handle performance benchmarking against global standards."""

    def __init__(self):
        self.db = None

    def __enter__(self):
        self.db = SessionLocal()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.db:
            self.db.close()

    def get_benchmark(self, industry, platform, media_type):
        """
        Hierarchical Fallback Matching:
        1. Exact Match (Industry + Platform + Media)
        2. Platform + Media
        3. Industry + Media
        4. Global Media Average
        """
        # 1. Exact Match
        benchmark = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.industry == industry,
            GlobalBenchmark.platform == platform,
            GlobalBenchmark.media_type == media_type
        ).first()
        if benchmark: return benchmark

        # 2. Platform + Media
        benchmark = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.platform == platform,
            GlobalBenchmark.media_type == media_type
        ).first()
        if benchmark: return benchmark

        # 3. Industry + Media
        benchmark = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.industry == industry,
            GlobalBenchmark.media_type == media_type
        ).first()
        if benchmark: return benchmark

        # 4. Global Media Average
        benchmark = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.media_type == media_type
        ).first()

        return benchmark

    def get_performance_report(self, results, industry, platform, media_type):
        """Generates a comparative report between results and benchmarks."""
        benchmark = self.get_benchmark(industry, platform, media_type)
        if not benchmark:
            return None

        # Internal KPI mapping for consistency
        # results["marketing_kpis"] keys: ScrollStopRate, PurchaseIntent, Clarity, ViralPotential
        # benchmark columns: scroll_stop_rate, purchase_intent, clarity_score, viral_potential, winning_probability

        kpis = results.get("marketing_kpis", {})
        report = {
            "context": {
                "matched_industry": benchmark.industry,
                "matched_platform": benchmark.platform,
                "media_type": benchmark.media_type
            },
            "ratings": {}
        }

        comparisons = [
            ("ScrollStopRate", benchmark.scroll_stop_rate),
            ("PurchaseIntent", benchmark.purchase_intent),
            ("Clarity", benchmark.clarity_score),
            ("ViralPotential", benchmark.viral_potential)
        ]

        for kpi_key, b_val in comparisons:
            if kpi_key in kpis and b_val:
                actual = np.mean(kpis[kpi_key])
                variance = ((actual - b_val) / b_val) * 100

                # Assign Rating
                if variance > 20: rating = "Elite"
                elif variance > 5: rating = "Above Average"
                elif variance > -5: rating = "Average"
                elif variance > -20: rating = "Below Average"
                else: rating = "At Risk"

                report["ratings"][kpi_key] = {
                    "actual": round(actual, 1),
                    "benchmark": round(b_val, 1),
                    "variance_pct": round(variance, 1),
                    "rating": rating
                }

        # Overall Winning Probability
        actual_win = results.get("winning_probability", 0)
        win_variance = 0
        if benchmark.winning_probability:
            win_variance = ((actual_win - benchmark.winning_probability) / benchmark.winning_probability) * 100

        if win_variance > 20: win_rating = "Elite"
        elif win_variance > 5: win_rating = "Above Average"
        elif win_variance > -5: win_rating = "Average"
        elif win_variance > -20: win_rating = "Below Average"
        else: win_rating = "At Risk"

        report["overall"] = {
            "actual": round(actual_win, 1),
            "benchmark": round(benchmark.winning_probability, 1),
            "variance_pct": round(win_variance, 1),
            "rating": win_rating
        }

        return report
