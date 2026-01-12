# Brain Stroke Prediction

A machine learning web application to predict the likelihood of a brain stroke based on user input parameters.

## Overview
Stroke is a leading cause of death and disability worldwide. Early prediction can help in prevention and timely treatment. This application leverages a trained Machine Learning model to assess stroke risk based on factors like age, gender, hypertension, heart disease, glucose levels, and BMI.

## Features
- **User-Friendly Interface**: Simple web form to input health details.
- **Instant Prediction**: Real-time analysis using a pre-trained ML model.
- **Accurate Assessment**: considers multiple risk factors.

## Technology Stack
- **Frontend**: HTML5, CSS3, Bootstrap 5
- **Backend**: Flask (Python)
- **Machine Learning**: Scikit-Learn, Pandas, NumPy, Joblib

## Dataset
The model works on a dataset containing the following attributes:
- Gender, Age, Hypertension, Heart Disease
- Ever Married, Work Type, Residence Type
- Average Glucose Level, BMI, Smoking Status

## Setup and Installation

### Prerequisites
- Python 3.8 or higher
- pip (Python package manager)

### Installation Steps
1. **Clone the repository** (if applicable) or navigate to the project directory.

2. **Install Dependencies**
   Run the following command to install the required Python packages:
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the Application**
   Start the Flask server:
   ```bash
   python app.py
   ```

4. **Access the App**
   Open your web browser and go to:
   `http://127.0.0.1:5000`

## Deployment on Vercel

This project is configured for deployment on Vercel.

1.  **Push to GitHub**: Ensure your project is pushed to a GitHub repository.
2.  **Login to Vercel**: Go to [vercel.com](https://vercel.com) and login with GitHub.
3.  **Import Project**: Click "Add New..." -> "Project" and select your repository.
4.  **Deploy**: Vercel will detect the `vercel.json` configuration automatically. Click "Deploy".
    *   *Note*: If the build fails due to missing dependencies, check the "Logs" tab on Vercel.

## Project Structure
- `app.py`: Main Flask application file.
- `model.joblib`: Pre-trained machine learning model.
- `templates/`: HTML templates for the web interface.
  - `index.html`: Input form.
  - `result.html`: Prediction result page.
- `requirements.txt`: List of dependencies.

## Usage
1. Enter your personal and health information in the form.
2. Click on "Predict Stroke Likelihood".
3. View the result ("Likely" or "Not Likely") on the next page.