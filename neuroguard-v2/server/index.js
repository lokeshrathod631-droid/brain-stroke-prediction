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

// Helper: Sanitize Input
function sanitizeInput(str) {
    if (typeof str !== 'string') return str;
    // Remove control characters, newlines, and potential HTML/Script injection
    return str.replace(/[\r\n<>{}]/g, "").trim();
}

app.post('/api/assess', upload.single('medical_file'), async (req, res) => {
    let file = null;
    try {
        const data = req.body;
        file = req.file;

        console.log("Received Assessment Request:", sanitizeInput(data.name));

        // 1. Get Prediction from Python Microservice
        // Validate numeric inputs
        const age = parseInt(data.age);
        const avgGlucose = parseFloat(data.avg_glucose_level);
        const bmi = parseFloat(data.bmi || 0);

        if (isNaN(age) || isNaN(avgGlucose)) {
            return res.status(400).json({ error: "Invalid or missing required numeric fields (age, avg_glucose_level)" });
        }

        const modelInput = {
            name: sanitizeInput(data.name),
            gender: sanitizeInput(data.gender),
            age: age,
            hypertension: parseInt(data.hypertension || 0),
            heart_disease: parseInt(data.heart_disease || 0),
            ever_married: sanitizeInput(data.ever_married || "No"),
            work_type: sanitizeInput(data.work_type || "Private"),
            Residence_type: sanitizeInput(data.residence_type || "Urban"),
            avg_glucose_level: avgGlucose,
            bmi: isNaN(bmi) ? 0 : bmi,
            smoking_status: sanitizeInput(data.smoking_status),
            other_conditions: sanitizeInput(data.conditions || "")
        };

        let prediction = "Unknown";
        let predictionResult = 0;

        try {
            const mlResponse = await axios.post(ML_SERVICE_URL, modelInput, {
                timeout: 30000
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
        Patient: ${modelInput.name}, ${modelInput.age} yrs, ${modelInput.gender}.
        BMI: ${modelInput.bmi}, Glucose: ${modelInput.avg_glucose_level}.
        History: ${modelInput.other_conditions}.
        Stroke Risk Prediction: ${prediction}.
        
        Provide a concise medical wellness report in HTML format.
        Structure: Analysis, Key Indicators, Recommendations.
        `;

        const parts = [prompt];

        if (file) {
            const mimeType = file.mimetype;
            if (mimeType.startsWith('image/') || mimeType === 'application/pdf') {
                // Note: Gemini API PDF support depends on specific method/beta, sticking to image logic for now or raw data
                // For this implementation we treat it as inline data part
                parts.push(fileToGenerativePart(file.path, mimeType));
                console.log("File attached to AI prompt");
            }
        }

        const result = await model.generateContent(parts);
        const responseText = result.response.text();

        res.json({
            prediction,
            predictionResult,
            advice: responseText
        });

    } catch (error) {
        console.error("Server Error:", error);
        res.status(500).json({ error: "Internal Server Error" });
    } finally {
        // Cleanup uploaded file in all cases (Success or Error)
        if (file && file.path) {
            try {
                if (fs.existsSync(file.path)) {
                    fs.unlinkSync(file.path);
                    console.log("Cleanup: Deleted temporary file.");
                }
            } catch (cleanupError) {
                console.error("Cleanup Error: Failed to delete file:", cleanupError);
            }
        }
    }
});

// Start Server
app.listen(PORT, () => {
    console.log(`Server running on port ${PORT}`);
});
