import base64
import json
from typing import List, Dict, Any, Optional
from fastapi import FastAPI, Depends, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.app.models.database import (
    init_db, get_db, get_or_create_profile, UserProfile, StudyPlan, QuizHistory
)
from backend.app.services.tutor_service import tutor_service
from backend.app.services.audio_service import audio_service

# Initialize database
init_db()

app = FastAPI(
    title="AI Personalized Learning Tutor Backend",
    description="FastAPI service for custom study plans, explanations, quizzes, and voice learning."
)

# Enable CORS for Streamlit
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Pydantic Request/Response Models ---

class ProfileUpdate(BaseModel):
    name: Optional[str] = None
    grade: Optional[str] = None
    goal: Optional[str] = None
    learning_style: Optional[str] = None

class StudyPlanCreate(BaseModel):
    subject: str
    goal: Optional[str] = None

class ToggleStepRequest(BaseModel):
    plan_id: int
    step_id: int

class DoubtRequest(BaseModel):
    query: str
    history: List[Dict[str, str]] = []
    voice_response: bool = False

class DoubtResponse(BaseModel):
    response: str
    audio_base64: Optional[str] = None  # Base64 encoded MP3 audio bytes

class ExplainRequest(BaseModel):
    topic: str

class ExplainResponse(BaseModel):
    explanation: str
    audio_base64: Optional[str] = None

class QuizGenerateRequest(BaseModel):
    topic: str
    num_questions: int = 5

class QuizSubmitRequest(BaseModel):
    topic: str
    score: float  # Percentage score
    total_questions: int
    incorrect_topics: List[str] = []  # Topics the user got wrong
    correct_topics: List[str] = []    # Topics the user got right

# --- Routes ---

@app.get("/")
def read_root():
    return {"message": "Welcome to the AI Personalized Learning Tutor API!"}

# -- Profile Routes --

@app.get("/api/profile")
def get_profile(db: Session = Depends(get_db)):
    profile = get_or_create_profile(db)
    return {
        "id": profile.id,
        "name": profile.name,
        "grade": profile.grade,
        "goal": profile.goal,
        "learning_style": profile.learning_style,
        "weak_topics": profile.get_weak_topics()
    }

@app.post("/api/profile")
def update_profile(data: ProfileUpdate, db: Session = Depends(get_db)):
    profile = get_or_create_profile(db)
    if data.name is not None:
        profile.name = data.name
    if data.grade is not None:
        profile.grade = data.grade
    if data.goal is not None:
        profile.goal = data.goal
    if data.learning_style is not None:
        profile.learning_style = data.learning_style
    
    db.commit()
    db.refresh(profile)
    return {
        "message": "Profile updated successfully",
        "profile": {
            "name": profile.name,
            "grade": profile.grade,
            "goal": profile.goal,
            "learning_style": profile.learning_style,
            "weak_topics": profile.get_weak_topics()
        }
    }

# -- Study Plan Routes --

@app.post("/api/study-plan/create")
def create_plan(data: StudyPlanCreate, db: Session = Depends(get_db)):
    profile = get_or_create_profile(db)
    
    # Generate study plan using LLM service
    raw_plan = tutor_service.create_study_plan(
        subject=data.subject,
        goal=data.goal or profile.goal,
        grade=profile.grade,
        learning_style=profile.learning_style,
        weak_topics=profile.get_weak_topics()
    )
    
    # Store in DB
    new_plan = StudyPlan(
        subject=data.subject,
        goal_description=data.goal or profile.goal
    )
    new_plan.set_plan_data(raw_plan)
    
    db.add(new_plan)
    db.commit()
    db.refresh(new_plan)
    
    return {
        "plan_id": new_plan.id,
        "subject": new_plan.subject,
        "goal_description": new_plan.goal_description,
        "created_at": new_plan.created_at,
        "steps": new_plan.get_plan_data()
    }

@app.get("/api/study-plan/active")
def get_active_plan(db: Session = Depends(get_db)):
    # Returns the most recently created study plan
    plan = db.query(StudyPlan).order_by(StudyPlan.id.desc()).first()
    if not plan:
        return {"plan_id": None, "steps": []}
    
    return {
        "plan_id": plan.id,
        "subject": plan.subject,
        "goal_description": plan.goal_description,
        "created_at": plan.created_at,
        "steps": plan.get_plan_data()
    }

@app.post("/api/study-plan/toggle-step")
def toggle_step(data: ToggleStepRequest, db: Session = Depends(get_db)):
    plan = db.query(StudyPlan).filter(StudyPlan.id == data.plan_id).first()
    if not plan:
        raise HTTPException(status_code=404, detail="Study plan not found")
    
    steps = plan.get_plan_data()
    updated = False
    for step in steps:
        if step.get("id") == data.step_id:
            step["completed"] = not step.get("completed", False)
            updated = True
            break
            
    if not updated:
        raise HTTPException(status_code=404, detail="Step ID not found in plan")
        
    plan.set_plan_data(steps)
    db.commit()
    
    return {"message": "Step completion status toggled", "steps": steps}

