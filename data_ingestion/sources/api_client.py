"""
API client for fetching articles from various news APIs with robust error handling
"""

import requests
import time
import logging
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any, Tuple
from dateutil import parser as date_parser

from .base_source import BaseSource, Article

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class APIError(Exception):
    """Custom exception for API-related errors"""
    pass

class RateLimitError(APIError):
    """Exception for rate limiting issues"""
    pass

class AuthenticationError(APIError):
    """Exception for authentication failures"""
    pass

class NewsAPIClient(BaseSource):
    """Client for NewsAPI.org with comprehensive error handling"""
    
    def __init__(self, name: str, config: Dict[str, Any]):
        super().__init__(name, config)
        self.api_key = config['api_key']
        self.base_url = 'https://newsapi.org/v2'
        self.requests_per_day = config.get('requests_per_day', 1000)
        self.delay_between_requests = config.get('delay_seconds', 1)
        self.max_retries = config.get('max_retries', 3)
    
    def fetch_articles(self, limit: Optional[int] = None) -> List[Article]:
        """Fetch articles from NewsAPI with error handling and retries"""
        logger.info(f"Fetching from NewsAPI: {self.name}")
        
        endpoint = f"{self.base_url}/everything"
        
        params = {
            'apiKey': self.api_key,
            'q': self.config.get('query', 'international OR politics OR economy'),
            'language': self.config.get('language', 'en'),
            'sortBy': 'publishedAt',
            'pageSize': min(limit or 100, 100),
            'from': (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
        }
        
        if 'domains' in self.config:
            params['domains'] = self.config['domains']
        
        # Retry logic with exponential backoff
        for attempt in range(self.max_retries):
            try:
                logger.info(f"Attempt {attempt + 1}/{self.max_retries} for NewsAPI")
                
                response = requests.get(
                    endpoint, 
                    params=params, 
                    timeout=30,
                    headers={'User-Agent': 'Global Narratives Data Ingestion 1.0'}
                )
                
                # Check for rate limiting
                if response.status_code == 429:
                    wait_time = int(response.headers.get('Retry-After', 60))
                    logger.warning(f"Rate limited by NewsAPI. Waiting {wait_time} seconds...")
                    if attempt < self.max_retries - 1:
                        time.sleep(wait_time)
                        continue
                    else:
                        raise RateLimitError(f"Rate limited after {self.max_retries} attempts")
                
                # Check for authentication errors
                if response.status_code == 401:
                    raise AuthenticationError("Invalid API key for NewsAPI")
                
                # Check for other HTTP errors
                response.raise_for_status()
                
                data = response.json()
                
                # Check API-specific error responses
                if data.get('status') != 'ok':
                    error_msg = data.get('message', 'Unknown API error')
                    error_code = data.get('code', 'unknown')
                    
                    if error_code == 'rateLimited':
                        raise RateLimitError(f"NewsAPI rate limit: {error_msg}")
                    elif error_code in ['apiKeyInvalid', 'apiKeyMissing']:
                        raise AuthenticationError(f"NewsAPI auth error: {error_msg}")
                    else:
                        raise APIError(f"NewsAPI error: {error_msg}")
                
                # Parse articles
                articles = []
                raw_articles = data.get('articles', [])
                
                if not raw_articles:
                    logger.warning(f"No articles returned from NewsAPI for query: {params['q']}")
                    return []
                
                successful_parses = 0
                failed_parses = 0
                
                for item in raw_articles:
                    try:
                        article = self._parse_article(item)
                        if article:
                            articles.append(article)
                            successful_parses += 1
                        else:
                            failed_parses += 1
                    except Exception as e:
                        logger.warning(f"Failed to parse NewsAPI article: {e}")
                        failed_parses += 1
                
                logger.info(f"NewsAPI: {successful_parses} articles parsed successfully, {failed_parses} failed")
                self.last_fetch_time = datetime.now()
                return articles
                
            except (requests.exceptions.RequestException, requests.exceptions.Timeout) as e:
                logger.warning(f"Network error on attempt {attempt + 1}: {e}")
                if attempt < self.max_retries - 1:
                    wait_time = 2 ** attempt  # Exponential backoff
                    logger.info(f"Retrying in {wait_time} seconds...")
                    time.sleep(wait_time)
                else:
                    logger.error(f"Failed to fetch from NewsAPI after {self.max_retries} attempts")
                    raise APIError(f"Network error after {self.max_retries} attempts: {e}")
            
            except (RateLimitError, AuthenticationError, APIError):
                # Don't retry these errors
                raise
            
            except Exception as e:
                logger.error(f"Unexpected error on attempt {attempt + 1}: {e}")
                if attempt < self.max_retries - 1:
                    time.sleep(2 ** attempt)
                else:
                    raise APIError(f"Unexpected error: {e}")
        
        return []
    
    def _parse_article(self, item: dict) -> Optional[Article]:
        """Parse NewsAPI article format with validation"""
        try:
            title = item.get('title', '').strip()
            url = item.get('url', '').strip()
            
            # Skip articles with missing required fields or removed content
            if not title or not url or title == '[Removed]' or title.lower() == 'removed':
                return None
            
            # Skip articles with placeholder content
            if 'removed' in title.lower() or len(title) < 10:
                return None
            
            # Parse and validate date
            published_date = self._parse_date_safe(item.get('publishedAt'))
            
            # Validate URL format
            if not (url.startswith('http://') or url.startswith('https://')):
                logger.warning(f"Invalid URL format: {url}")
                return None
            
            return Article(
                title=title,
                url=url,
                published_date=published_date,
                source_name=self.name,
                summary=item.get('description', ''),
                content=item.get('content', ''),
                author=item.get('author', ''),
                source_id=url
            )
            
        except Exception as e:
            logger.warning(f"Error parsing NewsAPI article: {e}")
            return None
    
    def _parse_date_safe(self, date_str: str) -> datetime:
        """Safely parse date with fallback"""
        if not date_str:
            return datetime.now()
        
        try:
            return date_parser.parse(date_str)
        except Exception as e:
            logger.warning(f"Could not parse date '{date_str}': {e}")
            return datetime.now()
    
    def is_healthy(self) -> bool:
        """Check if NewsAPI is accessible with detailed diagnostics"""
        try:
            response = requests.get(
                f"{self.base_url}/top-headlines", 
                params={'apiKey': self.api_key, 'pageSize': 1, 'country': 'us'}, 
                timeout=10
            )
            
            if response.status_code == 401:
                logger.error("NewsAPI health check failed: Invalid API key")
                return False
            elif response.status_code == 429:
                logger.warning("NewsAPI health check: Rate limited")
                return True  # Service is healthy, just rate limited
            elif response.status_code == 200:
                data = response.json()
                if data.get('status') == 'ok':
                    logger.info("NewsAPI health check: OK")
                    return True
                else:
                    logger.warning(f"NewsAPI health check failed: {data.get('message')}")
                    return False
            else:
                logger.warning(f"NewsAPI health check failed: HTTP {response.status_code}")
                return False
                
        except Exception as e:
            logger.error(f"NewsAPI health check error: {e}")
            return False

class NewsDataClient(BaseSource):
    """Client for NewsData.io with comprehensive error handling"""
    
    def __init__(self, name: str, config: Dict[str, Any]):
        super().__init__(name, config)
        self.api_key = config['api_key']
        self.base_url = 'https://newsdata.io/api/1'
        self.requests_per_day = config.get('requests_per_day', 200)
        self.max_retries = config.get('max_retries', 3)
    
    def fetch_articles(self, limit: Optional[int] = None) -> List[Article]:
        """Fetch articles from NewsData.io with error handling"""
        logger.info(f"Fetching from NewsData.io: {self.name}")
        
        endpoint = f"{self.base_url}/news"
        
        params = {
            'apikey': self.api_key,
            'q': self.config.get('query', 'international OR politics OR economy'),
            'language': self.config.get('language', 'en'),
            'size': min(limit or 10, 10)  # Free tier limit
        }
        
        if 'country' in self.config:
            params['country'] = self.config['country']
        
        for attempt in range(self.max_retries):
            try:
                logger.info(f"Attempt {attempt + 1}/{self.max_retries} for NewsData.io")
                
                response = requests.get(endpoint, params=params, timeout=30)
                
                if response.status_code == 401:
                    raise AuthenticationError("Invalid API key for NewsData.io")
                elif response.status_code == 429:
                    logger.warning("Rate limited by NewsData.io")
                    if attempt < self.max_retries - 1:
                        time.sleep(60)  # Wait 1 minute for NewsData.io
                        continue
                    else:
                        raise RateLimitError("Rate limited by NewsData.io")
                
                response.raise_for_status()
                data = response.json()
                
                if data.get('status') != 'success':
                    error_msg = data.get('message', 'Unknown error')
                    raise APIError(f"NewsData.io error: {error_msg}")
                
                articles = []
                raw_articles = data.get('results', [])
                
                successful_parses = 0
                failed_parses = 0
                
                for item in raw_articles:
                    try:
                        article = self._parse_article(item)
                        if article:
                            articles.append(article)
                            successful_parses += 1
                        else:
                            failed_parses += 1
                    except Exception as e:
                        logger.warning(f"Failed to parse NewsData.io article: {e}")
                        failed_parses += 1
                
                logger.info(f"NewsData.io: {successful_parses} articles parsed successfully, {failed_parses} failed")
                self.last_fetch_time = datetime.now()
                return articles
                
            except (RateLimitError, AuthenticationError, APIError):
                raise
            except Exception as e:
                logger.warning(f"NewsData.io error on attempt {attempt + 1}: {e}")
                if attempt < self.max_retries - 1:
                    time.sleep(2 ** attempt)
                else:
                    raise APIError(f"NewsData.io failed after {self.max_retries} attempts: {e}")
        
        return []
    
    def _parse_article(self, item: dict) -> Optional[Article]:
        """Parse NewsData.io article format with validation"""
        try:
            title = item.get('title', '').strip()
            url = item.get('link', '').strip()
            
            if not title or not url or len(title) < 10:
                return None
            
            if not (url.startswith('http://') or url.startswith('https://')):
                return None
            
            published_date = self._parse_date_safe(item.get('pubDate'))
            
            return Article(
                title=title,
                url=url,
                published_date=published_date,
                source_name=self.name,
                summary=item.get('description', ''),
                content=item.get('content', ''),
                author=item.get('creator', [''])[0] if item.get('creator') else '',
                tags=item.get('keywords', []) or [],
                source_id=item.get('article_id', url)
            )
            
        except Exception as e:
            logger.warning(f"Error parsing NewsData.io article: {e}")
            return None
    
    def _parse_date_safe(self, date_str: str) -> datetime:
        """Safely parse date with fallback"""
        if not date_str:
            return datetime.now()
        
        try:
            return date_parser.parse(date_str)
        except Exception:
            return datetime.now()
    
    def is_healthy(self) -> bool:
        """Check if NewsData.io is accessible"""
        try:
            response = requests.get(
                f"{self.base_url}/news", 
                params={'apikey': self.api_key, 'size': 1}, 
                timeout=10
            )
            
            if response.status_code == 401:
                logger.error("NewsData.io health check failed: Invalid API key")
                return False
            elif response.status_code == 200:
                data = response.json()
                if data.get('status') == 'success':
                    logger.info("NewsData.io health check: OK")
                    return True
            
            logger.warning(f"NewsData.io health check failed: HTTP {response.status_code}")
            return False
            
        except Exception as e:
            logger.error(f"NewsData.io health check error: {e}")
            return False

class GuardianAPIClient(BaseSource):
    """Client for Guardian API with comprehensive error handling"""
    
    def __init__(self, name: str, config: Dict[str, Any]):
        super().__init__(name, config)
        self.api_key = config['api_key']
        self.base_url = 'https://content.guardianapis.com'
        self.max_retries = config.get('max_retries', 3)
    
    def fetch_articles(self, limit: Optional[int] = None) -> List[Article]:
        """Fetch articles from Guardian API with error handling"""
        logger.info(f"Fetching from Guardian API: {self.name}")
        
        endpoint = f"{self.base_url}/search"
        
        params = {
            'api-key': self.api_key,
            'q': self.config.get('query', 'international OR politics OR economy'),
            'section': self.config.get('section', 'world'),
            'page-size': min(limit or 50, 50),
            'show-fields': 'trailText,bodyText,byline',
            'order-by': 'newest'
        }
        
        for attempt in range(self.max_retries):
            try:
                logger.info(f"Attempt {attempt + 1}/{self.max_retries} for Guardian API")
                
                response = requests.get(endpoint, params=params, timeout=30)
                
                if response.status_code == 401:
                    raise AuthenticationError("Invalid API key for Guardian")
                elif response.status_code == 403:
                    raise AuthenticationError("Guardian API access forbidden")
                
                response.raise_for_status()
                data = response.json()
                
                if data['response']['status'] != 'ok':
                    error_msg = data['response'].get('message', 'Unknown error')
                    raise APIError(f"Guardian API error: {error_msg}")
                
                articles = []
                raw_articles = data['response'].get('results', [])
                
                successful_parses = 0
                failed_parses = 0
                
                for item in raw_articles:
                    try:
                        article = self._parse_article(item)
                        if article:
                            articles.append(article)
                            successful_parses += 1
                        else:
                            failed_parses += 1
                    except Exception as e:
                        logger.warning(f"Failed to parse Guardian article: {e}")
                        failed_parses += 1
                
                logger.info(f"Guardian: {successful_parses} articles parsed successfully, {failed_parses} failed")
                self.last_fetch_time = datetime.now()
                return articles
                
            except (AuthenticationError, APIError):
                raise
            except Exception as e:
                logger.warning(f"Guardian error on attempt {attempt + 1}: {e}")
                if attempt < self.max_retries - 1:
                    time.sleep(2 ** attempt)
                else:
                    raise APIError(f"Guardian failed after {self.max_retries} attempts: {e}")
        
        return []
    
    def _parse_article(self, item: dict) -> Optional[Article]:
        """Parse Guardian API article format with validation"""
        try:
            title = item.get('webTitle', '').strip()
            url = item.get('webUrl', '').strip()
            
            if not title or not url or len(title) < 10:
                return None
            
            published_date = self._parse_date_safe(item.get('webPublicationDate'))
            fields = item.get('fields', {})
            
            return Article(
                title=title,
                url=url,
                published_date=published_date,
                source_name=self.name,
                summary=fields.get('trailText', ''),
                content=fields.get('bodyText', ''),
                author=fields.get('byline', ''),
                tags=[tag['webTitle'] for tag in item.get('tags', [])],
                source_id=item.get('id', url)
            )
            
        except Exception as e:
            logger.warning(f"Error parsing Guardian article: {e}")
            return None
    
    def _parse_date_safe(self, date_str: str) -> datetime:
        """Safely parse date with fallback"""
        if not date_str:
            return datetime.now()
        
        try:
            return date_parser.parse(date_str)
        except Exception:
            return datetime.now()
    
    def is_healthy(self) -> bool:
        """Check if Guardian API is accessible"""
        try:
            response = requests.get(
                f"{self.base_url}/search", 
                params={'api-key': self.api_key, 'page-size': 1}, 
                timeout=10
            )
            
            if response.status_code in [401, 403]:
                logger.error("Guardian health check failed: Invalid API key")
                return False
            elif response.status_code == 200:
                data = response.json()
                if data['response']['status'] == 'ok':
                    logger.info("Guardian health check: OK")
                    return True
            
            logger.warning(f"Guardian health check failed: HTTP {response.status_code}")
            return False
            
        except Exception as e:
            logger.error(f"Guardian health check error: {e}")
            return False

# Configuration for API sources using config loader
from config_loader import get_api_key, get_search_keywords

API_CONFIGS = {
    'newsapi_international': {
        'name': 'NewsAPI International',
        'client_class': NewsAPIClient,
        'api_key': get_api_key('newsapi'),
        'query': get_search_keywords('asia_pacific'),
        'language': 'en'
    },
    'newsdata_global': {
        'name': 'NewsData Global',
        'client_class': NewsDataClient,
        'api_key': get_api_key('newsdata'),
        'query': get_search_keywords('asia_pacific'),
        'language': 'en'
    },
    'guardian_world': {
        'name': 'Guardian World',
        'client_class': GuardianAPIClient,
        'api_key': get_api_key('guardian'),
        'query': get_search_keywords('asia_pacific'),
        'section': 'world'
    }
}

def create_api_client(source_key: str, api_key: str = None) -> Optional[BaseSource]:
    """Create an API client for a predefined source with error handling"""
    if source_key not in API_CONFIGS:
        logger.error(f"Unknown API source: {source_key}")
        logger.info(f"Available sources: {list(API_CONFIGS.keys())}")
        return None
    
    try:
        config = API_CONFIGS[source_key].copy()
        if api_key:
            config['api_key'] = api_key
        
        client_class = config.pop('client_class')
        return client_class(config['name'], config)
        
    except Exception as e:
        logger.error(f"Failed to create API client for {source_key}: {e}")
        return None