import json
from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, Float
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from backend.app.config import settings

# Setup SQLite Database
engine = create_engine(
    settings.DATABASE_URL, 
    connect_args={"check_same_thread": False} if "sqlite" in settings.DATABASE_URL else {}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class UserProfile(Base):
    __tablename__ = "user_profiles"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, default="Student")
    grade = Column(String, default="High School")
    goal = Column(String, default="General Learning & Mastery")
    learning_style = Column(String, default="Analogy-driven")  # "ELI5", "Analogy-driven", "Deep Dive", "Standard"
    
    # Store weak topics and their mastery scores (0.0 to 1.0) as JSON
    # e.g., '{"Newtonian Mechanics": 0.3, "Photosynthesis": 0.5}'
    weak_topics_json = Column(Text, default="{}")

    def get_weak_topics(self):
        try:
            return json.loads(self.weak_topics_json or "{}")
        except Exception:
            return {}

    def set_weak_topics(self, data):
        self.weak_topics_json = json.dumps(data)

class StudyPlan(Base):
    __tablename__ = "study_plans"

    id = Column(Integer, primary_key=True, index=True)
    subject = Column(String, index=True)
    goal_description = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Store the actual plan items as a JSON list
    # e.g., '[{"id": 1, "topic": "Introduction", "duration": "1 day", "completed": false}]'
    plan_data_json = Column(Text, default="[]")

    def get_plan_data(self):
        try:
            return json.loads(self.plan_data_json or "[]")
        except Exception:
            return []

    def set_plan_data(self, data):
        self.plan_data_json = json.dumps(data)

class QuizHistory(Base):
    __tablename__ = "quiz_histories"

    id = Column(Integer, primary_key=True, index=True)
    topic = Column(String, index=True)
    score = Column(Float)  # Percentage score e.g. 80.0
    total_questions = Column(Integer)
    taken_at = Column(DateTime, default=datetime.utcnow)
    
    # Details of performance (JSON string)
    details_json = Column(Text, default="{}")

# Create tables
def init_db():
    Base.metadata.create_all(bind=engine)

# Helper to get db session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Helper functions to initialize profile or get user profile
def get_or_create_profile(db):
    profile = db.query(UserProfile).first()
    if not profile:
        profile = UserProfile(
            name="Curious Learner",
            grade="High School",
            goal="Master STEM subjects",
            learning_style="Analogy-driven",
            weak_topics_json="{}"
        )
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return profile
