const express = require('express');
const cors = require('cors');
const dotenv = require('dotenv');
const { GoogleGenerativeAI } = require('@google/generative-ai');
const multer = require('multer');
const fs = require('fs');
const path = require('path');
const axios = require('axios');

dotenv.config();

const app = express();
const PORT = process.env.PORT || 5000;
const ML_SERVICE_URL = 'http://127.0.0.1:5001/predict'; // Python Microservice

// Middleware
app.use(cors());
app.use(express.json());

// File Upload Config
const upload = multer({
    dest: 'uploads/',
    limits: {
        fileSize: 10 * 1024 * 1024 // 10MB limit
    },
    fileFilter: (req, file, cb) => {
        const allowedTypes = ['image/jpeg', 'image/png', 'image/gif', 'application/pdf'];
        if (allowedTypes.includes(file.mimetype)) {
            cb(null, true);
        } else {
            cb(new Error('Invalid file type. Only JPEG, PNG, GIF, and PDF are allowed.'), false);
        }
    }
});

// Initialize Gemini
if (!process.env.GEMINI_API_KEY) {
    throw new Error('GEMINI_API_KEY environment variable is required');
}
const genAI = new GoogleGenerativeAI(process.env.GEMINI_API_KEY);

// Helper: File to GenerativePart
function fileToGenerativePart(path, mimeType) {
    return {
        inlineData: {
            data: Buffer.from(fs.readFileSync(path)).toString("base64"),
            mimeType
        },
    };
}

// Routes
app.get('/', (req, res) => {
    res.send('NeuroGuard v2 API is Running');
});

app.post('/api/assess', upload.single('medical_file'), async (req, res) => {
    try {
        const data = req.body;
        const file = req.file;

        console.log("Received Assessment Request:", data.name);

        // 1. Get Prediction from Python Microservice
        // Validate numeric inputs
        const age = parseInt(data.age);
        const avgGlucose = parseFloat(data.avg_glucose_level);
        const bmi = parseFloat(data.bmi || 0);

        if (isNaN(age) || isNaN(avgGlucose)) {
            return res.status(400).json({ error: "Invalid or missing required numeric fields (age, avg_glucose_level)" });
        }

        const modelInput = {
            name: data.name,
            gender: data.gender,
            age: age,
            hypertension: parseInt(data.hypertension || 0),
            heart_disease: parseInt(data.heart_disease || 0),
            ever_married: data.ever_married || "No",
            work_type: data.work_type || "Private",
            Residence_type: data.residence_type || "Urban",
            avg_glucose_level: avgGlucose,
            bmi: isNaN(bmi) ? 0 : bmi,
            smoking_status: data.smoking_status,
            other_conditions: data.conditions
        };

        // Note: Python side expects specific keys. We ensure they match.
        // work_type mapping might be needed if frontend values differ from model values.

        let prediction = "Unknown";
        let predictionResult = 0;

        try {
            const mlResponse = await axios.post(ML_SERVICE_URL, modelInput, {
                timeout: 30000 // 30 second timeout
            });
            prediction = mlResponse.data.prediction;
            predictionResult = mlResponse.data.raw_result;
        } catch (mlError) {
            console.error("ML Service Error:", mlError.message);
            // Fallback if ML is down
            prediction = "Analysis Unavailable";
        }

        // 2. Generate AI Advice
        const model = genAI.getGenerativeModel({ model: "gemini-1.5-flash" });

        let prompt = `
        Act as Dr. NeuroGuard.
        Patient: ${data.name}, ${data.age} yrs, ${data.gender}.
        BMI: ${data.bmi}, Glucose: ${data.avg_glucose_level}.
        History: ${data.conditions}.
        Stroke Risk Prediction: ${prediction}.
        
        Provide a concise medical wellness report in HTML format.
        Structure: Analysis, Key Indicators, Recommendations.
        `;

        const parts = [prompt];

        if (file) {
            // Determine mime type roughly
            const mimeType = file.mimetype;
            if (mimeType.startsWith('image/')) {
                parts.push(fileToGenerativePart(file.path, mimeType));
                console.log("Image attached to AI prompt");
            }
        }

        const result = await model.generateContent(parts);
        const responseText = result.response.text();

        // Cleanup uploaded file
        if (file) {
            fs.unlinkSync(file.path);
        }

        res.json({
            prediction,
            predictionResult,
            advice: responseText
        });

    } catch (error) {
        console.error("Server Error:", error);
        res.status(500).json({ error: "Internal Server Error" });
    }
});

// Start Server
app.listen(PORT, () => {
    console.log(`Server running on port ${PORT}`);
});
