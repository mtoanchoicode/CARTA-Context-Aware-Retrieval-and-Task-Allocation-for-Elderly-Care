import os
import sys
import json
from query_parser import QueryParser
from graph_retriever import GraphRetriever
from task_generator import TaskGenerator, ResponseGenerator

def main():
    print("=" * 70)
    print("CARTA FRAMEWORK - SINGLE QUERY DEMO")
    print("=" * 70)

    # Check for API key
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("ERROR: OPENAI_API_KEY environment variable not set!")
        print("Please set it before running the demo.")
        sys.exit(1)

    print("\n[Initializing Modules...]")
    parser = QueryParser(api_key)
    task_gen = TaskGenerator(api_key)
    response_gen = ResponseGenerator(api_key)

    try:
        retriever = GraphRetriever('enriched_environment_graph.json')
        retriever.load_graph()
    except FileNotFoundError:
        print("ERROR: 'enriched_environment_graph.json' not found!")
        print("Please ensure you have generated the graph first.")
        sys.exit(1)

    # Example single query (you can change this!)
    test_query = "I'm exhausted and I just want to sit down and drink some water."

    print(f"\nUser Query: '{test_query}'")
    print("-" * 70)

    # Step 1: Parse intent
    print("\n[1/4] Parsing intent using LLM...")
    intent = parser.parse_query_to_intent(test_query)
    print(f"      -> Intent Category: {intent.get('intent_category')}")
    print(f"      -> Constraints: {intent.get('constraints')}")

    # Step 2: Retrieve objects from the graph
    print("\n[2/4] Retrieving feasible objects from Enriched Graph...")
    retrieved_objects = retriever.retrieve_objects(intent)
    
    # Extract just the object names for a cleaner print
    primary_objs = [obj["id"] for obj in retrieved_objects.get("primary_objects", [])]
    print(f"      -> Primary Objects found: {primary_objs}")

    # Step 3: Generate robot tasks
    print("\n[3/4] Generating robot task plan via Chain-of-Thought...")
    query_data = retriever.format_full_output(intent, retrieved_objects)
    task_list = task_gen.generate_tasks(query_data)
    task_gen.display_tasks(task_list)

    # Step 4: Generate human-friendly response
    print("\n[4/4] Generating empathetic response for the user...")
    friendly_response = response_gen.generate_friendly_response(test_query, task_list)
    response_gen.display_response(friendly_response)

    print("\n" + "=" * 70)
    print("DEMO COMPLETE")
    print("=" * 70)

if __name__ == "__main__":
    main()
