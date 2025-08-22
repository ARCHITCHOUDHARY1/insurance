from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, computed_field, field_validator
from typing import Annotated as annotated, Literal
from enum import Enum
from pathlib import Path
import pickle
import pandas as pd
import os
import logging
import traceback
import sys
from contextlib import asynccontextmanager
from dotenv import load_dotenv

load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Add parent directory to path for database imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from database.connection import get_database_connection, get_database_config
    DATABASE_AVAILABLE = True
    logger.info("Database connection module imported successfully")
except ImportError as e:
    logger.warning(f"Database connection not available: {e}")
    DATABASE_AVAILABLE = False

# City tier configuration
tier_1_cities = ['Mumbai', 'Delhi', 'Bangalore', 'Chennai', 'Kolkata', 'Hyderabad', 'Pune']
tier_2_cities = ['Ahmedabad', 'Jaipur', 'Lucknow', 'Kanpur', 'Nagpur', 'Indore', 'Thane', 'Bhopal']

class UserInput(BaseModel):
    age: annotated[int, Field(..., gt=10, lt=120, description='Age of the user')]
    weight: annotated[float, Field(..., gt=0, description='Weight in kg')]
    height: annotated[float, Field(..., ge=1.0, le=2.5, description='Height in meters')]
    income_lpa: annotated[float, Field(..., gt=0.5, description='Income in lakhs per annum')]
    smoker: annotated[bool, Field(..., description='Smoking status True/False')]
    city: annotated[str, Field(..., description='City of residance')]
    occupation: annotated[Literal["retired","freelancer","student","government_job","business_owner","unemployed","private_job"], Field(..., description='Occupation of the user')]
    
    @field_validator('city')
    @classmethod
    def normalize_city(cls, v: str) -> str:
        return v.strip().title()
    
    @computed_field
    @property
    def bmi(self) -> float:
        return self.weight / (self.height ** 2)
    
    @computed_field
    @property
    def lifestyle_risk(self) -> str:
        return "low"
        
    @computed_field
    @property
    def age_group(self) -> str:
        if self.age < 25:
            return "young"
        elif self.age < 45:
            return "adult"
        elif self.age < 60:
            return "middle_aged"
        return "senior"
    
    @computed_field
    @property
    def city_tier(self) -> int:
        if self.city in tier_1_cities:
            return 1
        elif self.city in tier_2_cities:
            return 2
        else:
            return 3

class PredictionResponse(BaseModel):
    predicted_category: str
    confidence: float
    class_probabilities: dict = None

# Global variables for model
model = None
MODEL_VERSION = '1.0.0'
class_labels = []

# Load ML Model
def load_model():
    env_path = os.getenv('MODEL_PATH')
    paths_to_try = [
        Path(env_path) if env_path else None,
        Path(__file__).resolve().parent.parent / 'model' / 'model.pkl',
        Path(__file__).resolve().parent / 'model' / 'model.pkl',
        Path.cwd() / 'model' / 'model.pkl',
    ]
    
    model_path = None
    for path in paths_to_try:
        if path and path.exists():
            model_path = path
            break
    
    if not model_path:
        checked_paths = [str(p) for p in paths_to_try if p]
        raise FileNotFoundError(
            f"model.pkl not found. Checked: {', '.join(checked_paths)}.\n"
            "Put your trained model at 'model/model.pkl' or set MODEL_PATH env var."
        )
    
    try:
        with open(model_path, 'rb') as f:
            return pickle.load(f)
    except Exception as e:
        raise RuntimeError(f"Failed to load model from {model_path!s}: {e}")

