"""
RawEvent model - staging table for imported events before processing.

Raw events are imported from Excel and go through manual review before
becoming final Event records.
"""

from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Boolean
from datetime import datetime
from .database import Base

class RawEvent(Base):
    """
    Raw articles from RSS feeds and APIs before processing into Events
    This is the staging area for manual review and event extraction
    """
    __tablename__ = 'raw_articles'
   
    id = Column(Integer, primary_key=True)
    title = Column(String(500), nullable=False)
    url = Column(String(1000), nullable=False, unique=True)
    published_date = Column(DateTime, nullable=False)
    source_name = Column(String(100), nullable=False)
    source_id = Column(String(200))
    summary = Column(Text)
    content = Column(Text)
    author = Column(String(200))
    tags = Column(String(500))
   
    # Processing status
    is_processed = Column(Boolean, default=False)
    is_duplicate = Column(Boolean, default=False)
   
    # Metadata
    ingested_at = Column(DateTime, default=datetime.utcnow)
    batch_id = Column(String(50))
   
    def __repr__(self):
        return f"<RawEvent(id={self.id}, title='{self.title[:50]}...', source='{self.source_name}')>"