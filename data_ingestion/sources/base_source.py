"""
Base class for all news sources (RSS, API, etc.)
Defines the common interface that all sources must implement
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional, Dict, Any

@dataclass
class Article:
    """Standardized article format that all sources produce"""
    title: str
    url: str
    published_date: datetime
    source_name: str
    summary: Optional[str] = None
    content: Optional[str] = None
    author: Optional[str] = None
    tags: List[str] = None
    source_id: Optional[str] = None  # Unique ID from the source
    
    def __post_init__(self):
        if self.tags is None:
            self.tags = []

class BaseSource(ABC):
    """Abstract base class for all news sources"""
    
    def __init__(self, name: str, config: Dict[str, Any]):
        self.name = name
        self.config = config
        self.last_fetch_time = None
    
    @abstractmethod
    def fetch_articles(self, limit: Optional[int] = None) -> List[Article]:
        """
        Fetch articles from this source
        
        Args:
            limit: Maximum number of articles to fetch (None for all available)
            
        Returns:
            List of Article objects
        """
        pass
    
    @abstractmethod
    def is_healthy(self) -> bool:
        """
        Check if the source is responding properly
        
        Returns:
            True if source is accessible, False otherwise
        """
        pass
    
    def get_source_info(self) -> Dict[str, Any]:
        """Get information about this source"""
        return {
            'name': self.name,
            'type': self.__class__.__name__,
            'last_fetch': self.last_fetch_time,
            'config': self.config
        }