"""
Models package for Global Narratives v0.9.1

This package contains all database models split into logical files.
Import order matters due to relationships - Base and association tables first,
then models in dependency order.
"""

# Import Base and database utilities first
from models.database import Base, create_database, get_session

# Import association tables (defined in database.py to avoid circular imports)
from models.database import (
    event_actor_association, 
    narrative_actor_association,
    scenario_narrative_association
)

# Import models in dependency order (least dependent first)
from .institution import Institution
from .actor import Actor
from .scenario import Scenario
from .narrative import Narrative
from .event import Event
from .articles import RawEvent
from .event_scenario_assignment import EventScenarioAssignment

# Export all models and utilities for easy importing
__all__ = [
    'Base',
    'create_database',
    'get_session',
    'event_actor_association', 
    'narrative_actor_association',
    'scenario_narrative_association',
    'Institution',
    'Actor',
    'Scenario',
    'Narrative',
    'Event',
    'RawEvent',
    'EventScenarioAssignment'
]