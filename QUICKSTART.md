# Quick Start Guide - LinkedIn Insights Microservice

This guide will help you get the LinkedIn Insights Microservice up and running in under 10 minutes.

## Prerequisites

- Python 3.9 or higher
- Google Chrome browser
- Git

## Quick Setup (5 minutes)

### 1. Clone and Setup
```bash
git clone <your-repo-url>
cd "Linkedin Insights Microservice"
python -m venv venv
venv\Scripts\activate  # On Windows
pip install -r requirements.txt
```

### 2. Configure Environment
Create a `.env` file by copying `.env.example`:
```bash
copy .env.example .env
```

**Minimum required configuration** (edit `.env` file):
```env
MONGO_URI=mongodb://localhost:27017
MONGO_DB_NAME=linkedin_insights
```

The app will work with just MongoDB. Other features (Redis, AI, S3) are optional.

### 3. Start MongoDB
Choose one of these options:

**Option A: Using Docker (Recommended)**
```bash
docker-compose up -d mongodb
```

**Option B: Local MongoDB**
- Download from https://www.mongodb.com/try/download/community
- Install and start the MongoDB service

### 4. Run the Application
```bash
python main.py
```

The API will be available at: http://localhost:8000

## Testing the API

### 1. Check Health
Open browser: http://localhost:8000/health

### 2. View API Documentation
Open browser: http://localhost:8000/docs

### 3. Scrape Your First LinkedIn Page
```bash
curl -X POST "http://localhost:8000/api/pages/scrape/deepsolv?scrape_posts=true&scrape_people=true"
```

### 4. Retrieve Page Data
```bash
curl "http://localhost:8000/api/pages/deepsolv"
```

## Optional Features

### Enable Caching (Redis)
```bash
# Using Docker
docker-compose up -d redis

# Update .env
REDIS_HOST=localhost
REDIS_PORT=6379
```

### Enable AI Summaries (OpenAI)
```bash
# Update .env
OPENAI_API_KEY=sk-your-api-key-here
```

Then access: http://localhost:8000/api/pages/deepsolv/ai-summary

### Enable Cloud Storage (AWS S3)
```bash
# Update .env
AWS_ACCESS_KEY_ID=your_key
AWS_SECRET_ACCESS_KEY=your_secret
S3_BUCKET_NAME=your-bucket-name
```

## Full Stack with Docker

To run everything (API + MongoDB + Redis) with one command:
```bash
docker-compose up --build
```

## Troubleshooting

### ChromeDriver Issues
- Ensure Google Chrome is installed
- The app auto-downloads the correct ChromeDriver version

### MongoDB Connection Failed
```bash
# Check if MongoDB is running
mongosh
```

### Port Already in Use
Change the port in `.env`:
```env
APP_PORT=8001
```

## API Endpoints Summary

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Health check |
| `/health` | GET | Detailed health status |
| `/api/pages/scrape/{page_id}` | POST | Scrape LinkedIn page |
| `/api/pages/{page_id}` | GET | Get page details |
| `/api/pages` | GET | List all pages with filters |
| `/api/pages/{page_id}/posts` | GET | Get page posts |
| `/api/pages/{page_id}/people` | GET | Get people at company |
| `/api/pages/{page_id}/ai-summary` | GET | Get AI summary (requires OpenAI) |
| `/api/cache/clear` | DELETE | Clear cache |
| `/api/stats` | GET | Get statistics |

## Example Workflow

```bash
# 1. Scrape a company
curl -X POST "http://localhost:8000/api/pages/scrape/microsoft"

# 2. Get company details
curl "http://localhost:8000/api/pages/microsoft"

# 3. Get their posts
curl "http://localhost:8000/api/pages/microsoft/posts"

# 4. Search for tech companies with 10k-50k followers
curl "http://localhost:8000/api/pages?industry=Technology&min_followers=10000&max_followers=50000"

# 5. Get AI insights (if OpenAI configured)
curl "http://localhost:8000/api/pages/microsoft/ai-summary"
```

## Next Steps

1. Import `postman_collection.json` into Postman for easier testing
2. Check out the full README.md for advanced features
3. Deploy to production (Railway, Render, etc.)

## Support

- Read the main README.md for detailed documentation
- Check the API docs at http://localhost:8000/docs
- Review the code - it's well-commented!

---

**Happy scraping! 🚀**
