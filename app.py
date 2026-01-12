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

import base64

def determine_specialist(data, prediction):
    """Determines the most relevant specialist based on patient risk factors."""
    if data['heart_disease']:
        return "Cardiologist"
    elif prediction == "Likely" or data['hypertension']:
        return "Neurologist"
    elif data['avg_glucose_level'] > 140 or "Diabetes" in data['other_conditions']:
        return "Endocrinologist"
    else:
        return "General Practitioner"

def generate_health_advice(data, prediction_result, medical_file=None):
    if not GEMINI_API_KEY:
        return "AI Health Report unavailable. Please configure the API Key."
    
    try:
        # Construct detailed medical prompt
        prompt_text = f"""
        Act as a senior health consultant (Dr. NeuroGuard).
        Patient Data: 
        - Age: {data['age']}, Gender: {data['gender']}
        - BMI: {data['bmi']}
        - Glucose: {data['avg_glucose_level']}
        - Hypertension: {'Yes' if data['hypertension'] else 'No'}
        - Heart Disease: {'Yes' if data['heart_disease'] else 'No'}
        - Smoking: {data['smoking_status']}
        - Other Conditions: {data.get('other_conditions', 'None')}
        
        Prediction: The patient is {prediction_result} to have a stroke.
        
        Task: Provide a structured wellness report in valid HTML format.
        If a medical image is attached, analyze it for visible anomalies related to their details.
        
        Structure:
        1. <b>Analysis:</b> Contextualized risk assessment (mention File Analysis if applicable).
        2. <b>Key Indicators:</b> 3 specific biomarkers to watch.
        3. <b>Lifestyle Suggestions:</b> 3 actionable habits.
        4. <b>Consultation:</b> Recommending {determine_specialist(data, prediction_result)}.
        
        Keep it professional, empathetic, and concise.
        """

        parts = [{"text": prompt_text}]

        # Handle Image Logic (Gemini Vision)
        if medical_file and medical_file.filename:
            # Check if image
            if medical_file.filename.lower().endswith(('.png', '.jpg', '.jpeg')):
                try:
                    # Reset file pointer to beginning before reading
                    medical_file.seek(0)
                    image_data = medical_file.read()
                    encoded_image = base64.b64encode(image_data).decode('utf-8')
                    
                    # Determine correct MIME type
                    mime_type = "image/png" if medical_file.filename.lower().endswith('.png') else "image/jpeg"
                    
                    parts.append({
                        "inline_data": {
                            "mime_type": mime_type, 
                            "data": encoded_image
                        }
                    })
                    print(f"Image attached to AI Prompt ({mime_type}).")
                except Exception as e:
                    print(f"Error processing image for AI: {e}")

        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={GEMINI_API_KEY}"
        headers = {'Content-Type': 'application/json'}
        payload = {
            "contents": [{
                "parts": parts
            }]
        }

        response = requests.post(url, headers=headers, json=payload, timeout=10)

        if response.status_code == 200:
            result = response.json()
            return result['candidates'][0]['content']['parts'][0]['text']
        else:
            print(f"Gemini API Error: {response.status_code} - {response.text}")
            return get_fallback_advice(data, prediction_result)

    except requests.exceptions.Timeout:
        print("AI Request Timed Out.")
        return get_fallback_advice(data, prediction_result)
    except requests.exceptions.RequestException as e:
        print(f"AI Request Failed: {e}")
        return get_fallback_advice(data, prediction_result)
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"AI Critical Error: {e}")
        return get_fallback_advice(data, prediction_result)

def get_fallback_advice(data, prediction):
    """Provides dynamic, logic-based advice when AI is unavailable."""
    
    # 1. Analyze Specific Risk Factors
    risks = []
    if data['hypertension']: risks.append("Hypertension")
    if data['heart_disease']: risks.append("Heart Disease")
    if data['bmi'] >= 30: risks.append(f"Obesity (BMI {data['bmi']})")
    elif data['bmi'] >= 25: risks.append(f"Overweight (BMI {data['bmi']})")
    if data['smoking_status'] in ['smokes', 'formerly smoked']: risks.append("Smoking History")
    if data['avg_glucose_level'] > 140: risks.append("High Glucose")

    risk_text = ", ".join(risks) if risks else "No major specific risk factors detected."
    
    # 2. Generate Advice based on specific conditions
    if prediction == "Likely" or len(risks) >= 2:
        # High Risk Profile (Either ML predicted it OR multiple risk factors exist)
        return f"""
        <b>Analysis:</b> Clinical profile indicates specific areas of concern: {risk_text}.<br>
        <b>Key Indicators:</b>
        <ul>
            <li><b>Blood Pressure:</b> {'Requires immediate attention' if data['hypertension'] else 'Monitor regularly'}.</li>
            <li><b>BMI Status:</b> {f'Your BMI ({data["bmi"]}) requires management' if data['bmi'] > 25 else 'Within healthy range'}.</li>
            <li><b>Heart Health:</b> {'Consult a cardiologist' if data['heart_disease'] else 'Standard screening recommended'}.</li>
        </ul>
        <b>Lifestyle Suggestions:</b>
        <ul>
            <li>Strictly limit sodium intake to lower blood pressure.</li>
            <li>Prioritize 150 minutes of moderate aerobic activity per week.</li>
            <li>Aim for a balanced diet rich in potassium and fiber.</li>
        </ul>
        <b>Consultation:</b> <b>Highly Recommended:</b> Please visit a Neurologist or Cardiologist soon.
        """
    else:
        # Lower Risk Profile
        return f"""
        <b>Analysis:</b> Your overall stroke risk appears low, but attention is needed for: {risk_text}.<br>
        <b>Key Indicators:</b>
        <ul>
            <li><b>Weight Management:</b> {f'Aim to lower BMI from {data["bmi"]}' if data['bmi'] > 25 else 'Maintain your healthy weight'}.</li>
            <li><b>Vitals:</b> Keep tracking blood pressure and glucose yearly.</li>
        </ul>
        <b>Lifestyle Suggestions:</b>
        <ul>
            <li>Maintain a consistent sleep schedule (7-8 hours).</li>
            <li>Stay hydrated and limit processed foods.</li>
            <li>Manage stress through mindfulness or hobbies.</li>
        </ul>
        <b>Consultation:</b> Routine check-ups with your General Practitioner are sufficient.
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
        patient_name = request.form["name"]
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
        
        # New: Get Lists and Files
        other_conditions = request.form.getlist('conditions') # List of strings
        medical_file = request.files.get('medical_file')
        
        file_attached = "Yes" if medical_file and medical_file.filename else "No"

        # Map work type
        work_type_mapping = {
            "Government job": "Govt_job",
            "Children": "children",
            "Never Worked": "Never_worked",
            "Private": "Private",
        }

        single_input = {
            "name": patient_name,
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
            "other_conditions": ", ".join(other_conditions) if other_conditions else "None", 
            "file_attached": file_attached
        }

        # Predict
        prediction = predict_input(single_input)
        result = "Likely" if prediction[0] == 1 else "Not Likely"
        
        # Determine Specialist
        specialist = determine_specialist(single_input, result)

        # Generate AI Advice (Pass file object)
        ai_advice = generate_health_advice(single_input, result, medical_file)
        
        # Save to Database
        save_to_database(single_input, result, ai_advice)
        
        return render_template("result.html", result=result, data=single_input, advice=ai_advice, specialist=specialist)

    return render_template("index.html")


if __name__ == "__main__":
    app.run(debug=True)
