from sqlalchemy import create_engine, Column, String, Float, Integer, JSON, DateTime, ForeignKey, Index
from sqlalchemy.orm import declarative_base, sessionmaker
from datetime import datetime, UTC

Base = declarative_base()

def get_utc_now():
    return datetime.now(UTC)

class User(Base):
    __tablename__ = 'users'
    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    role = Column(String, default="Marketer") # Admin, Marketer, Viewer
    created_at = Column(DateTime, default=get_utc_now)

class Campaign(Base):
    __tablename__ = 'campaigns'
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, unique=True)
    created_at = Column(DateTime, default=get_utc_now)

class AnalysisTask(Base):
    __tablename__ = 'analysis_tasks'
    id = Column(String, primary_key=True)
    campaign_id = Column(Integer, ForeignKey('campaigns.id'))
    media_type = Column(String)
    file_path = Column(String)

    # Audience Parameters (MMP)
    audience_age = Column(String, nullable=True)
    audience_platform = Column(String, nullable=True)
    audience_industry = Column(String, nullable=True)
    audience_awareness = Column(String, nullable=True)
    persona_description = Column(String, nullable=True)

    status = Column(String, default="processing")
    results = Column(JSON, nullable=True) # Predicted Neuro & Marketing KPIs
    ai_advice = Column(String, nullable=True)
    created_at = Column(DateTime, default=get_utc_now)

class MarketingResult(Base):
    __tablename__ = 'marketing_results'
    id = Column(Integer, primary_key=True, autoincrement=True)
    task_id = Column(String, ForeignKey('analysis_tasks.id'))
    ctr = Column(Float, nullable=True)
    cpc = Column(Float, nullable=True)
    cpa = Column(Float, nullable=True)
    conversion_rate = Column(Float, nullable=True)
    notes = Column(String, nullable=True)
    created_at = Column(DateTime, default=get_utc_now)

class GlobalBenchmark(Base):
    __tablename__ = 'global_benchmarks'
    id = Column(Integer, primary_key=True, autoincrement=True)
    industry = Column(String, index=True)
    platform = Column(String, index=True)
    media_type = Column(String, index=True)
    kpi_name = Column(String) # ScrollStopRate, PurchaseIntent, Clarity, etc.
    value = Column(Float)
    last_updated = Column(DateTime, default=get_utc_now, onupdate=get_utc_now)

    __table_args__ = (
        Index('ix_benchmark_lookup', 'industry', 'platform', 'media_type'),
    )

# Database Setup
import logging
from core.config import DB_PATH

logger = logging.getLogger(__name__)

logger.info(f"Connecting to database at {DB_PATH}")
engine = create_engine(DB_PATH)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def init_db():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    # Initial mock campaign
    if not db.query(Campaign).filter_by(name="Default Campaign").first():
        db.add(Campaign(name="Default Campaign"))
        db.commit()

    # Seed Global Benchmarks
    if not db.query(GlobalBenchmark).first():
        benchmarks = [
            # Meta D2C
            GlobalBenchmark(industry="D2C", platform="Meta", media_type="video", kpi_name="ScrollStopRate", value=65.0),
            GlobalBenchmark(industry="D2C", platform="Meta", media_type="video", kpi_name="PurchaseIntent", value=45.0),
            GlobalBenchmark(industry="D2C", platform="Meta", media_type="video", kpi_name="Clarity", value=80.0),
            GlobalBenchmark(industry="D2C", platform="Meta", media_type="video", kpi_name="ViralPotential", value=50.0),

            # LinkedIn SaaS
            GlobalBenchmark(industry="SaaS", platform="LinkedIn", media_type="video", kpi_name="ScrollStopRate", value=40.0),
            GlobalBenchmark(industry="SaaS", platform="LinkedIn", media_type="video", kpi_name="PurchaseIntent", value=35.0),
            GlobalBenchmark(industry="SaaS", platform="LinkedIn", media_type="video", kpi_name="Clarity", value=90.0),
            GlobalBenchmark(industry="SaaS", platform="LinkedIn", media_type="video", kpi_name="ViralPotential", value=20.0),

            # TikTok Info Products
            GlobalBenchmark(industry="Info Products", platform="TikTok", media_type="video", kpi_name="ScrollStopRate", value=75.0),
            GlobalBenchmark(industry="Info Products", platform="TikTok", media_type="video", kpi_name="PurchaseIntent", value=55.0),
            GlobalBenchmark(industry="Info Products", platform="TikTok", media_type="video", kpi_name="Clarity", value=70.0),
            GlobalBenchmark(industry="Info Products", platform="TikTok", media_type="video", kpi_name="ViralPotential", value=85.0),

            # Global Fallbacks (Video)
            GlobalBenchmark(industry="Global", platform="Global", media_type="video", kpi_name="ScrollStopRate", value=50.0),
            GlobalBenchmark(industry="Global", platform="Global", media_type="video", kpi_name="PurchaseIntent", value=40.0),
            GlobalBenchmark(industry="Global", platform="Global", media_type="video", kpi_name="Clarity", value=75.0),
            GlobalBenchmark(industry="Global", platform="Global", media_type="video", kpi_name="ViralPotential", value=40.0),
        ]
        db.add_all(benchmarks)
        db.commit()
        logger.info("Seeded Global Benchmarks.")

    db.close()

if __name__ == "__main__":
    init_db()
    print("Database Initialized.")
