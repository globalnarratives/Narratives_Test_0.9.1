# Global Narratives v0.9.1

A system for tracking and analyzing global events through structured narratives and falsifiable scenarios.

## Project Overview

Global Narratives is a research and analysis tool that connects international news articles to broader analytical frameworks. The system ingests articles from multiple sources, allows manual review and event creation, and tracks how events influence the probability of binary, time-bound predictions (scenarios) within larger narrative contexts.

## Architecture

### Core Components

1. **Data Ingestion Engine** (`data_ingestion/`)
   - Automated RSS feed and API collection from Channel NewsAsia, SCMP, Reuters, NewsAPI, Guardian
   - Deduplication and normalization
   - Storage in staging database for manual review
   - Target: 50-200 articles/day

2. **Narratives Test System** (`narratives-v0.9.1/`)
   - Flask web application for manual review and event creation
   - Event coding and actor assignment
   - Scenario probability tracking
   - Narrative relationship management

### Data Model

```
Articles (ingested) → Events (structured) → Scenarios (predictions) → Narratives (frameworks)
                              ↓
                           Actors (people/institutions)
```

**Key Entities:**
- **Articles**: Raw news from ingestion pipeline
- **Events**: Structured records created from articles with standardized codes (DDMMYYYY.XXX format)
- **Actors**: Individuals involved in events
- **Institutions**: Organizations actors are affiliated with
- **Scenarios**: Binary, falsifiable predictions with probability scores and resolution dates
- **Narratives**: Thematic frameworks that group related scenarios
- **Event-Scenario Assignments**: Links events to scenarios with weight (-7 to +7) indicating impact direction

## Current Status (v0.9.1)

### Working Features
✅ Automated article ingestion from multiple sources  
✅ Article viewing and review interface  
✅ Event creation from articles with auto-generated event codes  
✅ Actor and institution management  
✅ Scenario creation and tracking  
✅ Event-to-scenario assignment with weights  
✅ Narrative framework with actor and scenario associations  

### In Development
🚧 Probability calculations when events are assigned to scenarios  
🚧 Event counter updates on scenario pages  
🚧 Full end-to-end narrative workflow testing  
🚧 Analytics and reporting dashboard  

### Known Issues
- Event count display on scenarios not updating immediately
- Some template field naming inconsistencies
- Probability impact calculations not yet implemented

## Installation

### Prerequisites
- Python 3.8+
- Virtual environment (recommended)

### Setup

1. Clone the repository:
```bash
git clone [repository-url]
cd narratives-v0.9.1
```

2. Create and activate virtual environment:
```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Initialize databases:
```bash
# Databases will auto-create on first run
# narratives.db - main application data
# Data_test.db - ingested articles
```

5. Run the application:
```bash
python app.py
```

6. Access at `http://localhost:5000`

## Usage

### Basic Workflow

1. **Article Ingestion** (automated)
   - Run data ingestion scripts to collect articles
   - Articles stored in `Data_test.db` for review

2. **Article Review**
   - Navigate to Articles dashboard
   - Review unprocessed articles
   - Click "Create Event from This Article"

3. **Event Creation**
   - Event code auto-generated (e.g., `16092025.001`)
   - Add description (max 100 chars)
   - Add core action code (max 6 chars)
   - Select relevant actors
   - Optionally assign to scenarios with weights

4. **Scenario Management**
   - Create binary, time-bound predictions
   - Set initial probability (0.0-1.0)
   - Set resolution date
   - Associate with narratives

5. **Analysis**
   - View how events affect scenario probabilities
   - Track narrative developments over time
   - Monitor actor involvement across events

## Database Schema

### Main Database (narratives.db)

- `events` - Structured event records
- `actors` - Individual people
- `institutions` - Organizations
- `scenarios` - Binary predictions
- `narratives` - Thematic frameworks
- `event_scenario_assignments` - Event-scenario links with weights
- `event_actor_association` - Event-actor relationships
- `scenario_narrative_association` - Scenario-narrative relationships
- `narrative_actor_association` - Narrative principal actors

### Ingestion Database (Data_test.db)

- `raw_articles` - Ingested articles awaiting review
- `ingestion_logs` - Batch processing records

## Event Coding System

Events use a standardized code format: `DDMMYYYY.XXX`

- **Date component**: Day-Month-Year of event occurrence
- **Ordinal**: Sequential number for events on that date (001, 002, etc.)
- Example: `16092025.001` = First event processed from September 16, 2025

## Configuration

Key configuration in `app.py`:
- Flask secret key
- Database paths
- Session configuration

## Development Notes

### Testing Considerations

This is a prototype system (v0.9.1) focused on proving core concepts:
- Manual event creation and review workflow
- Relationship management between entities
- Scenario tracking framework

Not yet production-ready - designed for small-scale testing with ~5-10 users processing hundreds of items.

### Technical Debt

- Field naming inconsistencies between ingestion and narratives databases (legacy from merging two systems)
- Some template code duplication
- Commented-out legacy code preserved for reference
- Probability calculation logic not yet implemented

## Project Structure

```
narratives-v0.9.1/
├── app.py                 # Main Flask application
├── utils.py              # Event code generation
├── models/               # Database models
│   ├── __init__.py
│   ├── database.py       # DB configuration
│   ├── event.py
│   ├── scenario.py
│   ├── narrative.py
│   ├── actor.py
│   ├── institution.py
│   ├── articles.py       # Ingestion data model
│   └── event_scenario_assignment.py
├── templates/            # Jinja2 templates
│   ├── base.html
│   ├── dashboard.html
│   ├── articles/
│   ├── events/
│   ├── scenarios/
│   ├── narratives/
│   ├── actors/
│   └── institutions/
├── static/              # CSS and static assets
├── data_ingestion/      # Ingestion pipeline
└── requirements.txt

```

## Future Development

### Planned Features
- Automated probability calculations based on event weights
- Advanced analytics and visualization
- User authentication and role management
- API for programmatic access
- Export functionality for analysis
- Historical probability tracking and charting

### Research Goals
- Test efficacy of scenario-based prediction tracking
- Evaluate human analyst workflow efficiency
- Validate narrative framework utility
- Assess event coding consistency

## Contributing

This is currently a research prototype. If you're interested in contributing or have questions about the methodology, please reach out.

## License

[To be determined]

## Contact

[Your contact information]

## Acknowledgments

Built through iterative development and extensive debugging sessions. The system integrates concepts from intelligence analysis, prediction markets, and structured analytical techniques.

---

**Version**: 0.9.1  
**Status**: Prototype - Core functionality operational, testing phase  
**Last Updated**: October 2025