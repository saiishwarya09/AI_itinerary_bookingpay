from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, between
from datetime import date, timedelta
from typing import List, Dict, Any, Optional
import uuid
import numpy as np

from app.db import models
from app.schemas import planner_schemas
from app.services.groq_service import GroqService

class PlannerService:
    def __init__(self, db: Session):
        self.db = db
        self.groq_service = GroqService()
    
    async def generate_itineraries(
        self, 
        request: planner_schemas.ItineraryGenerationRequest
    ) -> planner_schemas.ItineraryGenerationResponse:
        
        
        session_id = request.session_id or str(uuid.uuid4())
        
        
        self._save_user_preferences(session_id, request)
        
        
        filters = self._build_filters(request)
        
        
        cruises = self._get_matching_cruises(filters, request)
        
        
        matches = await self._process_matches(cruises, request)
        
        
        matches.sort(key=lambda x: x.match_score, reverse=True)
        
        return planner_schemas.ItineraryGenerationResponse(
            session_id=session_id,
            matches=matches[:10],  
            total_matches=len(matches),
            generated_at=datetime.utcnow(),
            filters_applied={
                "destination": request.destination,
                "date_range": f"{request.start_date} to {request.end_date}",
                "budget_range": f"${request.budget_min} - ${request.budget_max}",
                "duration": request.duration,
                "flexible_dates": request.flexible_dates
            }
        )
    
    async def regenerate_itineraries(
        self,
        request: planner_schemas.RegenerateRequest
    ) -> planner_schemas.ItineraryGenerationResponse:
        
        
        previous_prefs = self._get_user_preferences(request.session_id)
        
        if request.modified_preferences:
            
            previous_prefs.update(request.modified_preferences)
        
        
        new_request = planner_schemas.ItineraryGenerationRequest(
            session_id=request.session_id,
            **previous_prefs
        )
        
        
        exclude_ids = request.exclude_cruise_ids or []
        
        return await self.generate_itineraries(new_request, exclude_ids)
    
    
    async def edit_preferences(
        self,
        request: planner_schemas.EditRequest
    ) -> planner_schemas.ItineraryGenerationResponse:
        
        
        return await self.regenerate_itineraries(
            planner_schemas.RegenerateRequest(
                session_id=request.session_id,
                modified_preferences=request.updated_preferences
            )
        )
    
    def _save_user_preferences(self, session_id: str, request: planner_schemas.ItineraryGenerationRequest):
        """Save user preferences to database"""
        pref = models.UserPreference(
            session_id=session_id,
            destination=request.destination,
            start_date=request.start_date,
            end_date=request.end_date,
            duration=request.duration,
            budget_min=request.budget_min,
            budget_max=request.budget_max,
            travelers=request.travelers,
            travel_style=json.dumps(request.travel_style)
        )
        self.db.add(pref)
        self.db.commit()
    
    def _build_filters(self, request: planner_schemas.ItineraryGenerationRequest) -> Dict[str, Any]:
        """Build database filters based on user request"""
        filters = {
            "destination": request.destination,
            "duration": request.duration
        }
        
        # Add date flexibility if enabled
        if request.flexible_dates and request.flexible_duration > 0:
            filters["date_range"] = {
                "start": request.start_date - timedelta(days=request.flexible_duration),
                "end": request.end_date + timedelta(days=request.flexible_duration)
            }
            filters["duration_range"] = {
                "min": max(1, request.duration - request.flexible_duration),
                "max": request.duration + request.flexible_duration
            }
        
        return filters
    
    def _get_matching_cruises(
        self, 
        filters: Dict[str, Any], 
        request: planner_schemas.ItineraryGenerationRequest,
        exclude_ids: Optional[List[int]] = None
    ) -> List[models.Cruise]:
        """Query database for matching cruises with available sailings"""
        
        query = self.db.query(models.Cruise).distinct()
        
        # Filter by destination
        if filters.get("destination"):
            query = query.filter(models.Cruise.destination.ilike(f"%{filters['destination']}%"))
        
        
        query = query.join(models.Cruise.sailings)
        
        
        date_filter = []
        
        if "date_range" in filters:
            date_range = filters["date_range"]
            date_filter.append(
                between(
                    models.Sailing.embarkation_date,
                    date_range["start"],
                    date_range["end"]
                )
            )
        else:
            date_filter.append(
                between(
                    models.Sailing.embarkation_date,
                    request.start_date,
                    request.end_date
                )
            )
        
        
        date_filter.append(models.Sailing.is_sold_out == False)
        date_filter.append(models.Sailing.available_cabins > 0)
        
       
        if "duration_range" in filters:
            duration_range = filters["duration_range"]
            query = query.filter(
                between(
                    models.Cruise.duration_days,
                    duration_range["min"],
                    duration_range["max"]
                )
            )
        else:
            query = query.filter(models.Cruise.duration_days == filters["duration"])
        
        
        query = query.filter(
            between(
                models.Sailing.current_price * request.travelers,
                request.budget_min,
                request.budget_max
            )
        )
        
        
        query = query.filter(and_(*date_filter))
        
        
        if exclude_ids:
            query = query.filter(models.Cruise.id.notin_(exclude_ids))
        
        return query.all()
    
    async def _process_matches(
        self, 
        cruises: List[models.Cruise], 
        request: planner_schemas.ItineraryGenerationRequest
    ) -> List[planner_schemas.CruiseMatch]:
        """Process cruises into matches with scores and AI insights"""
        matches = []
        
        for cruise in cruises:
            
            sailing = self._get_best_sailing(cruise, request)
            if not sailing:
                continue
            
            
            match_score = self._calculate_match_score(cruise, sailing, request)
            
            
            cruise_data = {
                "name": cruise.name,
                "destination": cruise.destination,
                "duration_days": cruise.duration_days,
                "tags": [tag.name for tag in cruise.tags],
                "highlights": [h.name for h in cruise.onboard_highlights[:3]],
                "ship_name": cruise.ship_name
            }
            
            
            ai_insight = await self.groq_service.generate_cruise_insight(
                cruise_data, 
                request.dict()
            )
            
            
            match = planner_schemas.CruiseMatch(
                cruise_id=cruise.id,
                cruise_name=cruise.name,
                ship_name=cruise.ship_name,
                destination=cruise.destination,
                duration_days=cruise.duration_days,
                sailing_date=sailing.embarkation_date,
                price_range=self._format_price_range(sailing, request.travelers),
                ports_of_call=[
                    planner_schemas.PortOfCall(
                        port_name=port.port_name,
                        arrival_date=port.arrival_date,
                        departure_date=port.departure_date,
                        description=port.description
                    ) for port in cruise.ports_of_call
                ],
                onboard_highlights=[
                    planner_schemas.OnboardHighlight(
                        category=h.category,
                        name=h.name,
                        description=h.description
                    ) for h in cruise.onboard_highlights
                ],
                tags=[
                    planner_schemas.Tag(
                        id=tag.id,
                        name=tag.name,
                        category=tag.category
                    ) for tag in cruise.tags
                ],
                availability=sailing.available_cabins,
                ai_insight=ai_insight,
                match_score=match_score
            )
            
            matches.append(match)
        
        return matches
    
    def _get_best_sailing(
        self, 
        cruise: models.Cruise, 
        request: planner_schemas.ItineraryGenerationRequest
    ) -> Optional[models.Sailing]:
        """Get the best available sailing for a cruise based on user preferences"""
        sailings = [
            s for s in cruise.sailings 
            if not s.is_sold_out 
            and s.available_cabins > 0
            and request.start_date <= s.embarkation_date <= request.end_date
            and request.budget_min <= s.current_price * request.travelers <= request.budget_max
        ]
        
        if not sailings:
            return None
        
        # Return the sailing closest to preferred start date
        return min(sailings, key=lambda s: abs((s.embarkation_date - request.start_date).days))
    
    def _calculate_match_score(
        self, 
        cruise: models.Cruise, 
        sailing: models.Sailing, 
        request: planner_schemas.ItineraryGenerationRequest
    ) -> float:
        """Calculate how well this cruise matches user preferences (0-100)"""
        score = 70.0  
        
        # Date proximity (0-15 points)
        date_diff = abs((sailing.embarkation_date - request.start_date).days)
        if date_diff == 0:
            score += 15
        elif date_diff <= 3:
            score += 10
        elif date_diff <= 7:
            score += 5
        
        # Budget proximity (0-10 points)
        total_price = sailing.current_price * request.travelers
        budget_range = request.budget_max - request.budget_min
        if budget_range > 0:
            price_position = (total_price - request.budget_min) / budget_range
            if 0.2 <= price_position <= 0.8:  # Sweet spot in the middle
                score += 10
            elif price_position < 0.2:  # Lower than preferred
                score += 5
            elif price_position > 0.8:  # Higher but within budget
                score += 3
        
        # Travel style matching (0-5 points per matching tag)
        user_styles = set(request.travel_style.get("preferred_styles", []))
        cruise_styles = set([tag.name for tag in cruise.tags])
        matching_styles = user_styles.intersection(cruise_styles)
        score += min(15, len(matching_styles) * 5)
        
        return min(100, score)
    
    def _format_price_range(self, sailing: models.Sailing, travelers: int) -> str:
        """Format price range for response"""
        total = sailing.current_price * travelers
        return f"${total:,.0f} - ${total * 1.2:,.0f}"  # Add 20% for taxes/fees
    
    def _get_user_preferences(self, session_id: str) -> Dict[str, Any]:
        """Retrieve user preferences from database"""
        pref = self.db.query(models.UserPreference).filter(
            models.UserPreference.session_id == session_id
        ).order_by(models.UserPreference.created_at.desc()).first()
        
        if not pref:
            raise ValueError(f"No preferences found for session {session_id}")
        
        return {
            "destination": pref.destination,
            "start_date": pref.start_date,
            "end_date": pref.end_date,
            "duration": pref.duration,
            "budget_min": pref.budget_min,
            "budget_max": pref.budget_max,
            "travelers": pref.travelers,
            "travel_style": json.loads(pref.travel_style)
        }