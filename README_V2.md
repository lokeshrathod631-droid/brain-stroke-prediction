# NeuroGuard V2: Setup & Running Guide

This guide explains how to run the new Full-Stack Architecture (React + Node.js + Python).

## Prerequisites
*   Node.js (Installed)
*   Python (Installed)
*   Git Bash or PowerShell

## Architecture Overview
The app runs as **3 separate services**:
1.  **ML Service (Port 5001)**: Python Microservice serving the stroke prediction model.
2.  **Server (Port 5000)**: Node.js Backend handling API requests, Database, and Gemini AI.
3.  **Client (Port 5173)**: React Frontend UI.

---

## Only One Command to Run (Easy Mode)
We have set up the project so you can run everything easily.

### Step 1: Start the ML Service
Open a **new terminal** and run:
```powershell
# Install dependencies if not done yet
pip install flask pandas joblib scikit-learn

# Run the service
python neuroguard-v2/ml_service/main.py
```
*It should say "Running on http://127.0.0.1:5001"*

### Step 2: Start the Backend Server
Open a **second terminal** and run:
```powershell
cd neuroguard-v2/server
# Ensure .env exists with GEMINI_API_KEY=...
# We need to add the dev script to package.json first if not present
npm run dev
```
*It should say "Server running on port 5000"*

### Step 3: Start the Frontend
Open a **third terminal** and run:
```powershell
cd neuroguard-v2/client
npm run dev
```
*Click the Local URL (e.g., http://localhost:5173) to open the app.*

---

## Troubleshooting
*   **"GEMINI_API_KEY environment variable is required"**:
    Create a file named `.env` inside the `neuroguard-v2/server/` folder and add:
    ```
    GEMINI_API_KEY=your_actual_api_key_here
    ```
*   **"Model not loaded"**:
    Ensure `model.joblib` exists in `neuroguard-v2/ml_service/`. If not, copy it from the root folder.
