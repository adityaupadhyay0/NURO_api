import logging
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from core.database import GlobalBenchmark, SessionLocal

logger = logging.getLogger(__name__)

class BenchmarkService:
    def __init__(self, db: Optional[Session] = None):
        self._db = db
        self._external_session = db is not None

    def __enter__(self):
        if not self._db:
            self._db = SessionLocal()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if not self._external_session and self._db:
            self._db.close()

    def get_performance_report(self, results: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Enriches results with benchmark ratings and market context.
        context: {industry, platform, media_type}
        """
        industry = context.get("industry", "D2C")
        platform = context.get("platform", "Meta")
        media_type = context.get("media_type", "video")

        benchmark = self._find_benchmark(industry, platform, media_type)
        if not benchmark:
            logger.warning(f"No benchmark found for {industry}/{platform}/{media_type}")
            return results

        report = {
            "context": {
                "matched_industry": benchmark.industry,
                "matched_platform": benchmark.platform,
                "matched_media": benchmark.media_type
            },
            "ratings": {},
            "benchmarks": {
                "ScrollStopRate": benchmark.scroll_stop_rate,
                "PurchaseIntent": benchmark.purchase_intent,
                "Clarity": benchmark.clarity_score,
                "ViralPotential": benchmark.viral_potential,
                "WinningProbability": benchmark.winning_probability
            }
        }

        # Calculate ratings for each KPI
        kpis_to_check = {
            "ScrollStopRate": results["marketing_kpis"].get("ScrollStopRate"),
            "PurchaseIntent": results["marketing_kpis"].get("PurchaseIntent"),
            "Clarity": results["marketing_kpis"].get("Clarity"),
            "ViralPotential": results["marketing_kpis"].get("ViralPotential"),
            "WinningProbability": results.get("winning_probability")
        }

        for kpi, val in kpis_to_check.items():
            if val is None:
                continue

            # Use mean for list of values
            avg_val = sum(val) / len(val) if isinstance(val, list) else val
            benchmark_val = getattr(benchmark, self._map_kpi_to_db_field(kpi))

            # Division by zero check
            if benchmark_val and benchmark_val != 0:
                variance_pct = ((avg_val - benchmark_val) / benchmark_val * 100)
            else:
                variance_pct = 0

            rating = self._get_rating(variance_pct)

            report["ratings"][kpi] = {
                "rating": rating,
                "variance_pct": round(variance_pct, 1),
                "benchmark_value": benchmark_val,
                "actual_value": round(avg_val, 1)
            }

        results["benchmark_report"] = report
        return results

    def _find_benchmark(self, industry: str, platform: str, media_type: str) -> Optional[GlobalBenchmark]:
        db = self._db
        if not db:
            logger.error("Database session not initialized in BenchmarkService")
            return None

        # 1. Exact Match
        bench = db.query(GlobalBenchmark).filter_by(industry=industry, platform=platform, media_type=media_type).first()
        if bench: return bench

        # 2. Platform + Media (Across industries)
        bench = db.query(GlobalBenchmark).filter_by(platform=platform, media_type=media_type).first()
        if bench: return bench

        # 3. Industry + Media (Across platforms)
        bench = db.query(GlobalBenchmark).filter_by(industry=industry, media_type=media_type).first()
        if bench: return bench

        # 4. Global Media Average
        bench = db.query(GlobalBenchmark).filter_by(industry="Global", platform="Global", media_type=media_type).first()
        return bench

    def _map_kpi_to_db_field(self, kpi: str) -> str:
        mapping = {
            "ScrollStopRate": "scroll_stop_rate",
            "PurchaseIntent": "purchase_intent",
            "Clarity": "clarity_score",
            "ViralPotential": "viral_potential",
            "WinningProbability": "winning_probability"
        }
        return mapping.get(kpi)

    def _get_rating(self, variance_pct: float) -> str:
        if variance_pct > 20: return "Elite"
        if variance_pct > 5: return "Above Average"
        if variance_pct >= -5: return "Average"
        if variance_pct >= -20: return "Below Average"
        return "At Risk"
