"""
Data ingestion models for storing raw articles from RSS feeds and APIs
Integrated with the main narrative database architecture
"""

from sqlalchemy import Column, Integer, String, DateTime, Text, Boolean
from datetime import datetime

# Import Base from your existing models structure
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from models import Base
from models.articles import RawEvent 

# class RawEvent(Base):
#     """
#     Raw articles from RSS feeds and APIs before processing into Events
#     This is the staging area for manual review and event extraction
#     """
#     __tablename__ = 'raw_articles'
    
#     id = Column(Integer, primary_key=True)
#     title = Column(String(500), nullable=False)
#     url = Column(String(1000), nullable=False, unique=True)  # Unique to prevent duplicates
#     published_date = Column(DateTime, nullable=False)
#     source_name = Column(String(100), nullable=False)
#     source_id = Column(String(200))  # Unique ID from the source
#     summary = Column(Text)
#     content = Column(Text)
#     author = Column(String(200))
#     tags = Column(String(500))  # Comma-separated tags
    
#     # Processing status
#     is_processed = Column(Boolean, default=False)
#     is_duplicate = Column(Boolean, default=False)
    
#     # Metadata
#     ingested_at = Column(DateTime, default=datetime.utcnow)
#     batch_id = Column(String(50))  # For tracking ingestion batches
    
#     def __repr__(self):
#         return f"<RawEvent(id={self.id}, title='{self.title[:50]}...', source='{self.source_name}')>"

class IngestionLog(Base):
    """
    Log of ingestion runs for monitoring and debugging
    """
    __tablename__ = 'ingestion_logs'
    
    id = Column(Integer, primary_key=True)
    batch_id = Column(String(50), nullable=False)
    source_name = Column(String(100), nullable=False)
    started_at = Column(DateTime, nullable=False)
    completed_at = Column(DateTime)
    articles_fetched = Column(Integer, default=0)
    articles_stored = Column(Integer, default=0)
    duplicates_found = Column(Integer, default=0)
    errors = Column(Text)  # JSON string of any errors
    status = Column(String(20), default='running')  # running, completed, failed
    
    def __repr__(self):
        return f"<IngestionLog(batch_id='{self.batch_id}', source='{self.source_name}', status='{self.status}')>"