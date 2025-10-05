from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from datetime import datetime
import os
import sys
import pandas as pd

# Import all models from the models package
from models import (
    Base, create_database, get_session,
    Institution, Actor, Narrative, Event, RawEvent,
    Scenario, EventScenarioAssignment
)

# Add the current directory to path so we can import our models
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Import utilities
from utils import generate_event_code

# Import database sessions
from models.database import Session, IngestionSession

# Create all database tables (after all models are imported)
from models.database import narratives_engine
from models import Base
Base.metadata.create_all(narratives_engine)

# Add the current directory to path so we can import our models
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

app = Flask(__name__)
app.secret_key = 'your-secret-key-change-this-for-production'

# Initialize database
engine = create_database("sqlite:///narratives.db")

@app.route('/')
def dashboard():
    """Main dashboard showing all narratives and scenarios"""
    session = get_session(engine)
    try:
        narratives = session.query(Narrative).all()
        actors = session.query(Actor).all()
        institutions = session.query(Institution).all()
        events = session.query(Event).all()
        scenarios = session.query(Scenario).all()
        
        stats = {
            'narrative_count': len(narratives),
            'actor_count': len(actors),
            'institution_count': len(institutions),
            'event_count': len(events),
            'scenario_count': len(scenarios),
            'active_scenario_count': len([s for s in scenarios if s.is_active]),
            'resolved_scenario_count': len([s for s in scenarios if s.is_resolved])
        }
        
        return render_template('dashboard.html', 
                             narratives=narratives[:10],  # Show first 10
                             scenarios=scenarios[:5],     # Show first 5 active scenarios
                             stats=stats)
    finally:
        session.close()

# ============================================================================
# Actor & Institution ROUTES
# ============================================================================

@app.route('/actor/new', methods=['GET', 'POST'])
def create_actor():
    """Create a new actor"""
    session = get_session(engine)
    try:
        if request.method == 'POST':
            # Get form data
            first_name = request.form['first_name']
            last_name = request.form['last_name']
            title = request.form.get('title', '')  # Optional field
            institution_id = request.form['institution_id']
            
            # Create new actor
            actor = Actor(
                first_name=first_name,
                last_name=last_name,
                title=title if title else None,
                affiliation_id=int(institution_id)  # Note: using affiliation_id for the model field
            )
            
            session.add(actor)
            session.commit()
            flash(f'Actor "{last_name.upper()}, {first_name}" created successfully!', 'success')
            return redirect(url_for('list_actors'))
        
        # GET request - show the form
        institutions = session.query(Institution).order_by(Institution.name).all()
        return render_template('actors/create.html', institutions=institutions)
        
    except Exception as e:
        session.rollback()
        flash(f'Error creating actor: {str(e)}', 'error')
        return redirect(url_for('list_actors'))
    finally:
        session.close()


# Add this route to your app.py

@app.route('/institution/new', methods=['GET', 'POST'])
def create_institution():
    """Create a new institution"""
    session = get_session(engine)
    try:
        if request.method == 'POST':
            # Get form data
            name = request.form['name']
            country = request.form['country']
            description = request.form.get('description', '')  # Optional field
            
            # Create new institution
            institution = Institution(
                name=name,
                country=country,
                description=description
            )
            
            session.add(institution)
            session.commit()
            flash(f'Institution "{name}" created successfully!', 'success')
            return redirect(url_for('list_institutions'))
        
        # GET request - show the form
        return render_template('institutions/create.html')
        
    except Exception as e:
        session.rollback()
        flash(f'Error creating institution: {str(e)}', 'error')
        return redirect(url_for('list_institutions'))
    finally:
        session.close()

# ============================================================================
# SCENARIO ROUTES
# ============================================================================

@app.route('/scenarios')
def list_scenarios():
    """List all scenarios"""
    session = get_session(engine)
    try:
        scenarios = session.query(Scenario).order_by(Scenario.date_created.desc()).all()
        return render_template('scenarios/index.html', scenarios=scenarios)
    finally:
        session.close()

