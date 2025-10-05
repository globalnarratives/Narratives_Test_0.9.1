"""
RSS Feed fetcher for pulling articles from RSS sources with robust error handling
"""

import feedparser
import requests
import logging
from datetime import datetime
from typing import List, Optional, Dict, Any
from dateutil import parser as date_parser
import time

from .base_source import BaseSource, Article

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class RSSError(Exception):
    """Custom exception for RSS-related errors"""
    pass

class RSSFetcher(BaseSource):
    """Fetches articles from RSS feeds with comprehensive error handling"""
    
    def __init__(self, name: str, config: Dict[str, Any]):
        super().__init__(name, config)
        self.feed_url = config['feed_url']
        self.user_agent = config.get('user_agent', 'Global Narratives RSS Reader 1.0')
        self.timeout = config.get('timeout', 30)
        self.max_retries = config.get('max_retries', 3)
    
    def fetch_articles(self, limit: Optional[int] = None) -> List[Article]:
        """Fetch articles from the RSS feed with error handling and retries"""
        logger.info(f"Fetching RSS from {self.name}: {self.feed_url}")
        
        for attempt in range(self.max_retries):
            try:
                logger.info(f"Attempt {attempt + 1}/{self.max_retries} for RSS feed {self.name}")
                
                # First check if the feed URL is accessible
                response = requests.head(self.feed_url, timeout=10, allow_redirects=True)
                if response.status_code >= 400:
                    logger.warning(f"RSS feed returned HTTP {response.status_code}")
                    if attempt < self.max_retries - 1:
                        time.sleep(2 ** attempt)
                        continue
                
                # Configure feedparser with error handling
                feed = feedparser.parse(
                    self.feed_url,
                    agent=self.user_agent,
                )
                
                # Check for feedparser errors
                if hasattr(feed, 'status') and feed.status >= 400:
                    logger.warning(f"Feed returned status {feed.status}")
                    if attempt < self.max_retries - 1:
                        time.sleep(2 ** attempt)
                        continue
                    else:
                        raise RSSError(f"Feed returned HTTP {feed.status}")
                
                # Check for parsing errors
                if feed.bozo:
                    logger.warning(f"Feed parsing issues in {self.name}: {feed.bozo_exception}")
                    # Don't fail completely for bozo feeds, but log the issue
                
                # Validate feed structure
                if not hasattr(feed, 'entries'):
                    logger.error(f"Feed {self.name} has no entries attribute")
                    if attempt < self.max_retries - 1:
                        time.sleep(2 ** attempt)
                        continue
                    else:
                        raise RSSError("Feed has invalid structure")
                
                if not feed.entries:
                    logger.warning(f"No entries found in feed {self.name}")
                    return []
                
                # Log feed metadata for debugging
                if hasattr(feed, 'feed'):
                    feed_title = getattr(feed.feed, 'title', 'Unknown')
                    logger.info(f"Processing feed: {feed_title} ({len(feed.entries)} entries)")
                
                articles = []
                entries_to_process = feed.entries[:limit] if limit else feed.entries
                
                successful_parses = 0
                failed_parses = 0
                
                for entry in entries_to_process:
                    try:
                        article = self._parse_entry(entry)
                        if article:
                            articles.append(article)
                            successful_parses += 1
                        else:
                            failed_parses += 1
                    except Exception as e:
                        logger.warning(f"Error parsing entry from {self.name}: {e}")
                        failed_parses += 1
                        continue
                
                logger.info(f"RSS {self.name}: {successful_parses} articles parsed successfully, {failed_parses} failed")
                self.last_fetch_time = datetime.now()
                return articles
                
            except requests.exceptions.Timeout:
                logger.warning(f"Timeout fetching RSS feed {self.name} on attempt {attempt + 1}")
                if attempt < self.max_retries - 1:
                    time.sleep(2 ** attempt)
                else:
                    raise RSSError(f"Timeout after {self.max_retries} attempts")
            
            except requests.exceptions.ConnectionError:
                logger.warning(f"Connection error for RSS feed {self.name} on attempt {attempt + 1}")
                if attempt < self.max_retries - 1:
                    time.sleep(2 ** attempt)
                else:
                    raise RSSError(f"Connection failed after {self.max_retries} attempts")
            
            except Exception as e:
                logger.warning(f"Unexpected error fetching RSS feed {self.name} on attempt {attempt + 1}: {e}")
                if attempt < self.max_retries - 1:
                    time.sleep(2 ** attempt)
                else:
                    raise RSSError(f"Failed after {self.max_retries} attempts: {e}")
        
        return []
    
    def _parse_entry(self, entry) -> Optional[Article]:
        """Parse a single RSS entry into an Article object with validation"""
        try:
            # Extract and validate title
            title = getattr(entry, 'title', '').strip()
            if not title or len(title) < 5:
                logger.debug(f"Skipping entry with invalid title: '{title}'")
                return None
            
            # Extract and validate URL
            url = getattr(entry, 'link', '').strip()
            if not url:
                logger.debug(f"Skipping entry with no URL: '{title}'")
                return None
            
            # Validate URL format
            if not (url.startswith('http://') or url.startswith('https://')):
                logger.debug(f"Skipping entry with invalid URL: '{url}'")
                return None
            
            # Extract and parse publication date
            published_date = self._parse_date_safe(entry)
            
            # Extract summary/description with fallbacks
            summary = self._extract_summary(entry)
            
            # Extract author with fallbacks
            author = self._extract_author(entry)
            
            # Extract tags with validation
            tags = self._extract_tags(entry)
            
            # Create unique source ID with fallback
            source_id = getattr(entry, 'id', url)
            
            return Article(
                title=title,
                url=url,
                published_date=published_date,
                source_name=self.name,
                summary=summary,
                author=author,
                tags=tags,
                source_id=source_id
            )
            
        except Exception as e:
            logger.warning(f"Error parsing RSS entry: {e}")
            return None
    
    def _parse_date_safe(self, entry) -> datetime:
        """Parse publication date from RSS entry with multiple fallbacks"""
        # Try different date fields that might be present
        date_fields = ['published_parsed', 'updated_parsed', 'published', 'updated', 'date']
        
        for field in date_fields:
            if hasattr(entry, field):
                date_value = getattr(entry, field)
                
                # Handle time.struct_time (from feedparser)
                if hasattr(date_value, 'tm_year'):
                    try:
                        return datetime(*date_value[:6])
                    except (ValueError, TypeError) as e:
                        logger.debug(f"Could not parse struct_time date: {e}")
                        continue
                
                # Handle string dates
                if isinstance(date_value, str) and date_value.strip():
                    try:
                        return date_parser.parse(date_value)
                    except (ValueError, TypeError) as e:
                        logger.debug(f"Could not parse string date '{date_value}': {e}")
                        continue
        
        # Fallback to current time if no valid date found
        logger.debug("No valid date found, using current time")
        return datetime.now()
    
    def _extract_summary(self, entry) -> Optional[str]:
        """Extract summary/description from RSS entry with fallbacks"""
        summary_fields = ['summary', 'description', 'content']
        
        for field in summary_fields:
            if hasattr(entry, field):
                summary = getattr(entry, field, '').strip()
                if summary and len(summary) > 10:
                    # Clean up HTML if present
                    if '<' in summary and '>' in summary:
                        # Basic HTML stripping - could be enhanced with BeautifulSoup if needed
                        import re
                        summary = re.sub(r'<[^>]+>', '', summary)
                    return summary[:500]  # Limit summary length
        
        return None
    
    def _extract_author(self, entry) -> Optional[str]:
        """Extract author from RSS entry with fallbacks"""
        author_fields = ['author', 'dc_creator', 'creator']
        
        for field in author_fields:
            if hasattr(entry, field):
                author = getattr(entry, field, '').strip()
                if author and len(author) > 0:
                    return author[:100]  # Limit author length
        
        return None
    
    def _extract_tags(self, entry) -> List[str]:
        """Extract tags from RSS entry with validation"""
        tags = []
        
        if hasattr(entry, 'tags') and entry.tags:
            for tag in entry.tags:
                if hasattr(tag, 'term') and tag.term:
                    tag_text = tag.term.strip()
                    if tag_text and len(tag_text) > 0:
                        tags.append(tag_text)
        
        # Also check for category field
        if hasattr(entry, 'category') and entry.category:
            category = entry.category.strip()
            if category and category not in tags:
                tags.append(category)
        
        # Limit number and length of tags
        return [tag[:50] for tag in tags[:10]]
    
    def is_healthy(self) -> bool:
        """Check if the RSS feed is accessible with detailed diagnostics"""
        try:
            logger.info(f"Health checking RSS feed: {self.feed_url}")
            
            # First try HEAD request for quick check
            response = requests.head(
                self.feed_url, 
                timeout=10, 
                allow_redirects=True,
                headers={'User-Agent': self.user_agent}
            )
            
            if response.status_code == 200:
                logger.info(f"RSS feed {self.name} health check: OK")
                return True
            elif response.status_code in [301, 302, 303, 307, 308]:
                logger.info(f"RSS feed {self.name} redirected to: {response.headers.get('Location')}")
                return True
            else:
                logger.warning(f"RSS feed {self.name} health check failed: HTTP {response.status_code}")
                return False
                
        except requests.exceptions.Timeout:
            logger.warning(f"RSS feed {self.name} health check: Timeout")
            return False
        except requests.exceptions.ConnectionError:
            logger.warning(f"RSS feed {self.name} health check: Connection error")
            return False
        except Exception as e:
            logger.error(f"RSS feed {self.name} health check error: {e}")
            return False

