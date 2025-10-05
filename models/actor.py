"""
Actor model - individual people involved in events and narratives.
"""

from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from .database import Base, narrative_actor_association, event_actor_association

class Actor(Base):
    __tablename__ = 'actors'
    
    id = Column(Integer, primary_key=True)
    first_name = Column(String(255), nullable=False)
    last_name = Column(String(255), nullable=False)
    title = Column(String(255), nullable=True)
    affiliation_id = Column(Integer, ForeignKey('institutions.id'), nullable=True)
    description = Column(Text, nullable=True)
    date_created = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    # Many-to-one: Actor belongs to one Institution
    affiliation = relationship("Institution", back_populates="actors")
    
    # Many-to-many: Actor can be principal in multiple Narratives
    narratives = relationship("Narrative", secondary=narrative_actor_association, back_populates="principal_actors")
    
    # Many-to-many: Actor can be involved in multiple Events
    events = relationship("Event", secondary=event_actor_association, back_populates="actors")
    
    @property
    def full_name(self):
        """Return name in 'Last, First' format"""
        return f"{self.last_name}, {self.first_name}"
    
    @property
    def display_name(self):
        """Return name in 'First Last' format for casual display"""
        return f"{self.first_name} {self.last_name}"
    
    def __repr__(self):
        return f"<Actor(name='{self.full_name}', title='{self.title}', affiliation='{self.affiliation.name if self.affiliation else None}')>"