@app.route('/scenario/new', methods=['GET', 'POST'])
def create_scenario():
    """Create a new scenario"""
    session = get_session(engine)
    try:
        if request.method == 'POST':
            # Parse the resolution date
            resolution_date = datetime.strptime(request.form['resolution_date'], '%Y-%m-%d')
            
            scenario = Scenario(
                name=request.form['name'],
                description=request.form.get('description', ''),
                start_probability=float(request.form['start_probability']),
                current_probability=float(request.form['start_probability']),  # Initially same as start
                resolution_date=resolution_date,
                created_by='manual'  # Future: use actual user
            )
            
            session.add(scenario)
            session.commit()
            flash(f'Scenario created successfully! Initial probability: {scenario.start_probability:.3f}', 'success')
            return redirect(url_for('list_scenarios'))
        
        # GET request - show the form
        return render_template('scenarios/create.html')
        
    except Exception as e:
        session.rollback()
        flash(f'Error creating scenario: {str(e)}', 'error')
        return redirect(url_for('list_scenarios'))
    finally:
        session.close()

@app.route('/scenario/<int:id>')
def view_scenario(id):
    """View details of a specific scenario"""
    session = get_session(engine)
    try:
        scenario = session.query(Scenario).get(id)
        if not scenario:
            flash('Scenario not found', 'error')
            return redirect(url_for('list_scenarios'))
        
        # Get recent event assignments for this scenario
        recent_assignments = session.query(EventScenarioAssignment)\
                                  .filter(EventScenarioAssignment.scenario_id == id)\
                                  .order_by(EventScenarioAssignment.assignment_date.desc())\
                                  .limit(10).all()
        
        return render_template('scenarios/detail.html', 
                             scenario=scenario,
                             recent_assignments=recent_assignments)
    finally:
        session.close()

@app.route('/scenario/<int:id>/edit', methods=['GET', 'POST'])
def edit_scenario(id):
    """Edit an existing scenario"""
    session = get_session(engine)
    try:
        scenario = session.query(Scenario).get(id)
        if not scenario:
            flash('Scenario not found', 'error')
            return redirect(url_for('list_scenarios'))
        
        if request.method == 'POST':
            # Update scenario fields
            scenario.name = request.form['name']
            scenario.description = request.form.get('description', '')
            scenario.resolution_date = datetime.strptime(request.form['resolution_date'], '%Y-%m-%d')
            
            # Only allow editing probability if not resolved
            if not scenario.is_resolved:
                scenario.current_probability = float(request.form['current_probability'])
            
            session.commit()
            flash('Scenario updated successfully!', 'success')
            return redirect(url_for('view_scenario', id=scenario.id))
        
        # GET request - show the form pre-populated
        return render_template('scenarios/edit.html', scenario=scenario)
        
    except Exception as e:
        session.rollback()
        flash(f'Error updating scenario: {str(e)}', 'error')
        return redirect(url_for('view_scenario', id=id))
    finally:
        session.close()

@app.route('/scenario/<int:id>/resolve', methods=['POST'])
def resolve_scenario(id):
    """Resolve a scenario with final outcome"""
    session = get_session(engine)
    try:
        scenario = session.query(Scenario).get(id)
        if not scenario:
            flash('Scenario not found', 'error')
            return redirect(url_for('list_scenarios'))
        
        final_outcome = request.form.get('final_outcome') == 'true'
        scenario.is_resolved = True
        scenario.final_outcome = final_outcome
        scenario.current_probability = 1.0 if final_outcome else 0.0
        
        session.commit()
        outcome_text = "YES" if final_outcome else "NO"
        flash(f'Scenario resolved as {outcome_text}', 'success')
        return redirect(url_for('view_scenario', id=id))
        
    except Exception as e:
        session.rollback()
        flash(f'Error resolving scenario: {str(e)}', 'error')
        return redirect(url_for('view_scenario', id=id))
    finally:
        session.close()

# ============================================================================
# EVENT-SCENARIO ASSIGNMENT ROUTES
# ============================================================================

# @app.route('/event/<int:event_id>/assign-scenario', methods=['GET', 'POST'])
# def assign_event_to_scenario(event_id):
#     """Assign an event to one or more scenarios with weights"""
#     session = Session()
#     try:
#         event = session.query(Event).get(event_id)
#         if not event:
#             flash('Event not found', 'error')
#             return redirect(url_for('list_events'))
        
#         if request.method == 'POST':
#             scenario_ids = request.form.getlist('scenario_ids')
#             weights = request.form.getlist('weights')
#             reasonings = request.form.getlist('reasonings')
            
