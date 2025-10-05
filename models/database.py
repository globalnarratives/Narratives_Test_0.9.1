"""
Database configuration and association tables.

This file contains:
1. SQLAlchemy Base and database setup functions
2. All association tables (to avoid circular imports)
3. Database utilities
"""

from sqlalchemy import create_engine, Column, Integer, ForeignKey, Table
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# Create the declarative base
Base = declarative_base()

# Association tables - defined here to avoid circular imports
# These are many-to-many relationship tables that don't need their own model classes

# Association table for many-to-many relationship between Narratives and Principal Actors
narrative_actor_association = Table(
    'narrative_actors',
    Base.metadata,
    Column('narrative_id', Integer, ForeignKey('narratives.id')),
    Column('actor_id', Integer, ForeignKey('actors.id'))
)

# Association table for many-to-many relationship between Scenarios and Narratives
scenario_narrative_association = Table(
    'scenario_narratives',
    Base.metadata,
    Column('scenario_id', Integer, ForeignKey('scenarios.id')),
    Column('narrative_id', Integer, ForeignKey('narratives.id'))
)

# Database setup functions
def create_database(db_url="sqlite:///narratives.db"):
    """Create the database and all tables"""
    engine = create_engine(db_url)
    Base.metadata.create_all(engine)
    return engine

def get_session(engine):
    """Get a database session"""
    Session = sessionmaker(bind=engine)
    return Session()

# Event-Actor association table (many-to-many)
event_actor_association = Table(
    'event_actor_association',
    Base.metadata,
    Column('event_id', Integer, ForeignKey('events.id'), primary_key=True),
    Column('actor_id', Integer, ForeignKey('actors.id'), primary_key=True)
)

# Create engines for both databases
narratives_engine = create_engine("sqlite:///narratives.db")
ingestion_engine = create_engine("sqlite:///Data_test.db")

# Create session factories
Session = sessionmaker(bind=narratives_engine)
IngestionSession = sessionmaker(bind=ingestion_engine)