def predict_output(user_input: dict):
    if model is None:
        raise RuntimeError("Model not loaded")
    
    df = pd.DataFrame([user_input])
    predicted_class = model.predict(df)[0]
    probabilities = model.predict_proba(df)[0]
    confidence = max(probabilities)
    
    class_probs = dict(zip(class_labels, map(lambda p: round(p, 4), probabilities))) if class_labels else {}
    
    return {
        "predicted_category": predicted_class,
        "confidence": round(confidence, 4),
        "class_probabilities": class_probs
    }

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    global model, class_labels
    logger.info("Starting Insurance Premium Prediction API")
    try:
        model = load_model()
        class_labels = model.classes_.tolist() if hasattr(model, 'classes_') else []
        logger.info("Model loaded successfully")
        logger.info(f"Model version: {MODEL_VERSION}")
        logger.info(f"Model loaded: {model is not None}")
    except Exception as e:
        logger.error(f"Failed to load model: {e}")
        model = None
        class_labels = []
    
    yield
    
    # Shutdown
    logger.info("Shutting down Insurance Premium Prediction API")

# FastAPI app with lifespan
app = FastAPI(
    title="Insurance Premium Prediction API",
    description="API for predicting insurance premium categories",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get('/')
def home():
    return {
        'message': 'Insurance Premium Prediction API',
        'version': MODEL_VERSION,
        'endpoints': {
            'health': '/health',
            'docs': '/docs',
            'predict': '/predict',
            'db_status': '/db/status'
        }
    }

@app.get('/health')
def health_check():
    """Health check endpoint with database status"""
    health_status = {
        'status': 'OK',
        'version': MODEL_VERSION,
        'model_loaded': model is not None,
        'sklearn_version': getattr(model, '_sklearn_version', 'unknown') if model else None,
        'database_available': DATABASE_AVAILABLE
    }
    
    if DATABASE_AVAILABLE:
        try:
            conn = get_database_connection()
            if conn:
                with conn.cursor() as cursor:
                    cursor.execute("SELECT 1")
                    cursor.fetchone()
                conn.close()
                health_status["database_status"] = "connected"
            else:
                health_status["database_status"] = "disconnected"
        except Exception as e:
            health_status["database_status"] = f"error: {str(e)}"
    else:
        health_status["database_status"] = "not_configured"
    
    return health_status

@app.get("/db/status")
def database_status():
    """Get detailed database connection information"""
    if not DATABASE_AVAILABLE:
        raise HTTPException(status_code=503, detail="Database connection not configured")
    
    try:
        config = get_database_config()
        conn = get_database_connection()
        
        if conn:
            with conn.cursor() as cursor:
                cursor.execute("SELECT version()")
                version = cursor.fetchone()[0]
                
                cursor.execute("SELECT current_database()")
                current_db = cursor.fetchone()[0]
            
            conn.close()
            
            return {
                "status": "connected",
                "host": config['host'],
                "port": config['port'],
                "database": config['database'],
                "current_database": current_db,
                "version": version,
                "user": config['user']
            }
        else:
            raise HTTPException(status_code=503, detail="Could not establish database connection")
            
    except Exception as e:
        logger.error(f"Database status check failed: {e}")
        raise HTTPException(status_code=503, detail=f"Database error: {str(e)}")

@app.post('/predict', response_model=PredictionResponse)
def predict_premium(data: UserInput):
    """Predict insurance premium category based on user input."""
    try:
        logger.info(f"Prediction request: age={data.age}, city={data.city}, occupation={data.occupation}")
        
        if model is None:
            logger.error("Model is not loaded")
            raise HTTPException(status_code=500, detail="Model not available")
        
        user_input = {
            'bmi': data.bmi,
            'age_group': data.age_group,
            'lifestyle_risk': data.lifestyle_risk,
            'city_tier': data.city_tier,
            'income_lpa': data.income_lpa,
            'occupation': data.occupation
        }
        
        logger.info(f"Processed input: {user_input}")
        prediction = predict_output(user_input)
        logger.info(f"Prediction result: {prediction}")
        
        return PredictionResponse(
            predicted_category=prediction.get('predicted_category', 'Unknown'),
            confidence=prediction.get('confidence', 0.0),
            class_probabilities=prediction.get('class_probabilities', {})
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Prediction error: {str(e)}")
        logger.error(traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)