#             assignments_created = 0
#             for i, scenario_id in enumerate(scenario_ids):
#                 if scenario_id and weights[i]:  # Only create if both are provided
#                     weight = int(weights[i])
#                     reasoning = reasonings[i] if i < len(reasonings) else ''
                    
#                     # Check if assignment already exists
#                     existing = session.query(EventScenarioAssignment).filter(
#                         EventScenarioAssignment.event_id == event_id,
#                         EventScenarioAssignment.scenario_id == scenario_id
#                     ).first()
                    
#                     if not existing:
#                         assignment = EventScenarioAssignment(
#                             event_id=event_id,
#                             scenario_id=scenario_id,
#                             weight=weight,
#                             reasoning=reasoning,
#                             assigned_by='manual'
#                         )
#                         session.add(assignment)
#                         assignments_created += 1
            
#             if assignments_created > 0:
#                 session.commit()
#                 flash(f'Created {assignments_created} scenario assignments', 'success')
#             else:
#                 flash('No new assignments were created', 'warning')
            
#             return redirect(url_for('view_event', event_id=event_id))
        
#         # GET request - show assignment form
#         scenarios = session.query(Scenario).filter(Scenario.is_resolved == False).all()
#         return render_template('assignments/assign.html', 
#                              event=event, 
#                              scenarios=scenarios)
        
#     except Exception as e:
#         session.rollback()
#         flash(f'Error assigning event to scenarios: {str(e)}', 'error')
#         return redirect(url_for('view_event', event_id=event_id))
#     finally:
#         session.close()

@app.route('/assignments')
def list_assignments():
    """List all event-scenario assignments"""
    session = get_session(engine)
    try:
        assignments = session.query(EventScenarioAssignment)\
                           .order_by(EventScenarioAssignment.assignment_date.desc())\
                           .limit(50).all()
        return render_template('assignments/index.html', assignments=assignments)
    finally:
        session.close()

# ============================================================================
# EXISTING V0.9 ROUTES (PRESERVED)
# ============================================================================

@app.route('/narratives')
def list_narratives():
    """List all narratives"""
    session = get_session(engine)
    try:
        narratives = session.query(Narrative).all()
        return render_template('narratives/index.html', narratives=narratives)
    finally:
        session.close()

@app.route('/narrative/<int:id>')
def view_narrative(id):
    """View details of a specific narrative"""
    session = get_session(engine)
    try:
        narrative = session.query(Narrative).get(id)
        if not narrative:
            flash('Narrative not found', 'error')
            return redirect(url_for('list_narratives'))
        return render_template('narratives/detail.html', narrative=narrative)
    finally:
        session.close()

@app.route('/narrative/new', methods=['GET', 'POST'])
def create_narrative():
    """Create a new narrative"""
    session = get_session(engine)
    try:
                      
        if request.method == 'POST':
            narrative = Narrative(
                name=request.form['name'],
                code=request.form['code'],
                region=request.form['region'],
                type=request.form['type'],
                objective_category_tier1=request.form['objective_category_tier1'],
                objective_category_tier2=request.form.get('objective_category_tier2', ''),
                description=request.form.get('description', ''),
                date_started=datetime.strptime(request.form['date_started'], '%Y-%m-%d') if request.form.get('date_started') else None
            )
            
            # Add selected principal actors
            actor_ids = request.form.getlist('principal_actors')
            if actor_ids:
                actors = session.query(Actor).filter(Actor.id.in_(actor_ids)).all()
                narrative.principal_actors.extend(actors)
            
            # Add selected scenarios (NEW)
            scenario_ids = request.form.getlist('scenarios')
            if scenario_ids:
                scenarios = session.query(Scenario).filter(Scenario.id.in_(scenario_ids)).all()
                narrative.scenarios.extend(scenarios)
            
            session.add(narrative)
            session.commit()
            flash('Narrative created successfully!', 'success')
            return redirect(url_for('list_narratives'))
        
        # GET request - show the form with available actors and scenarios
        actors = session.query(Actor).order_by(Actor.last_name, Actor.first_name).all()
        scenarios = session.query(Scenario).filter(Scenario.is_resolved == False).all()
        return render_template('narratives/create.html', actors=actors, scenarios=scenarios)
        
    except Exception as e:
        session.rollback()
        flash(f'Error creating narrative: {str(e)}', 'error')
        return redirect(url_for('list_narratives'))
    
    finally:
        session.close()

