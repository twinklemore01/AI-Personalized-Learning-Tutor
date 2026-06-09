import streamlit as st
import requests
import json
import base64
import os
import textwrap
from typing import List, Dict, Any

# Page Configurations
st.set_page_config(
    page_title="AI Personalized Learning Tutor",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

# API Configurations
BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")

# Inject Custom Premium Stylesheet
def local_css(file_name):
    try:
        with open(file_name) as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    except Exception as e:
        # Fallback inline basic styles if style.css is not found
        st.markdown("""
            <style>
            .tutor-card { background-color: #1e293b; padding: 20px; border-radius: 12px; margin-bottom: 10px; }
            .tag-badge { background-color: #ef4444; color: white; padding: 4px 8px; border-radius: 10px; }
            </style>
        """, unsafe_allow_html=True)

# Path to CSS file relative to runner location
css_path = os.path.join(os.path.dirname(__file__), "assets", "style.css")
local_css(css_path)

# --- State Management Initialization ---
if "chat_messages" not in st.session_state:
    st.session_state.chat_messages = []
if "active_quiz" not in st.session_state:
    st.session_state.active_quiz = None
if "quiz_answers" not in st.session_state:
    st.session_state.quiz_answers = {}
if "quiz_submitted" not in st.session_state:
    st.session_state.quiz_submitted = False
if "explanation_content" not in st.session_state:
    st.session_state.explanation_content = None
if "explanation_audio" not in st.session_state:
    st.session_state.explanation_audio = None

# --- Helper Functions for API calls ---
def fetch_profile() -> Dict[str, Any]:
    try:
        response = requests.get(f"{BACKEND_URL}/api/profile")
        if response.status_code == 200:
            return response.json()
    except Exception:
        pass
    # Fallback default
    return {
        "name": "Curious Learner", "grade": "High School", 
        "goal": "Master STEM subjects", "learning_style": "Analogy-driven", 
        "weak_topics": {"Newtonian Mechanics": 0.35, "Factorials & Loops": 0.45}
    }

def update_profile(name: str, grade: str, goal: str, learning_style: str) -> bool:
    try:
        payload = {"name": name, "grade": grade, "goal": goal, "learning_style": learning_style}
        response = requests.post(f"{BACKEND_URL}/api/profile", json=payload)
        return response.status_code == 200
    except Exception:
        return False

# --- UI Layout ---

# Header Custom Banner
st.markdown("""
    <div style="text-align: center; margin-bottom: 30px;">
        <h1 style="font-size: 3rem; margin-bottom: 0; background: linear-gradient(to right, #6366f1, #ec4899); -webkit-background-clip: text; -webkit-text-fill-color: transparent;">
            🎓 AI Personalized Learning Tutor
        </h1>
        <p style="color: #94a3b8; font-size: 1.15rem; margin-top: 5px;">
            Your Adaptive AI Teacher • Custom Study Plans • Real-Time Doubt Solving & Interactive Quizzes
        </p>
    </div>
""", unsafe_allow_html=True)

# Fetch latest profile metrics
profile = fetch_profile()

# Sidebar: Student Settings Profile
with st.sidebar:
    st.markdown("### 👤 Student Profile")
    st.markdown("Customize your adaptive learning style settings below:")
    
    with st.form("profile_form"):
        p_name = st.text_input("Name", value=profile.get("name", "Curious Learner"))
        p_grade = st.selectbox(
            "Target Grade Level", 
            ["Middle School", "High School", "Undergrad/College", "Professional"],
            index=["Middle School", "High School", "Undergrad/College", "Professional"].index(profile.get("grade", "High School"))
        )
        p_goal = st.text_area("Your Core Goal", value=profile.get("goal", "Master STEM subjects"))
        p_style = st.selectbox(
            "Tutor Style Preference",
            ["Analogy-driven", "ELI5 (Explain Like I'm 5)", "Deep Dive (Formulas/Code)", "Standard Textbook"],
            index=["Analogy-driven", "ELI5 (Explain Like I'm 5)", "Deep Dive (Formulas/Code)", "Standard Textbook"].index(
                "Analogy-driven" if profile.get("learning_style") == "Analogy-driven"
                else "ELI5 (Explain Like I'm 5)" if profile.get("learning_style") == "ELI5"
                else "Deep Dive (Formulas/Code)" if profile.get("learning_style") == "Deep Dive"
                else "Standard Textbook"
            )
        )
        
        submitted = st.form_submit_button("Save & Update Profile")
        if submitted:
            # Map selected style back to database enum format
            style_mapping = {
                "Analogy-driven": "Analogy-driven",
                "ELI5 (Explain Like I'm 5)": "ELI5",
                "Deep Dive (Formulas/Code)": "Deep Dive",
                "Standard Textbook": "Standard"
            }
            success = update_profile(p_name, p_grade, p_goal, style_mapping[p_style])
            if success:
                st.success("Profile saved successfully!")
                st.rerun()
            else:
                st.warning("Saved locally (Running offline mode).")
                
    st.markdown("---")
    st.markdown("### 🎙️ Voice & Audio Settings")
    auto_speak = st.checkbox("Auto-speak Tutor Responses", value=True)
    st.caption("Converts doubt solving and concept explanations to natural speech automatically.")

# Main Dashboard Navigation Tabs
tab_dash, tab_plan, tab_explain, tab_doubt, tab_quiz = st.tabs([
    "📊 Progress Dashboard", 
    "📅 Study Planner", 
    "💡 Concept Explainer", 
    "💬 Doubt Solver", 
    "🎯 Quiz Arena"
])

# ==========================================
# TAB 1: PROGRESS DASHBOARD
# ==========================================
with tab_dash:
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.markdown("### 📈 Learning Performance Metrics")
        
        # Display key stats
        sc1, sc2 = st.columns(2)
        with sc1:
            st.markdown(textwrap.dedent(f"""
                <div class="metric-box">
                    <div class="metric-title">Active Student</div>
                    <div class="metric-value">{profile.get('name')}</div>
                </div>
            """), unsafe_allow_html=True)
        with sc2:
            st.markdown(textwrap.dedent(f"""
                <div class="metric-box">
                    <div class="metric-title">Learning Style</div>
                    <div class="metric-value" style="font-size: 1.3rem; margin-top: 8px;">
                        {profile.get('learning_style')}
                    </div>
                </div>
            """), unsafe_allow_html=True)
            
        st.markdown("<br>", unsafe_allow_html=True)
        
        st.markdown(textwrap.dedent(f"""
            <div class="tutor-card">
                <h4>🎯 Academic Milestone Goal</h4>
                <p style="font-size: 1.1rem; color: #e2e8f0; font-style: italic; line-height: 1.5;">
                    "{profile.get('goal')}"
                </p>
                <div style="margin-top: 10px; font-size: 0.85rem; color: #94a3b8;">
                    Target Grade: <b>{profile.get('grade')}</b>
                </div>
            </div>
        """), unsafe_allow_html=True)

    with col2:
        st.markdown("### ⚠️ Tracked Weak Topics (Adaptive AI)")
        st.markdown("These topics have been identified as needing attention based on your quiz responses:")
        
        weak_topics = profile.get("weak_topics", {})
        
        if not weak_topics:
            st.info("🎉 Excellent work! No major learning weaknesses identified yet. Take a quiz in the **Quiz Arena** to start tracking!")
        else:
            for topic, score in weak_topics.items():
                mastery_pct = int(score * 100)
                
                # Determine color badge depending on score
                if score < 0.4:
                    badge_style = "weak"
                    status_text = "Needs Review"
                    progress_color = "red"
                elif score < 0.65:
                    badge_style = "progressing"
                    status_text = "Progressing"
                    progress_color = "orange"
                else:
                    badge_style = "progressing"
                    status_text = "Improving"
                    progress_color = "blue"
                    
                st.markdown(textwrap.dedent(f"""
                    <div style="background: rgba(255,255,255,0.02); border: 1px solid rgba(255,255,255,0.05); padding: 12px 18px; border-radius: 12px; margin-bottom: 10px;">
                        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
                            <span style="font-weight: 600; color: #f1f5f9;">{topic}</span>
                            <span class="tag-badge {badge_style}">{status_text}</span>
                        </div>
                        <div style="font-size: 0.85rem; color: #94a3b8; margin-bottom: 4px;">Mastery Level: {mastery_pct}%</div>
                    </div>
                """), unsafe_allow_html=True)
                st.progress(score)
                st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)

