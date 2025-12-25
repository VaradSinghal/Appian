"""
Metadata filtering logic for case context.
"""

from typing import Dict, Optional
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class MetadataFilter:
    """Builds metadata filters from case context."""
    
    def build_filters(self, case_data: Dict) -> Dict:
        """
        Build metadata filters from case data.
        
        Args:
            case_data: Dictionary with keys:
                - claim_type
                - jurisdiction
                - case_stage
                - risk_category
                - policy_effective_date
                
        Returns:
            Dictionary of filters for vector store search
        """
        filters = {}
        
        # Jurisdiction filter (exact match)
        if case_data.get('jurisdiction'):
            filters['jurisdiction'] = case_data['jurisdiction']
        
        # Policy type filter (derived from claim_type)
        if case_data.get('claim_type'):
            policy_type = self._map_claim_type_to_policy_type(case_data['claim_type'])
            if policy_type:
                filters['policy_type'] = policy_type
        
        # Risk category filter
        if case_data.get('risk_category'):
            filters['risk_category'] = case_data['risk_category']
        
        # Date filter - documents effective on or before policy_effective_date
        if case_data.get('policy_effective_date'):
            filters['effective_date'] = case_data['policy_effective_date']
        
        return filters
    
    def _map_claim_type_to_policy_type(self, claim_type: str) -> Optional[str]:
        """Map claim type to policy type for filtering."""
        mapping = {
            'flood_insurance': 'flood_policy',
            'property_insurance': 'property_policy',
            'liability_insurance': 'liability_policy',
            'health_insurance': 'health_policy',
            'auto_insurance': 'auto_policy'
        }
        return mapping.get(claim_type.lower())