@app.route('/actors')
def list_actors():
    """List all actors"""
    session = get_session(engine)
    try:
        actors = session.query(Actor).order_by(Actor.last_name, Actor.first_name).all()
        return render_template('actors/index.html', actors=actors)
    finally:
        session.close()

@app.route('/actor/<int:id>')
def view_actor(id):
    """View details of a specific actor"""
    session = get_session(engine)
    try:
        actor = session.query(Actor).get(id)
        if not actor:
            flash('Actor not found', 'error')
            return redirect(url_for('list_actors'))
        return render_template('actors/detail.html', actor=actor)
    finally:
        session.close()

@app.route('/institutions')
def list_institutions():
    """List all institutions"""
    session = get_session(engine)
    try:
        institutions = session.query(Institution).all()
        return render_template('institutions/index.html', institutions=institutions)
    finally:
        session.close()

@app.route('/events')
def list_events():
    """List all events"""
    session = get_session(engine)
    try:
        events = session.query(Event).order_by(Event.event_code.desc()).all()
        return render_template('events/index.html', events=events)
    finally:
        session.close()

# API endpoint for checking narrative codes (from v0.9)
@app.route('/api/check-narrative-code/<region>/<type>')
def check_narrative_code(region, type):
    """API endpoint to get next available narrative code for region/type"""
    session = get_session(engine)
    try:
        existing_narratives = session.query(Narrative).filter(
            Narrative.region == region,
            Narrative.type == type
        ).all()
        
        max_number = 0
        for narrative in existing_narratives:
            code_parts = narrative.code.split('.')
            if len(code_parts) == 4:
                try:
                    number = int(code_parts[3])
                    max_number = max(max_number, number)
                except ValueError:
                    continue
        
        next_number = max_number + 1
        next_code = f"N.{region}.{type}.{next_number:03d}"
        
        return {'next_code': next_code, 'next_number': next_number}
    finally:
        session.close()

# Add these routes to your app.py

# ============================================================================
# INSTITUTION DETAIL AND EDIT ROUTES
# ============================================================================

@app.route('/institution/<int:id>')
def view_institution(id):
    """View details of a specific institution"""
    session = get_session(engine)
    try:
        institution = session.query(Institution).get(id)
        if not institution:
            flash('Institution not found', 'error')
            return redirect(url_for('list_institutions'))
        return render_template('institutions/detail.html', institution=institution)
    finally:
        session.close()

@app.route('/institution/<int:id>/edit', methods=['GET', 'POST'])
def edit_institution(id):
    """Edit an existing institution"""
    session = get_session(engine)
    try:
        institution = session.query(Institution).get(id)
        if not institution:
            flash('Institution not found', 'error')
            return redirect(url_for('list_institutions'))
        
        if request.method == 'POST':
            # Update institution fields
            institution.name = request.form['name']
            institution.country = request.form['country']
            institution.description = request.form.get('description', '')
            
            session.commit()
            flash('Institution updated successfully!', 'success')
            return redirect(url_for('view_institution', id=institution.id))
        
        # GET request - show the form pre-populated
        return render_template('institutions/edit.html', institution=institution)
        
    except Exception as e:
        session.rollback()
        flash(f'Error updating institution: {str(e)}', 'error')
        return redirect(url_for('view_institution', id=id))
    finally:
        session.close()

@app.route('/institution/<int:id>/delete', methods=['POST'])
def delete_institution(id):
    """Delete an institution (only if no actors are affiliated)"""
    session = get_session(engine)
    try:
        institution = session.query(Institution).get(id)
        if not institution:
            flash('Institution not found', 'error')
            return redirect(url_for('list_institutions'))
        
        # Check if institution has actors
        if institution.actors:
            flash(f'Cannot delete "{institution.name}" - it has {len(institution.actors)} affiliated actor(s). Please reassign or delete the actors first.', 'error')
            return redirect(url_for('view_institution', id=institution.id))
        
        name = institution.name
        session.delete(institution)
        session.commit()
        flash(f'Institution "{name}" deleted successfully.', 'success')
        return redirect(url_for('list_institutions'))
        
    except Exception as e:
        session.rollback()
        flash(f'Error deleting institution: {str(e)}', 'error')
        return redirect(url_for('view_institution', id=id))
    finally:
        session.close()

