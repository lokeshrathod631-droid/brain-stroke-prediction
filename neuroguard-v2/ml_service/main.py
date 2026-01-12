from flask import Flask, request, jsonify
import pandas as pd
import joblib
import os

app = Flask(__name__)

# Load the existing model
# We assume the model is in the root or we copy it here. 
# For now, pointing to the parent directory's model if possible, or we will copy it.
MODEL_PATH = "../model.joblib" 
if not os.path.exists(MODEL_PATH):
    # Fallback to absolute path if running from subdir
    MODEL_PATH = "../../model.joblib"

try:
    stroke_model = joblib.load(MODEL_PATH)
    print("Model loaded successfully.")
except Exception as e:
    print(f"Error loading model: {e}")
    stroke_model = None

def predict_input(single_input):
    if not stroke_model:
        return None
        
    required_keys = ["encoded_cols", "numeric_cols", "preprocessor", "model"]
    if not all(key in stroke_model for key in required_keys):
        raise ValueError("Model is missing required components")

    input_df = pd.DataFrame([single_input])
    encoded_cols, numeric_cols = stroke_model["encoded_cols"], stroke_model["numeric_cols"]
    preprocessor = stroke_model["preprocessor"]
    input_df[encoded_cols] = preprocessor.transform(input_df)
    X = input_df[numeric_cols + encoded_cols]
    prediction = stroke_model['model'].predict(X)
    return prediction[0]

@app.route('/predict', methods=['POST'])
def predict():
    try:
        data = request.json
        if not data:
            return jsonify({"error": "No data provided"}), 400
            
        result = predict_input(data)
        
        if result is None:
            return jsonify({"error": "Model not loaded"}), 500
            
        prediction_text = "Likely" if result == 1 else "Not Likely"
        return jsonify({"prediction": prediction_text, "raw_result": int(result)})
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    import os
    debug_mode = os.environ.get('FLASK_DEBUG', 'false').lower() == 'true'
    app.run(port=5001, debug=debug_mode)
