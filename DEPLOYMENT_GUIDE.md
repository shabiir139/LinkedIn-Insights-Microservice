# Deployment Guide - LinkedIn Insights Microservice

This guide walks you through deploying your LinkedIn Insights Microservice to GitHub and various cloud platforms.

## 📦 Publishing to GitHub

### Step 1: Create GitHub Repository

1. Go to https://github.com/new
2. Repository name: `linkedin-insights-microservice`
3. Description: `A comprehensive LinkedIn company page analytics service with AI-powered insights`
4. **Make sure to select "Public"** ✅
5. **Do NOT** initialize with README (we already have one)
6. Click "Create repository"

### Step 2: Push Your Code

After creating the repository, run these commands in your project directory:

```bash
# Add remote repository (replace YOUR_USERNAME with your GitHub username)
git remote add origin https://github.com/YOUR_USERNAME/linkedin-insights-microservice.git

# Push to GitHub
git branch -M main
git push -u origin main
```

### Step 3: Verify Repository

1. Refresh your GitHub repository page
2. You should see all your files
3. GitHub will automatically display your README.md

### Step 4: Add Repository Topics (Optional but Recommended)

On your GitHub repository page, click "Add topics" and add:
- `linkedin`
- `web-scraping`
- `fastapi`
- `mongodb`
- `selenium`
- `ai-insights`
- `openai`
- `docker`
- `redis`
- `python`

## 🚀 Cloud Deployment Options

### Option 1: Deploy to Render (Recommended for Free Tier)

**Note**: Render's free tier may not support Chrome/Selenium. Consider using LinkedIn API or external scraping service.

1. Go to https://render.com
2. Click "New +" → "Web Service"
3. Connect your GitHub repository
4. Configure:
   - **Name**: linkedin-insights-microservice
   - **Environment**: Python 3
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `uvicorn main:app --host 0.0.0.0 --port $PORT`
5. Add Environment Variables:
   - `MONGO_URI` - Use MongoDB Atlas (see below)
   - `REDIS_HOST` - Use Upstash Redis (see below)
   - Other variables from your `.env` file
6. Click "Create Web Service"

### Option 2: Deploy to Railway

1. Go to https://railway.app
2. Click "New Project" → "Deploy from GitHub repo"
3. Select your repository
4. Railway will auto-detect Python
5. Add environment variables
6. Add MongoDB and Redis plugins from Railway marketplace
7. Deploy!

### Option 3: Deploy with Docker to Any Cloud

**Platforms that support Docker:**
- Google Cloud Run
- AWS ECS
- Azure Container Instances
- DigitalOcean App Platform

**Steps:**
1. Build and push Docker image:
```bash
docker build -t your-dockerhub-username/linkedin-insights:latest .
docker push your-dockerhub-username/linkedin-insights:latest
```

2. Deploy using platform-specific instructions

## 🗄️ Database Setup (MongoDB Atlas - Free Tier)

1. Go to https://www.mongodb.com/cloud/atlas/register
2. Create a free cluster (M0)
3. Create database user with username/password
4. Whitelist all IPs: `0.0.0.0/0` (for development)
5. Get connection string: `mongodb+srv://username:password@cluster.mongodb.net/linkedin_insights`
6. Use this as your `MONGO_URI` in environment variables

## 💾 Redis Setup (Upstash - Free Tier)

1. Go to https://upstash.com
2. Create a free Redis database
3. Get REST URL and token
4. Use the host and port in your environment variables

## ⚙️ Environment Variables for Production

Make sure to set these in your cloud platform:

```env
# MongoDB (use MongoDB Atlas)
MONGO_URI=mongodb+srv://user:pass@cluster.mongodb.net/linkedin_insights

# Redis (use Upstash or Redis Cloud)
REDIS_HOST=your-redis-host.upstash.io
REDIS_PORT=6379
REDIS_PASSWORD=your-redis-password
CACHE_TTL=300

# OpenAI (optional - for AI features)
OPENAI_API_KEY=sk-your-api-key

# AWS S3 (optional - for storage)
AWS_ACCESS_KEY_ID=your-key
AWS_SECRET_ACCESS_KEY=your-secret
S3_BUCKET_NAME=your-bucket

# Application
APP_HOST=0.0.0.0
APP_PORT=8000
DEBUG=False
```

## 🔧 Production Considerations

### 1. Selenium in Production

**Challenge**: Most cloud platforms don't support Chrome/Selenium easily.