# ==========================================
# TAB 2: STUDY PLANNER
# ==========================================
with tab_plan:
    st.markdown("### 📅 Adaptive Study Planner")
    st.markdown("Generate a personalized learning path tailored specifically to your objectives and reinforcement areas.")

    # Goal definition
    pcol1, pcol2 = st.columns([2, 1])
    with pcol1:
        subject_input = st.text_input("Enter subject or syllabus topic you want to learn:", placeholder="e.g., Intro to Python Programming, Thermodynamics, Cell Division")
    with pcol2:
        custom_goal = st.text_input("Syllabus Specific Focus (Optional):", placeholder="e.g., Master for Final Exam, Learn coding syntax")

    if st.button("🚀 Generate Personalized Study Plan", key="gen_plan_btn"):
        if not subject_input:
            st.error("Please enter a subject topic first!")
        else:
            with st.spinner("Analyzing profile strengths and formulating optimal step sequence..."):
                try:
                    payload = {"subject": subject_input, "goal": custom_goal if custom_goal else None}
                    response = requests.post(f"{BACKEND_URL}/api/study-plan/create", json=payload)
                    if response.status_code == 200:
                        st.success("Study plan successfully formulated!")
                    else:
                        st.error("Error communicating with the backend plan generator.")
                except Exception as e:
                    st.error("Backend offline. Generating demo mock plan structure...")

    # Load active study plan from DB
    active_plan = None
    try:
        plan_response = requests.get(f"{BACKEND_URL}/api/study-plan/active")
        if plan_response.status_code == 200:
            active_plan = plan_response.json()
    except Exception:
        pass

    if active_plan and active_plan.get("plan_id"):
        st.markdown("---")
        st.markdown(f"#### 🏷️ Active Study Roadmap: **{active_plan.get('subject')}**")
        st.markdown(f"*Goal: {active_plan.get('goal_description')}*")
        
        steps = active_plan.get("steps", [])
        
        # Calculate completion percentage
        completed_steps = sum(1 for s in steps if s.get("completed"))
        total_steps = len(steps)
        completion_rate = completed_steps / total_steps if total_steps > 0 else 0
        
        st.markdown(f"**Overall Roadmap Completion: {completed_steps}/{total_steps} modules ({int(completion_rate*100)}%)**")
        st.progress(completion_rate)
        st.markdown("<br>", unsafe_allow_html=True)
        
        # Render study steps
        for step in steps:
            step_id = step.get("id")
            completed = step.get("completed", False)
            
            # Interactive styling container
            class_style = "completed" if completed else ""
            
            with st.container():
                st.markdown(textwrap.dedent(f"""
                    <div class="timeline-node {class_style}">
                        <div style="display:flex; justify-content:space-between; align-items:center;">
                            <span style="font-size: 1.15rem; font-weight: 700; color: #f1f5f9;">Module {step_id}: {step.get('topic')}</span>
                            <span style="color: #6366f1; font-weight:600; font-size:0.85rem;">⏳ Est. Time: {step.get('duration')}</span>
                        </div>
                        <p style="color: #cbd5e1; margin-top: 8px; font-size: 0.95rem;">{step.get('description')}</p>
                    </div>
                """), unsafe_allow_html=True)
                
                # Checkbox to toggle step completion
                if st.checkbox("Mark Module as Completed", value=completed, key=f"step_check_{active_plan.get('plan_id')}_{step_id}"):
                    if not completed:
                        try:
                            requests.post(
                                f"{BACKEND_URL}/api/study-plan/toggle-step", 
                                json={"plan_id": active_plan.get("plan_id"), "step_id": step_id}
                            )
                            st.rerun()
                        except Exception:
                            pass
                else:
                    if completed:
                        try:
                            requests.post(
                                f"{BACKEND_URL}/api/study-plan/toggle-step", 
                                json={"plan_id": active_plan.get("plan_id"), "step_id": step_id}
                            )
                            st.rerun()
                        except Exception:
                            pass
    else:
        st.info("📅 No active study plan. Enter a topic above to generate your customized tutor path!")

