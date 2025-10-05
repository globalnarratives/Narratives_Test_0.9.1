"""
EventScenarioAssignment model - links events to scenarios with weight and reasoning.
This tracks how each event influences the probability of scenarios.
"""
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from .database import Base

class EventScenarioAssignment(Base):
    """Association table for Event-Scenario relationships with metadata"""
    __tablename__ = 'event_scenario_assignments'
    
    id = Column(Integer, primary_key=True)
    
    # Foreign keys
    event_id = Column(Integer, ForeignKey('events.id'), nullable=False)
    scenario_id = Column(Integer, ForeignKey('scenarios.id'), nullable=False)
    
    # Assignment metadata
    weight = Column(Integer, nullable=False)  # -7 to +7
    reasoning = Column(String(100), nullable=True)  # Optional explanation
    
    # Audit fields
    assignment_date = Column(DateTime, default=datetime.utcnow)
    assigned_by = Column(String(100), nullable=True)
    
    # Relationships
    event = relationship("Event", back_populates="scenario_assignments")
    scenario = relationship("Scenario", back_populates="event_assignments")
    
    @property
    def weight_display(self):
        """Display weight with sign"""
        return f"{self.weight:+d}"
    
    def __repr__(self):
        return f"<EventScenarioAssignment(event='{self.event.event_code}', scenario_id={self.scenario_id}, weight={self.weight})>"