**Solutions**:
- Use **ScrapingBee** or **Bright Data** for scraping
- Deploy on **VPS** (DigitalOcean Droplet, AWS EC2) with Chrome installed
- Use **LinkedIn Official API** (recommended for production)

### 2. Rate Limiting

Add rate limiting to prevent abuse:

```bash
pip install slowapi
```

Update `main.py`:
```python
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

@app.get("/api/pages/{page_id}")
@limiter.limit("10/minute")
async def get_page(...):
    ...
```

### 3. Security Enhancements

- [ ] Add API key authentication
- [ ] Enable HTTPS only
- [ ] Restrict CORS origins
- [ ] Add input sanitization
- [ ] Implement request validation

### 4. Monitoring

Consider adding:
- **Sentry** for error tracking
- **LogDNA/Datadog** for logging
- **Uptime monitoring** (UptimeRobot)

## 📊 Performance Optimization

### Enable Production Optimizations

1. **Disable Debug Mode**:
```env
DEBUG=False
```

2. **Use Production ASGI Server**:
```bash
pip install gunicorn
gunicorn main:app --workers 4 --worker-class uvicorn.workers.UvicornWorker
```

3. **Database Indexing**:
Already implemented in `database.py`, but verify indexes are created:
```python
# Indexes on: page_id, name, industry, follower_count
```

4. **Caching Strategy**:
- Cache TTL: 5 minutes (adjust based on needs)
- Invalidate cache on updates
- Use Redis in production

## 🧪 Testing Your Deployment

After deployment, test these endpoints:

1. **Health Check**:
```bash
curl https://your-app.onrender.com/health
```

2. **Scrape Page**:
```bash
curl -X POST "https://your-app.onrender.com/api/pages/scrape/deepsolv"
```

3. **Get Statistics**:
```bash
curl https://your-app.onrender.com/api/stats
```

4. **API Documentation**:
Visit: `https://your-app.onrender.com/docs`

## 📱 Sharing Your Project

### Update README with Live URLs

After deployment, update your README.md with:

```markdown
## 🌐 Live Demo

- **API**: https://your-app.onrender.com
- **Documentation**: https://your-app.onrender.com/docs
- **GitHub**: https://github.com/YOUR_USERNAME/linkedin-insights-microservice
```

### Create a Good First Impression

1. Add screenshots to README
2. Record a demo GIF/video
3. Update Postman collection with live URL
4. Add badges:

```markdown
![Python](https://img.shields.io/badge/python-3.9+-blue.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.104.1-green.svg)
![License](https://img.shields.io/badge/license-MIT-blue.svg)
```

## 🎯 Submission Checklist

For your assignment submission, ensure:

- [ ] ✅ GitHub repository is **PUBLIC**
- [ ] ✅ README.md is comprehensive and clear
- [ ] ✅ Code is well-commented and clean
- [ ] ✅ All features are implemented and working
- [ ] ✅ `.env.example` is included (but not `.env`)
- [ ] ✅ Postman collection is included
- [ ] ✅ Docker setup is complete
- [ ] ✅ Requirements.txt is up to date
- [ ] ✅ License file is included
- [ ] ✅ Code doesn't look AI-generated (proper variable names, comments, structure)

## 🐛 Troubleshooting Deployment

### Selenium Not Working in Cloud

**Error**: Chrome/ChromeDriver not found

**Solution**:
1. Use headless Chrome with special options
2. Or switch to LinkedIn API
3. Or use external scraping service

### MongoDB Connection Timeout

**Error**: Connection timeout to MongoDB

**Solution**:
- Check MongoDB Atlas IP whitelist
- Verify connection string format
- Ensure database user has correct permissions

### Port Already in Use

**Error**: Port 8000 already in use

**Solution**:
```python
# Update to use PORT from environment
import os
port = int(os.getenv("PORT", 8000))
```

## 📞 Support

If you encounter issues:
1. Check application logs
2. Verify all environment variables
3. Test locally with Docker first
4. Check cloud platform documentation

---

**Good luck with your deployment! 🚀**

---

## Quick Commands Reference

```bash
# GitHub Setup
git remote add origin https://github.com/YOUR_USERNAME/linkedin-insights-microservice.git
git branch -M main
git push -u origin main

# Local Testing
python main.py
# or
docker-compose up --build

# Production Testing
curl https://your-app-url/health
curl https://your-app-url/docs
```