# ============================================================================
# ACTOR DETAIL AND EDIT ROUTES
# ============================================================================

@app.route('/actor/<int:id>/edit', methods=['GET', 'POST'])
def edit_actor(id):
    """Edit an existing actor"""
    session = get_session(engine)
    try:
        actor = session.query(Actor).get(id)
        if not actor:
            flash('Actor not found', 'error')
            return redirect(url_for('list_actors'))
        
        if request.method == 'POST':
            # Update actor fields
            actor.first_name = request.form['first_name']
            actor.last_name = request.form['last_name']
            actor.title = request.form.get('title', '')
            actor.institution_id = int(request.form['institution_id'])
            
            session.commit()
            flash(f'Actor "{actor.last_name.upper()}, {actor.first_name}" updated successfully!', 'success')
            return redirect(url_for('view_actor', id=actor.id))
        
        # GET request - show the form pre-populated
        institutions = session.query(Institution).order_by(Institution.name).all()
        return render_template('actors/edit.html', actor=actor, institutions=institutions)
        
    except Exception as e:
        session.rollback()
        flash(f'Error updating actor: {str(e)}', 'error')
        return redirect(url_for('view_actor', id=id))
    finally:
        session.close()

@app.route('/actor/<int:id>/delete', methods=['POST'])
def delete_actor(id):
    """Delete an actor"""
    session = get_session(engine)
    try:
        actor = session.query(Actor).get(id)
        if not actor:
            flash('Actor not found', 'error')
            return redirect(url_for('list_actors'))
        
        actor_name = f"{actor.last_name.upper()}, {actor.first_name}"
        session.delete(actor)
        session.commit()
        flash(f'Actor "{actor_name}" deleted successfully.', 'success')
        return redirect(url_for('list_actors'))
        
    except Exception as e:
        session.rollback()
        flash(f'Error deleting actor: {str(e)}', 'error')
        return redirect(url_for('view_actor', id=id))
    finally:
        session.close()

# Add these routes to your app.py

@app.route('/narrative/<int:id>/edit', methods=['GET', 'POST'])
def edit_narrative(id):
    """Edit an existing narrative"""
    session = get_session(engine)
    try:
        narrative = session.query(Narrative).get(id)
        if not narrative:
            flash('Narrative not found', 'error')
            return redirect(url_for('list_narratives'))
        
        if request.method == 'POST':
            # Update narrative fields
            narrative.name = request.form['name']
            narrative.code = request.form['code']
            narrative.region = request.form['region']
            narrative.type = request.form['type']
            narrative.objective_category_tier1 = request.form['objective_category_tier1']
            narrative.objective_category_tier2 = request.form.get('objective_category_tier2', '')
            narrative.description = request.form.get('description', '')
            
            # Handle date_started
            if request.form.get('date_started'):
                narrative.date_started = datetime.strptime(request.form['date_started'], '%Y-%m-%d')
            else:
                narrative.date_started = None
            
            # Update principal actors - clear existing and add new selections
            narrative.principal_actors.clear()
            actor_ids = request.form.getlist('principal_actors')
            if actor_ids:
                actors = session.query(Actor).filter(Actor.id.in_(actor_ids)).all()
                narrative.principal_actors.extend(actors)
            
            # Update scenarios - clear existing and add new selections
            narrative.scenarios.clear()
            scenario_ids = request.form.getlist('scenarios')
            if scenario_ids:
                scenarios = session.query(Scenario).filter(Scenario.id.in_(scenario_ids)).all()
                narrative.scenarios.extend(scenarios)
            
            session.commit()
            flash('Narrative updated successfully!', 'success')
            return redirect(url_for('view_narrative', id=narrative.id))
        
        # GET request - show the form pre-populated
        actors = session.query(Actor).order_by(Actor.last_name, Actor.first_name).all()
        scenarios = session.query(Scenario).filter(Scenario.is_resolved == False).all()
        return render_template('narratives/edit.html', 
                             narrative=narrative, 
                             actors=actors, 
                             scenarios=scenarios)
        
    except Exception as e:
        session.rollback()
        flash(f'Error updating narrative: {str(e)}', 'error')
        return redirect(url_for('view_narrative', id=id))
    finally:
        session.close()

