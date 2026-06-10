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
    industry = Column(String, index=True) # e.g. D2C, SaaS, Info Products
    platform = Column(String, index=True) # e.g. Meta, TikTok, LinkedIn
    media_type = Column(String, index=True) # e.g. video, text, url
    kpi_name = Column(String) # e.g. ScrollStopRate, PurchaseIntent
    benchmark_value = Column(Float)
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
            # Meta - D2C - Video
            {"industry": "D2C", "platform": "Meta", "media_type": "video", "kpi_name": "ScrollStopRate", "benchmark_value": 65.0},
            {"industry": "D2C", "platform": "Meta", "media_type": "video", "kpi_name": "PurchaseIntent", "benchmark_value": 45.0},
            {"industry": "D2C", "platform": "Meta", "media_type": "video", "kpi_name": "Clarity", "benchmark_value": 80.0},
            {"industry": "D2C", "platform": "Meta", "media_type": "video", "kpi_name": "ViralPotential", "benchmark_value": 50.0},

            # TikTok - Info Products - Video
            {"industry": "Info Products", "platform": "TikTok", "media_type": "video", "kpi_name": "ScrollStopRate", "benchmark_value": 78.0},
            {"industry": "Info Products", "platform": "TikTok", "media_type": "video", "kpi_name": "PurchaseIntent", "benchmark_value": 55.0},
            {"industry": "Info Products", "platform": "TikTok", "media_type": "video", "kpi_name": "Clarity", "benchmark_value": 70.0},
            {"industry": "Info Products", "platform": "TikTok", "media_type": "video", "kpi_name": "ViralPotential", "benchmark_value": 85.0},

            # LinkedIn - SaaS - Video
            {"industry": "SaaS", "platform": "LinkedIn", "media_type": "video", "kpi_name": "ScrollStopRate", "benchmark_value": 52.0},
            {"industry": "SaaS", "platform": "LinkedIn", "media_type": "video", "kpi_name": "PurchaseIntent", "benchmark_value": 38.0},
            {"industry": "SaaS", "platform": "LinkedIn", "media_type": "video", "kpi_name": "Clarity", "benchmark_value": 92.0},
            {"industry": "SaaS", "platform": "LinkedIn", "media_type": "video", "kpi_name": "ViralPotential", "benchmark_value": 35.0},

            # Global Defaults (Fallback)
            {"industry": "Global", "platform": "Global", "media_type": "video", "kpi_name": "ScrollStopRate", "benchmark_value": 60.0},
            {"industry": "Global", "platform": "Global", "media_type": "video", "kpi_name": "PurchaseIntent", "benchmark_value": 40.0},
            {"industry": "Global", "platform": "Global", "media_type": "video", "kpi_name": "Clarity", "benchmark_value": 80.0},
            {"industry": "Global", "platform": "Global", "media_type": "video", "kpi_name": "ViralPotential", "benchmark_value": 45.0},
        ]
        for b_data in benchmarks:
            db.add(GlobalBenchmark(**b_data))
        db.commit()
        logger.info("Global Benchmarks seeded.")

    db.close()

if __name__ == "__main__":
    init_db()
    print("Database Initialized.")
