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
    # 1. Validate Model Integrity
    if not stroke_model:
        raise ValueError("Model not loaded")
        
    required_model_keys = ["encoded_cols", "numeric_cols", "preprocessor", "model"]
    if not all(key in stroke_model for key in required_model_keys):
        missing = [k for k in required_model_keys if k not in stroke_model]
        raise ValueError(f"Model is missing required components: {missing}")

    encoded_cols = stroke_model["encoded_cols"]
    numeric_cols = stroke_model["numeric_cols"]

    # 2. Validate Input Data
    # Ensure all expected columns are present in the input
    # Note: encoded_cols here refers to the categorical features names in the raw input
    required_input_cols = encoded_cols + numeric_cols
    missing_cols = [col for col in required_input_cols if col not in single_input]
    
    if missing_cols:
        # Optional: Attempt to fill with defaults or fail
        raise ValueError(f"Input is missing required columns: {missing_cols}")

    try:
        input_df = pd.DataFrame([single_input])
        preprocessor = stroke_model["preprocessor"]
        
        # 3. Predict with Error Handling
        input_df[encoded_cols] = preprocessor.transform(input_df)
        X = input_df[numeric_cols + encoded_cols]
        prediction = stroke_model['model'].predict(X)
        return prediction[0]

    except KeyError as e:
        raise ValueError(f"Data processing error (KeyError): {str(e)}")
    except Exception as e:
        raise ValueError(f"Prediction execution failed: {str(e)}")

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
