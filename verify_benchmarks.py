from core.database import SessionLocal, GlobalBenchmark

db = SessionLocal()
benchmarks = db.query(GlobalBenchmark).all()
print(f"Total Benchmarks: {len(benchmarks)}")
for b in benchmarks:
    print(f"{b.industry} | {b.platform} | {b.media_type} | {b.kpi_name}: {b.benchmark_value}")
db.close()
