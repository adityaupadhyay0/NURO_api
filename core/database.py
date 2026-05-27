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
    industry = Column(String, index=True)
    platform = Column(String, index=True)
    media_type = Column(String, index=True)

    # Standard KPIs
    scroll_stop_rate = Column(Float)
    purchase_intent = Column(Float)
    clarity_score = Column(Float)
    brand_recall = Column(Float)
    viral_potential = Column(Float)
    winning_probability = Column(Float)

    updated_at = Column(DateTime, default=get_utc_now, onupdate=get_utc_now)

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
        benchmarks = [
            # Meta (D2C) - Gold Standard
            GlobalBenchmark(
                industry="D2C", platform="Meta", media_type="video",
                scroll_stop_rate=72.0, purchase_intent=65.0, clarity_score=88.0,
                brand_recall=70.0, viral_potential=60.0, winning_probability=68.0
            ),
            # LinkedIn (SaaS) - Gold Standard
            GlobalBenchmark(
                industry="SaaS", platform="LinkedIn", media_type="video",
                scroll_stop_rate=60.0, purchase_intent=55.0, clarity_score=92.0,
                brand_recall=80.0, viral_potential=40.0, winning_probability=62.0
            ),
            # TikTok (Info Products) - Gold Standard
            GlobalBenchmark(
                industry="Info Products", platform="TikTok", media_type="video",
                scroll_stop_rate=85.0, purchase_intent=70.0, clarity_score=80.0,
                brand_recall=60.0, viral_potential=90.0, winning_probability=75.0
            ),
            # Global Average (Video)
            GlobalBenchmark(
                industry="Global", platform="Global", media_type="video",
                scroll_stop_rate=65.0, purchase_intent=58.0, clarity_score=85.0,
                brand_recall=68.0, viral_potential=55.0, winning_probability=60.0
            ),
             # Global Average (Text/URL)
            GlobalBenchmark(
                industry="Global", platform="Global", media_type="url",
                scroll_stop_rate=50.0, purchase_intent=45.0, clarity_score=90.0,
                brand_recall=60.0, viral_potential=30.0, winning_probability=48.0
            )
        ]
        db.add_all(benchmarks)
        db.commit()
        logger.info("Seeded initial global benchmarks.")

    db.close()

if __name__ == "__main__":
    init_db()
    print("Database Initialized.")