# -- Explanation & Doubt Solvers --

@app.post("/api/concept/explain", response_model=ExplainResponse)
def explain_concept(data: ExplainRequest, db: Session = Depends(get_db)):
    profile = get_or_create_profile(db)
    
    explanation = tutor_service.explain_concept(
        topic=data.topic,
        grade=profile.grade,
        learning_style=profile.learning_style
    )
    
    # Synthesize explanation TTS (capped for safety/performance)
    audio_base64 = None
    try:
        audio_bytes = audio_service.text_to_speech(explanation)
        if audio_bytes:
            audio_base64 = base64.b64encode(audio_bytes).decode("utf-8")
    except Exception as e:
        print(f"TTS Synthesis Failed: {e}")
        
    return ExplainResponse(explanation=explanation, audio_base64=audio_base64)

@app.post("/api/doubt/ask", response_model=DoubtResponse)
def ask_doubt(data: DoubtRequest, db: Session = Depends(get_db)):
    profile = get_or_create_profile(db)
    
    response_text = tutor_service.solve_doubt(
        chat_history=data.history,
        query=data.query,
        grade=profile.grade,
        learning_style=profile.learning_style
    )
    
    # Synthesize audio if requested
    audio_base64 = None
    if data.voice_response:
        try:
            audio_bytes = audio_service.text_to_speech(response_text)
            if audio_bytes:
                audio_base64 = base64.b64encode(audio_bytes).decode("utf-8")
        except Exception as e:
            print(f"Audio response generation failed: {e}")
            
    return DoubtResponse(response=response_text, audio_base64=audio_base64)

@app.post("/api/audio/transcribe")
async def transcribe_audio(file: UploadFile = File(...)):
    """
    Receives voice recording from Streamlit, transcribes it to text and returns.
    """
    audio_bytes = await file.read()
    transcription = audio_service.transcribe_audio(audio_bytes)
    return {"transcription": transcription}

# -- Quiz Endpoints with Weak Topic Tracking --

@app.post("/api/quiz/generate")
def generate_quiz(data: QuizGenerateRequest, db: Session = Depends(get_db)):
    profile = get_or_create_profile(db)
    questions = tutor_service.generate_quiz(
        topic=data.topic,
        grade=profile.grade,
        num_questions=data.num_questions
    )
    return {"topic": data.topic, "questions": questions}

@app.post("/api/quiz/submit-results")
def submit_quiz_results(data: QuizSubmitRequest, db: Session = Depends(get_db)):
    profile = get_or_create_profile(db)
    
    # Save to history
    history_item = QuizHistory(
        topic=data.topic,
        score=data.score,
        total_questions=data.total_questions,
        details_json=json.dumps({
            "correct_topics": data.correct_topics,
            "incorrect_topics": data.incorrect_topics
        })
    )
    db.add(history_item)
    
    # DYNAMIC WEAK TOPICS TRACKING
    # Update mastery levels in user profile
    weak_topics = profile.get_weak_topics()
    
    # Process topics the student struggled with
    # Decrease mastery or add them
    for t in data.incorrect_topics:
        current_mastery = weak_topics.get(t, 0.5)
        # Reduce mastery by 0.15, floor at 0.1
        new_mastery = max(0.1, current_mastery - 0.15)
        weak_topics[t] = round(new_mastery, 2)
        
    # Process topics the student got correct
    # Increase mastery
    for t in data.correct_topics:
        if t in weak_topics:
            current_mastery = weak_topics[t]
            # Increase mastery, if it reaches 0.8, remove from "weak topics" list
            new_mastery = current_mastery + 0.15
            if new_mastery >= 0.8:
                weak_topics.pop(t)
            else:
                weak_topics[t] = round(new_mastery, 2)
                
    # Also if overall score on the general quiz topic is bad (<60%), make sure the main topic is in weak topics
    if data.score < 60.0:
        main_topic = data.topic
        current_mastery = weak_topics.get(main_topic, 0.5)
        new_mastery = max(0.1, current_mastery - 0.2)
        weak_topics[main_topic] = round(new_mastery, 2)
    elif data.score >= 80.0 and data.topic in weak_topics:
        # Solid performance, remove or heavily bump up the main topic
        current_mastery = weak_topics[data.topic]
        new_mastery = current_mastery + 0.25
        if new_mastery >= 0.8:
            weak_topics.pop(data.topic)
        else:
            weak_topics[data.topic] = round(new_mastery, 2)

    profile.set_weak_topics(weak_topics)
    db.commit()
    
    return {
        "message": "Quiz history and profile mastery updated successfully",
        "new_score": data.score,
        "weak_topics": profile.get_weak_topics()
    }
