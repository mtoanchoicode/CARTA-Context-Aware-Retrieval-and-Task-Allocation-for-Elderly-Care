import json
from typing import Dict, List, Any, Set, Tuple
import os

class GraphRetriever:
    def __init__(self, enriched_graph_path: str):
        """
        Initialize the GraphRetriever
        
        Args:
            enriched_graph_path: Path to the enriched graph JSON file
        """
        self.graph_path = enriched_graph_path
        self.graph = None
        self.nodes = {}
        self.edges = []
        self.edge_map = {}  # For quick edge lookups
        
    def load_graph(self):
        """Load the enriched graph"""
        with open(self.graph_path, 'r', encoding='utf-8') as f:
            self.graph = json.load(f)
        
        self.nodes = self.graph['nodes']
        self.edges = self.graph['edges']
        
        # Build edge map for efficient traversal
        self._build_edge_map()
        
        print(f"✓ Loaded graph with {len(self.nodes)} nodes and {len(self.edges)} edges")
    
    def _build_edge_map(self):
        """Build a map of edges for efficient neighbor lookup"""
        self.edge_map = {}
        
        for edge in self.edges:
            source = edge['source']
            target = edge['target']
            relation = edge['relation']
            
            if source not in self.edge_map:
                self.edge_map[source] = []
            
            self.edge_map[source].append({
                'target': target,
                'relation': relation
            })
    
    def search_nodes_by_intent(self, intent: Dict[str, Any]) -> List[str]:
        """
        Search for candidate nodes based on intent
        
        Args:
            intent: Intent dictionary from QueryParser
            
        Returns:
            List of node IDs that match the intent
        """
        candidates = []
        
        desired_objects = intent.get('desired_objects', [])
        desired_locations = intent.get('desired_locations', [])
        keywords = intent.get('keywords', [])
        intent_category = intent.get('intent_category', '')
        constraints = intent.get('constraints', {})
        
        # Search through all nodes
        for node_id, node_data in self.nodes.items():
            score = 0
            
            # Match by object type
            object_type = node_data.get('object_type', '')
            if object_type.lower() in [obj.lower() for obj in desired_objects]:
                score += 10
            
            # Match by category
            node_category = node_data.get('category', '')
            if self._category_matches_intent(node_category, intent_category):
                score += 5
            
            # Match by affordances
            affordances = node_data.get('affordances', [])
            if self._affordances_match_intent(affordances, intent_category):
                score += 3
            
            # Match by effort level
            node_effort = node_data.get('effort_level', 'medium')
            desired_effort = constraints.get('effort_level', 'medium')
            if self._effort_compatible(node_effort, desired_effort):
                score += 2
            
            # Match by safety
            node_safety = node_data.get('safety', {}).get('risk_level', 'low')
            safety_sensitive = constraints.get('safety_sensitive', False)
            if safety_sensitive and node_safety == 'low':
                score += 2
            
            # Match by keywords
            for keyword in keywords:
                if keyword.lower() in object_type.lower():
                    score += 1
            
            # Add to candidates if score is high enough
            if score > 0:
                candidates.append((node_id, score, node_data))
        
        # Sort by score and return top candidates
        candidates.sort(key=lambda x: x[1], reverse=True)
        
        print(f"✓ Found {len(candidates)} candidate nodes")
        
        return candidates
    
    def _category_matches_intent(self, node_category: str, intent_category: str) -> bool:
        """Check if node category matches intent"""
        category_mapping = {
            'relax_rest': ['Furniture', 'Leisure', 'Appliance'],
            'prepare_food': ['Food', 'Kitchenware', 'Appliance', 'Utensil'],
            'clean_organize': ['Cleaning', 'Container'],
            'work_study': ['Furniture', 'Leisure'],
            'entertainment': ['Appliance', 'Leisure'],
            'eat_drink': ['Food', 'Utensil', 'Kitchenware'],
            'sleep': ['Furniture'],
        }
        
        relevant_categories = category_mapping.get(intent_category, [])
        return node_category in relevant_categories
    
    def _affordances_match_intent(self, affordances: List[str], intent_category: str) -> bool:
        """Check if affordances match intent"""
        intent_affordance_mapping = {
            'relax_rest': ['Sit', 'Relax', 'Watch', 'Read', 'Toggle'],
            'prepare_food': ['Cook', 'Slice', 'Heat', 'Fill', 'Pour', 'Pickup'],
            'clean_organize': ['Clean', 'Pickup', 'Place', 'Fill'],
            'entertainment': ['Watch', 'Read', 'Toggle', 'Play'],
            'eat_drink': ['Eat', 'Drink', 'Pour', 'Fill'],
        }
        
        relevant_affordances = intent_affordance_mapping.get(intent_category, [])
        return any(aff in affordances for aff in relevant_affordances)
    
    def _effort_compatible(self, node_effort: str, desired_effort: str) -> bool:
        """Check if node effort is compatible with desired effort"""
        effort_levels = {'low': 1, 'medium': 2, 'high': 3}
        node_level = effort_levels.get(node_effort, 2)
        desired_level = effort_levels.get(desired_effort, 2)
        
        # Node effort should be <= desired effort
        return node_level <= desired_level
    
    def expand_neighbors(self, node_ids: List[str], max_depth: int = 2) -> Dict[str, List[str]]:
        """
        Expand neighbors from given nodes using graph edges
        
        Args:
            node_ids: List of node IDs to expand from
            max_depth: Maximum depth for neighbor expansion
            
        Returns:
            Dictionary mapping relation types to related node IDs
        """
        related_nodes = {
            'on_top_of': [],
            'located_in': [],
            'controls': [],
            'nearby': []
        }
        
        visited = set()
        
        for node_id in node_ids:
            self._expand_from_node(node_id, related_nodes, visited, depth=0, max_depth=max_depth)
        
        print(f"✓ Expanded to {sum(len(v) for v in related_nodes.values())} related nodes")
        
        return related_nodes
    
    def _expand_from_node(self, node_id: str, related_nodes: Dict, visited: Set, depth: int, max_depth: int):
        """Recursively expand neighbors from a node"""
        if depth >= max_depth or node_id in visited:
            return
        
        visited.add(node_id)
        
        # Get outgoing edges
        if node_id in self.edge_map:
            for edge in self.edge_map[node_id]:
                target = edge['target']
                relation = edge['relation']
                
                if relation in related_nodes:
                    if target not in related_nodes[relation]:
                        related_nodes[relation].append(target)
                
                # Continue expansion
                self._expand_from_node(target, related_nodes, visited, depth + 1, max_depth)
        
        # Get incoming edges (reverse direction)
        for edge in self.edges:
            if edge['target'] == node_id:
                source = edge['source']
                relation = edge['relation']
                
                if relation in related_nodes:
                    if source not in related_nodes[relation] and source not in visited:
                        related_nodes[relation].append(source)
                        related_nodes['nearby'].append(source)
    
    def retrieve_objects(self, intent: Dict[str, Any]) -> Dict[str, Any]:
        """
        Main retrieval function: search nodes and expand neighbors
        
        Args:
            intent: Intent dictionary from QueryParser
            
        Returns:
            Retrieved objects dictionary
        """
        # Search for candidate nodes
        candidates = self.search_nodes_by_intent(intent)
        
        # Separate primary and secondary objects
        primary_objects = []
        secondary_objects = []
        locations = []
        
        for node_id, score, node_data in candidates[:10]:  # Top 10 candidates
            node_type = node_data.get('type', '')
            
            if score >= 10:  # High relevance
                if node_type == 'object':
                    primary_objects.append(node_id)
                elif node_type == 'location':
                    locations.append(node_id)
            elif score >= 5:  # Medium relevance
                if node_type == 'object':
                    secondary_objects.append(node_id)
        
        # Expand neighbors from primary objects
        if primary_objects:
            related_nodes = self.expand_neighbors(primary_objects, max_depth=2)
            
            # Add related objects to secondary
            for relation, nodes in related_nodes.items():
                for node_id in nodes:
                    if node_id not in primary_objects and node_id not in secondary_objects:
                        node_data = self.nodes.get(node_id, {})
                        if node_data.get('type') == 'object':
                            secondary_objects.append(node_id)
                        elif node_data.get('type') == 'location':
                            if node_id not in locations:
                                locations.append(node_id)
        
        # Extract location from primary objects if not found
        if not locations and primary_objects:
            for node_id in primary_objects:
                for edge in self.edges:
                    if edge['source'] == node_id and edge['relation'] == 'located_in':
                        loc = edge['target']
                        if loc not in locations:
                            locations.append(loc)
        
        # Build result
        result = {
            "primary": primary_objects[:5],  # Top 5 primary
            "secondary": secondary_objects[:5],  # Top 5 secondary
            "location": locations[0] if locations else "Kitchen"  # Default location
        }
        
        return result
    
    def format_full_output(self, intent: Dict[str, Any], retrieved_objects: Dict[str, Any]) -> Dict[str, Any]:
        """
        Format the complete output combining intent and retrieved objects
        
        Args:
            intent: Intent dictionary
            retrieved_objects: Retrieved objects dictionary
            
        Returns:
            Complete formatted output
        """
        output = {
            "intent": intent,
            "retrieved_objects": retrieved_objects,
            "constraints": intent.get('constraints', {})
        }
        
        return output
    
    def display_retrieval_results(self, retrieved_objects: Dict[str, Any]):
        """Display retrieval results"""
        print("\n" + "=" * 70)
        print("RETRIEVED OBJECTS")
        print("=" * 70)
        
        print(f"\nPrimary Objects:")
        for obj_id in retrieved_objects.get('primary', []):
            obj_data = self.nodes.get(obj_id, {})
            print(f"  - {obj_data.get('object_type', obj_id)}")
            print(f"    Category: {obj_data.get('category', 'N/A')}")
            print(f"    Affordances: {', '.join(obj_data.get('affordances', []))}")
        
        print(f"\nSecondary Objects:")
        for obj_id in retrieved_objects.get('secondary', []):
            obj_data = self.nodes.get(obj_id, {})
            print(f"  - {obj_data.get('object_type', obj_id)}")
        
        print(f"\nLocation: {retrieved_objects.get('location', 'N/A')}")
        print("=" * 70)


