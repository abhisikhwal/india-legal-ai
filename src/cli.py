"""
Command Line Interface for Legal AI RAG System

Provides CLI access to the legal document processing and querying system.
"""

import argparse
import sys
import os
from pathlib import Path
from typing import Optional

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from legal_rag import LegalRAGSystem
from query_processor import QueryProcessor


def setup_environment() -> None:
    """Set up environment variables and paths."""
    # Set default environment variables if not set
    if "ENABLE_LLM_CALLS" not in os.environ:
        os.environ["ENABLE_LLM_CALLS"] = "false"
    if "ENABLE_VECTOR_BUILD" not in os.environ:
        os.environ["ENABLE_VECTOR_BUILD"] = "false"


def demo_mode() -> None:
    """Run the system in demo mode with mock data."""
    print("🚀 Legal AI RAG System - Demo Mode")
    print("=" * 50)
    
    # Initialize system in demo mode
    rag_system = LegalRAGSystem(demo_mode=True)
    query_processor = QueryProcessor(rag_system)
    
    # Show system info
    data_info = rag_system.get_data_info()
    print(f"📊 Mode: {data_info['mode']}")
    print(f"📚 Available Acts: {len(data_info['acts'])}")
    print(f"📄 Total Sections: {data_info['total_sections']}")
    print()
    
    # Demo queries
    demo_queries = [
        "What is the punishment for theft?",
        "Definition of robbery",
        "How long can a remand order last?",
        "What constitutes defamation?",
        "Minimum penalty for murder"
    ]
    
    print("🔍 Demo Queries:")
    print("-" * 30)
    
    for i, query in enumerate(demo_queries, 1):
        print(f"\n{i}. Query: {query}")
        result = query_processor.process_query(query, top_k=2)
        
        if result['success']:
            print(f"   ✅ Intent: {result['intent']}")
            print(f"   📄 Results: {len(result['results'])}")
            if result['results']:
                top_result = result['results'][0]
                print(f"   📋 Top: {top_result.get('title', 'N/A')}")
                print(f"   📜 Source: {top_result.get('code', 'N/A')} - {top_result.get('section', 'N/A')}")
        else:
            print(f"   ❌ Error: {result.get('error', 'Unknown error')}")
    
    print("\n✅ Demo completed successfully!")


def interactive_mode() -> None:
    """Run the system in interactive query mode."""
    print("🚀 Legal AI RAG System - Interactive Mode")
    print("=" * 50)
    print("Type 'quit' or 'exit' to stop")
    print()
    
    # Initialize system
    demo_mode = os.getenv("ENABLE_LLM_CALLS", "false").lower() != "true"
    rag_system = LegalRAGSystem(demo_mode=demo_mode)
    query_processor = QueryProcessor(rag_system)
    
    # Show system status
    data_info = rag_system.get_data_info()
    print(f"📊 Mode: {data_info['mode']}")
    print(f"📚 Available Acts: {len(data_info['acts'])}")
    print()
    
    while True:
        try:
            query = input("🔍 Enter your legal question: ").strip()
            
            if query.lower() in ['quit', 'exit', 'q']:
                print("👋 Goodbye!")
                break
            
            if not query:
                continue
            
            print("🔍 Processing...")
            result = query_processor.process_query(query, top_k=3)
            
            if result['success']:
                print(f"✅ Intent: {result['intent']}")
                print(f"📄 Found {len(result['results'])} results:")
                print()
                
                for i, res in enumerate(result['results'], 1):
                    print(f"{i}. {res.get('title', 'N/A')}")
                    print(f"   Source: {res.get('code', 'N/A')} - Section {res.get('section', 'N/A')}")
                    print(f"   Text: {res.get('text', 'N/A')[:200]}...")
                    print()
            else:
                print(f"❌ Error: {result.get('error', 'Unknown error')}")
            
            print("-" * 50)
            
        except KeyboardInterrupt:
            print("\n👋 Goodbye!")
            break
        except Exception as e:
            print(f"❌ Error: {e}")


