# Insurance Premium Prediction - Complete Setup

## Project Structure
```
insurance premium/
├── backend/
│   ├── app.py              # FastAPI application
│   ├── requirements.txt    # Backend dependencies
│   └── Dockerfile         # Backend container
├── frontend/
│   ├── streamlit_app.py   # Streamlit UI
│   ├── requirements.txt   # Frontend dependencies
│   └── Dockerfile        # Frontend container
├── model/
│   └── model.pkl         # ML model file
├── deployment/
│   ├── docker-compose.yml              # Full stack with database
│   ├── docker-compose.external-db.yml  # Connect to local pgAdmin
│   ├── database/
│   │   └── init.sql      # Database initialization
│   ├── .env.example      # Environment template
│   └── README.md         # Deployment guide
└── config/               # Configuration files
```

## Quick Start Options

### Option 1: Complete Stack (Recommended)
Includes PostgreSQL and pgAdmin containers:
```bash
cd "d:\insurance premium"
copy deployment\.env.example deployment\.env
docker-compose -f deployment/docker-compose.yml up -d
```

### Option 2: Connect to Your Local pgAdmin 4
Use your existing PostgreSQL 17 and pgAdmin 4:
```bash
# Update .env file with your database settings
docker-compose -f deployment/docker-compose.external-db.yml up -d
```

## Access Points
- **Frontend UI**: http://localhost:8501
- **Backend API**: http://localhost:8000/docs
- **pgAdmin**: http://localhost:5050 (if using Option 1)

## For Your Local pgAdmin 4 Connection (Option 2)

1. Open your local pgAdmin 4
2. Create new database: `insurance_db`
3. Run the SQL from `deployment/database/init.sql`
4. Update `deployment/.env`:
   ```
   POSTGRES_USER=your_local_user
   POSTGRES_PASSWORD=your_local_password
   POSTGRES_DB=insurance_db
   EXTERNAL_DB_PORT=5433
   ```

## Docker Hub Deployment

Ready to deploy? The project is structured for easy Docker Hub deployment:

```bash
# Build images
docker build -t yourusername/insurance-backend:latest ./backend
docker build -t yourusername/insurance-frontend:latest ./frontend

# Push to Docker Hub
docker push yourusername/insurance-backend:latest
docker push yourusername/insurance-frontend:latest
```

## Model Features

The ML model uses these features to predict premium categories:

- **Age**: Age of the applicant
- **BMI**: Calculated from weight and height
- **Income**: Annual income in lakhs
- **Smoking Status**: Boolean indicator
- **City Tier**: Derived from city classification
- **Occupation**: Job category
- **Lifestyle Risk**: Computed risk factor

## Premium Categories

- **Low**: Favorable premium rates
- **Medium**: Standard premium rates
- **High**: Higher premium rates

## Environment Variables

Create a `.env` file:

```env
DATABASE_URL=postgresql://username:password@localhost:5432/insurance_db
MODEL_PATH=model/model.pkl
```

## Development

### Running Tests

```bash
pytest tests/
```

### Code Formatting

```bash
black .
flake8 .
```

## License

MIT License
