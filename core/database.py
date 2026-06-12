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
    industry = Column(String, index=True) # D2C, SaaS, Info Products, etc.
    platform = Column(String, index=True) # Meta, TikTok, LinkedIn, YouTube
    media_type = Column(String, index=True) # video, image, text, url

    # KPI Standards (Aggregated Averages)
    avg_scroll_stop_rate = Column(Float)
    avg_purchase_intent = Column(Float)
    avg_clarity_score = Column(Float)
    avg_viral_potential = Column(Float)
    avg_winning_probability = Column(Float)

    last_updated = Column(DateTime, default=get_utc_now)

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

    # Seed Global Benchmarks if empty
    if not db.query(GlobalBenchmark).first():
        logger.info("Seeding Global Benchmarks...")
        benchmarks = [
            # Meta - D2C - Video (Gold Standard)
            GlobalBenchmark(
                industry="D2C", platform="Meta", media_type="video",
                avg_scroll_stop_rate=72.5, avg_purchase_intent=64.2,
                avg_clarity_score=85.0, avg_viral_potential=45.5,
                avg_winning_probability=68.0
            ),
            # TikTok - Info Products - Video
            GlobalBenchmark(
                industry="Info Products", platform="TikTok", media_type="video",
                avg_scroll_stop_rate=88.4, avg_purchase_intent=52.1,
                avg_clarity_score=78.5, avg_viral_potential=92.3,
                avg_winning_probability=74.5
            ),
            # LinkedIn - SaaS - Text/URL
            GlobalBenchmark(
                industry="SaaS", platform="LinkedIn", media_type="url",
                avg_scroll_stop_rate=45.2, avg_purchase_intent=78.5,
                avg_clarity_score=94.2, avg_viral_potential=22.1,
                avg_winning_probability=62.4
            ),
            # Global Media Averages (Fallbacks)
            GlobalBenchmark(
                industry="Global", platform="Global", media_type="video",
                avg_scroll_stop_rate=65.0, avg_purchase_intent=55.0,
                avg_clarity_score=80.0, avg_viral_potential=50.0,
                avg_winning_probability=55.0
            )
        ]
        db.add_all(benchmarks)
        db.commit()

    db.close()

if __name__ == "__main__":
    init_db()
    print("Database Initialized.")