@app.route('/narrative/<int:id>/delete', methods=['POST'])
def delete_narrative(id):
    """Delete a narrative"""
    session = get_session(engine)
    try:
        narrative = session.query(Narrative).get(id)
        if not narrative:
            flash('Narrative not found', 'error')
            return redirect(url_for('list_narratives'))
        
        narrative_name = narrative.name
        session.delete(narrative)
        session.commit()
        flash(f'Narrative "{narrative_name}" deleted successfully.', 'success')
        return redirect(url_for('list_narratives'))
        
    except Exception as e:
        session.rollback()
        flash(f'Error deleting narrative: {str(e)}', 'error')
        return redirect(url_for('view_narrative', id=id))
    finally:
        session.close()

# Add these routes to your app.py
# Replace the old event_dashboard, view_raw_article routes with these

from sqlalchemy import create_engine as create_db_engine
from sqlalchemy.orm import sessionmaker

# Create separate engine for ingestion database
ingestion_engine = create_db_engine('sqlite:///data_test.db', echo=False)
IngestionSession = sessionmaker(bind=ingestion_engine)

# Import Article model (renamed from RawArticle)
from data_ingestion.models import RawEvent as Article

@app.route('/article-dashboard')
def article_dashboard():
    """
    Display raw articles from ingestion database in chronological order
    Shows unprocessed articles ready for review and event creation
    """
    ingestion_session = IngestionSession()
    try:
        # Query unprocessed, non-duplicate articles in reverse chronological order
        articles = ingestion_session.query(Article).filter(
            Article.is_processed == False,
            Article.is_duplicate == False
        ).order_by(Article.published_date.desc()).limit(100).all()
        
        return render_template('articles/dashboard.html', articles=articles)
        
    finally:
        ingestion_session.close()

@app.route('/article-dashboard/<int:article_id>')
def view_article(article_id):
    """
    View a specific article from the ingestion database
    This is where you'll review the article and potentially create an event from it
    """
    ingestion_session = IngestionSession()
    try:
        article = ingestion_session.query(Article).filter(
            Article.id == article_id
        ).first()
        
        if not article:
            flash('Article not found', 'error')
            return redirect(url_for('article_dashboard'))
        
        return render_template('articles/detail.html', article=article)
        
    finally:
        ingestion_session.close()

@app.route('/article-dashboard/<int:article_id>/mark-processed', methods=['POST'])
def mark_article_processed(article_id):
    """
    Mark an article as processed (skipped without creating an event)
    """
    ingestion_session = IngestionSession()
    try:
        article = ingestion_session.query(Article).filter(
            Article.id == article_id
        ).first()
        
        if article:
            article.is_processed = True
            ingestion_session.commit()
            flash('Article marked as processed', 'success')
        else:
            flash('Article not found', 'error')
        
        return redirect(url_for('article_dashboard'))
        
    except Exception as e:
        ingestion_session.rollback()
        flash(f'Error marking article: {str(e)}', 'error')
        return redirect(url_for('article_dashboard'))
    finally:
        ingestion_session.close()


