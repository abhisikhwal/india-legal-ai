"""
Query Processor

Handles query processing, intent classification, and result formatting.
"""

from typing import Dict, List, Any, Optional
import pandas as pd
from .intent_classifier import IntentClassifier


class QueryProcessor:
    """
    Processes legal queries and returns structured results.
    
    Handles intent classification, query routing, and result formatting.
    """
    
    def __init__(self, rag_system):
        """
        Initialize the query processor.
        
        Args:
            rag_system: Reference to the main LegalRAGSystem instance
        """
        self.rag_system = rag_system
        self.intent_classifier = IntentClassifier()
    
    def process_query(self, question: str, top_k: int = 5) -> Dict[str, Any]:
        """
        Process a legal query and return structured results.
        
        Args:
            question: The legal question to process
            top_k: Number of top results to return
            
        Returns:
            Dictionary with query results and metadata
        """
        try:
            # Classify intent
            intent, topic = self.intent_classifier.classify_intent(question)
            
            # Route query based on intent
            results = self._route_query(question, intent, topic, top_k)
            
            return {
                "success": True,
                "intent": intent,
                "topic": topic,
                "results": results,
                "query": question,
                "total_results": len(results)
            }
            
        except Exception as e:
            return {
                "success": False,
                "intent": "unknown",
                "topic": "",
                "results": [],
                "query": question,
                "error": str(e),
                "total_results": 0
            }
    
    def _route_query(self, question: str, intent: str, topic: str, top_k: int) -> List[Dict[str, Any]]:
        """
        Route query to appropriate handler based on intent.
        
        Args:
            question: Original question
            intent: Classified intent
            topic: Extracted topic
            top_k: Number of results to return
            
        Returns:
            List of result dictionaries
        """
        if self.rag_system.demo_mode:
            return self._get_mock_results(question, intent, topic, top_k)
        
        # Production mode - use actual vector search
        try:
            if self.rag_system.vector_store and self.rag_system.embedder:
                return self._vector_search(question, top_k)
            else:
                # Fallback to keyword search
                return self._keyword_search(question, top_k)
        except Exception as e:
            print(f"⚠️ Error in query routing: {e}")
            return self._keyword_search(question, top_k)
    
    def _vector_search(self, question: str, top_k: int) -> List[Dict[str, Any]]:
        """
        Perform vector similarity search.
        
        Args:
            question: Query question
            top_k: Number of results to return
            
        Returns:
            List of search results
        """
        try:
            # Encode query
            query_embedding = self.rag_system.embedder.encode([question], convert_to_numpy=True)[0]
            
            # Search vector store
            results = self.rag_system.vector_store.query(
                query_embeddings=[query_embedding],
                n_results=top_k,
                include=["metadatas", "documents"]
            )
            
            # Format results
            formatted_results = []
            if results and results.get("documents") and results["documents"][0]:
                for doc, meta, dist in zip(
                    results["documents"][0], 
                    results["metadatas"][0], 
                    results["distances"][0]
                ):
                    formatted_results.append({
                        "code": meta.get("code", ""),
                        "section": meta.get("section", ""),
                        "title": meta.get("title", ""),
                        "text": doc,
                        "score": float(dist),
                        "source": "vector_search"
                    })
            
            return formatted_results
            
        except Exception as e:
            print(f"⚠️ Vector search error: {e}")
            return self._keyword_search(question, top_k)
    
    def _keyword_search(self, question: str, top_k: int) -> List[Dict[str, Any]]:
        """
        Perform keyword-based search as fallback.
        
        Args:
            question: Query question
            top_k: Number of results to return
            
        Returns:
            List of search results
        """
        try:
            # Use data loader for keyword search
            results = self.rag_system.data_loader.search_sections(question, top_k=top_k)
            
            # Format results
            formatted_results = []
            for result in results:
                formatted_results.append({
                    "code": result.get("code", ""),
                    "section": result.get("section", ""),
                    "title": result.get("title", ""),
                    "text": result.get("text", ""),
                    "score": None,
                    "source": "keyword_search"
                })
            
            return formatted_results
            
        except Exception as e:
            print(f"⚠️ Keyword search error: {e}")
            return []
    
    def _get_mock_results(self, question: str, intent: str, topic: str, top_k: int) -> List[Dict[str, Any]]:
        """
        Get mock results for demonstration purposes.
        
        Args:
            question: Query question
            intent: Classified intent
            topic: Extracted topic
            top_k: Number of results to return
            
        Returns:
            List of mock results
        """
        mock_results = []
        question_lower = question.lower()
        
        # Mock data based on common legal queries
        if "theft" in question_lower:
            mock_results.append({
                "code": "bns_2023",
                "section": "378",
                "title": "Theft",
                "text": "Whoever, intending to take dishonestly any moveable property out of the possession of any person without that person's consent, moves that property in order to such taking, is said to commit theft.",
                "score": 0.85,
                "source": "mock_data"
            })
        
        if "murder" in question_lower or "punishment" in question_lower:
            mock_results.append({
                "code": "bns_2023",
                "section": "302",
                "title": "Punishment for murder",
                "text": "Whoever commits murder shall be punished with death, or imprisonment for life, and shall also be liable to fine.",
                "score": 0.92,
                "source": "mock_data"
            })
        
        if "robbery" in question_lower:
            mock_results.append({
                "code": "bns_2023",
                "section": "390",
                "title": "Robbery",
                "text": "In all robbery there is either theft or extortion. When theft is robbery: Theft is 'robbery' if, in order to the committing of the theft, or in committing the theft, or in carrying away or attempting to carry away property obtained by the theft, the offender, for that end, voluntarily causes or attempts to cause to any person death or hurt or wrongful restraint, or fear of instant death or of instant hurt, or of instant wrongful restraint.",
                "score": 0.88,
                "source": "mock_data"
            })
        
        if "defamation" in question_lower:
            mock_results.append({
                "code": "bns_2023",
                "section": "499",
                "title": "Defamation",
                "text": "Whoever, by words either spoken or intended to be read, or by signs or by visible representations, makes or publishes any imputation concerning any person intending to harm, or knowing or having reason to believe that such imputation will harm, the reputation of such person, is said, except in the cases hereinafter expected, to defame that person.",
                "score": 0.90,
                "source": "mock_data"
            })
        
        # If no specific matches, return a generic result
        if not mock_results:
            mock_results.append({
                "code": "bns_2023",
                "section": "1",
                "title": "Short title, commencement and application",
                "text": "This Act may be called the Bharatiya Nyaya Sanhita, 2023. It shall come into force on such date as the Central Government may, by notification in the Official Gazette, appoint.",
                "score": 0.70,
                "source": "mock_data"
            })
        
        return mock_results[:top_k]
