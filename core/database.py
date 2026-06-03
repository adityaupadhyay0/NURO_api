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
    industry = Column(String, index=True) # e.g., "D2C", "SaaS", "Global"
    platform = Column(String, index=True) # e.g., "Meta", "TikTok", "Global"
    media_type = Column(String, index=True) # e.g., "video", "image", "Global"

    # Benchmarked KPI Values (Averages)
    scroll_stop_rate = Column(Float)
    purchase_intent = Column(Float)
    clarity_score = Column(Float)
    viral_potential = Column(Float)

    created_at = Column(DateTime, default=get_utc_now)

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

    # Seed Gold Standard Benchmarks if empty
    if not db.query(GlobalBenchmark).first():
        benchmarks = [
            # Meta D2C Video (Gold Standard)
            GlobalBenchmark(industry="D2C", platform="Meta", media_type="video",
                            scroll_stop_rate=32.5, purchase_intent=18.2, clarity_score=85.0, viral_potential=12.5),
            # TikTok Info Products Video
            GlobalBenchmark(industry="Info Products", platform="TikTok", media_type="video",
                            scroll_stop_rate=45.0, purchase_intent=22.5, clarity_score=78.0, viral_potential=35.0),
            # LinkedIn SaaS Video
            GlobalBenchmark(industry="SaaS", platform="LinkedIn", media_type="video",
                            scroll_stop_rate=15.0, purchase_intent=12.0, clarity_score=92.0, viral_potential=5.0),
            # Global Averages (Fallbacks)
            GlobalBenchmark(industry="Global", platform="Global", media_type="video",
                            scroll_stop_rate=25.0, purchase_intent=15.0, clarity_score=80.0, viral_potential=15.0)
        ]
        db.add_all(benchmarks)
        db.commit()
        print("Global Benchmarks seeded.")

    db.close()

if __name__ == "__main__":
    init_db()
    print("Database Initialized.")