@app.route('/event/create/<int:article_id>', methods=['GET', 'POST'])
def create_event(article_id):
    """
    Create a new event from an article.
    GET: Display the creation form with article info
    POST: Process the form and create the event
    """
    ingestion_session = IngestionSession()
    narratives_session = Session()
    
    try:
        # Get the source article
        article = ingestion_session.query(RawEvent).filter(
            RawEvent.id == article_id
        ).first()
        
        if not article:
            flash('Article not found', 'error')
            return redirect(url_for('article_dashboard'))
        
        if request.method == 'GET':
            # Generate event code for display
            event_code = generate_event_code(narratives_session, article.published_date)
            
            # Get all actors for the dropdown
            actors = narratives_session.query(Actor).order_by(Actor.last_name).all()
            
            # Get all active scenarios for assignment
            scenarios = narratives_session.query(Scenario).filter(
                Scenario.is_resolved == False
            ).order_by(Scenario.name).all()
            
            return render_template('events/create.html',
                                 article=article,
                                 event_code=event_code,
                                 actors=actors,
                                 scenarios=scenarios)
        
        # POST: Create the event
        event_code = generate_event_code(narratives_session, article.published_date)
        
        new_event = Event(
            event_code=event_code,
            description=request.form.get('description'),
            core_action=request.form.get('core_action'),
            article_id=article_id
        )
        
        # Add selected actors
        actor_ids = request.form.getlist('actor_ids')
        if actor_ids:
            actors = narratives_session.query(Actor).filter(
                Actor.id.in_(actor_ids)
            ).all()
            new_event.actors = actors
        
        narratives_session.add(new_event)
        narratives_session.flush()  # Get the event ID
        
        # Process scenario assignments
        scenario_ids = request.form.getlist('scenario_ids')
        weights = request.form.getlist('weights')
        reasonings = request.form.getlist('reasonings')
        
        for i, scenario_id in enumerate(scenario_ids):
            if scenario_id:  # Skip empty selections
                assignment = EventScenarioAssignment(
                    event_id=new_event.id,
                    scenario_id=int(scenario_id),
                    weight=int(weights[i]),
                    reasoning=reasonings[i] if i < len(reasonings) else None
                )
                narratives_session.add(assignment)
        
        # Mark article as processed
        article.processing_status = 'imported'
        # article.date_processed = datetime.utcnow()
        # article.final_event_id = new_event.id
        
        narratives_session.commit()
        ingestion_session.commit()
        
        flash(f'Event {event_code} created successfully!', 'success')
        return redirect(url_for('view_event', event_id=new_event.id))
        
    except Exception as e:
        narratives_session.rollback()
        ingestion_session.rollback()
        flash(f'Error creating event: {str(e)}', 'error')
        return redirect(url_for('view_article', article_id=article_id))
    finally:
        narratives_session.close()
        ingestion_session.close()

# ========== EVENT DETAIL ==========

@app.route('/event/<int:event_id>')
def view_event(event_id):
    """View a specific event with all its details and assignments"""
    session = Session()
    try:
        event = session.query(Event).filter(Event.id == event_id).first()
        
        if not event:
            flash('Event not found', 'error')
            return redirect(url_for('events_index'))
        
        # Get available scenarios for adding new assignments
        available_scenarios = session.query(Scenario).filter(
            Scenario.is_resolved == False
        ).order_by(Scenario.name).all()
        
        return render_template('events/detail.html',
                             event=event,
                             available_scenarios=available_scenarios)
    finally:
        session.close()

# ========== EVENT INDEX ==========

@app.route('/events')
def events_index():
    """List all events"""
    session = Session()
    try:
        events = session.query(Event).order_by(Event.date_created.desc()).all()
        return render_template('events/index.html', events=events)
    finally:
        session.close()

# ========== ADD SCENARIO ASSIGNMENT TO EXISTING EVENT ==========

@app.route('/event/<int:event_id>/assign-scenario', methods=['POST'])
def add_scenario_assignment(event_id):
    """Add a new scenario assignment to an existing event"""
    session = Session()
    try:
        event = session.query(Event).filter(Event.id == event_id).first()
        
        if not event:
            flash('Event not found', 'error')
            return redirect(url_for('events_index'))
        
        scenario_id = request.form.get('scenario_id')
        weight = request.form.get('weight')
        reasoning = request.form.get('reasoning')
        
        if not scenario_id or not weight:
            flash('Scenario and weight are required', 'error')
            return redirect(url_for('view_event', event_id=event_id))
        
        # Check if assignment already exists
        existing = session.query(EventScenarioAssignment).filter(
            EventScenarioAssignment.event_id == event_id,
            EventScenarioAssignment.scenario_id == int(scenario_id)
        ).first()
        
        if existing:
            flash('This event is already assigned to that scenario', 'warning')
            return redirect(url_for('view_event', event_id=event_id))
        
        assignment = EventScenarioAssignment(
            event_id=event_id,
            scenario_id=int(scenario_id),
            weight=int(weight),
            reasoning=reasoning if reasoning else None
        )
        
        session.add(assignment)
        session.commit()
        
        flash('Scenario assignment added successfully!', 'success')
        return redirect(url_for('view_event', event_id=event_id))
        
    except Exception as e:
        session.rollback()
        flash(f'Error adding assignment: {str(e)}', 'error')
        return redirect(url_for('view_event', event_id=event_id))
    finally:
        session.close()






if __name__ == '__main__':
    app.run(debug=True, port=5000)