# LinkedIn Insights Microservice

A comprehensive LinkedIn company page analytics service that scrapes, stores, and analyzes LinkedIn pages with advanced features including AI-powered insights, caching, and cloud storage integration.

## 🚀 Features

### Mandatory Features ✅
- **LinkedIn Scraper**: Automated scraping of LinkedIn company pages using Selenium
  - Basic page details (name, URL, profile picture, description, website, industry)
  - Follower count and employee headcount
  - Company specialties and location
  - Recent posts (15-25 posts) with engagement metrics
  - Comments on posts
  - People working at the company

- **Database Storage**: MongoDB with well-structured schemas and relationships
  - Separate collections for Pages, Posts, People, and Comments
  - Indexed fields for optimized queries
  - Maintained relationships between entities

- **REST API Endpoints**:
  - `GET /api/pages/{page_id}` - Get page details (auto-scrapes if not in DB)
  - `GET /api/pages` - List pages with advanced filtering
  - `POST /api/pages/scrape/{page_id}` - Manually trigger scraping
  - `GET /api/pages/{page_id}/posts` - Get recent posts
  - `GET /api/pages/{page_id}/people` - Get people working at company
  - Pagination support on all list endpoints

- **Advanced Filtering**:
  - Search by company name (partial match)
  - Filter by industry
  - Filter by follower count range (min/max)
  - Combine multiple filters

### Bonus Features 🌟
- **AI-Powered Insights**: OpenAI GPT integration for intelligent analysis
  - Automated summaries of company pages
  - Follower demographics insights
  - Engagement analysis
  - Company categorization

- **Asynchronous Architecture**: Full async/await implementation
  - Async database operations with Motor
  - Async HTTP requests
  - Non-blocking I/O for better performance

- **Cloud Storage Integration**: AWS S3 support for media files
  - Automatic upload of profile pictures
  - Post images storage
  - Cached URLs for fast access

- **Redis Caching**: Smart caching with configurable TTL
  - 5-minute default TTL (configurable)
  - Cache invalidation on updates
  - Pattern-based cache clearing
  - Significant performance boost

- **Docker Support**: Complete containerization
  - Multi-container setup with Docker Compose
  - MongoDB and Redis containers
  - Production-ready configuration

## 📋 Requirements

- Python 3.9+
- MongoDB
- Redis (optional, for caching)
- Chrome/Chromium (for Selenium)
- AWS S3 account (optional, for cloud storage)
- OpenAI API key (optional, for AI features)

## 🛠️ Installation

### 1. Clone the Repository
```bash
git clone <repository-url>
cd "Linkedin Insights Microservice"
```

### 2. Create Virtual Environment
```bash
python -m venv venv
# On Windows
venv\Scripts\activate
# On Linux/Mac
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables
Copy `.env.example` to `.env` and update with your settings:
```bash
cp .env.example .env
```

Edit `.env` file:
```env
# MongoDB Configuration
MONGO_URI=mongodb://localhost:27017
MONGO_DB_NAME=linkedin_insights

# Redis Configuration
REDIS_HOST=localhost
REDIS_PORT=6379
CACHE_TTL=300

# OpenAI Configuration (optional)
OPENAI_API_KEY=your_openai_api_key_here

# AWS S3 Configuration (optional)
AWS_ACCESS_KEY_ID=your_aws_access_key
AWS_SECRET_ACCESS_KEY=your_aws_secret_key
S3_BUCKET_NAME=linkedin-insights-storage
```

### 5. Start MongoDB and Redis

**Using Docker:**
```bash
docker-compose up -d mongodb redis
```

**Or install locally:**
- MongoDB: https://www.mongodb.com/try/download/community
- Redis: https://redis.io/download

## 🚀 Running the Application

### Option 1: Direct Python Execution
```bash
python main.py
```

### Option 2: Using Uvicorn
```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### Option 3: Docker Compose (Recommended)
```bash
docker-compose up --build
```

The API will be available at: `http://localhost:8000`

## 📚 API Documentation

Once the application is running, visit:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### Key Endpoints

#### 1. Scrape LinkedIn Page
```http
POST /api/pages/scrape/{page_id}?scrape_posts=true&scrape_people=true
```
Example:
```bash
curl -X POST "http://localhost:8000/api/pages/scrape/deepsolv?scrape_posts=true&scrape_people=true"
```

#### 2. Get Page Details
```http
GET /api/pages/{page_id}?auto_scrape=false
```
Example:
```bash
curl "http://localhost:8000/api/pages/deepsolv"
```

#### 3. List Pages with Filters
```http
GET /api/pages?min_followers=10000&max_followers=100000&industry=Technology&page=1&page_size=10
```
Example:
```bash
curl "http://localhost:8000/api/pages?min_followers=10000&max_followers=50000"
```

#### 4. Get Page Posts
```http
GET /api/pages/{page_id}/posts?limit=15
```
Example:
```bash
curl "http://localhost:8000/api/pages/deepsolv/posts?limit=20"
```

