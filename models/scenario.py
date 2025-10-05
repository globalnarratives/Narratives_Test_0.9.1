"""
Scenario model - binary predictions with probability tracking.

Scenarios are falsifiable, time-bound predictions that serve as measurement
tools for analyzing the influence and importance of events within narratives.
"""

from sqlalchemy import Column, Integer, String, Text, DateTime, Float, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
from .database import Base, scenario_narrative_association

class Scenario(Base):
    __tablename__ = 'scenarios'
    
    id = Column(Integer, primary_key=True)
    name = Column(String(500), nullable=False)  # "Shigeru Ishiba will not be Prime Minister of Japan on January 1, 2026"
    description = Column(Text, nullable=True)   # Additional context/explanation
    start_probability = Column(Float, nullable=False)  # Initial probability (0.0-1.0)
    current_probability = Column(Float, nullable=False) # Current probability (updated by events)
    resolution_date = Column(DateTime, nullable=False)  # When the scenario resolves
    is_resolved = Column(Boolean, default=False)       # Whether it's been resolved
    final_outcome = Column(Boolean, nullable=True)     # True/False when resolved (1 or 0)
    date_created = Column(DateTime, default=datetime.utcnow)
    created_by = Column(String(100), nullable=True)    # Who created this scenario
    
    # Calculated fields for volatility tracking
    total_events = Column(Integer, default=0)          # Number of events assigned
    volatility_score = Column(Float, default=0.0)      # Delta D equivalent - total absolute change
    
    # Relationships
    # One-to-many: Scenario has many event assignments
    event_assignments = relationship("EventScenarioAssignment", back_populates="scenario", cascade="all, delete-orphan")
    
    # Many-to-many: Scenario can be associated with multiple Narratives
    narratives = relationship("Narrative", secondary=scenario_narrative_association, back_populates="scenarios")
    
    @property
    def probability_change(self):
        """Calculate total probability change from start to current"""
        return self.current_probability - self.start_probability
    
    @property
    def is_active(self):
        """Check if scenario is still active (not resolved and not past resolution date)"""
        return not self.is_resolved and datetime.utcnow() < self.resolution_date
    
    @property
    def status(self):
        """Return human-readable status"""
        if self.is_resolved:
            return f"Resolved: {'YES' if self.final_outcome else 'NO'}"
        elif datetime.utcnow() > self.resolution_date:
            return "Expired (unresolved)"
        else:
            return "Active"
    
    @property
    def days_until_resolution(self):
        """Calculate days until resolution date"""
        if self.is_resolved:
            return 0
        delta = self.resolution_date - datetime.utcnow()
        return max(0, delta.days)
    
    def __repr__(self):
        return f"<Scenario(name='{self.name[:50]}...', prob={self.current_probability:.3f}, status='{self.status}')>"