def build_vectors() -> None:
    """Build the vector store from legal documents."""
    print("🔨 Building Vector Store")
    print("=" * 50)
    
    # Check if vector building is enabled
    if os.getenv("ENABLE_VECTOR_BUILD", "false").lower() != "true":
        print("⚠️ Vector building is disabled for safety.")
        print("Set ENABLE_VECTOR_BUILD=true to enable.")
        return
    
    # Initialize system
    rag_system = LegalRAGSystem(demo_mode=False)
    
    print("📚 Checking data availability...")
    data_info = rag_system.get_data_info()
    
    if data_info['mode'] == 'error':
        print(f"❌ Error: {data_info['status']}")
        return
    
    print(f"📄 Found {data_info['total_sections']} sections across {len(data_info['acts'])} acts")
    
    # Build vector store
    print("🔨 Building vector store...")
    success = rag_system.build_vector_store()
    
    if success:
        print("✅ Vector store built successfully!")
    else:
        print("❌ Failed to build vector store")


def serve_api() -> None:
    """Start the FastAPI server."""
    print("🌐 Starting Legal AI API Server")
    print("=" * 50)
    
    try:
        import uvicorn
        from api import app
        
        print("🚀 Starting server on http://localhost:8000")
        print("📖 API docs available at http://localhost:8000/docs")
        print("🛑 Press Ctrl+C to stop")
        print()
        
        uvicorn.run(app, host="0.0.0.0", port=8000)
        
    except ImportError:
        print("❌ FastAPI not installed. Install with: pip install fastapi uvicorn")
    except Exception as e:
        print(f"❌ Error starting server: {e}")


def test_system() -> None:
    """Run system tests."""
    print("🧪 Running System Tests")
    print("=" * 50)
    
    # Initialize system
    rag_system = LegalRAGSystem(demo_mode=True)
    query_processor = QueryProcessor(rag_system)
    
    # Test queries
    test_queries = [
        "What is theft?",
        "Punishment for murder",
        "Definition of robbery",
        "How to file a complaint",
        "Bail for theft"
    ]
    
    passed = 0
    total = len(test_queries)
    
    for query in test_queries:
        try:
            result = query_processor.process_query(query, top_k=1)
            if result['success'] and result['results']:
                print(f"✅ '{query}' → {result['intent']}")
                passed += 1
            else:
                print(f"❌ '{query}' → Failed")
        except Exception as e:
            print(f"❌ '{query}' → Error: {e}")
    
    print(f"\n📊 Test Results: {passed}/{total} passed")
    
    if passed == total:
        print("🎉 All tests passed!")
    else:
        print("⚠️ Some tests failed")


def main():
    """Main CLI entry point."""
    setup_environment()
    
    parser = argparse.ArgumentParser(
        description="Legal AI RAG System - Command Line Interface",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python -m src.cli --demo                    # Run demo mode
  python -m src.cli --interactive             # Interactive query mode
  python -m src.cli --build-vectors           # Build vector store
  python -m src.cli --serve                   # Start API server
  python -m src.cli --test                    # Run system tests
        """
    )
    
    parser.add_argument(
        "--demo", 
        action="store_true", 
        help="Run in demo mode with mock data"
    )
    
    parser.add_argument(
        "--interactive", "-i", 
        action="store_true", 
        help="Run in interactive query mode"
    )
    
    parser.add_argument(
        "--build-vectors", 
        action="store_true", 
        help="Build vector store from legal documents"
    )
    
    parser.add_argument(
        "--serve", 
        action="store_true", 
        help="Start FastAPI server"
    )
    
    parser.add_argument(
        "--test", 
        action="store_true", 
        help="Run system tests"
    )
    
    args = parser.parse_args()
    
    # Execute based on arguments
    if args.demo:
        demo_mode()
    elif args.interactive:
        interactive_mode()
    elif args.build_vectors:
        build_vectors()
    elif args.serve:
        serve_api()
    elif args.test:
        test_system()
    else:
        # Default to demo mode
        demo_mode()


if __name__ == "__main__":
    main()
