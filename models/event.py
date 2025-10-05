"""
Event model - structured events created from raw articles.
Events are the core analytical units that connect to actors and scenarios.
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from .database import Base, event_actor_association

class Event(Base):
    """Structured events created from articles"""
    __tablename__ = 'events'
    
    id = Column(Integer, primary_key=True)
    
    # Core event fields
    event_code = Column(String(20), unique=True, nullable=False)  # e.g., "02102025.002"
    description = Column(String(100), nullable=False)             # Brief description
    core_action = Column(String(6), nullable=False)               # 6-char action code
    
    # Link to source article
    article_id = Column(Integer, ForeignKey('raw_articles.id'), nullable=False)
    
    # Audit fields
    date_created = Column(DateTime, default=datetime.utcnow)
    created_by = Column(String(100), nullable=True)
    
    # Relationships
    # Many-to-many: Event can involve multiple Actors
    actors = relationship("Actor", secondary=event_actor_association, back_populates="events")
    
    # One-to-many: Event can have multiple scenario assignments
    scenario_assignments = relationship(
        "EventScenarioAssignment", 
        back_populates="event",
        cascade="all, delete-orphan"
    )
    
    # Many-to-one: Event was created from one Article
    source_article = relationship("RawEvent", foreign_keys=[article_id])
    
    @property
    def date_occurred(self):
        """Extract date from event code (DDMMYYYY portion)"""
        date_str = self.event_code.split('.')[0]
        return datetime.strptime(date_str, '%d%m%Y')
    
    @property
    def ordinal(self):
        """Extract ordinal from event code"""
        return int(self.event_code.split('.')[1])
    
    @property
    def assigned_scenarios(self):
        """Get list of scenarios this event is assigned to"""
        return [assignment.scenario for assignment in self.scenario_assignments]
    
    def __repr__(self):
        return f"<Event(code='{self.event_code}', action='{self.core_action}', desc='{self.description[:30]}...')>"