"""
LinkedIn scraper service
Handles scraping of LinkedIn pages, posts, and related data
"""
import asyncio
import logging
import re
import time
from typing import Optional, List, Dict
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup
import random

logger = logging.getLogger(__name__)


class LinkedInScraper:
    """
    Scraper for LinkedIn company pages
    Uses Selenium for dynamic content loading
    """
    
    def __init__(self):
        self.driver = None
        self._setup_driver()
    
    def _setup_driver(self):
        """Initialize Chrome WebDriver with appropriate options"""
        try:
            chrome_options = Options()
            # Headless mode for server deployment
            chrome_options.add_argument('--headless')
            chrome_options.add_argument('--no-sandbox')
            chrome_options.add_argument('--disable-dev-shm-usage')
            chrome_options.add_argument('--disable-gpu')
            chrome_options.add_argument('--window-size=1920,1080')
            chrome_options.add_argument('--disable-blink-features=AutomationControlled')
            chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
            chrome_options.add_experimental_option('useAutomationExtension', False)
            
            # Random user agent to avoid detection
            user_agents = [
                'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36',
                'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36',
                'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36'
            ]
            chrome_options.add_argument(f'user-agent={random.choice(user_agents)}')
            
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            logger.info("Chrome WebDriver initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize WebDriver: {e}")
            raise
    
    def _random_delay(self, min_sec=1, max_sec=3):
        """Add random delay to mimic human behavior"""
        time.sleep(random.uniform(min_sec, max_sec))
    
    def _scroll_page(self, scroll_pause_time=2):
        """Scroll page to load dynamic content"""
        try:
            last_height = self.driver.execute_script("return document.body.scrollHeight")
            for _ in range(3):  # Scroll a few times
                self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                time.sleep(scroll_pause_time)
                new_height = self.driver.execute_script("return document.body.scrollHeight")
                if new_height == last_height:
                    break
                last_height = new_height
        except Exception as e:
            logger.warning(f"Error during scrolling: {e}")
    
    async def scrape_page(self, page_id: str) -> Optional[Dict]:
        """
        Scrape LinkedIn company page
        
        Args:
            page_id: LinkedIn page identifier (e.g., 'deepsolv')
            
        Returns:
            Dictionary with scraped page data or None if failed
        """
        url = f"https://www.linkedin.com/company/{page_id}/"
        
        try:
            logger.info(f"Starting to scrape page: {page_id}")
            self.driver.get(url)
            self._random_delay(2, 4)
            self._scroll_page()
            
            # Wait for main content to load
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            
            soup = BeautifulSoup(self.driver.page_source, 'html.parser')
            
            # Extract page data
            page_data = {
                'page_id': page_id,
                'url': url,
                'name': self._extract_name(soup),
                'linkedin_internal_id': self._extract_internal_id(),
                'profile_picture': self._extract_profile_picture(soup),
                'description': self._extract_description(soup),
                'website': self._extract_website(soup),
                'industry': self._extract_industry(soup),
                'follower_count': self._extract_follower_count(soup),
                'employee_count': self._extract_employee_count(soup),
                'specialties': self._extract_specialties(soup),
                'location': self._extract_location(soup),
                'scraped_at': datetime.utcnow()
            }
            
            logger.info(f"Successfully scraped page: {page_id}")
            return page_data
            
        except Exception as e:
            logger.error(f"Error scraping page {page_id}: {e}")
            return None
    
    def _extract_name(self, soup: BeautifulSoup) -> str:
        """Extract company name"""
        try:
            # Try multiple selectors
            name_elem = soup.find('h1', class_=re.compile('org-top-card-summary__title'))
            if name_elem:
                return name_elem.get_text(strip=True)
            
            # Alternative selector
            name_elem = soup.find('title')
            if name_elem:
                text = name_elem.get_text(strip=True)
                return text.split('|')[0].strip() if '|' in text else text
            
            return "Unknown"
        except Exception as e:
            logger.warning(f"Error extracting name: {e}")
            return "Unknown"
    
    def _extract_internal_id(self) -> Optional[str]:
        """Extract LinkedIn's internal ID from page source"""
        try:
            page_source = self.driver.page_source
            # Look for organization ID in page source
            match = re.search(r'"organizationId":"(\d+)"', page_source)
            if match:
                return match.group(1)
            return None
        except Exception as e:
            logger.warning(f"Error extracting internal ID: {e}")
            return None
    
    def _extract_profile_picture(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract company profile picture URL"""
        try:
            img = soup.find('img', class_=re.compile('org-top-card-primary-content__logo'))
            if img and img.get('src'):
                return img['src']
            return None
        except Exception as e:
            logger.warning(f"Error extracting profile picture: {e}")
            return None
    
    def _extract_description(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract company description"""
        try:
            desc_elem = soup.find('p', class_=re.compile('break-words'))
            if desc_elem:
                return desc_elem.get_text(strip=True)
            
            # Alternative selector
            desc_elem = soup.find('div', class_=re.compile('org-about-us-organization-description'))
            if desc_elem:
                return desc_elem.get_text(strip=True)
            
            return None
        except Exception as e:
            logger.warning(f"Error extracting description: {e}")
            return None
    
    def _extract_website(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract company website"""
        try:
            link = soup.find('a', class_=re.compile('org-about-us-organization__website'))
            if link and link.get('href'):
                return link['href']
            return None
        except Exception as e:
            logger.warning(f"Error extracting website: {e}")
            return None
    
    def _extract_industry(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract company industry"""
        try:
            # Look for industry in about section
            text = soup.get_text()
            # This is a simplified extraction - may need refinement
            if 'Industry' in text:
                # Extract text after "Industry" keyword
                industry_match = re.search(r'Industry[:\s]+([^\n]+)', text)
                if industry_match:
                    return industry_match.group(1).strip()
            return None
        except Exception as e:
            logger.warning(f"Error extracting industry: {e}")
            return None
    
    def _extract_follower_count(self, soup: BeautifulSoup) -> int:
        """Extract follower count"""
        try:
            follower_elem = soup.find('div', class_=re.compile('org-top-card-summary-info-list__info-item'))
            if follower_elem:
                text = follower_elem.get_text(strip=True)
                # Extract number from text like "50,234 followers"
                numbers = re.findall(r'[\d,]+', text)
                if numbers:
                    return int(numbers[0].replace(',', ''))
            return 0
        except Exception as e:
            logger.warning(f"Error extracting follower count: {e}")
            return 0
    
    def _extract_employee_count(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract employee count range"""
        try:
            # Look for employee count in page text
            text = soup.get_text()
            # Match patterns like "51-200 employees" or "1,001-5,000 employees"
            match = re.search(r'([\d,]+-[\d,]+|[\d,]+)\s+employees?', text, re.IGNORECASE)
            if match:
                return match.group(1)
            return None
        except Exception as e:
            logger.warning(f"Error extracting employee count: {e}")
            return None
    
    def _extract_specialties(self, soup: BeautifulSoup) -> List[str]:
        """Extract company specialties"""
        try:
            # Look for specialties section
            text = soup.get_text()
            if 'Specialties' in text:
                spec_match = re.search(r'Specialties[:\s]+([^\n]+)', text)
                if spec_match:
                    specialties_text = spec_match.group(1)
                    # Split by common delimiters
                    specialties = [s.strip() for s in re.split(r'[,;]', specialties_text)]
                    return [s for s in specialties if s]
            return []
        except Exception as e:
            logger.warning(f"Error extracting specialties: {e}")
            return []
    
    def _extract_location(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract company location"""
        try:
            location_elem = soup.find('div', class_=re.compile('org-top-card-summary-info-list__info-item'))
            if location_elem:
                # Location is typically in the same area as followers
                text = location_elem.get_text(strip=True)
                # Filter out follower text
                if 'followers' not in text.lower():
                    return text
            return None
        except Exception as e:
            logger.warning(f"Error extracting location: {e}")
            return None
    
    async def scrape_posts(self, page_id: str, max_posts: int = 20) -> List[Dict]:
        """
        Scrape recent posts from a LinkedIn page
        
        Args:
            page_id: LinkedIn page identifier
            max_posts: Maximum number of posts to scrape
            
        Returns:
            List of post dictionaries
        """
        url = f"https://www.linkedin.com/company/{page_id}/posts/"
        posts = []
        
        try:
            logger.info(f"Scraping posts for page: {page_id}")
            self.driver.get(url)
            self._random_delay(3, 5)
            self._scroll_page(scroll_pause_time=3)
            
            soup = BeautifulSoup(self.driver.page_source, 'html.parser')
            
            # Find post elements - these selectors may need adjustment
            post_elements = soup.find_all('div', class_=re.compile('feed-shared-update-v2'), limit=max_posts)
            
            for idx, post_elem in enumerate(post_elements):
                try:
                    post_data = {
                        'post_id': f"{page_id}_post_{idx}_{int(time.time())}",
                        'page_id': page_id,
                        'content': self._extract_post_content(post_elem),
                        'image_url': self._extract_post_image(post_elem),
                        'likes': self._extract_post_likes(post_elem),
                        'comments_count': self._extract_post_comments(post_elem),
                        'shares': self._extract_post_shares(post_elem),
                        'created_at': datetime.utcnow()
                    }
                    posts.append(post_data)
                except Exception as e:
                    logger.warning(f"Error extracting individual post: {e}")
                    continue
            
            logger.info(f"Scraped {len(posts)} posts for page: {page_id}")
            
        except Exception as e:
            logger.error(f"Error scraping posts for {page_id}: {e}")
        
        return posts
    
    def _extract_post_content(self, post_elem) -> str:
        """Extract post content text"""
        try:
            content_elem = post_elem.find('span', class_=re.compile('break-words'))
            if content_elem:
                return content_elem.get_text(strip=True)
            return ""
        except Exception:
            return ""
    
    def _extract_post_image(self, post_elem) -> Optional[str]:
        """Extract post image URL"""
        try:
            img = post_elem.find('img', class_=re.compile('feed-shared-image'))
            if img and img.get('src'):
                return img['src']
            return None
        except Exception:
            return None
    
    def _extract_post_likes(self, post_elem) -> int:
        """Extract post like count"""
        try:
            like_elem = post_elem.find('span', class_=re.compile('social-details-social-counts__reactions-count'))
            if like_elem:
                text = like_elem.get_text(strip=True)
                numbers = re.findall(r'[\d,]+', text)
                if numbers:
                    return int(numbers[0].replace(',', ''))
            return 0
        except Exception:
            return 0
    
    def _extract_post_comments(self, post_elem) -> int:
        """Extract post comment count"""
        try:
            comment_elem = post_elem.find('button', class_=re.compile('comment'))
            if comment_elem:
                text = comment_elem.get_text(strip=True)
                numbers = re.findall(r'[\d,]+', text)
                if numbers:
                    return int(numbers[0].replace(',', ''))
            return 0
        except Exception:
            return 0
    
    def _extract_post_shares(self, post_elem) -> int:
        """Extract post share count"""
        try:
            # Shares are often combined with comments
            # This is a simplified extraction
            return 0
        except Exception:
            return 0
    
    async def scrape_people(self, page_id: str, max_people: int = 20) -> List[Dict]:
        """
        Scrape people working at a company
        
        Args:
            page_id: LinkedIn page identifier
            max_people: Maximum number of people to scrape
            
        Returns:
            List of person dictionaries
        """
        url = f"https://www.linkedin.com/company/{page_id}/people/"
        people = []
        
        try:
            logger.info(f"Scraping people for page: {page_id}")
            self.driver.get(url)
            self._random_delay(3, 5)
            self._scroll_page()
            
            soup = BeautifulSoup(self.driver.page_source, 'html.parser')
            
            # Find people elements
            person_elements = soup.find_all('li', class_=re.compile('org-people-profile-card'), limit=max_people)
            
            for idx, person_elem in enumerate(person_elements):
                try:
                    person_data = {
                        'person_id': f"{page_id}_person_{idx}_{int(time.time())}",
                        'page_id': page_id,
                        'name': self._extract_person_name(person_elem),
                        'profile_url': self._extract_person_profile_url(person_elem),
                        'position': self._extract_person_position(person_elem),
                        'profile_picture': self._extract_person_picture(person_elem),
                        'location': None  # Not always available
                    }
                    people.append(person_data)
                except Exception as e:
                    logger.warning(f"Error extracting individual person: {e}")
                    continue
            
            logger.info(f"Scraped {len(people)} people for page: {page_id}")
            
        except Exception as e:
            logger.error(f"Error scraping people for {page_id}: {e}")
        
        return people
    
    def _extract_person_name(self, person_elem) -> str:
        """Extract person name"""
        try:
            name_elem = person_elem.find('div', class_=re.compile('org-people-profile-card__profile-title'))
            if name_elem:
                return name_elem.get_text(strip=True)
            return "Unknown"
        except Exception:
            return "Unknown"
    
    def _extract_person_profile_url(self, person_elem) -> Optional[str]:
        """Extract person profile URL"""
        try:
            link = person_elem.find('a', href=re.compile('/in/'))
            if link and link.get('href'):
                return f"https://www.linkedin.com{link['href']}"
            return None
        except Exception:
            return None
    
    def _extract_person_position(self, person_elem) -> Optional[str]:
        """Extract person job title"""
        try:
            position_elem = person_elem.find('div', class_=re.compile('org-people-profile-card__profile-info'))
            if position_elem:
                return position_elem.get_text(strip=True)
            return None
        except Exception:
            return None
    
    def _extract_person_picture(self, person_elem) -> Optional[str]:
        """Extract person profile picture"""
        try:
            img = person_elem.find('img')
            if img and img.get('src'):
                return img['src']
            return None
        except Exception:
            return None
    
    def close(self):
        """Close the WebDriver"""
        if self.driver:
            self.driver.quit()
            logger.info("WebDriver closed")
    
    def __del__(self):
        """Cleanup when object is destroyed"""
        self.close()
