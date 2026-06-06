from sqlalchemy.orm import Session
from core.database import GlobalBenchmark
import logging

logger = logging.getLogger(__name__)

class BenchmarkService:
    def __init__(self, db: Session):
        self.db = db

    def get_benchmark(self, industry: str, platform: str, media_type: str = "video"):
        """
        Fetches the most relevant benchmark using a hierarchical fallback system.
        Hierarchy:
        1. Exact Match (Industry + Platform + Media)
        2. Platform Match (Global Industry + Platform + Media)
        3. Industry Match (Industry + Global Platform + Media)
        4. Global Match (Global Industry + Global Platform + Media)
        """

        # 1. Exact Match
        bench = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.industry == industry,
            GlobalBenchmark.platform == platform,
            GlobalBenchmark.media_type == media_type
        ).first()
        if bench:
            return bench, "Exact Match"

        # 2. Platform Match (Generic Industry)
        bench = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.platform == platform,
            GlobalBenchmark.media_type == media_type
        ).first()
        if bench:
            return bench, f"Platform Match ({platform})"

        # 3. Industry Match (Generic Platform)
        bench = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.industry == industry,
            GlobalBenchmark.media_type == media_type
        ).first()
        if bench:
            return bench, f"Industry Match ({industry})"

        # 4. Global Fallback
        bench = self.db.query(GlobalBenchmark).filter(
            GlobalBenchmark.industry == "Global",
            GlobalBenchmark.platform == "Global"
        ).first()

        return bench, "Global Average"

    def calculate_rating(self, value, benchmark_value):
        if benchmark_value == 0:
            return "Average", 0

        variance_pct = ((value - benchmark_value) / benchmark_value) * 100

        if variance_pct > 20:
            return "Elite", variance_pct
        elif variance_pct > 5:
            return "Above Average", variance_pct
        elif variance_pct > -5:
            return "Average", variance_pct
        elif variance_pct > -20:
            return "Below Average", variance_pct
        else:
            return "At Risk", variance_pct

    def get_performance_report(self, results, audience_params, media_type="video"):
        industry = audience_params.get("industry", "D2C")
        platform = audience_params.get("platform", "Meta")

        bench, match_type = self.get_benchmark(industry, platform, media_type)

        if not bench:
            return {"error": "No benchmarks found"}

        kpis = results.get("marketing_kpis", {})
        report = {
            "context": {
                "matched_industry": bench.industry,
                "matched_platform": bench.platform,
                "match_type": match_type
            },
            "ratings": {},
            "benchmarks": {
                "ScrollStopRate": bench.scroll_stop_rate,
                "PurchaseIntent": bench.purchase_intent,
                "Clarity": bench.clarity_score,
                "ViralPotential": bench.viral_potential,
                "WinningProbability": bench.winning_probability
            }
        }

        # Mapping internal keys to benchmark columns
        mapping = {
            "ScrollStopRate": bench.scroll_stop_rate,
            "PurchaseIntent": bench.purchase_intent,
            "Clarity": bench.clarity_score,
            "ViralPotential": bench.viral_potential
        }

        for kpi, b_val in mapping.items():
            if kpi in kpis:
                avg_val = sum(kpis[kpi]) / len(kpis[kpi])
                rating, variance = self.calculate_rating(avg_val, b_val)
                report["ratings"][kpi] = {
                    "rating": rating,
                    "variance_pct": round(variance, 2),
                    "actual_avg": round(avg_val, 2)
                }

        # Winning Probability (Aggregated)
        win_prob = results.get("winning_probability", 0)
        rating, variance = self.calculate_rating(win_prob, bench.winning_probability)
        report["ratings"]["WinningProbability"] = {
            "rating": rating,
            "variance_pct": round(variance, 2),
            "actual": round(win_prob, 2)
        }

        return report
