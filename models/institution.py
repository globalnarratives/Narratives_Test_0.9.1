"""
Institution model - organizations that actors are affiliated with.
"""

from sqlalchemy import Column, Integer, String, Text, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime
from .database import Base

class Institution(Base):
    __tablename__ = 'institutions'
    
    id = Column(Integer, primary_key=True)
    name = Column(String(255), nullable=False, unique=True)
    country = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    date_created = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    # One-to-many: Institution has many Actors
    actors = relationship("Actor", back_populates="affiliation")
    
    def __repr__(self):
        return f"<Institution(name='{self.name}')>"