# Predefined RSS sources with enhanced configuration
PREDEFINED_RSS_SOURCES = {
    'channel_newsasia': {
        'name': 'Channel NewsAsia',
        'feed_url': 'https://www.channelnewsasia.com/api/v1/rss-outbound-feed?_format=xml',
        'user_agent': 'Global Narratives RSS Reader 1.0',
        'timeout': 30,
        'max_retries': 3
    },
    'scmp_world': {
        'name': 'South China Morning Post - World',
        'feed_url': 'https://www.scmp.com/rss/4/feed',
        'user_agent': 'Global Narratives RSS Reader 1.0',
        'timeout': 30,
        'max_retries': 3
    },
    'bbc_world': {
        'name': 'BBC World News',
        'feed_url': 'http://feeds.bbci.co.uk/news/world/rss.xml',
        'user_agent': 'Global Narratives RSS Reader 1.0',
        'timeout': 30,
        'max_retries': 3
    },
    'bbc_general': {
        'name': 'BBC News',
        'feed_url': 'http://feeds.bbci.co.uk/news/rss.xml',
        'user_agent': 'Global Narratives RSS Reader 1.0',
        'timeout': 30,
        'max_retries': 3
    },
    'cnn_world': {
        'name': 'CNN World',
        'feed_url': 'http://rss.cnn.com/rss/edition.rss',
        'user_agent': 'Global Narratives RSS Reader 1.0',
        'timeout': 30,
        'max_retries': 3
    },
    'npr_news': {
        'name': 'NPR News',
        'feed_url': 'https://feeds.npr.org/1001/rss.xml',
        'user_agent': 'Global Narratives RSS Reader 1.0',
        'timeout': 30,
        'max_retries': 3
    }
}

def create_rss_fetcher(source_key: str) -> Optional[RSSFetcher]:
    """Create an RSS fetcher for a predefined source with error handling"""
    if source_key not in PREDEFINED_RSS_SOURCES:
        logger.error(f"Unknown RSS source: {source_key}")
        logger.info(f"Available sources: {list(PREDEFINED_RSS_SOURCES.keys())}")
        return None
    
    try:
        config = PREDEFINED_RSS_SOURCES[source_key]
        return RSSFetcher(config['name'], config)
    except Exception as e:
        logger.error(f"Failed to create RSS fetcher for {source_key}: {e}")
        return None