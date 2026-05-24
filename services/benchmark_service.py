from sqlalchemy.orm import Session
from core.database import GlobalBenchmark, AnalysisTask
import numpy as np

class BenchmarkService:
    @staticmethod
    def get_benchmark_for_task(db: Session, task: AnalysisTask):
        """Finds the most relevant performance benchmark based on industry, platform, and media type."""
        # 1. Try Exact Match (Industry + Platform + Media Type)
        benchmark = db.query(GlobalBenchmark).filter(
            GlobalBenchmark.industry == task.audience_industry,
            GlobalBenchmark.platform == task.audience_platform,
            GlobalBenchmark.media_type == task.media_type
        ).first()
        if benchmark: return benchmark

        # 2. Fallback: Match by Platform + Media Type
        benchmark = db.query(GlobalBenchmark).filter(
            GlobalBenchmark.platform == task.audience_platform,
            GlobalBenchmark.media_type == task.media_type
        ).first()
        if benchmark: return benchmark

        # 3. Fallback: Match by Industry + Media Type
        benchmark = db.query(GlobalBenchmark).filter(
            GlobalBenchmark.industry == task.audience_industry,
            GlobalBenchmark.media_type == task.media_type
        ).first()
        if benchmark: return benchmark

        # 4. Ultimate Fallback: Match by Media Type
        return db.query(GlobalBenchmark).filter(GlobalBenchmark.media_type == task.media_type).first()

    @staticmethod
    def compare_to_benchmark(task_results, benchmark: GlobalBenchmark):
        """Calculates the delta between task results and the global standard."""
        if not benchmark or not task_results:
            return None

        kpis = task_results.get("marketing_kpis", {})
        if not kpis:
            return None

        # Calculate Task Averages
        task_ssr = np.mean(kpis.get("ScrollStopRate", [0]))
        task_pi = np.mean(kpis.get("PurchaseIntent", [0]))
        task_clarity = np.mean(kpis.get("Clarity", [0]))
        task_viral = np.mean(kpis.get("ViralPotential", [0]))
        task_win_prob = task_results.get("winning_probability", 0)

        comparison = {
            "benchmark_info": {
                "industry": benchmark.industry,
                "platform": benchmark.platform,
                "media_type": benchmark.media_type
            },
            "deltas": {
                "ScrollStopRate": round(float(task_ssr - benchmark.avg_scroll_stop_rate), 2),
                "PurchaseIntent": round(float(task_pi - benchmark.avg_purchase_intent), 2),
                "Clarity": round(float(task_clarity - benchmark.avg_clarity_score), 2),
                "ViralPotential": round(float(task_viral - benchmark.avg_viral_potential), 2),
                "WinningProbability": round(float(task_win_prob - benchmark.avg_winning_probability), 2)
            }
        }

        # Performance Rating Logic
        win_delta = comparison["deltas"]["WinningProbability"]
        if win_delta > 15:
            rating = "Elite (Top 1%)"
        elif win_delta > 5:
            rating = "Above Average (Top 15%)"
        elif win_delta > -5:
            rating = "Competitive (Market Average)"
        elif win_delta > -15:
            rating = "Underperforming"
        else:
            rating = "Critically Low Engagement"

        comparison["performance_rating"] = rating
        return comparison
