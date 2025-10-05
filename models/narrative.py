"""
Narrative model - core analytical frameworks that connect events and scenarios.

Narratives represent ongoing stories that span multiple events and involve 
various actors over time, measured through associated scenarios.
"""

from sqlalchemy import Column, Integer, String, Text, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime
from .database import Base, narrative_actor_association, scenario_narrative_association

class Narrative(Base):
    __tablename__ = 'narratives'
    
    id = Column(Integer, primary_key=True)
    name = Column(String(255), nullable=False)
    code = Column(String(50), unique=True, nullable=False)  # e.g., "N.NAF.POL.001"
    region = Column(String(10), nullable=False)  # extracted from code
    type = Column(String(10), nullable=False)    # extracted from code
    objective_category_tier1 = Column(String(100), nullable=False)
    objective_category_tier2 = Column(String(100), nullable=True)
    description = Column(Text, nullable=True)
    date_created = Column(DateTime, default=datetime.utcnow)
    date_started = Column(DateTime, nullable=True)  # when the narrative actually began
        
    # Many-to-many: Narrative can have multiple principal Actors
    principal_actors = relationship("Actor", secondary=narrative_actor_association, back_populates="narratives")
    
    # Many-to-many: Narrative can be measured by multiple Scenarios
    scenarios = relationship("Scenario", secondary=scenario_narrative_association, back_populates="narratives")
    
    @property
    def active_scenarios_count(self):
        """Count of active (unresolved) scenarios"""
        return sum(1 for scenario in self.scenarios if scenario.is_active)
    
    @property
    def resolved_scenarios_count(self):
        """Count of resolved scenarios"""
        return sum(1 for scenario in self.scenarios if scenario.is_resolved)
    
    def __repr__(self):
        return f"<Narrative(code='{self.code}', name='{self.name}')>"