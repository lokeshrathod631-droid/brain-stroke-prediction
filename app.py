from flask import Flask, render_template, request
import pandas as pd
import joblib

import os
# import google.generativeai as genai  <-- Removed to save space
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

# Configure Gemini AI (REST API Mode to save space)
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# Configure Supabase Code
from supabase import create_client, Client
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
supabase: Client = None

if SUPABASE_URL and SUPABASE_KEY:
    try:
        supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
    except Exception as e:
        print(f"Supabase connection error: {e}")

# Load the model
stroke_model = joblib.load("model.joblib")

# Helper function for prediction
def predict_input(single_input):
    input_df = pd.DataFrame([single_input])
    encoded_cols, numeric_cols = stroke_model["encoded_cols"], stroke_model["numeric_cols"]
    preprocessor = stroke_model["preprocessor"]
    input_df[encoded_cols] = preprocessor.transform(input_df)
    X = input_df[numeric_cols + encoded_cols]
    prediction = stroke_model['model'].predict(X)
    return prediction

import requests
import json

def generate_health_advice(data, prediction_result):
    if not GEMINI_API_KEY:
        return "AI Health Report unavailable. Please configure the API Key."
    
    try:
        # Construct detailed medical prompt (Softened for API Safety)
        prompt_text = f"""
        Act as a health guide.
        Patient Data: 
        - Age: {data['age']}
        - BMI: {data['bmi']}
        - Glucose: {data['avg_glucose_level']}
        - Hypertension: {'Yes' if data['hypertension'] else 'No'}
        - Heart Disease: {'Yes' if data['heart_disease'] else 'No'}
        - Smoking: {data['smoking_status']}
        
        Prediction: The patient is {prediction_result} to have a stroke.
        
        Task: Provide a structured wellness report in valid HTML format (no markdown).
        Structure:
        1. <b>Analysis:</b> Explain risk factors.
        2. <b>Key Indicators:</b> List 3 things to watch.
        3. <b>Lifestyle Suggestions:</b> 3 positive habits to adopt.
        4. <b>Consultation:</b> Suggest seeing a specialist if needed.
        
        Keep it professional and helpful.
        """

        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={GEMINI_API_KEY}"
        headers = {'Content-Type': 'application/json'}
        payload = {
            "contents": [{
                "parts": [{"text": prompt_text}]
            }]
        }

        if response.status_code == 200:
            result = response.json()
            return result['candidates'][0]['content']['parts'][0]['text']
        else:
            print(f"Gemini API Error: {response.status_code} - {response.text}")
            return get_fallback_advice(data, prediction_result)
            
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"AI Critical Error: {e}")
        return get_fallback_advice(data, prediction_result)

def get_fallback_advice(data, prediction):
    """Provides professional static advice if AI service is offline."""
    if prediction == "Likely":
        return f"""
        <b>Analysis:</b> High risk factors detected (Age: {data['age']}, BMI: {data['bmi']}).<br>
        <b>Key Indicators:</b>
        <ul>
            <li>Monitor blood pressure daily.</li>
            <li>Watch for sudden numbness or confusion.</li>
            <li>Check glucose levels regularly.</li>
        </ul>
        <b>Lifestyle Suggestions:</b>
        <ul>
            <li>Adopt a low-sodium, heart-healthy diet immediately.</li>
            <li>Engage in moderate physical activity (30 mins/day).</li>
            <li>Quit smoking if applicable to reduce vascular stress.</li>
        </ul>
        <b>Consultation:</b> Please schedule an appointment with a Neurologist urgently.
        """
    else:
        return f"""
        <b>Analysis:</b> Your profile suggests a low risk of stroke at this time.<br>
        <b>Key Indicators:</b>
        <ul>
            <li>Maintain your current healthy BMI ({data['bmi']}).</li>
            <li>Continue monitoring yearly health stats.</li>
        </ul>
        <b>Lifestyle Suggestions:</b>
        <ul>
            <li>Keep a balanced diet rich in vegetables.</li>
            <li>Stay hydrated and maintain regular sleep.</li>
            <li>Limit stress where possible.</li>
        </ul>
        <b>Consultation:</b> Routine check-ups with your General Practitioner are recommended.
        """

def save_to_database(data, prediction, advice):
    if not supabase:
        return
    
    try:
        # Prepare data for insertion (match columns to schema)
        db_data = {
            "name": data.get('name', 'Anonymous'),
            "gender": data['gender'],
            "age": data['age'],
            "hypertension": data['hypertension'],
            "heart_disease": data['heart_disease'],
            "ever_married": data['ever_married'],
            "work_type": data['work_type'],
            "residence_type": data['Residence_type'],
            "avg_glucose_level": data['avg_glucose_level'],
            "bmi": data['bmi'],
            "smoking_status": data['smoking_status'],
            "prediction_result": prediction,
            "ai_advice": advice
        }
        supabase.table("patients").insert(db_data).execute()
        print("Data saved to Supabase.")
    except Exception as e:
        print(f"Failed to save to database: {e}")

@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        # Get form data
        patient_name = request.form["name"]  # Get Name
        gender = request.form["gender"].lower()
        age = int(request.form["age"])
        hypertension = int(request.form["hypertension"])
        heart_disease = int(request.form["heart_disease"])
        ever_married = request.form["ever_married"].lower()
        work_type = request.form["work_type"]
        residence_type = request.form["residence_type"]
        avg_glucose_level = float(request.form["avg_glucose_level"])
        bmi = float(request.form["bmi"])
        smoking_status = request.form["smoking_status"].lower()

        # Map work type
        work_type_mapping = {
            "Government job": "Govt_job",
            "Children": "children",
            "Never Worked": "Never_worked",
            "Private": "Private",
        }

        single_input = {
            "name": patient_name, # Store Name
            "gender": gender,
            "age": age,
            "hypertension": hypertension,
            "heart_disease": heart_disease,
            "ever_married": ever_married,
            "work_type": work_type_mapping.get(work_type, work_type),
            "Residence_type": residence_type,
            "avg_glucose_level": avg_glucose_level,
            "bmi": bmi,
            "smoking_status": smoking_status,
        }

        # Predict
        prediction = predict_input(single_input)
        result = "Likely" if prediction[0] == 1 else "Not Likely"
        
        # Generate AI Advice
        ai_advice = generate_health_advice(single_input, result)
        
        # Save to Database
        save_to_database(single_input, result, ai_advice)
        
        return render_template("result.html", result=result, data=single_input, advice=ai_advice)

    return render_template("index.html")


if __name__ == "__main__":
    app.run(debug=True)
