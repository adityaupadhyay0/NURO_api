import logging
from core.database import GlobalBenchmark
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

class BenchmarkService:
    def __init__(self):
        pass

    def get_benchmark(self, db: Session, industry: str, platform: str, media_type: str):
        """
        Retrieves the most relevant benchmark using a hierarchical fallback system.
        Exact Match -> Platform + Media -> Industry + Media -> Global Fallback
        """
        # 1. Exact Match
        bench = db.query(GlobalBenchmark).filter_by(
            industry=industry, platform=platform, media_type=media_type
        ).first()
        if bench:
            return bench, f"Exact Match ({industry}/{platform})"

        # 2. Platform + Media Match
        bench = db.query(GlobalBenchmark).filter_by(
            platform=platform, media_type=media_type
        ).first()
        if bench:
            return bench, f"Platform Average ({platform})"

        # 3. Industry + Media Match
        bench = db.query(GlobalBenchmark).filter_by(
            industry=industry, media_type=media_type
        ).first()
        if bench:
            return bench, f"Industry Average ({industry})"

        # 4. Global Fallback
        bench = db.query(GlobalBenchmark).filter_by(industry="Global").first()
        if bench:
            return bench, "Global Media Average"

        return None, "No Benchmark Found"

    def calculate_rating(self, actual_value: float, benchmark_value: float):
        """
        Calculates variance and assigns a performance rating.
        Ratings: Elite, Above Average, Average, Below Average, At Risk
        """
        if benchmark_value == 0:
            return 0.0, "N/A"

        variance_pct = ((actual_value - benchmark_value) / benchmark_value) * 100

        if variance_pct > 20:
            rating = "Elite"
        elif variance_pct > 5:
            rating = "Above Average"
        elif variance_pct >= -5:
            rating = "Average"
        elif variance_pct >= -20:
            rating = "Below Average"
        else:
            rating = "At Risk"

        return variance_pct, rating

    def get_performance_report(self, db: Session, kpis: dict, industry: str, platform: str, media_type: str):
        """
        Generates a full benchmarking report for a set of marketing KPIs.
        kpis: dict of lists or single values (averages will be taken if lists)
        """
        benchmark, match_type = self.get_benchmark(db, industry, platform, media_type)
        if not benchmark:
            return {"error": "No benchmark data available", "context": {"match_type": match_type}}

        report = {
            "ratings": {},
            "context": {
                "match_type": match_type,
                "matched_industry": benchmark.industry,
                "matched_platform": benchmark.platform,
                "matched_media": benchmark.media_type
            }
        }

        bench_data = benchmark.kpi_content

        for kpi_name, value in kpis.items():
            if kpi_name not in bench_data:
                continue

            # Handle list of values (timeline) by taking the mean
            actual_val = value
            if isinstance(value, list):
                actual_val = sum(value) / len(value) if value else 0.0

            variance, rating = self.calculate_rating(actual_val, bench_data[kpi_name])
            report["ratings"][kpi_name] = {
                "actual": round(actual_val, 2),
                "benchmark": bench_data[kpi_name],
                "variance_pct": round(variance, 2),
                "rating": rating
            }

        return report