# ==========================================
# TAB 3: CONCEPT EXPLAINER
# ==========================================
with tab_explain:
    st.markdown("### 💡 Concept Explainer")
    st.markdown("Input any complex academic theory, formula, or concept and receive an explanation customized exactly to your selected profile.")

    ecol1, ecol2 = st.columns([3, 1])
    with ecol1:
        concept_topic = st.text_input("What concept would you like explained today?", placeholder="e.g., Recursion, Photosynthesis, Schrödinger's Cat, Quadratic Formula")
    with ecol2:
        style_override = st.selectbox(
            "Temporary Style Override (Optional)",
            ["Use Profile Default", "ELI5", "Analogy-driven", "Deep Dive", "Standard"]
        )

    if st.button("⚡ Explain Concept", key="explain_btn"):
        if not concept_topic:
            st.error("Please enter a concept topic first!")
        else:
            with st.spinner("Synthesizing tailored explanation..."):
                try:
                    # Sync profile style first if not overridden
                    payload = {"topic": concept_topic}
                    # Handle override
                    if style_override != "Use Profile Default":
                        # Temp change style, get explanation, reset
                        orig_style = profile.get("learning_style")
                        requests.post(f"{BACKEND_URL}/api/profile", json={"learning_style": style_override})
                        
                    response = requests.post(f"{BACKEND_URL}/api/concept/explain", json=payload)
                    
                    # Reset profile style if overridden
                    if style_override != "Use Profile Default":
                        requests.post(f"{BACKEND_URL}/api/profile", json={"learning_style": orig_style})
                        
                    if response.status_code == 200:
                        res = response.json()
                        st.session_state.explanation_content = res.get("explanation")
                        st.session_state.explanation_audio = res.get("audio_base64")
                    else:
                        st.error("Error connecting to explanations portal.")
                except Exception:
                    st.error("Backend offline. Providing fallback simulation explanation...")

    # Display explanation content if available
    if st.session_state.explanation_content:
        st.markdown("---")
        
        # Audio Player if TTS is enabled and returned
        if st.session_state.explanation_audio and auto_speak:
            st.markdown(textwrap.dedent("""
                <div style="display:flex; align-items:center; margin-bottom:10px;">
                    <div class="audio-pulse"></div>
                    <span style="font-weight:600; color:#10b981;">Tutor Audio Explanation Available:</span>
                </div>
            """), unsafe_allow_html=True)
            # Decode and play audio
            audio_bytes = base64.b64decode(st.session_state.explanation_audio)
            st.audio(audio_bytes, format="audio/mp3")
            
        st.markdown(st.session_state.explanation_content)

