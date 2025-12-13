"""
AI service for generating page insights and summaries
Uses OpenAI GPT for intelligent analysis
"""
import logging
from typing import Optional, Dict
from openai import AsyncOpenAI
from config import settings
from models import AISummary
from datetime import datetime

logger = logging.getLogger(__name__)


class AIService:
    """
    AI-powered insights generation service
    """
    
    def __init__(self):
        self.client = None
        if settings.openai_api_key:
            self.client = AsyncOpenAI(api_key=settings.openai_api_key)
            logger.info("OpenAI client initialized")
        else:
            logger.warning("OpenAI API key not provided, AI features disabled")
    
    async def generate_page_summary(self, page_data: Dict, posts: list = None) -> Optional[AISummary]:
        """
        Generate AI-powered summary and insights for a LinkedIn page
        
        Args:
            page_data: Dictionary with page information
            posts: Optional list of recent posts
            
        Returns:
            AISummary object or None if generation fails
        """
        if not self.client:
            logger.warning("AI service not available")
            return None
        
        try:
            # Prepare context for GPT
            context = self._prepare_context(page_data, posts)
            
            # Generate summary
            response = await self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert business analyst specializing in LinkedIn company profiles. Provide concise, insightful analysis."
                    },
                    {
                        "role": "user",
                        "content": f"Analyze this LinkedIn company page and provide insights:\n\n{context}\n\nProvide:\n1. Overall summary (2-3 sentences)\n2. Follower insights\n3. Engagement analysis\n4. Page type/category"
                    }
                ],
                max_tokens=500,
                temperature=0.7
            )
            
            # Parse response
            summary_text = response.choices[0].message.content
            parsed_summary = self._parse_summary(summary_text, page_data['page_id'])
            
            logger.info(f"Generated AI summary for page: {page_data['page_id']}")
            return parsed_summary
            
        except Exception as e:
            logger.error(f"Error generating AI summary: {e}")
            return None
    
    def _prepare_context(self, page_data: Dict, posts: list = None) -> str:
        """
        Prepare context string for GPT
        
        Args:
            page_data: Page information
            posts: Recent posts
            
        Returns:
            Formatted context string
        """
        context_parts = [
            f"Company: {page_data.get('name', 'Unknown')}",
            f"Industry: {page_data.get('industry', 'Not specified')}",
            f"Followers: {page_data.get('follower_count', 0):,}",
            f"Employees: {page_data.get('employee_count', 'Not specified')}",
            f"Description: {page_data.get('description', 'No description available')[:500]}",
        ]
        
        if page_data.get('specialties'):
            specialties = ', '.join(page_data['specialties'][:5])
            context_parts.append(f"Specialties: {specialties}")
        
        if posts:
            context_parts.append(f"\nRecent Posts ({len(posts)}):")
            for i, post in enumerate(posts[:5], 1):
                engagement = post.get('likes', 0) + post.get('comments_count', 0)
                context_parts.append(f"{i}. {post.get('content', '')[:100]}... (Engagement: {engagement})")
        
        return "\n".join(context_parts)
    
    def _parse_summary(self, summary_text: str, page_id: str) -> AISummary:
        """
        Parse GPT response into structured summary
        
        Args:
            summary_text: Raw GPT response
            page_id: Page identifier
            
        Returns:
            AISummary object
        """
        # Split summary into sections
        lines = summary_text.split('\n')
        
        summary = ""
        follower_insights = ""
        engagement_analysis = ""
        page_type = ""
        
        current_section = None
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Detect section headers
            lower_line = line.lower()
            if 'summary' in lower_line or 'overall' in lower_line:
                current_section = 'summary'
                continue
            elif 'follower' in lower_line:
                current_section = 'followers'
                continue
            elif 'engagement' in lower_line:
                current_section = 'engagement'
                continue
            elif 'type' in lower_line or 'category' in lower_line:
                current_section = 'type'
                continue
            
            # Add content to appropriate section
            if current_section == 'summary':
                summary += line + " "
            elif current_section == 'followers':
                follower_insights += line + " "
            elif current_section == 'engagement':
                engagement_analysis += line + " "
            elif current_section == 'type':
                page_type += line + " "
        
        # If parsing failed, use full text as summary
        if not summary:
            summary = summary_text[:500]
            follower_insights = "Analysis not available"
            engagement_analysis = "Analysis not available"
            page_type = "Business"
        
        return AISummary(
            page_id=page_id,
            summary=summary.strip(),
            follower_insights=follower_insights.strip() or "No specific insights available",
            engagement_analysis=engagement_analysis.strip() or "No engagement data available",
            page_type=page_type.strip() or "Business",
            generated_at=datetime.utcnow()
        )
    
    async def generate_comparative_analysis(self, pages: list) -> Optional[str]:
        """
        Generate comparative analysis for multiple pages
        
        Args:
            pages: List of page dictionaries
            
        Returns:
            Comparative analysis text
        """
        if not self.client or len(pages) < 2:
            return None
        
        try:
            # Prepare comparison context
            comparison_context = "Compare these LinkedIn pages:\n\n"
            for page in pages:
                comparison_context += f"- {page.get('name')}: {page.get('follower_count', 0):,} followers, Industry: {page.get('industry', 'N/A')}\n"
            
            response = await self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {
                        "role": "system",
                        "content": "You are a business intelligence analyst comparing LinkedIn pages."
                    },
                    {
                        "role": "user",
                        "content": comparison_context + "\n\nProvide a brief comparative analysis."
                    }
                ],
                max_tokens=300,
                temperature=0.7
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            logger.error(f"Error generating comparative analysis: {e}")
            return None


# Global AI service instance
ai_service = AIService()
