"""
EventScenarioAssignment model - tracks event assignments to scenarios with weighting.

This model captures the analyst's assessment of how events impact scenario
probabilities, including weight (-7 to +7), reasoning, and calculated impacts.
"""

from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Float
from sqlalchemy.orm import relationship
from datetime import datetime
from .database import Base

class EventScenarioAssignment(Base):
    __tablename__ = 'event_scenario_assignments'
    
    id = Column(Integer, primary_key=True)
    event_id = Column(Integer, ForeignKey('events.id'), nullable=False)
    scenario_id = Column(Integer, ForeignKey('scenarios.id'), nullable=False)
    weight = Column(Integer, nullable=False)            # -7 to +7 impact weight
    reasoning = Column(Text, nullable=True)             # Analyst explanation for assignment
    assignment_date = Column(DateTime, default=datetime.utcnow)
    assigned_by = Column(String(100), nullable=True)    # Who made the assignment
    
    # Calculated fields for tracking (populated by probability update algorithms)
    probability_change = Column(Float, nullable=True)   # How much this event changed the probability
    volatility_contribution = Column(Float, nullable=True) # Absolute impact for Delta D calculation
    
    # Relationships
    event = relationship("Event", back_populates="scenario_assignments")
    scenario = relationship("Scenario", back_populates="event_assignments")
    
    @property
    def weight_category(self):
        """Determine weight category for scaling (1, 2, or 3)"""
        abs_weight = abs(self.weight)
        if abs_weight in [1, 2, 3]:
            return 1
        elif abs_weight in [4, 5, 6]:
            return 2
        elif abs_weight == 7:
            return 3
        else:
            return 0  # Invalid weight
    
    @property
    def direction(self):
        """Return direction of impact"""
        if self.weight > 0:
            return "Positive"
        elif self.weight < 0:
            return "Negative"
        else:
            return "Neutral"
    
    @property
    def impact_magnitude(self):
        """Return descriptive magnitude based on weight category"""
        category = self.weight_category
        if category == 1:
            return "Minor"
        elif category == 2:
            return "Moderate"
        elif category == 3:
            return "Major"
        else:
            return "Invalid"
    
    @property
    def scaled_weight(self):
        """Calculate scaled weight based on category (for algorithm implementation)"""
        category = self.weight_category
        if category == 1:
            return self.weight * 0.01  # Category 1: divide by 100
        elif category == 2:
            return self.weight * 0.1   # Category 2: divide by 10
        elif category == 3:
            return self.weight * 1.0   # Category 3: no scaling
        else:
            return 0
    
    def __repr__(self):
        return f"<EventScenarioAssignment(event_id={self.event_id}, scenario_id={self.scenario_id}, weight={self.weight}, direction='{self.direction}')>"