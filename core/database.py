from sqlalchemy import create_engine, Column, String, Float, Integer, JSON, DateTime, ForeignKey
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
    industry = Column(String, index=True) # e.g. D2C, SaaS, Global
    platform = Column(String, index=True) # e.g. Meta, TikTok, Global
    media_type = Column(String, index=True) # e.g. video, image, text
    kpi_name = Column(String) # ScrollStopRate, PurchaseIntent, etc.
    value = Column(Float)
    last_updated = Column(DateTime, default=get_utc_now, onupdate=get_utc_now)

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

    # Seed Initial "Gold Standard" Benchmarks
    if not db.query(GlobalBenchmark).first():
        logger.info("Seeding Gold Standard benchmarks...")
        benchmarks = [
            # Meta D2C Video
            GlobalBenchmark(industry="D2C", platform="Meta", media_type="video", kpi_name="ScrollStopRate", value=32.5),
            GlobalBenchmark(industry="D2C", platform="Meta", media_type="video", kpi_name="PurchaseIntent", value=18.2),
            GlobalBenchmark(industry="D2C", platform="Meta", media_type="video", kpi_name="Clarity", value=85.0),
            GlobalBenchmark(industry="D2C", platform="Meta", media_type="video", kpi_name="ViralPotential", value=22.4),

            # TikTok Info Products Video
            GlobalBenchmark(industry="Info Products", platform="TikTok", media_type="video", kpi_name="ScrollStopRate", value=45.0),
            GlobalBenchmark(industry="Info Products", platform="TikTok", media_type="video", kpi_name="PurchaseIntent", value=25.5),
            GlobalBenchmark(industry="Info Products", platform="TikTok", media_type="video", kpi_name="Clarity", value=78.0),
            GlobalBenchmark(industry="Info Products", platform="TikTok", media_type="video", kpi_name="ViralPotential", value=42.0),

            # LinkedIn SaaS Video
            GlobalBenchmark(industry="SaaS", platform="LinkedIn", media_type="video", kpi_name="ScrollStopRate", value=28.0),
            GlobalBenchmark(industry="SaaS", platform="LinkedIn", media_type="video", kpi_name="PurchaseIntent", value=12.5),
            GlobalBenchmark(industry="SaaS", platform="LinkedIn", media_type="video", kpi_name="Clarity", value=92.0),
            GlobalBenchmark(industry="SaaS", platform="LinkedIn", media_type="video", kpi_name="ViralPotential", value=15.0),

            # Global Defaults (Fallback)
            GlobalBenchmark(industry="Global", platform="Global", media_type="video", kpi_name="ScrollStopRate", value=25.0),
            GlobalBenchmark(industry="Global", platform="Global", media_type="video", kpi_name="PurchaseIntent", value=10.0),
            GlobalBenchmark(industry="Global", platform="Global", media_type="video", kpi_name="Clarity", value=75.0),
            GlobalBenchmark(industry="Global", platform="Global", media_type="video", kpi_name="ViralPotential", value=10.0),
        ]
        db.add_all(benchmarks)
        db.commit()

    db.close()

if __name__ == "__main__":
    init_db()
    print("Database Initialized.")
