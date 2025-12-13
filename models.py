"""
Data models for LinkedIn Insights Microservice
Defines Pydantic models for request/response validation
"""
from pydantic import BaseModel, Field, HttpUrl
from typing import Optional, List
from datetime import datetime
from enum import Enum


class IndustryEnum(str, Enum):
    """Common LinkedIn industry categories"""
    TECHNOLOGY = "Technology"
    FINANCE = "Finance"
    HEALTHCARE = "Healthcare"
    EDUCATION = "Education"
    RETAIL = "Retail"
    MANUFACTURING = "Manufacturing"
    OTHER = "Other"


class PageBase(BaseModel):
    """Base model for LinkedIn page information"""
    page_id: str = Field(..., description="LinkedIn page identifier")
    name: str = Field(..., description="Company/page name")
    url: str = Field(..., description="Full LinkedIn page URL")
    linkedin_internal_id: Optional[str] = Field(None, description="LinkedIn's internal ID")
    profile_picture: Optional[str] = Field(None, description="URL to profile picture")
    description: Optional[str] = Field(None, description="Company description")
    website: Optional[str] = Field(None, description="Company website")
    industry: Optional[str] = Field(None, description="Industry category")
    follower_count: int = Field(0, description="Number of followers")
    employee_count: Optional[str] = Field(None, description="Company size/headcount")
    specialties: List[str] = Field(default_factory=list, description="Company specialties")
    location: Optional[str] = Field(None, description="Company headquarters location")
    founded_year: Optional[int] = Field(None, description="Year company was founded")


class PageInDB(PageBase):
    """Page model as stored in database"""
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    scraped_at: datetime = Field(default_factory=datetime.utcnow)


class PageResponse(PageBase):
    """Page response model for API"""
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    post_count: Optional[int] = 0
    employee_count_value: Optional[int] = 0


class Post(BaseModel):
    """LinkedIn post model"""
    post_id: str = Field(..., description="Unique post identifier")
    page_id: str = Field(..., description="Page that created the post")
    content: str = Field(..., description="Post content/text")
    image_url: Optional[str] = Field(None, description="Post image URL")
    likes: int = Field(0, description="Number of likes")
    comments_count: int = Field(0, description="Number of comments")
    shares: int = Field(0, description="Number of shares")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    post_url: Optional[str] = Field(None, description="Direct URL to the post")


class Comment(BaseModel):
    """Comment on a LinkedIn post"""
    comment_id: str = Field(..., description="Unique comment identifier")
    post_id: str = Field(..., description="Post this comment belongs to")
    author_name: str = Field(..., description="Comment author name")
    author_profile: Optional[str] = Field(None, description="Author profile URL")
    content: str = Field(..., description="Comment text")
    likes: int = Field(0, description="Number of likes on comment")
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Person(BaseModel):
    """Person working at a company"""
    person_id: str = Field(..., description="Unique person identifier")
    page_id: str = Field(..., description="Company page ID")
    name: str = Field(..., description="Person's name")
    profile_url: Optional[str] = Field(None, description="LinkedIn profile URL")
    position: Optional[str] = Field(None, description="Job title")
    profile_picture: Optional[str] = Field(None, description="Profile picture URL")
    location: Optional[str] = Field(None, description="Person's location")


class PageFilterParams(BaseModel):
    """Query parameters for filtering pages"""
    name: Optional[str] = Field(None, description="Search by page name (partial match)")
    industry: Optional[str] = Field(None, description="Filter by industry")
    min_followers: Optional[int] = Field(None, description="Minimum follower count")
    max_followers: Optional[int] = Field(None, description="Maximum follower count")
    page: int = Field(1, ge=1, description="Page number for pagination")
    page_size: int = Field(10, ge=1, le=100, description="Items per page")


class PaginatedResponse(BaseModel):
    """Generic paginated response"""
    total: int = Field(..., description="Total number of items")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Items per page")
    total_pages: int = Field(..., description="Total number of pages")
    data: List = Field(..., description="Page data")


class AISummary(BaseModel):
    """AI-generated page summary"""
    page_id: str
    summary: str
    follower_insights: str
    engagement_analysis: str
    page_type: str
    generated_at: datetime = Field(default_factory=datetime.utcnow)


class ScrapingStatus(BaseModel):
    """Status of scraping operation"""
    status: str = Field(..., description="Status: success, failed, in_progress")
    message: str = Field(..., description="Status message")
    page_id: Optional[str] = None
    data: Optional[dict] = None
