import streamlit as st
import requests
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import json
from typing import Dict, Any
import time

# Configure page
st.set_page_config(
    page_title="Insurance Premium Prediction",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for modern UI
st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
        font-weight: bold;
    }
    .prediction-high { 
        color: #e74c3c; 
        font-weight: bold; 
        font-size: 2rem;
    }
    .prediction-medium { 
        color: #f39c12; 
        font-weight: bold; 
        font-size: 2rem;
    }
    .prediction-low { 
        color: #27ae60; 
        font-weight: bold; 
        font-size: 2rem;
    }
    .metric-container {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 1.5rem;
        border-radius: 10px;
        margin: 1rem 0;
        color: white;
        text-align: center;
    }
</style>
""", unsafe_allow_html=True)

# API Configuration
API_BASE_URL = "http://localhost:8000"

# Initialize session state
if 'prediction_history' not in st.session_state:
    st.session_state.prediction_history = []

def check_backend_health():
    """Check if backend is healthy"""
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=5)
        if response.status_code == 200:
            return True, response.json()
        else:
            return False, {"error": f"HTTP {response.status_code}"}
    except requests.exceptions.ConnectionError:
        return False, {"error": "Connection refused - Backend not running"}
    except Exception as e:
        return False, {"error": str(e)}

def make_prediction(user_data: Dict[str, Any]):
    """Make prediction via API"""
    try:
        response = requests.post(
            f"{API_BASE_URL}/predict", 
            json=user_data, 
            timeout=30,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 200:
            result = response.json()
            return True, result
        elif response.status_code == 422:
            error_detail = response.json().get('detail', 'Validation error')
            return False, {"error": "Input validation failed", "details": error_detail}
        else:
            error_detail = response.json().get('detail', 'Unknown error')
            return False, {"error": f"Prediction failed: {error_detail}"}
            
    except requests.exceptions.ConnectionError:
        return False, {"error": "Cannot connect to backend API"}
    except Exception as e:
        return False, {"error": f"Unexpected error: {str(e)}"}

def create_confidence_gauge(confidence: float, predicted_category: str):
    """Create confidence gauge chart"""
    if predicted_category.lower() == "high":
        gauge_color = "#e74c3c"
    elif predicted_category.lower() == "medium":
        gauge_color = "#f39c12"
    else:
        gauge_color = "#27ae60"
    
    fig = go.Figure(go.Indicator(
        mode = "gauge+number",
        value = confidence * 100,
        title = {'text': f"Confidence Score<br>{predicted_category.upper()}"},
        gauge = {
            'axis': {'range': [None, 100]},
            'bar': {'color': gauge_color},
            'steps': [
                {'range': [0, 50], 'color': '#ffebee'},
                {'range': [50, 80], 'color': '#fff3e0'},
                {'range': [80, 100], 'color': '#e8f5e8'}
            ]
        }
    ))
    
    fig.update_layout(height=300)
    return fig

def main():
    # Header
    st.markdown('<h1 class="main-header">🏥 Insurance Premium Prediction</h1>', unsafe_allow_html=True)
    
    # Check backend status
    backend_healthy, backend_status = check_backend_health()
    if not backend_healthy:
        st.error(f"❌ Backend not available: {backend_status.get('error')}")
        st.info("Please start the backend server first:")
        st.code("cd backend && python app.py")
        st.stop()
    else:
        st.success("✅ Backend connected")
    
    # Main layout
    col1, col2 = st.columns([1, 2])
    
    with col1:
        st.markdown("### 📝 Enter Your Details")
        
        # User inputs
        age = st.slider("Age", min_value=18, max_value=100, value=35)
        weight = st.slider("Weight (kg)", min_value=40.0, max_value=150.0, value=70.0, step=0.5)
        height = st.slider("Height (m)", min_value=1.4, max_value=2.2, value=1.75, step=0.01)
        income_lpa = st.slider("Annual Income (Lakhs)", min_value=1.0, max_value=100.0, value=12.0, step=0.5)
        
        smoker = st.selectbox("Smoking Status", ["No", "Yes"])
        smoker_bool = smoker == "Yes"
        
        city = st.selectbox("City", [
            "Mumbai", "Delhi", "Bangalore", "Chennai", "Kolkata", "Hyderabad", "Pune",
            "Ahmedabad", "Jaipur", "Lucknow", "Other"
        ])
        
        occupation = st.selectbox("Occupation", [
            "private_job", "government_job", "business_owner", "freelancer", 
            "student", "retired", "unemployed"
        ])
        
        # BMI calculation
        bmi = weight / (height ** 2)
        st.markdown("---")
        st.metric("BMI", f"{bmi:.1f}")
        
        # Prediction button
        predict_button = st.button("🔮 Predict Premium", type="primary", use_container_width=True)
    
    with col2:
        st.markdown("### 🎯 Prediction Results")
        
        if predict_button:
            # Prepare data
            user_data = {
                "age": age,
                "weight": weight,
                "height": height,
                "income_lpa": income_lpa,
                "smoker": smoker_bool,
                "city": city,
                "occupation": occupation
            }
            
            # Make prediction
            with st.spinner("🔄 Making prediction..."):
                success, result = make_prediction(user_data)
            
            if success:
                st.success("✅ Prediction completed!")
                
                # Extract results
                predicted_category = result.get("predicted_category", "Unknown")
                confidence = result.get("confidence", 0.0)
                class_probabilities = result.get("class_probabilities", {})
                
                # Display results
                if predicted_category.lower() == "high":
                    category_class = "prediction-high"
                    category_emoji = "🔴"
                elif predicted_category.lower() == "medium":
                    category_class = "prediction-medium"
                    category_emoji = "🟡"
                else:
                    category_class = "prediction-low"
                    category_emoji = "🟢"
                
                # Results display
                result_col1, result_col2 = st.columns([1, 1])
                
                with result_col1:
                    st.markdown(f'<div class="metric-container">'
                               f'<h3>Premium Category</h3>'
                               f'<p class="{category_class}">{category_emoji} {predicted_category.upper()}</p>'
                               f'<p>Confidence: {confidence:.1%}</p>'
                               f'</div>', unsafe_allow_html=True)
                
                with result_col2:
                    st.plotly_chart(create_confidence_gauge(confidence, predicted_category), use_container_width=True)
                
                # Risk factors
                st.markdown("### 💡 Risk Factors")
                if smoker_bool:
                    st.warning("🚬 Smoking increases premium risk")
                if bmi > 30:
                    st.warning("⚖️ High BMI increases risk")
                if age > 55:
                    st.warning("👴 Senior age increases risk")
                
                if not any([smoker_bool, bmi > 30, age > 55]):
                    st.success("✅ Low risk profile!")
                
                # Probabilities
                if class_probabilities:
                    st.markdown("### 📊 Probability Distribution")
                    prob_df = pd.DataFrame(
                        list(class_probabilities.items()), 
                        columns=["Category", "Probability"]
                    )
                    prob_df["Probability"] = prob_df["Probability"].apply(lambda x: f"{x:.1%}")
                    st.dataframe(prob_df, use_container_width=True)
            
            else:
                st.error(f"❌ Prediction failed: {result.get('error')}")
        
        else:
            st.info("👆 Enter your details and click 'Predict Premium' to get started!")

if __name__ == "__main__":
    main()