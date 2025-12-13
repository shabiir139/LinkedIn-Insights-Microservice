"""
Main FastAPI application for LinkedIn Insights Microservice
Provides RESTful API endpoints for LinkedIn page analytics
"""
import logging
from contextlib import asynccontextmanager
from typing import Optional, List
from datetime import datetime

from fastapi import FastAPI, HTTPException, Query, Depends, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from motor.motor_asyncio import AsyncIOMotorDatabase

from config import settings
from database import Database, get_database
from models import (
    PageResponse, PaginatedResponse, PageFilterParams,
    Post, Person, ScrapingStatus, AISummary
)
from cache import cache_service
from scraper import LinkedInScraper
from storage import storage_service
from ai_service import ai_service

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager
    Handles startup and shutdown events
    """
    # Startup
    logger.info("Starting LinkedIn Insights Microservice...")
    await Database.connect_db()
    await cache_service.connect()
    logger.info("Application started successfully")
    
    yield
    
    # Shutdown
    logger.info("Shutting down application...")
    await Database.close_db()
    await cache_service.close()
    logger.info("Application shutdown complete")


# Initialize FastAPI app
app = FastAPI(
    title="LinkedIn Insights Microservice",
    description="API for scraping and analyzing LinkedIn company pages",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", tags=["Health"])
async def root():
    """Root endpoint - health check"""
    return {
        "service": "LinkedIn Insights Microservice",
        "status": "running",
        "version": "1.0.0",
        "timestamp": datetime.utcnow().isoformat()
    }


@app.get("/health", tags=["Health"])
async def health_check(db: AsyncIOMotorDatabase = Depends(get_database)):
    """
    Comprehensive health check endpoint
    """
    health_status = {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "services": {
            "database": "unknown",
            "cache": "unknown",
            "storage": "unknown",
            "ai": "unknown"
        }
    }
    
    # Check database
    try:
        await db.command('ping')
        health_status["services"]["database"] = "healthy"
    except Exception as e:
        health_status["services"]["database"] = f"unhealthy: {str(e)}"
        health_status["status"] = "degraded"
    
    # Check cache
    try:
        if cache_service.redis_client:
            await cache_service.redis_client.ping()
            health_status["services"]["cache"] = "healthy"
        else:
            health_status["services"]["cache"] = "disabled"
    except Exception as e:
        health_status["services"]["cache"] = f"unhealthy: {str(e)}"
    
    # Check storage
    health_status["services"]["storage"] = "healthy" if storage_service.s3_client else "disabled"
    
    # Check AI service
    health_status["services"]["ai"] = "healthy" if ai_service.client else "disabled"
    
    return health_status


@app.post("/api/pages/scrape/{page_id}", response_model=ScrapingStatus, tags=["Scraping"])
async def scrape_page(
    page_id: str,
    background_tasks: BackgroundTasks,
    scrape_posts: bool = Query(True, description="Also scrape posts"),
    scrape_people: bool = Query(True, description="Also scrape people"),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """
    Scrape a LinkedIn page and store data in database
    
    Args:
        page_id: LinkedIn page identifier (e.g., 'deepsolv')
        scrape_posts: Whether to scrape posts (default: True)
        scrape_people: Whether to scrape people (default: True)
    
    Returns:
        Scraping status and basic page info
    """
    logger.info(f"Scraping request for page: {page_id}")
    
    scraper = None
    try:
        # Initialize scraper
        scraper = LinkedInScraper()
        
        # Scrape page data
        page_data = await scraper.scrape_page(page_id)
        
        if not page_data:
            raise HTTPException(status_code=404, detail=f"Could not scrape page: {page_id}")
        
        # Upload profile picture to cloud storage if available
        if page_data.get('profile_picture'):
            stored_url = await storage_service.upload_from_url(
                page_data['profile_picture'],
                f"profiles/{page_id}/profile_picture.jpg"
            )
            page_data['profile_picture'] = stored_url
        
        # Store page data
        page_data['updated_at'] = datetime.utcnow()
        page_data['scraped_at'] = datetime.utcnow()
        
        await db.pages.update_one(
            {'page_id': page_id},
            {'$set': page_data},
            upsert=True
        )
        
        # Scrape posts if requested
        posts_count = 0
        if scrape_posts:
            posts = await scraper.scrape_posts(page_id, max_posts=20)
            if posts:
                for post in posts:
                    await db.posts.update_one(
                        {'post_id': post['post_id']},
                        {'$set': post},
                        upsert=True
                    )
                posts_count = len(posts)
        
        # Scrape people if requested
        people_count = 0
        if scrape_people:
            people = await scraper.scrape_people(page_id, max_people=20)
            if people:
                for person in people:
                    await db.people.update_one(
                        {'person_id': person['person_id']},
                        {'$set': person},
                        upsert=True
                    )
                people_count = len(people)
        
        # Clear cache for this page
        await cache_service.delete(f"page:{page_id}")
        await cache_service.delete(f"posts:{page_id}")
        await cache_service.delete(f"people:{page_id}")
        
        logger.info(f"Successfully scraped page: {page_id}")
        
        return ScrapingStatus(
            status="success",
            message=f"Successfully scraped page {page_id}. Posts: {posts_count}, People: {people_count}",
            page_id=page_id,
            data={
                "name": page_data.get('name'),
                "follower_count": page_data.get('follower_count'),
                "posts_scraped": posts_count,
                "people_scraped": people_count
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error scraping page {page_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Scraping failed: {str(e)}")
    finally:
        if scraper:
            scraper.close()


@app.get("/api/pages/{page_id}", response_model=PageResponse, tags=["Pages"])
async def get_page(
    page_id: str,
    auto_scrape: bool = Query(False, description="Auto-scrape if not in database"),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """
    Get LinkedIn page details
    
    Args:
        page_id: LinkedIn page identifier
        auto_scrape: If True and page not in DB, scrape it automatically
    
    Returns:
        Page details
    """
    # Check cache first
    cache_key = f"page:{page_id}"
    cached_data = await cache_service.get(cache_key)
    if cached_data:
        logger.info(f"Returning cached data for page: {page_id}")
        return PageResponse(**cached_data)
    
    # Query database
    page_data = await db.pages.find_one({'page_id': page_id})
    
    # If not found and auto_scrape is True, scrape it
    if not page_data and auto_scrape:
        logger.info(f"Page {page_id} not in database, auto-scraping...")
        scraper = None
        try:
            scraper = LinkedInScraper()
            page_data = await scraper.scrape_page(page_id)
            if page_data:
                await db.pages.insert_one(page_data)
        except Exception as e:
            logger.error(f"Auto-scrape failed for {page_id}: {e}")
        finally:
            if scraper:
                scraper.close()
    
    if not page_data:
        raise HTTPException(status_code=404, detail=f"Page not found: {page_id}")
    
    # Get post count
    post_count = await db.posts.count_documents({'page_id': page_id})
    
    # Prepare response
    page_data['_id'] = str(page_data.get('_id'))
    page_data['post_count'] = post_count
    
    response = PageResponse(**page_data)
    
    # Cache the response
    await cache_service.set(cache_key, response.dict())
    
    return response


@app.get("/api/pages", response_model=PaginatedResponse, tags=["Pages"])
async def list_pages(
    name: Optional[str] = Query(None, description="Search by name (partial match)"),
    industry: Optional[str] = Query(None, description="Filter by industry"),
    min_followers: Optional[int] = Query(None, description="Minimum follower count"),
    max_followers: Optional[int] = Query(None, description="Maximum follower count"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(10, ge=1, le=100, description="Items per page"),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """
    List LinkedIn pages with filtering and pagination
    
    Args:
        name: Search by page name (case-insensitive partial match)
        industry: Filter by industry
        min_followers: Minimum follower count
        max_followers: Maximum follower count
        page: Page number (starts at 1)
        page_size: Number of items per page
    
    Returns:
        Paginated list of pages
    """
    # Build query filter
    query_filter = {}
    
    if name:
        query_filter['name'] = {'$regex': name, '$options': 'i'}
    
    if industry:
        query_filter['industry'] = {'$regex': industry, '$options': 'i'}
    
    if min_followers is not None or max_followers is not None:
        follower_filter = {}
        if min_followers is not None:
            follower_filter['$gte'] = min_followers
        if max_followers is not None:
            follower_filter['$lte'] = max_followers
        query_filter['follower_count'] = follower_filter
    
    # Get total count
    total = await db.pages.count_documents(query_filter)
    
    # Calculate pagination
    skip = (page - 1) * page_size
    total_pages = (total + page_size - 1) // page_size if total > 0 else 0
    
    # Query pages
    cursor = db.pages.find(query_filter).sort('follower_count', -1).skip(skip).limit(page_size)
    pages = await cursor.to_list(length=page_size)
    
    # Convert ObjectId to string
    for page_doc in pages:
        page_doc['_id'] = str(page_doc['_id'])
    
    return PaginatedResponse(
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
        data=pages
    )


@app.get("/api/pages/{page_id}/posts", response_model=List[Post], tags=["Posts"])
async def get_page_posts(
    page_id: str,
    limit: int = Query(15, ge=1, le=50, description="Maximum number of posts"),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """
    Get recent posts from a LinkedIn page
    
    Args:
        page_id: LinkedIn page identifier
        limit: Maximum number of posts to return
    
    Returns:
        List of posts
    """
    # Check cache
    cache_key = f"posts:{page_id}:{limit}"
    cached_posts = await cache_service.get(cache_key)
    if cached_posts:
        logger.info(f"Returning cached posts for page: {page_id}")
        return [Post(**p) for p in cached_posts]
    
    # Query database
    cursor = db.posts.find({'page_id': page_id}).sort('created_at', -1).limit(limit)
    posts = await cursor.to_list(length=limit)
    
    if not posts:
        # Check if page exists
        page = await db.pages.find_one({'page_id': page_id})
        if not page:
            raise HTTPException(status_code=404, detail=f"Page not found: {page_id}")
        return []
    
    # Convert to Post models
    post_models = [Post(**{k: v for k, v in post.items() if k != '_id'}) for post in posts]
    
    # Cache the results
    await cache_service.set(cache_key, [p.dict() for p in post_models])
    
    return post_models


@app.get("/api/pages/{page_id}/people", response_model=List[Person], tags=["People"])
async def get_page_people(
    page_id: str,
    limit: int = Query(20, ge=1, le=100, description="Maximum number of people"),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """
    Get people working at a company
    
    Args:
        page_id: LinkedIn page identifier
        limit: Maximum number of people to return
    
    Returns:
        List of people
    """
    # Check cache
    cache_key = f"people:{page_id}:{limit}"
    cached_people = await cache_service.get(cache_key)
    if cached_people:
        logger.info(f"Returning cached people for page: {page_id}")
        return [Person(**p) for p in cached_people]
    
    # Query database
    cursor = db.people.find({'page_id': page_id}).limit(limit)
    people = await cursor.to_list(length=limit)
    
    if not people:
        # Check if page exists
        page = await db.pages.find_one({'page_id': page_id})
        if not page:
            raise HTTPException(status_code=404, detail=f"Page not found: {page_id}")
        return []
    
    # Convert to Person models
    person_models = [Person(**{k: v for k, v in person.items() if k != '_id'}) for person in people]
    
    # Cache the results
    await cache_service.set(cache_key, [p.dict() for p in person_models])
    
    return person_models


@app.get("/api/pages/{page_id}/ai-summary", response_model=AISummary, tags=["AI Insights"])
async def get_ai_summary(
    page_id: str,
    regenerate: bool = Query(False, description="Force regenerate summary"),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """
    Get AI-generated summary and insights for a page
    
    Args:
        page_id: LinkedIn page identifier
        regenerate: Force regenerate summary even if cached
    
    Returns:
        AI-generated summary
    """
    # Check cache unless regenerate is requested
    if not regenerate:
        cache_key = f"ai_summary:{page_id}"
        cached_summary = await cache_service.get(cache_key)
        if cached_summary:
            logger.info(f"Returning cached AI summary for page: {page_id}")
            return AISummary(**cached_summary)
    
    # Get page data
    page_data = await db.pages.find_one({'page_id': page_id})
    if not page_data:
        raise HTTPException(status_code=404, detail=f"Page not found: {page_id}")
    
    # Get recent posts
    cursor = db.posts.find({'page_id': page_id}).sort('created_at', -1).limit(10)
    posts = await cursor.to_list(length=10)
    
    # Generate summary
    summary = await ai_service.generate_page_summary(page_data, posts)
    
    if not summary:
        raise HTTPException(status_code=503, detail="AI service unavailable or failed to generate summary")
    
    # Store summary in database
    summary_dict = summary.dict()
    await db.ai_summaries.update_one(
        {'page_id': page_id},
        {'$set': summary_dict},
        upsert=True
    )
    
    # Cache the summary
    cache_key = f"ai_summary:{page_id}"
    await cache_service.set(cache_key, summary_dict, ttl=600)  # Cache for 10 minutes
    
    return summary


@app.delete("/api/cache/clear", tags=["Cache"])
async def clear_cache(
    pattern: Optional[str] = Query(None, description="Pattern to clear (e.g., 'page:*')")
):
    """
    Clear cache entries
    
    Args:
        pattern: Cache key pattern to clear (default: clear all)
    
    Returns:
        Status message
    """
    try:
        if pattern:
            await cache_service.clear_pattern(pattern)
            return {"status": "success", "message": f"Cleared cache pattern: {pattern}"}
        else:
            await cache_service.clear_pattern("*")
            return {"status": "success", "message": "Cleared all cache"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to clear cache: {str(e)}")


@app.get("/api/stats", tags=["Statistics"])
async def get_statistics(db: AsyncIOMotorDatabase = Depends(get_database)):
    """
    Get database statistics
    
    Returns:
        Statistics about stored data
    """
    try:
        stats = {
            "total_pages": await db.pages.count_documents({}),
            "total_posts": await db.posts.count_documents({}),
            "total_people": await db.people.count_documents({}),
            "total_ai_summaries": await db.ai_summaries.count_documents({}),
            "timestamp": datetime.utcnow().isoformat()
        }
        
        # Get top pages by followers
        cursor = db.pages.find({}).sort('follower_count', -1).limit(5)
        top_pages = await cursor.to_list(length=5)
        stats["top_pages"] = [
            {"page_id": p['page_id'], "name": p.get('name'), "followers": p.get('follower_count', 0)}
            for p in top_pages
        ]
        
        return stats
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get statistics: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.app_host,
        port=settings.app_port,
        reload=settings.debug
    )