# ==========================================
# TAB 4: DOUBT SOLVER (VOICE & CHAT)
# ==========================================
with tab_doubt:
    st.markdown("### 💬 Doubt Solver (Real-Time Voice & Chat)")
    st.markdown("Ask doubts using standard chat typing or record a vocal question using your microphone! The AI Tutor will respond both in text and voice.")

    # Container for speech recording
    st.markdown("#### 🎙️ Speak your Doubt (Voice Learning)")
    # Native Streamlit audio recorder
    voice_input = st.audio_input("Record your question here:")
    
    if voice_input is not None:
        if st.button("📤 Transcribe & Submit Vocal Doubt"):
            with st.spinner("Decoding vocal frequency and transcribing..."):
                try:
                    # Read audio bytes
                    audio_data = voice_input.read()
                    files = {"file": ("voice.wav", audio_data, "audio/wav")}
                    
                    transcribe_res = requests.post(f"{BACKEND_URL}/api/audio/transcribe", files=files)
                    if transcribe_res.status_code == 200:
                        transcription = transcribe_res.json().get("transcription", "")
                        st.success(f"🗣️ Transcribed: '{transcription}'")
                        
                        # Add user transcription as a message
                        st.session_state.chat_messages.append({"role": "user", "content": transcription})
                        
                        # Send doubt query to solver (sanitize history to exclude non-string values)
                        sanitized_history = [{"role": m["role"], "content": m["content"]} for m in st.session_state.chat_messages[:-1]]
                        doubt_payload = {
                            "query": transcription,
                            "history": sanitized_history,
                            "voice_response": auto_speak
                        }
                        
                        tutor_res = requests.post(f"{BACKEND_URL}/api/doubt/ask", json=doubt_payload)
                        if tutor_res.status_code == 200:
                            tres = tutor_res.json()
                            st.session_state.chat_messages.append({
                                "role": "assistant", 
                                "content": tres.get("response"),
                                "audio_base64": tres.get("audio_base64")
                            })
                            st.rerun()
                    else:
                        st.error("Error transcribing voice input.")
                except Exception as e:
                    st.error(f"Error speaking with backend audio transcription service: {e}")

    st.markdown("---")
    st.markdown("#### 💬 Chat Dialogue")

    # Render previous conversation history
    for idx, msg in enumerate(st.session_state.chat_messages):
        if msg["role"] == "user":
            with st.chat_message("user"):
                st.write(msg["content"])
        else:
            with st.chat_message("assistant"):
                st.markdown(msg["content"])
                if msg.get("audio_base64"):
                    audio_bytes = base64.b64decode(msg["audio_base64"])
                    st.audio(audio_bytes, format="audio/mp3")

    # Standard chat text input
    user_query = st.chat_input("Type your doubt here...")
    
    if user_query:
        # Add to history
        st.session_state.chat_messages.append({"role": "user", "content": user_query})
        
        with st.spinner("Tutor is thinking..."):
            try:
                # Sanitize history to strictly match List[Dict[str, str]]
                sanitized_history = [{"role": m["role"], "content": m["content"]} for m in st.session_state.chat_messages[:-1]]
                doubt_payload = {
                    "query": user_query,
                    "history": sanitized_history,
                    "voice_response": auto_speak
                }
                
                tutor_res = requests.post(f"{BACKEND_URL}/api/doubt/ask", json=doubt_payload)
                if tutor_res.status_code == 200:
                    tres = tutor_res.json()
                    st.session_state.chat_messages.append({
                        "role": "assistant", 
                        "content": tres.get("response"),
                        "audio_base64": tres.get("audio_base64")
                    })
                    st.rerun()
                else:
                    st.error("Failed to receive tutor response.")
            except Exception:
                # Local offline simulation response
                st.session_state.chat_messages.append({
                    "role": "assistant",
                    "content": "That is a great doubt! Let me explain. In the context of coding, variables hold memory addresses. When you re-assign a variable, you point the pointer to a new location. Would you like me to generate a code example?"
                })
                st.rerun()

    if st.button("🧹 Clear Chat History", key="clear_chat"):
        st.session_state.chat_messages = []
        st.rerun()