def main():
    """Test the graph retriever"""
    import sys
    from query_parser import QueryParser
    
    # Check for API key
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("ERROR: OPENAI_API_KEY environment variable not set!")
        sys.exit(1)
    
    # Load enriched graph
    try:
        retriever = GraphRetriever('enriched_environment_graph.json')
        retriever.load_graph()
    except FileNotFoundError:
        print("ERROR: enriched_environment_graph.json not found!")
        print("Please run enrich_graph.py first to generate the enriched graph.")
        sys.exit(1)
    
    # Initialize parser
    parser = QueryParser(api_key)
    
    # Test query
    test_query = "I feel exhausted and hungry"
    
    print("=" * 70)
    print("GRAPH RETRIEVAL TEST")
    print("=" * 70)
    print(f"\nQuery: '{test_query}'")
    
    # Parse intent
    print("\n[1] Parsing intent...")
    intent = parser.parse_query_to_intent(test_query)
    parser.display_intent(intent)
    
    # Retrieve objects
    print("\n[2] Retrieving objects from graph...")
    retrieved_objects = retriever.retrieve_objects(intent)
    retriever.display_retrieval_results(retrieved_objects)
    
    # Format full output
    print("\n[3] Formatting complete output...")
    full_output = retriever.format_full_output(intent, retrieved_objects)
    
    print("\n" + "=" * 70)
    print("COMPLETE OUTPUT")
    print("=" * 70)
    print(json.dumps(full_output, indent=2))
    
    # Save output
    with open('graph_retrieval_output.json', 'w', encoding='utf-8') as f:
        json.dump(full_output, f, indent=2)
    
    print(f"\n✓ Output saved to 'graph_retrieval_output.json'")


if __name__ == "__main__":
    main()