#### 5. Get People Working at Company
```http
GET /api/pages/{page_id}/people?limit=20
```
Example:
```bash
curl "http://localhost:8000/api/pages/deepsolv/people"
```

#### 6. Get AI Summary (Bonus)
```http
GET /api/pages/{page_id}/ai-summary?regenerate=false
```
Example:
```bash
curl "http://localhost:8000/api/pages/deepsolv/ai-summary"
```

#### 7. Clear Cache
```http
DELETE /api/cache/clear?pattern=page:*
```

#### 8. Get Statistics
```http
GET /api/stats
```

## 🏗️ Project Structure

```
Linkedin Insights Microservice/
├── main.py                 # FastAPI application and routes
├── config.py              # Configuration management
├── database.py            # MongoDB connection and setup
├── models.py              # Pydantic data models
├── scraper.py             # LinkedIn scraping logic
├── cache.py               # Redis caching service
├── storage.py             # AWS S3 storage service
├── ai_service.py          # OpenAI integration
├── requirements.txt       # Python dependencies
├── Dockerfile            # Docker configuration
├── docker-compose.yml    # Multi-container setup
├── .env.example          # Environment variables template
├── .gitignore           # Git ignore rules
└── README.md            # This file
```

## 🗄️ Database Schema

### Pages Collection
```javascript
{
  page_id: String (unique),
  name: String,
  url: String,
  linkedin_internal_id: String,
  profile_picture: String,
  description: String,
  website: String,
  industry: String,
  follower_count: Number,
  employee_count: String,
  specialties: [String],
  location: String,
  created_at: DateTime,
  updated_at: DateTime,
  scraped_at: DateTime
}
```

### Posts Collection
```javascript
{
  post_id: String (unique),
  page_id: String (foreign key),
  content: String,
  image_url: String,
  likes: Number,
  comments_count: Number,
  shares: Number,
  created_at: DateTime,
  post_url: String
}
```

### People Collection
```javascript
{
  person_id: String (unique),
  page_id: String (foreign key),
  name: String,
  profile_url: String,
  position: String,
  profile_picture: String,
  location: String
}
```

## 🔍 Testing

### Manual Testing
Use the Postman collection provided in `postman_collection.json`

### Example Workflow
1. Scrape a page:
   ```bash
   curl -X POST "http://localhost:8000/api/pages/scrape/deepsolv"
   ```

2. Get page details:
   ```bash
   curl "http://localhost:8000/api/pages/deepsolv"
   ```

3. Search pages by followers:
   ```bash
   curl "http://localhost:8000/api/pages?min_followers=20000&max_followers=40000"
   ```

4. Get AI summary:
   ```bash
   curl "http://localhost:8000/api/pages/deepsolv/ai-summary"
   ```

## 📊 Performance Features

1. **Caching**: Redis-based caching reduces database load
2. **Indexing**: MongoDB indexes on frequently queried fields
3. **Async Operations**: Non-blocking I/O for better concurrency
4. **Pagination**: Efficient data retrieval for large datasets
5. **Connection Pooling**: Reusable database connections

## 🔒 Security Considerations

- Environment variables for sensitive data
- No hardcoded credentials
- Input validation with Pydantic
- Rate limiting recommended for production
- CORS middleware configured

## 🐛 Troubleshooting

### Common Issues

1. **Chrome Driver Error**:
   - The application auto-downloads ChromeDriver
   - Ensure Google Chrome is installed
   - Check Chrome version compatibility

2. **MongoDB Connection Failed**:
   - Verify MongoDB is running: `mongosh`
   - Check MONGO_URI in .env file

3. **Redis Connection Failed**:
   - Application works without Redis (caching disabled)
   - Verify Redis: `redis-cli ping`

4. **Scraping Fails**:
   - LinkedIn may block automated requests
   - Use delays between requests
   - Consider using LinkedIn API for production

## 📝 Development Notes

- Built with clean code principles
- Follows RESTful API design patterns
- Comprehensive error handling
- Detailed logging for debugging
- Type hints throughout codebase
- Modular architecture for maintainability

## 🚀 Deployment

### Deploy with Docker
```bash
docker build -t linkedin-insights .
docker run -p 8000:8000 --env-file .env linkedin-insights
```

### Deploy to Cloud (Railway, Render, etc.)
1. Push code to GitHub
2. Connect repository to deployment platform
3. Set environment variables
4. Deploy

Note: Some platforms may not support Selenium. Consider using LinkedIn API or external scraping services for production.

## 🤝 Contributing

This project was developed as part of a technical assignment. Feel free to fork and enhance!

## 📄 License

This project is for educational and evaluation purposes.

## 👤 Author

Developed by Shabbir as part of GenAI Developer Intern Assignment

## 🙏 Acknowledgments

- FastAPI for the excellent web framework
- Selenium for web scraping capabilities
- MongoDB for flexible data storage
- OpenAI for AI capabilities

---

**Note**: This application is designed for educational purposes. Always respect LinkedIn's Terms of Service and robots.txt when scraping data. For production use, consider using official LinkedIn APIs.
# LinkedIn-Insights-Microservice
