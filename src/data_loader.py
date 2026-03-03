"""
Legal Data Loader

Handles loading and processing of legal documents and metadata.
"""

import json
from pathlib import Path
from typing import Dict, List, Optional, Any
import pandas as pd


class LegalDataLoader:
    """
    Loads and manages legal document data from various sources.
    
    Supports both demo mode (mock data) and production mode (real data).
    """
    
    def __init__(self, data_dir: Path, demo_mode: bool = True):
        """
        Initialize the data loader.
        
        Args:
            data_dir: Path to the data directory
            demo_mode: If True, uses mock data instead of real files
        """
        self.data_dir = data_dir
        self.demo_mode = demo_mode
        
        # Define data paths
        self.raw_dir = data_dir / "raw" / "central"
        self.parsed_dir = data_dir / "parsed_structured"
        self.enriched_dir = data_dir / "parsed_enriched"
        self.vector_dir = data_dir / "vectorstore" / "central"
    
    def get_available_acts(self) -> List[str]:
        """
        Get list of available legal acts.
        
        Returns:
            List of act names (e.g., ['BNS_2023', 'IPC_1860'])
        """
        if self.demo_mode:
            return ["BNS_2023", "IPC_1860", "Constitution", "CPC_1908", "CrPC_1973", 
                   "BNSS_2023", "BSA_2023", "Evidence_Act_1860"]
        
        try:
            # Get acts from parsed structured data
            if self.parsed_dir.exists():
                acts = [f.stem for f in self.parsed_dir.glob("*.json")]
                return sorted(acts)
            
            # Fallback to raw PDFs
            if self.raw_dir.exists():
                acts = [f.stem for f in self.raw_dir.glob("*.pdf")]
                return sorted(acts)
                
        except Exception as e:
            print(f"⚠️ Error loading acts: {e}")
        
        return []
    
    def get_total_sections(self) -> int:
        """
        Get total number of sections across all acts.
        
        Returns:
            Total number of sections
        """
        if self.demo_mode:
            return 10000  # Mock value
        
        try:
            total = 0
            if self.parsed_dir.exists():
                for json_file in self.parsed_dir.glob("*.json"):
                    with open(json_file, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                        total += len(data)
            return total
        except Exception as e:
            print(f"⚠️ Error counting sections: {e}")
            return 0
    
    def load_act_data(self, act_name: str) -> List[Dict[str, Any]]:
        """
        Load data for a specific legal act.
        
        Args:
            act_name: Name of the act to load
            
        Returns:
            List of section dictionaries
        """
        if self.demo_mode:
            return self._get_mock_act_data(act_name)
        
        try:
            # Try enriched data first
            enriched_file = self.enriched_dir / f"{act_name}.json"
            if enriched_file.exists():
                with open(enriched_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            
            # Fallback to structured data
            structured_file = self.parsed_dir / f"{act_name}.json"
            if structured_file.exists():
                with open(structured_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
                    
        except Exception as e:
            print(f"⚠️ Error loading act {act_name}: {e}")
        
        return []
    
    def _get_mock_act_data(self, act_name: str) -> List[Dict[str, Any]]:
        """Get mock data for demonstration purposes."""
        mock_data = {
            "BNS_2023": [
                {
                    "section": "302",
                    "title": "Punishment for murder",
                    "text": "Whoever commits murder shall be punished with death, or imprisonment for life, and shall also be liable to fine.",
                    "code": "bns_2023",
                    "category": "punishment_murder",
                    "keywords": ["murder", "death", "imprisonment", "life", "fine"]
                },
                {
                    "section": "378",
                    "title": "Theft",
                    "text": "Whoever, intending to take dishonestly any moveable property out of the possession of any person without that person's consent, moves that property in order to such taking, is said to commit theft.",
                    "code": "bns_2023",
                    "category": "definition_theft",
                    "keywords": ["theft", "moveable", "property", "possession", "consent"]
                }
            ],
            "IPC_1860": [
                {
                    "section": "302",
                    "title": "Punishment for murder",
                    "text": "Whoever commits murder shall be punished with death, or imprisonment for life, and shall also be liable to fine.",
                    "code": "ipc_1860",
                    "category": "punishment_murder",
                    "keywords": ["murder", "death", "imprisonment", "life", "fine"]
                },
                {
                    "section": "378",
                    "title": "Theft",
                    "text": "Whoever, intending to take dishonestly any moveable property out of the possession of any person without that person's consent, moves that property in order to such taking, is said to commit theft.",
                    "code": "ipc_1860",
                    "category": "definition_theft",
                    "keywords": ["theft", "moveable", "property", "possession", "consent"]
                }
            ]
        }
        
        return mock_data.get(act_name, [])
    
    def search_sections(self, query: str, act_name: Optional[str] = None, 
                       top_k: int = 5) -> List[Dict[str, Any]]:
        """
        Search for sections matching a query.
        
        Args:
            query: Search query
            act_name: Specific act to search (None for all acts)
            top_k: Maximum number of results
            
        Returns:
            List of matching sections
        """
        if self.demo_mode:
            return self._mock_search(query, top_k)
        
        try:
            results = []
            acts_to_search = [act_name] if act_name else self.get_available_acts()
            
            for act in acts_to_search:
                sections = self.load_act_data(act)
                for section in sections:
                    if self._matches_query(section, query):
                        results.append(section)
                        if len(results) >= top_k:
                            break
                if len(results) >= top_k:
                    break
            
            return results[:top_k]
            
        except Exception as e:
            print(f"⚠️ Error searching sections: {e}")
            return []
    
    def _mock_search(self, query: str, top_k: int) -> List[Dict[str, Any]]:
        """Mock search for demonstration."""
        query_lower = query.lower()
        mock_results = []
        
        # Simple keyword matching
        if "theft" in query_lower:
            mock_results.append({
                "section": "378",
                "title": "Theft",
                "text": "Whoever, intending to take dishonestly any moveable property out of the possession of any person without that person's consent, moves that property in order to such taking, is said to commit theft.",
                "code": "bns_2023",
                "category": "definition_theft",
                "keywords": ["theft", "moveable", "property", "possession", "consent"]
            })
        
        if "murder" in query_lower or "punishment" in query_lower:
            mock_results.append({
                "section": "302",
                "title": "Punishment for murder",
                "text": "Whoever commits murder shall be punished with death, or imprisonment for life, and shall also be liable to fine.",
                "code": "bns_2023",
                "category": "punishment_murder",
                "keywords": ["murder", "death", "imprisonment", "life", "fine"]
            })
        
        return mock_results[:top_k]
    
    def _matches_query(self, section: Dict[str, Any], query: str) -> bool:
        """Check if a section matches the search query."""
        query_lower = query.lower()
        text = section.get("text", "").lower()
        title = section.get("title", "").lower()
        
        return (query_lower in text or 
                query_lower in title or
                any(keyword in query_lower for keyword in section.get("keywords", [])))
