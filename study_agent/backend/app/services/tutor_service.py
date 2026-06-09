import json
import random
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import JsonOutputParser

from backend.app.config import settings

# Structured output Pydantic schemas for perfect JSON formatting
class PlanStep(BaseModel):
    id: int = Field(description="Sequential ID starting from 1")
    topic: str = Field(description="Short title of the module/topic")
    description: str = Field(description="What needs to be learned in this step")
    duration: str = Field(description="Suggested study duration (e.g., '1 day', '2 hours')")
    completed: bool = Field(default=False, description="Default is False")

class QuizQuestion(BaseModel):
    id: int = Field(description="Sequential ID starting from 1")
    question: str = Field(description="The multiple choice question")
    options: List[str] = Field(description="Exactly 4 options to choose from")
    correct_option_index: int = Field(description="0-indexed position of correct answer (0, 1, 2, or 3)")
    explanation: str = Field(description="Detailed explanation of the correct option")

class TutorService:
    def __init__(self):
        self.provider = settings.LLM_PROVIDER.lower()
        self.llm = None
        self.use_mock = False

        # Initialize LLM based on settings
        if self.provider == "groq" and settings.GROQ_API_KEY:
            try:
                from langchain_openai import ChatOpenAI
                self.llm = ChatOpenAI(
                    model="llama-3.1-8b-instant",  # Use robust Llama 3.1 8B on Groq
                    openai_api_key=settings.GROQ_API_KEY,
                    openai_api_base="https://api.groq.com/openai/v1",
                    temperature=0.7
                )
                print("Groq Chat LLM initialized successfully.")
            except Exception as e:
                print(f"Error loading Groq model, falling back to mock mode: {e}")
                self.use_mock = True
        elif self.provider == "gemini" and settings.GOOGLE_API_KEY:
            try:
                from langchain_google_genai import ChatGoogleGenerativeAI
                self.llm = ChatGoogleGenerativeAI(
                    model="gemini-1.5-flash",
                    google_api_key=settings.GOOGLE_API_KEY,
                    temperature=0.7
                )
            except Exception as e:
                print(f"Error loading Gemini model, falling back to mock mode: {e}")
                self.use_mock = True
        elif self.provider == "openai" and settings.OPENAI_API_KEY:
            try:
                from langchain_openai import ChatOpenAI
                self.llm = ChatOpenAI(
                    model="gpt-4o-mini",
                    openai_api_key=settings.OPENAI_API_KEY,
                    temperature=0.7
                )
            except Exception as e:
                print(f"Error loading OpenAI model, falling back to mock mode: {e}")
                self.use_mock = True
        else:
            print("No active LLM API keys provided. Running in high-fidelity Demo Mock Mode.")
            self.use_mock = True

    def create_study_plan(self, subject: str, goal: str, grade: str, learning_style: str, weak_topics: Dict[str, float]) -> List[Dict[str, Any]]:
        """
        Generates a custom study plan based on user profile and targets.
        """
        if self.use_mock:
            return self._get_mock_study_plan(subject, goal)

        # Prepare list of weak topics to address
        weak_topics_str = ", ".join([f"{topic} (Mastery: {score*100:.0f}%)" for topic, score in weak_topics.items() if score < 0.6])
        if not weak_topics_str:
            weak_topics_str = "None identified yet."

        parser = JsonOutputParser(pydantic_object=PlanStep)
        
        prompt = PromptTemplate(
            template=(
                "You are an expert AI Personalized Learning Tutor.\n"
                "Create a structured, step-by-step custom study plan for a {grade}-level student studying '{subject}'.\n"
                "The student's target goal is: '{goal}'.\n"
                "Their preferred learning style is '{learning_style}'.\n"
                "Please pay special attention to these identified weak topics that need reinforcement: {weak_topics}.\n\n"
                "Format the output as a valid JSON array of objects representing study steps.\n"
                "{format_instructions}\n"
                "Keep the study plan to 5-8 concrete, progressive learning steps."
            ),
            input_variables=["grade", "subject", "goal", "learning_style", "weak_topics"],
            partial_variables={"format_instructions": parser.get_format_instructions()}
        )

        chain = prompt | self.llm
        
        try:
            response = chain.invoke({
                "grade": grade,
                "subject": subject,
                "goal": goal,
                "learning_style": learning_style,
                "weak_topics": weak_topics_str
            })
            # Parse response
            # Sometimes models return code blocks, clean it
            content = response.content.strip()
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()
            
            return json.loads(content)
        except Exception as e:
            print(f"Error generating LLM study plan: {e}. Falling back to dynamic mock.")
            return self._get_mock_study_plan(subject, goal)

    def explain_concept(self, topic: str, grade: str, learning_style: str) -> str:
        """
        Explains a specific concept tailored to the user's grade and learning style.
        """
        if self.use_mock:
            return self._get_mock_explanation(topic, grade, learning_style)

        prompt = PromptTemplate(
            template=(
                "You are an expert AI Personalized Learning Tutor. Explain the concept of '{topic}' to a {grade}-level student.\n"
                "CRITICAL: Tailor your explanation to their learning style: '{learning_style}'.\n"
                "- If 'ELI5': Use simple analogies, avoid complex jargon, and explain as if to a 5-year-old.\n"
                "- If 'Analogy-driven': Use vivid, creative real-world analogies to make the abstract feel concrete.\n"
                "- If 'Deep Dive': Provide comprehensive details, underlying technical formulas, code blocks if appropriate, and structural equations.\n"
                "- If 'Standard': Use normal textbook explanations with good structure, definitions, and key takeaways.\n\n"
                "Include standard Markdown headers, bullet points, and code/math blocks where helpful.\n"
                "End the explanation with a brief **💡 Tutor Tip** specifically tailored to the student."
            ),
            input_variables=["topic", "grade", "learning_style"]
        )

        chain = prompt | self.llm
        try:
            response = chain.invoke({
                "topic": topic,
                "grade": grade,
                "learning_style": learning_style
            })
            return response.content
        except Exception as e:
            print(f"Error generating LLM concept explanation: {e}")
            return self._get_mock_explanation(topic, grade, learning_style)

    def solve_doubt(self, chat_history: List[Dict[str, str]], query: str, grade: str, learning_style: str) -> str:
        """
        Doubt solver that keeps track of the conversation context.
        """
        if self.use_mock:
            return self._get_mock_doubt_solving(query, learning_style)

        history_str = "\n".join([f"{msg['role'].capitalize()}: {msg['content']}" for msg in chat_history[-5:]])
        
        prompt = PromptTemplate(
            template=(
                "You are an interactive, supportive AI tutor. The student is asking a doubt.\n"
                "Student Grade: {grade}\n"
                "Preferred Style: {learning_style}\n\n"
                "Conversation History:\n{history}\n"
                "Student Question: {query}\n\n"
                "Respond in an encouraging, helpful manner. Answer the question directly using clear examples."
            ),
            input_variables=["grade", "learning_style", "history", "query"]
        )

        chain = prompt | self.llm
        try:
            response = chain.invoke({
                "grade": grade,
                "learning_style": learning_style,
                "history": history_str,
                "query": query
            })
            return response.content
        except Exception as e:
            print(f"Error solving doubt with LLM: {e}")
            return self._get_mock_doubt_solving(query, learning_style)

    def generate_quiz(self, topic: str, grade: str, num_questions: int = 5) -> List[Dict[str, Any]]:
        """
        Generates structured quiz questions for a topic.
        """
        if self.use_mock:
            return self._get_mock_quiz(topic, num_questions)

        parser = JsonOutputParser(pydantic_object=QuizQuestion)
        
        prompt = PromptTemplate(
            template=(
                "You are an expert AI Personalized Learning Tutor.\n"
                "Generate a quiz with exactly {num_questions} multiple-choice questions about '{topic}' suitable for a {grade}-level student.\n\n"
                "Format the output as a valid JSON array of objects.\n"
                "{format_instructions}\n"
                "Ensure options are distinct and each question has exactly one correct choice."
            ),
            input_variables=["topic", "grade", "num_questions"],
            partial_variables={"format_instructions": parser.get_format_instructions()}
        )

        chain = prompt | self.llm
        try:
            response = chain.invoke({
                "topic": topic,
                "grade": grade,
                "num_questions": num_questions
            })
            content = response.content.strip()
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()
            
            questions = json.loads(content)
            if not isinstance(questions, list):
                raise ValueError("Output must be a list of questions")
            return questions[:num_questions]
        except Exception as e:
            print(f"Error generating LLM quiz: {e}. Falling back to mock quiz.")
            return self._get_mock_quiz(topic, num_questions)

    # --- High Quality Mock Fallbacks to guarantee frictionless system operation ---

    def _get_mock_study_plan(self, subject: str, goal: str) -> List[Dict[str, Any]]:
        """
        Generates rich, tailored study steps in case LLM keys are absent.
        """
        subject_lower = subject.lower()
        if "python" in subject_lower or "programming" in subject_lower or "code" in subject_lower:
            return [
                {"id": 1, "topic": "Python Setup & Variables", "description": "Install Python, use VSCode, and learn how integers, strings, and booleans represent data.", "duration": "1 hour", "completed": False},
                {"id": 2, "topic": "Control Structures (If-Else & Loops)", "description": "Learn boolean logic and construct code utilizing loops for iterative actions.", "duration": "2 hours", "completed": False},
                {"id": 3, "topic": "Python Functions & Scope", "description": "Write reusable logic using functions, passing arguments, and returning values.", "duration": "2 hours", "completed": False},
                {"id": 4, "topic": "Data Structures: Lists, Dicts & Tuples", "description": "Group items together, look up keys, and write simple list comprehensions.", "duration": "2 hours", "completed": False},
                {"id": 5, "topic": "Simple OOP & File Operations", "description": "Define classes with instance variables and read/write JSON files.", "duration": "3 hours", "completed": False},
                {"id": 6, "topic": "Capstone: Simple Weather / Task Manager", "description": "Put everything together in a fully functional command-line script.", "duration": "4 hours", "completed": False}
            ]
        elif "physics" in subject_lower or "mechanics" in subject_lower or "science" in subject_lower:
            return [
                {"id": 1, "topic": "Introduction to Motion & Scalars", "description": "Define displacement, velocity, and acceleration; distinguish scalars from vectors.", "duration": "1.5 hours", "completed": False},
                {"id": 2, "topic": "Newton's Laws of Motion", "description": "Master Inertia (1st Law), F=ma (2nd Law), and action-reaction pairs (3rd Law).", "duration": "2 hours", "completed": False},
                {"id": 3, "topic": "Friction & Gravity on Inclined Planes", "description": "Draw free-body diagrams and decompose forces on diagonal slopes.", "duration": "2.5 hours", "completed": False},
                {"id": 4, "topic": "Work, Energy & Power", "description": "Equate kinetic energy with potential energy to compute velocities under conservation.", "duration": "2 hours", "completed": False},
                {"id": 5, "topic": "Momentum & Collisions", "description": "Analyze elastic and inelastic collisions between target masses.", "duration": "3 hours", "completed": False}
            ]
        else:
            # General fallback
            return [
                {"id": 1, "topic": f"Core Foundations of {subject}", "description": f"Master the fundamental definitions, history, and context surrounding {subject}.", "duration": "1 hour", "completed": False},
                {"id": 2, "topic": "Intermediate Frameworks & Theories", "description": "Discover structural relationships and standard operations.", "duration": "2 hours", "completed": False},
                {"id": 3, "topic": "Practical Applications & Formulas", "description": "Apply abstract theories to solve real-world problems and calculate outputs.", "duration": "3 hours", "completed": False},
                {"id": 4, "topic": "Common Pitfalls & Review", "description": "Debug mistakes and solidify difficult segments of the syllabus.", "duration": "2 hours", "completed": False},
                {"id": 5, "topic": "Comprehensive Capstone Project", "description": f"Validate understanding of {subject} by solving a unified final case study.", "duration": "4 hours", "completed": False}
            ]

    def _get_mock_explanation(self, topic: str, grade: str, learning_style: str) -> str:
        """
        Creates rich, stylized explanations for standard learning topics.
        """
        topic_lower = topic.lower()
        style_title = learning_style.replace("-", " ")
        
        intro = f"### Understanding **{topic}**\n\n*Grade: {grade} | Explanation Style: {style_title}*\n\n"
        
        if "recursion" in topic_lower:
            if learning_style == "ELI5":
                return intro + (
                    "Imagine you are inside a beautiful **hall of mirrors** or looking at a picture of yourself holding a picture of yourself.\n\n"
                    "In computer science, **Recursion** is when a function calls itself. It is like a nesting doll! You open a big doll, and inside is a slightly smaller doll, and inside is an even smaller doll.\n\n"
                    "But wait! You cannot open dolls forever, right? Eventually, you reach the tiniest doll that cannot be opened. In coding, this is called the **Base Case**! If you forget the basecase, the program will go on forever and crash your computer (a Stack Overflow!).\n\n"
                    "**💡 Tutor Tip**: When writing a recursive function, always write the 'exit door' (the base case) first!"
                )
            elif learning_style == "Analogy-driven":
                return intro + (
                    "Think of recursion like **climbing down a dark winding staircase** to retrieve a golden key at the very bottom, and then walking back up step-by-step with the key.\n\n"
                    "1. Each step down represents a **recursive call** where you are solving a slightly smaller version of the problem (you are closer to the bottom).\n"
                    "2. The bottom of the stairs is the **Base Case** (you find the key!).\n"
                    "3. Walking back up to the top is the **unwinding phase** where the computer returns the values computed at each step back to the step above it.\n\n"
                    "Without the key at the bottom (base case), you would walk down the stairs forever into a bottomless pit!\n\n"
                    "**💡 Tutor Tip**: Visualize recursion as a stack of plates. You add plates as you go deeper, and pop them off as you calculate answers."
                )
            elif learning_style == "Deep Dive":
                return intro + (
                    "**Recursion** is a programming pattern where a method calls itself directly or indirectly to solve a problem by dividing it into subproblems.\n\n"
                    "Every recursive algorithm must satisfy two criteria:\n"
                    "1. **Base Case**: The termination condition that returns a value without further recursive calls.\n"
                    "2. **Recurrence Relation**: The logic that reduces the problem instance and invokes the function recursively.\n\n"
                    "#### Code Implementation (Factorial in Python)\n"
                    "```python\n"
                    "def factorial(n: int) -> int:\n"
                    "    # Base Case\n"
                    "    if n <= 1:\n"
                    "        return 1\n"
                    "    # Recurrence Relation: n! = n * (n-1)!\n"
                    "    return n * factorial(n - 1)\n"
                    "```\n\n"
                    "#### Call Stack Trace for `factorial(3)`:\n"
                    "- `factorial(3)` calls `factorial(2)` -> pushes to stack\n"
                    "- `factorial(2)` calls `factorial(1)` -> pushes to stack\n"
                    "- `factorial(1)` hits base case, returns `1` -> pops from stack\n"
                    "- `factorial(2)` computes `2 * 1 = 2`, returns `2` -> pops from stack\n"
                    "- `factorial(3)` computes `3 * 2 = 6`, returns `6` -> pops from stack\n\n"
                    "**💡 Tutor Tip**: Be mindful of call stack depth limits in Python (default is 1000). Use memoization or tail-call optimization strategies where available."
                )
        
        # Default mock explanation
        return intro + (
            f"Here is a comprehensive overview of **{topic}** tailored as a **{style_title}** explanation.\n\n"
            f"1. **Core Concept**: {topic} is one of the most critical elements in this course. It describes how components interact under standard conditions.\n"
            "2. **Why it Matters**: Understanding this prevents common conceptual errors and allows you to apply formulas correctly.\n"
            "3. **Practical Example**: Think of a clock. Each gear is calibrated to turn exactly when the preceding gear turns. This synchronicity is identical to how this concept operates.\n\n"
            "**💡 Tutor Tip**: Focus on learning the fundamental rules first before tackling the complex equations!"
        )

    def _get_mock_doubt_solving(self, query: str, learning_style: str) -> str:
        """
        Mock solver to provide realistic responses to common queries.
        """
        query_lower = query.lower()
        if "what is" in query_lower or "explain" in query_lower:
            return (
                f"That's an excellent question! In our curriculum, we define this as a primary mechanism of system operations.\n\n"
                f"Specifically, think of it as a **bridge**. One side is your input, and the other side is the output. "
                f"Your query suggests you are trying to understand the link between them. Let me know if you would like me to generate a quick practice quiz to test this exact topic!"
            )
        elif "help" in query_lower or "how to" in query_lower:
            return (
                "No worries at all, I am here to help! Let's break this down into three simple steps:\n\n"
                "1. **Write down what is given**: Identify all your known variables first.\n"
                "2. **Determine the target**: What are you trying to solve or build?\n"
                "3. **Select your tool**: Use the custom method or formula we covered in Module 1.\n\n"
                "Would you like me to walk through a concrete example together?"
            )
        else:
            return (
                f"I completely understand your interest in '{query}'! "
                "This topic perfectly relates to what we are trying to master in your study plan. "
                "Let's focus on breaking it down step-by-step. What specific detail about this is causing you doubt?"
            )

    def _get_mock_quiz(self, topic: str, num_questions: int) -> List[Dict[str, Any]]:
        """
        Generates valid quiz lists for testing when LLM keys are absent.
        """
        topic_lower = topic.lower()
        if "python" in topic_lower or "programming" in topic_lower:
            questions = [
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
                    "question": "How do you start a comments section or a single-line comment in Python?",
                    "options": ["//", "/*", "#", "--"],
                    "correct_option_index": 2,
                    "explanation": "In Python, the hash character (#) starts a single-line comment. Everything after it on that line is ignored by the interpreter."
                },
                {
                    "id": 4,
                    "question": "What will `list(range(2, 6))` produce in Python?",
                    "options": ["[2, 3, 4, 5, 6]", "[2, 3, 4, 5]", "[3, 4, 5]", "[2, 4, 6]"],
                    "correct_option_index": 1,
                    "explanation": "The range(start, stop) function generates numbers starting from 'start' (inclusive) up to 'stop' (exclusive). Hence, range(2, 6) produces 2, 3, 4, and 5."
                },
                {
                    "id": 5,
                    "question": "What is the purpose of the 'self' keyword inside Python class methods?",
                    "options": ["It refers to the global class variable.", "It represents the current instance of the class.", "It acts as a placeholder for libraries.", "It automatically terminates the program."],
                    "correct_option_index": 1,
                    "explanation": "'self' represents the specific instance of the class being operated on, allowing the object to access its own attributes and methods."
                }
            ]
        elif "physics" in topic_lower or "motion" in topic_lower or "mechanics" in topic_lower:
            questions = [
                {
                    "id": 1,
                    "question": "According to Newton's First Law, what happens to an object in motion if no net force acts upon it?",
                    "options": [
                        "It will slowly come to a complete stop.",
                        "It will continue moving at a constant velocity.",
                        "It will immediately turn around.",
                        "It will accelerate exponentially."
                    ],
                    "correct_option_index": 1,
                    "explanation": "Newton's First Law of Motion (Inertia) states that an object in motion will continue in its state of motion at a constant speed and in a straight line unless acted upon by an external net force."
                },
                {
                    "id": 2,
                    "question": "What is the SI unit of Force?",
                    "options": ["Joule", "Newton", "Watt", "Pascal"],
                    "correct_option_index": 1,
                    "explanation": "The Newton (symbol: N) is the SI derived unit of force. It is defined as 1 kg·m/s²."
                },
                {
                    "id": 3,
                    "question": "A car accelerates from rest (0 m/s) to 20 m/s in 4 seconds. What is its average acceleration?",
                    "options": ["80 m/s²", "5 m/s²", "10 m/s²", "2 m/s²"],
                    "correct_option_index": 1,
                    "explanation": "Acceleration is change in velocity divided by time: (20 - 0) / 4 = 5 m/s²."
                },
                {
                    "id": 4,
                    "question": "Which of the following is a scalar quantity (has magnitude but NO direction)?",
                    "options": ["Velocity", "Displacement", "Acceleration", "Speed"],
                    "correct_option_index": 3,
                    "explanation": "Speed is a scalar quantity as it only measures how fast an object moves, whereas velocity, displacement, and acceleration all have specific spatial directions."
                },
                {
                    "id": 5,
                    "question": "What force acts in the opposite direction of an object's motion across a surface?",
                    "options": ["Gravity", "Frictional force", "Centripetal force", "Tension force"],
                    "correct_option_index": 1,
                    "explanation": "Frictional force acts parallel to the surface interface in the direction opposing the relative motion or tendency of motion of the object."
                }
            ]
        else:
            # General generic quiz questions
            questions = [
                {
                    "id": i,
                    "question": f"General knowledge question {i} about '{topic}': Which statement is correct?",
                    "options": ["Option A is factually invalid.", "Option B is the correct thesis.", "Option C is an outlier theory.", "Option D is not proven."],
                    "correct_option_index": 1,
                    "explanation": f"Based on academic frameworks, Option B constitutes the standard definition and consensus surrounding {topic}."
                }
                for i in range(1, num_questions + 1)
            ]
            
        return questions[:num_questions]

tutor_service = TutorService()