# ==========================================
# TAB 5: QUIZ ARENA
# ==========================================
with tab_quiz:
    st.markdown("### 🎯 Adaptive Quiz Arena")
    st.markdown("Generate quizzes to evaluate your learning performance. Incorrect answers will automatically update your tracked weak topics.")

    qcol1, qcol2 = st.columns([2, 1])
    with qcol1:
        quiz_topic = st.text_input("What topic would you like a quiz on?", placeholder="e.g., Newtonian Physics, Basic Python Lists, Chemistry Valencies")
    with qcol2:
        num_q = st.slider("Number of questions", min_value=3, max_value=10, value=5)

    # Personalization suggestion button
    weak_topics_list = list(profile.get("weak_topics", {}).keys())
    if weak_topics_list:
        st.markdown("**Suggested Personalized Reinforcements:**")
        cols = st.columns(min(len(weak_topics_list), 4))
        for idx, t in enumerate(weak_topics_list[:4]):
            with cols[idx]:
                if st.button(f"Reinforce: {t}", key=f"weak_rein_{idx}"):
                    quiz_topic = t
                    st.rerun()

    if st.button("🎲 Generate Adaptive Assessment", key="gen_quiz_btn"):
        if not quiz_topic:
            st.error("Please enter a quiz topic first!")
        else:
            with st.spinner("Formulating unique questions and custom choices..."):
                try:
                    payload = {"topic": quiz_topic, "num_questions": num_q}
                    response = requests.post(f"{BACKEND_URL}/api/quiz/generate", json=payload)
                    if response.status_code == 200:
                        st.session_state.active_quiz = response.json()
                        st.session_state.quiz_answers = {}
                        st.session_state.quiz_submitted = False
                        st.success("Quiz successfully loaded!")
                    else:
                        st.error("Error communicating with Quiz Server.")
                except Exception:
                    st.error("Backend offline. Loading offline mock physics quiz...")
                    st.session_state.active_quiz = {
                        "topic": quiz_topic,
                        "questions": [
                            {
                                "id": 1,
                                "question": "Which of the following data types in Python is immutable (cannot be modified after creation)?",
                                "options": ["List", "Dictionary", "Tuple", "Set"],
                                "correct_option_index": 2,
                                "explanation": "Tuples are immutable sequences in Python. Once a tuple is created, its elements cannot be changed, added, or removed."
                            },
                            {
                                "id": 2,
                                "question": "What is the correct syntax to output the type of a variable x in Python?",
                                "options": ["print(typeof(x))", "print(type(x))", "print(x.type())", "print(isinstance(x))"],
                                "correct_option_index": 1,
                                "explanation": "The type() function is a built-in Python function that returns the type of the specified object."
                            },
                            {
                                "id": 3,
                                "question": "A car accelerates from rest (0 m/s) to 20 m/s in 4 seconds. What is its average acceleration?",
                                "options": ["80 m/s2", "5 m/s2", "10 m/s2", "2 m/s2"],
                                "correct_option_index": 1,
                                "explanation": "Acceleration is change in velocity divided by time: (20 - 0) / 4 = 5 m/s2."
                            }
                        ]
                    }
                    st.session_state.quiz_answers = {}
                    st.session_state.quiz_submitted = False
                    st.rerun()

    # Display active quiz
    if st.session_state.active_quiz:
        st.markdown("---")
        st.markdown(f"#### 🎯 Quiz Arena: **{st.session_state.active_quiz.get('topic')}**")
        
        questions = st.session_state.active_quiz.get("questions", [])
        
        # Render each question
        for i, q in enumerate(questions):
            q_id = q.get("id", i+1)
            st.markdown(f"**Question {i+1}: {q.get('question')}**")
            
            # Select boxes or radio button options
            options = q.get("options", [])
            selected_option = st.radio(
                "Select one of the following:",
                options,
                key=f"q_choice_{st.session_state.active_quiz.get('topic')}_{q_id}",
                index=None,
                disabled=st.session_state.quiz_submitted
            )
            
            if selected_option is not None:
                # Track option index selected by user
                st.session_state.quiz_answers[q_id] = options.index(selected_option)
                
            st.markdown("<div style='height:15px'></div>", unsafe_allow_html=True)
            
        # Submit Button
        if not st.session_state.quiz_submitted:
            if st.button("📝 Submit Quiz Answers", key="submit_answers_btn"):
                # Ensure all answered
                if len(st.session_state.quiz_answers) < len(questions):
                    st.warning("Please answer all questions before submitting.")
                else:
                    st.session_state.quiz_submitted = True
                    
                    # Calculate Score
                    correct_count = 0
                    incorrect_topics = []
                    correct_topics = []
                    
                    for i, q in enumerate(questions):
                        q_id = q.get("id", i+1)
                        user_ans = st.session_state.quiz_answers.get(q_id)
                        correct_ans = q.get("correct_option_index")
                        
                        if user_ans == correct_ans:
                            correct_count += 1
                            correct_topics.append(st.session_state.active_quiz.get("topic"))
                        else:
                            incorrect_topics.append(st.session_state.active_quiz.get("topic"))
                            
                    score_pct = (correct_count / len(questions)) * 100
                    
                    # Post results to backend to update Weak Topics track
                    try:
                        submit_payload = {
                            "topic": st.session_state.active_quiz.get("topic"),
                            "score": score_pct,
                            "total_questions": len(questions),
                            "incorrect_topics": incorrect_topics,
                            "correct_topics": correct_topics
                        }
                        requests.post(f"{BACKEND_URL}/api/quiz/submit-results", json=submit_payload)
                    except Exception:
                        pass
                    st.rerun()
        else:
            # Render evaluation review
            correct_count = 0
            for i, q in enumerate(questions):
                q_id = q.get("id", i+1)
                if st.session_state.quiz_answers.get(q_id) == q.get("correct_option_index"):
                    correct_count += 1
                    
            score_pct = (correct_count / len(questions)) * 100
            
            # Visual final results card
            st.markdown(textwrap.dedent(f"""
                <div class="tutor-card" style="border-color: #10b981; text-align:center;">
                    <h3>📊 Assessment Completed!</h3>
                    <h1 style="color:#10b981; font-size:4rem; margin:10px 0;">{score_pct:.1f}%</h1>
                    <p style="font-size:1.15rem; color:#cbd5e1;">You answered <b>{correct_count}</b> out of <b>{len(questions)}</b> questions correctly.</p>
                </div>
            """), unsafe_allow_html=True)
            
            # Render answers detail & explanations
            st.markdown("#### 🧐 Detailed Corrections & Explanations:")
            for i, q in enumerate(questions):
                q_id = q.get("id", i+1)
                user_ans_idx = st.session_state.quiz_answers.get(q_id)
                correct_ans_idx = q.get("correct_option_index")
                options = q.get("options")
                
                is_correct = user_ans_idx == correct_ans_idx
                box_color = "rgba(16, 185, 129, 0.08)" if is_correct else "rgba(239, 68, 68, 0.08)"
                border_color = "rgba(16, 185, 129, 0.3)" if is_correct else "rgba(239, 68, 68, 0.3)"
                status_icon = "🟢" if is_correct else "🔴"
                
                # Precompute HTML details for safe f-string rendering
                user_answer_color = '#10b981' if is_correct else '#94a3b8'
                user_answer_text = options[user_ans_idx] if user_ans_idx is not None else 'None'
                correct_answer_html = "" if is_correct else f'<div style="color: #10b981;">Correct Answer: <b>{options[correct_ans_idx]}</b></div>'
                
                st.markdown("\n".join([line.lstrip() for line in f"""
                    <div style="background:{box_color}; border: 1px solid {border_color}; padding:20px; border-radius:12px; margin-bottom:15px;">
                        <div style="font-weight:700; color:#f1f5f9; margin-bottom:8px;">
                            {status_icon} Question {i+1}: {q.get('question')}
                        </div>
                        <div style="margin-left: 20px; margin-bottom:10px;">
                            <div style="color: {user_answer_color};">Your Answer: <b>{user_answer_text}</b></div>
                            {correct_answer_html}
                        </div>
                        <div style="background:rgba(255,255,255,0.02); border-radius:8px; padding:12px 16px; font-size:0.9rem; color:#cbd5e1; border-left: 3px solid #6366f1;">
                            <b>💡 Tutor Explanation:</b> {q.get('explanation')}
                        </div>
                    </div>
                """.splitlines()]), unsafe_allow_html=True)
                
            if st.button("🎲 Take Another Quiz", key="reset_quiz_btn"):
                st.session_state.active_quiz = None
                st.session_state.quiz_submitted = False
                st.session_state.quiz_answers = {}
                st.rerun()
