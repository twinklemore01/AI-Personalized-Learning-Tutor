import subprocess
import time
import sys
import os

def main():
    print("==================================================")
    print("[START] Starting AI Personalized Learning Tutor (Unified Console)...")
    print("==================================================")
    
    # Ensure PYTHONPATH includes the current directory
    os.environ["PYTHONPATH"] = os.getcwd()

    # 1. Install dependencies
    print("[SETUP] Step 1: Verifying dependency requirements...")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("[OK] Dependencies verified successfully.")
    except Exception as e:
        print(f"[WARN] Error verifying dependencies: {e}. Attempting to launch anyway...")

    # 2. Launch FastAPI Backend
    print("\n[API] Step 2: Spawning FastAPI Backend Server on port 8000...")
    try:
        # We start the backend as a subprocess
        # Using sys.executable -m uvicorn guarantees using the active python environment
        backend_process = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "backend.app.main:app", "--port", "8000", "--host", "127.0.0.1"],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1
        )
    except Exception as e:
        print(f"[ERROR] Failed to start Backend Server: {e}")
        return

    # Wait a few seconds for the backend to bind port
    print("[WAIT] Waiting for backend to bind and initialize database...")
    time.sleep(4)

    # Check if backend crashed on start
    if backend_process.poll() is not None:
        print("[ERROR] Backend failed to start! Output error log:")
        out, _ = backend_process.communicate()
        print(out)
        return

    # 3. Launch Streamlit Frontend
    print("\n[UI] Step 3: Spawning Streamlit Frontend Dashboard on port 8501...")
    try:
        frontend_process = subprocess.Popen(
            [sys.executable, "-m", "streamlit", "run", "frontend/app.py", "--server.port", "8501"]
        )
    except Exception as e:
        print(f"[ERROR] Failed to start Frontend Dashboard: {e}")
        backend_process.terminate()
        return

    print("\n==================================================")
    print("[SUCCESS] AI PERSONALIZED TUTOR IS NOW ACTIVE!")
    print("--> Backend API status: http://127.0.0.1:8000")
    print("--> Frontend Dashboard: http://127.0.0.1:8501")
    print("==================================================")
    print("[INFO] The application is now fully running in Real-Time.")
    print("Press Ctrl+C inside this terminal to stop both servers at once.")
    print("==================================================\n")

    # Monitor processes and stream backend logs to console
    try:
        # Set backend pipe to non-blocking
        os.set_blocking(backend_process.stdout.fileno(), False)
    except Exception:
        pass  # On some systems blocking cannot be disabled, fallback to standard sleep

    try:
        while True:
            # Check backend process health
            if backend_process.poll() is not None:
                print("\n[ERROR] Backend server stopped unexpectedly!")
                break
            
            # Check frontend process health
            if frontend_process.poll() is not None:
                print("\n[ERROR] Frontend dashboard stopped unexpectedly!")
                break

            # Print any backend output
            try:
                line = backend_process.stdout.readline()
                if line:
                    print(f"[Backend] {line.strip()}")
            except Exception:
                pass

            time.sleep(0.1)
    except KeyboardInterrupt:
        print("\n[STOP] Received KeyboardInterrupt. Shutting down servers gracefully...")
    finally:
        print("[CLEAN] Cleaning up background processes...")
        backend_process.terminate()
        frontend_process.terminate()
        print("[EXIT] Servers stopped. Goodbye!")

if __name__ == "__main__":
    main()
