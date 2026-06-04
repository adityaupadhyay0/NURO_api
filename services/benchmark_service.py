from core.database import SessionLocal, GlobalBenchmark
import logging
import numpy as np

logger = logging.getLogger(__name__)

class BenchmarkService:
    def __init__(self, db_session=None):
        self.db = db_session or SessionLocal()
        self._external_session = db_session is not None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.db and not self._external_session:
            self.db.close()

    def get_performance_report(self, task_results, audience_params, media_type):
        """
        Generates a comparative performance report against the most relevant benchmark.
        """
        industry = audience_params.get("industry", "Global")
        platform = audience_params.get("platform", "Global")

        benchmark = self._find_benchmark(industry, platform, media_type)

        if not benchmark:
            logger.warning(f"No benchmark found for {industry}/{platform}/{media_type}")
            return None

        # Calculate average KPIs from task results
        kpis = task_results.get("marketing_kpis", {})
        actual_ssr = np.mean(kpis.get("ScrollStopRate", [0]))
        actual_pi = np.mean(kpis.get("PurchaseIntent", [0]))
        actual_clarity = np.mean(kpis.get("Clarity", [0]))
        actual_viral = np.mean(kpis.get("ViralPotential", [0]))
        actual_win_prob = task_results.get("winning_probability", 0)

        report = {
            "benchmark_id": benchmark.id,
            "context": {
                "matched_industry": benchmark.industry,
                "matched_platform": benchmark.platform
            },
            "comparisons": {
                "ScrollStopRate": self._calculate_variance(actual_ssr, benchmark.scroll_stop_rate),
                "PurchaseIntent": self._calculate_variance(actual_pi, benchmark.purchase_intent),
                "Clarity": self._calculate_variance(actual_clarity, benchmark.clarity_score),
                "ViralPotential": self._calculate_variance(actual_viral, benchmark.viral_potential),
                "WinningProbability": self._calculate_variance(actual_win_prob, benchmark.winning_probability)
            }
        }

        return report

    def _find_benchmark(self, industry, platform, media_type):
        """
        Hierarchical fallback:
        1. Exact Match (Industry + Platform + Media)
        2. Platform + Media (General Industry)
        3. Industry + Media (General Platform)
        4. Global + Media (General)
        """
        # 1. Exact Match
        res = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.industry == industry,
            GlobalBenchmark.platform == platform,
            GlobalBenchmark.media_type == media_type
        ).first()
        if res: return res

        # 2. Platform + Media Match
        res = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.platform == platform,
            GlobalBenchmark.media_type == media_type
        ).first()
        if res: return res

        # 3. Industry + Media Match
        res = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.industry == industry,
            GlobalBenchmark.media_type == media_type
        ).first()
        if res: return res

        # 4. Global Fallback
        res = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.industry == "Global",
            GlobalBenchmark.media_type == media_type
        ).first()

        return res

    def _calculate_variance(self, actual, benchmark):
        if benchmark == 0: return {"actual": actual, "benchmark": benchmark, "variance_pct": 0, "rating": "Average"}

        variance_pct = ((actual - benchmark) / benchmark) * 100

        # Rating Logic
        if variance_pct > 20: rating = "Elite"
        elif variance_pct > 5: rating = "Above Average"
        elif variance_pct > -5: rating = "Average"
        elif variance_pct > -20: rating = "Below Average"
        else: rating = "At Risk"

        return {
            "actual": round(float(actual), 1),
            "benchmark": float(benchmark),
            "variance_pct": round(float(variance_pct), 1),
            "rating": rating
        }
