"""
Intent Classifier

Classifies legal queries into different intent categories for better routing.
"""

import re
from typing import Tuple


class IntentClassifier:
    """
    Classifies legal queries into different intent categories.
    
    Uses regex patterns to identify common legal query types and extract topics.
    """
    
    def __init__(self):
        """Initialize the intent classifier with regex patterns."""
        # Define regex patterns for different intents
        self.patterns = {
            "punishment": re.compile(r'punishment\s+for\s+(.+?)\s*\?*$', re.I),
            "penalty_min": re.compile(r'(?:minimum|least)\s+(?:punishment|penalty)\s+for\s+(.+?)\s*\?*$', re.I),
            "penalty_max": re.compile(r'(?:maximum|greatest)\s+(?:punishment|penalty)\s+for\s+(.+?)\s*\?*$', re.I),
            "penalty_range": re.compile(r'(?:penalty|punishment)\s+range\s+for\s+(.+?)\s*\?*$', re.I),
            "definition": re.compile(r'(?:definition|define)\s+of\s+(.+?)\s*\?*$', re.I),
            "offence_scope": re.compile(r'(?:what\s+constitutes|scope\s+of)\s+(.+?)\s*\?*$', re.I),
            "statute_text": re.compile(r'(?:text|show)\s+of\s+section\s+(\d+)\s*(?:of\s*([\w_]+))?\s*\?*$', re.I),
            "procedure": re.compile(r'(?:how\s+to|procedure\s+for|process\s+of)\s+(.+?)\s*\?*$', re.I),
            "safeguards": re.compile(r'(?:safeguards?|exceptions?|defences?)\s+for\s+(.+?)\s*\?*$', re.I),
            "penalty": re.compile(r'(?:penalty|fine)\s+for\s+(.+?)\s*\?*$', re.I),
            "offence": re.compile(r'(?:offence|crime)\s+of\s+(.+?)\s*\?*$', re.I),
            "elements": re.compile(r'(?:elements|ingredients)\s+of\s+(.+?)\s*\?*$', re.I),
            "jurisdiction": re.compile(r'(?:jurisdiction|court)\s+for\s+(.+?)\s*\?*$', re.I),
            "evidence": re.compile(r'(?:evidence|proof)\s+for\s+(.+?)\s*\?*$', re.I),
            "bail": re.compile(r'(?:bail|bailable)\s+for\s+(.+?)\s*\?*$', re.I),
            "cognizable": re.compile(r'(?:cognizable|non-cognizable)\s+for\s+(.+?)\s*\?*$', re.I),
            "compoundable": re.compile(r'(?:compoundable|non-compoundable)\s+for\s+(.+?)\s*\?*$', re.I),
            "limitation": re.compile(r'(?:limitation|time\s+limit)\s+for\s+(.+?)\s*\?*$', re.I),
            "appeal": re.compile(r'(?:appeal|appealable)\s+for\s+(.+?)\s*\?*$', re.I),
            "revision": re.compile(r'(?:revision|revisable)\s+for\s+(.+?)\s*\?*$', re.I)
        }
    
    def classify_intent(self, question: str) -> Tuple[str, str]:
        """
        Classify a legal query into intent and topic.
        
        Args:
            question: The legal question to classify
            
        Returns:
            Tuple of (intent, topic) where:
            - intent: One of the defined intent categories
            - topic: Extracted topic or empty string
        """
        question = question.strip()
        
        # Try each pattern in order of specificity
        for intent, pattern in self.patterns.items():
            match = pattern.search(question)
            if match:
                if intent == "statute_text":
                    # Special handling for statute text queries
                    section = match.group(1)
                    code = match.group(2) or ""
                    topic = f"{code}:{section}" if code else section
                else:
                    topic = match.group(1).strip()
                
                return intent, topic
        
        # If no specific pattern matches, classify as general RAG query
        return "rag", ""
    
    def get_intent_description(self, intent: str) -> str:
        """
        Get a human-readable description of an intent.
        
        Args:
            intent: The intent category
            
        Returns:
            Description of the intent
        """
        descriptions = {
            "punishment": "Standard punishment/penalty lookup",
            "penalty_min": "Minimum punishment/penalty lookup",
            "penalty_max": "Maximum punishment/penalty lookup",
            "penalty_range": "Punishment/penalty range lookup",
            "definition": "Legal definition lookup",
            "offence_scope": "Offence scope/elements lookup",
            "statute_text": "Specific statute text lookup",
            "procedure": "Procedural information lookup",
            "safeguards": "Safeguards/exceptions lookup",
            "penalty": "Penalty/fine information",
            "offence": "Offence/crime information",
            "elements": "Offence elements/ingredients",
            "jurisdiction": "Jurisdiction/court information",
            "evidence": "Evidence/proof requirements",
            "bail": "Bail information",
            "cognizable": "Cognizable/non-cognizable status",
            "compoundable": "Compoundable/non-compoundable status",
            "limitation": "Limitation period information",
            "appeal": "Appeal information",
            "revision": "Revision information",
            "rag": "General legal information search"
        }
        
        return descriptions.get(intent, "Unknown intent")
    
    def get_supported_intents(self) -> list:
        """
        Get list of all supported intent categories.
        
        Returns:
            List of supported intent names
        """
        return list(self.patterns.keys()) + ["rag"]
