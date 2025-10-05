"""
Utility functions for event management.
"""
from datetime import datetime
from models.event import Event

def generate_event_code(session, date=None):
    """
    Generate the next event code for a given date.
    
    Format: DDMMYYYY.XXX where XXX is the ordinal (001, 002, etc.)
    
    Args:
        session: SQLAlchemy session
        date: datetime object (defaults to today)
    
    Returns:
        str: Event code like "02102025.001"
    """
    if date is None:
        date = datetime.utcnow()
    
    # Format date as DDMMYYYY
    date_str = date.strftime('%d%m%Y')
    
    # Find all events with this date prefix
    existing_codes = session.query(Event.event_code).filter(
        Event.event_code.like(f'{date_str}.%')
    ).all()
    
    # Extract ordinals and find the maximum
    if existing_codes:
        ordinals = [int(code[0].split('.')[1]) for code in existing_codes]
        next_ordinal = max(ordinals) + 1
    else:
        next_ordinal = 1
    
    # Format: DDMMYYYY.XXX (pad ordinal to 3 digits)
    return f"{date_str}.{next_ordinal:03d}"