# AI Personalized Learning Tutor

An **Adaptive AI Teacher** built using Python, Streamlit, FastAPI, and LangChain. The tutor automatically tailors its teaching styles (e.g. ELI5, Analogies, Deep Dive) to individual profiles, generates dynamic quizzes, speaker audio voice synthesis, transcripts spoken microphone questions, and tracks learning gaps in real-time.

---

## 🌟 Core Features

1. **📊 Progress Dashboard**: Real-time visualization of tracked weak topics, overall learning strengths, and student academic goals.
2. **📅 Custom Study Planner**: Step-by-step interactive timeline roadmap created to optimize syllabus milestones, dynamically integrating weak topics.
3. **💡 Tailored Concept Explainer**: Beautiful concept breakdowns rendering custom text depending on chosen profile style (ELI5, Analogy, Deep Dive, Standard) along with code blocks, math formulas, and vocal speech synthesis playing automatically.
4. **💬 Voice & Chat Doubt Solver**: A standard interactive chat window accepting voice inputs (via microphone recorder) and generating immediate audio spoken responses.
5. **🎯 Adaptive Quiz Arena**: Dynamic multiple-choice quiz sets with live grading. Incorrect answers automatically decrease topic mastery and add items to your tracked weak topics.

---

## 🛠️ Tech Stack

- **Frontend Dashboard**: Streamlit
- **Backend API Server**: FastAPI + Uvicorn
- **AI Orchestration**: LangChain (Supporting Gemini & OpenAI)
- **Database**: SQLite (SQLAlchemy) for local profile & plan state management
- **Audio Synthesizer**: `gTTS` (Google Text-To-Speech)
- **Voice Recognition**: `SpeechRecognition` for microphone voice input transcribing

---

## 🚀 Setup & Run Instructions

### 1. Clone & Set Up Directory
Navigate to the directory of the project:
```bash
cd c:/Users/Twinkle/OneDrive/Desktop/study_agent
```

### 2. Configure Environment Variables
Copy the `.env.example` file and create a `.env` file at the root:
```bash
cp .env.example .env
```
Fill in your API keys in the `.env` file:
```env
LLM_PROVIDER=gemini
GOOGLE_API_KEY=AIzaSy...
```
*(Note: If no API keys are provided, the tutor automatically runs in a high-fidelity offline Demo Mock Mode featuring pre-built, stylized lessons and interactive quizzes on Python and Newtonian Physics!)*

### 3. Install Dependencies
Make sure you have python installed. Run standard pip command:
```bash
pip install -r requirements.txt
```

### 4. Run the Application
To run the full stack, you need to start **both** the FastAPI backend server and the Streamlit frontend dashboard.

#### Step A: Start the FastAPI Backend
```bash
uvicorn backend.app.main:app --reload --port 8000
```

#### Step B: Start the Streamlit Frontend (In a separate terminal)
```bash
streamlit run frontend/app.py
```

Open your browser to `http://localhost:8501` to start learning!
