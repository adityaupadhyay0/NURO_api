from sqlalchemy import create_engine, Column, String, Float, Integer, JSON, DateTime, ForeignKey
from sqlalchemy.orm import declarative_base, sessionmaker
from datetime import datetime, UTC
import logging
from core.config import DB_PATH

Base = declarative_base()
logger = logging.getLogger(__name__)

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
    industry = Column(String, index=True) # e.g., D2C, SaaS
    platform = Column(String, index=True) # e.g., Meta, TikTok
    media_type = Column(String, index=True) # e.g., video, text

    # Benchmarks (Aggregated Means)
    avg_scroll_stop_rate = Column(Float)
    avg_purchase_intent = Column(Float)
    avg_clarity = Column(Float)
    avg_viral_potential = Column(Float)
    avg_winning_probability = Column(Float)

    last_updated = Column(DateTime, default=get_utc_now)

# Database Setup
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

    # Seed Global Benchmarks (Gold Standard)
    if not db.query(GlobalBenchmark).first():
        benchmarks = [
            # Meta - D2C - Video
            GlobalBenchmark(
                industry="D2C", platform="Meta", media_type="video",
                avg_scroll_stop_rate=72.5, avg_purchase_intent=65.0,
                avg_clarity=85.0, avg_viral_potential=55.0,
                avg_winning_probability=68.0
            ),
            # LinkedIn - SaaS - Video
            GlobalBenchmark(
                industry="SaaS", platform="LinkedIn", media_type="video",
                avg_scroll_stop_rate=45.0, avg_purchase_intent=52.0,
                avg_clarity=92.0, avg_viral_potential=30.0,
                avg_winning_probability=55.0
            ),
            # TikTok - Info Products - Video
            GlobalBenchmark(
                industry="Info Products", platform="TikTok", media_type="video",
                avg_scroll_stop_rate=88.0, avg_purchase_intent=45.0,
                avg_clarity=75.0, avg_viral_potential=85.0,
                avg_winning_probability=62.0
            ),
            # Global Defaults
            GlobalBenchmark(
                industry="Global", platform="Global", media_type="video",
                avg_scroll_stop_rate=60.0, avg_purchase_intent=50.0,
                avg_clarity=80.0, avg_viral_potential=40.0,
                avg_winning_probability=50.0
            ),
            GlobalBenchmark(
                industry="Global", platform="Global", media_type="text",
                avg_scroll_stop_rate=40.0, avg_purchase_intent=30.0,
                avg_clarity=90.0, avg_viral_potential=20.0,
                avg_winning_probability=35.0
            ),
            GlobalBenchmark(
                industry="Global", platform="Global", media_type="url",
                avg_scroll_stop_rate=55.0, avg_purchase_intent=45.0,
                avg_clarity=85.0, avg_viral_potential=25.0,
                avg_winning_probability=48.0
            )
        ]
        db.add_all(benchmarks)
        db.commit()
        logger.info("Global Benchmarks seeded.")

    db.close()

if __name__ == "__main__":
    init_db()
    print("Database Initialized.")
