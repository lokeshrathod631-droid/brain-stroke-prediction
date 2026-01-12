import React, { useState } from 'react';

const AssessmentForm = () => {
    const [formData, setFormData] = useState({
        name: '',
        gender: 'male',
        age: '',
        height: '',
        weight: '',
        hypertension: '0',
        heart_disease: '0',
        ever_married: 'No',
        work_type: 'Private',
        residence_type: 'Urban',
        avg_glucose_level: '',
        smoking_status: 'never smoked',
        conditions: [],
    });
    const [file, setFile] = useState(null);
    const [bmi, setBmi] = useState(null);

    const handleChange = (e) => {
        const { name, value } = e.target;
        setFormData({ ...formData, [name]: value });

        // Real-time BMI Calc
        if (name === 'height' || name === 'weight') {
            const h = name === 'height' ? value : formData.height;
            const w = name === 'weight' ? value : formData.weight;
            if (h && w) {
                const heightInM = h / 100;
                setBmi((w / (heightInM * heightInM)).toFixed(1));
            }
        }
    };

    const handleConditionChange = (e) => {
        const { value, checked } = e.target;
        let updatedConditions = [...formData.conditions];
        if (checked) {
            updatedConditions.push(value);
        } else {
            updatedConditions = updatedConditions.filter(c => c !== value);
        }
        setFormData({ ...formData, conditions: updatedConditions });
    };

    const handleFileChange = (e) => {
        setFile(e.target.files[0]);
    };

    const handleSubmit = async (e) => {
        e.preventDefault();

        const submitData = new FormData();
        // Append all text fields
        Object.keys(formData).forEach(key => {
            if (key === 'conditions') {
                submitData.append(key, formData[key].join(', '));
            } else {
                submitData.append(key, formData[key]);
            }
        });
        // Append calculated BMI
        submitData.append('bmi', bmi || '0');
        // Append file
        if (file) {
            submitData.append('medical_file', file);
        }

        try {
            const response = await fetch('http://localhost:5000/api/assess', {
                method: 'POST',
                body: submitData,
            });
            const result = await response.json();
            console.log("Result:", result);
            alert(`Analysis Complete!\nPrediction: ${result.prediction}`);
            // TODO: Navigate to result page or show modal
        } catch (error) {
            console.error("Submission Error:", error);
            alert("Failed to analyze. Ensure backend is running.");
        }
    };

    return (
        <div className="container mx-auto p-4 max-w-3xl">
            <div className="bg-white rounded-xl shadow-lg p-8 overflow-hidden">
                <div className="text-center mb-8">
                    <h1 className="text-3xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-blue-600 to-cyan-500">
                        NeuroGuard AI <span className="text-sm font-normal text-gray-500 block mt-1">Advanced Stroke Prediction & Health Analysis</span>
                    </h1>
                </div>

                <form onSubmit={handleSubmit} className="space-y-6">
                    {/* Basics */}
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        <div>
                            <label className="block text-sm font-medium text-gray-700">Patient Name</label>
                            <input type="text" name="name" required className="mt-1 block w-full rounded-md border border-gray-300 p-2 focus:ring-blue-500 focus:border-blue-500" onChange={handleChange} />
                        </div>
                        <div>
                            <label className="block text-sm font-medium text-gray-700">Age</label>
                            <input type="number" name="age" required className="mt-1 block w-full rounded-md border border-gray-300 p-2" onChange={handleChange} />
                        </div>
                    </div>

                    {/* Gender */}
                    <div>
                        <label className="block text-sm font-medium text-gray-700 mb-2">Gender</label>
                        <div className="flex gap-4">
                            {['Male', 'Female'].map(g => (
                                <label key={g} className="flex items-center space-x-2 border rounded-lg p-3 w-full cursor-pointer hover:bg-gray-50">
                                    <input type="radio" name="gender" value={g.toLowerCase()} checked={formData.gender === g.toLowerCase()} onChange={handleChange} className="text-blue-600" />
                                    <span>{g}</span>
                                </label>
                            ))}
                        </div>
                    </div>

                    {/* Vitals (BMI) */}
                    <div className="bg-blue-50 p-4 rounded-lg border border-blue-100">
                        <h3 className="font-semibold text-blue-800 mb-3">Body Metrics</h3>
                        <div className="grid grid-cols-3 gap-4">
                            <div>
                                <label className="block text-xs text-gray-500">Height (cm)</label>
                                <input type="number" name="height" className="w-full rounded border p-1" onChange={handleChange} />
                            </div>
                            <div>
                                <label className="block text-xs text-gray-500">Weight (kg)</label>
                                <input type="number" name="weight" className="w-full rounded border p-1" onChange={handleChange} />
                            </div>
                            <div className="text-center">
                                <label className="block text-xs text-gray-500">BMI</label>
                                <span className="block text-xl font-bold text-blue-600">{bmi || '--'}</span>
                            </div>
                        </div>
                    </div>

                    {/* Glucose & Smoking */}
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        <div>
                            <label className="block text-sm font-medium text-gray-700">Avg Glucose Level</label>
                            <input type="number" step="0.01" name="avg_glucose_level" required className="mt-1 block w-full rounded border border-gray-300 p-2" onChange={handleChange} />
                        </div>
                        <div>
                            <label className="block text-sm font-medium text-gray-700">Smoking Status</label>
                            <select name="smoking_status" className="mt-1 block w-full rounded border border-gray-300 p-2" onChange={handleChange}>
                                <option value="never smoked">Never Smoked</option>
                                <option value="formerly smoked">Formerly Smoked</option>
                                <option value="smokes">Smokes</option>
                                <option value="Unknown">Unknown</option>
                            </select>
                        </div>
                    </div>

                    {/* Conditions */}
                    <div>
                        <label className="block text-sm font-medium text-gray-700 mb-2">Existing Conditions</label>
                        <div className="grid grid-cols-2 gap-2">
                            {['Hypertension', 'Heart Disease'].map(c => {
                                const key = c.toLowerCase().replace(' ', '_');
                                return (
                                    <label key={c} className="flex items-center space-x-2 border p-2 rounded hover:bg-red-50 cursor-pointer">
                                        <input type="checkbox" name={key} value="1" onChange={(e) => setFormData({ ...formData, [key]: e.target.checked ? '1' : '0' })} />
                                        <span>{c}</span>
                                    </label>
                                );
                            })}
                        </div>
                    </div>

                    {/* Common Conditions */}
                    <div>
                        <label className="block text-sm font-medium text-gray-700 mb-2">Other History</label>
                        <div className="grid grid-cols-2 lg:grid-cols-4 gap-2">
                            {['Diabetes', 'High Cholesterol', 'Obesity', 'Atrial Fibrillation'].map(c => (
                                <label key={c} className="flex items-center space-x-2">
                                    <input type="checkbox" value={c} onChange={handleConditionChange} />
                                    <span className="text-sm text-gray-600">{c}</span>
                                </label>
                            ))}
                        </div>
                    </div>

                    {/* File Upload */}
                    <div className="border-2 border-dashed border-gray-300 rounded-lg p-6 text-center hover:bg-gray-50 transition-colors">
                        <i className="fas fa-cloud-upload-alt text-3xl text-gray-400 mb-2"></i>
                        <p className="text-sm text-gray-600 mb-2">Upload Medical Report (PDF/Image)</p>
                        <input type="file" accept=".pdf,.png,.jpg,.jpeg" onChange={handleFileChange} className="block w-full text-sm text-gray-500 file:mr-4 file:py-2 file:px-4 file:rounded-full file:border-0 file:text-sm file:font-semibold file:bg-blue-50 file:text-blue-700 hover:file:bg-blue-100" />
                        <p className="text-xs text-red-400 mt-1">*Files are analyzed securely by AI</p>
                    </div>

                    <button type="submit" className="w-full bg-blue-600 text-white py-3 rounded-lg font-bold shadow-lg hover:bg-blue-700 transition transform hover:-translate-y-1">
                        Analyze Health Profile
                    </button>
                </form>
            </div>
        </div>
    );
};

export default AssessmentForm;
