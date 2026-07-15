import json
import os
from openai import OpenAI
from typing import Dict, List, Any
import time

class GraphEnricher:
    def __init__(self, graph_file_path: str, api_key: str = None):
        """
        Initialize the GraphEnricher
        
        Args:
            graph_file_path: Path to the graph JSON file
            api_key: OpenAI API key (if None, will look for OPENAI_API_KEY env variable)
        """
        self.graph_file_path = graph_file_path
        self.api_key = api_key or os.getenv('OPENAI_API_KEY')
        self.client = OpenAI(api_key=self.api_key)
        self.graph = None
        self.enriched_nodes = {}
        
    def load_graph(self):
        """Load the graph from JSON file"""
        with open(self.graph_file_path, 'r', encoding='utf-8') as f:
            self.graph = json.load(f)
        print(f"Loaded graph with {len(self.graph['nodes'])} nodes")
        
    def create_enrichment_prompt(self, node_id: str, node_data: Dict) -> str:
        """
        Create a prompt for OpenAI to enrich node information
        
        Args:
            node_id: The node identifier
            node_data: The node data dictionary
            
        Returns:
            Prompt string for OpenAI
        """
        object_type = node_data.get('object_type', 'unknown')
        node_type = node_data.get('type', 'unknown')
        materials = node_data.get('material', [])
        affordance_candidates = node_data.get('affordance_candidates', [])
        
        prompt = f"""You are an expert in household objects and human-object interactions. 
Analyze the following object and provide enriched information in JSON format.

Object Information:
- Node ID: {node_id}
- Object Type: {object_type}
- Node Type: {node_type}
- Materials: {', '.join(materials) if materials else 'Not specified'}
- Affordance Candidates: {', '.join(affordance_candidates) if affordance_candidates else 'Not specified'}

Please provide the following enriched information in STRICT JSON format (no markdown, no code blocks):

{{
  "node_id": "{node_id}",
  "category": "string (choose from: Food, Kitchenware, Appliance, Furniture, Leisure, Cleaning, Container, Utensil, Decor, Other)",
  "affordances": ["list of practical actions users can do with this object"],
  "effort_level": "string (low/medium/high - how much effort to interact with this object)",
  "safety": {{
    "risk_level": "string (low/medium/high)",
    "warnings": ["list of safety warnings if any, empty array if none"]
  }},
  "usage_guidelines": ["list of practical usage guidelines and tips"]
}}

Important:
- Affordances should be practical, actionable verbs (e.g., "Eat", "Cook", "Clean", "Open")
- Usage guidelines should be specific and helpful
- Consider the object's materials and type when determining safety
- Return ONLY the JSON object, no additional text or markdown formatting"""

        return prompt
    
    def enrich_node_with_gpt(self, node_id: str, node_data: Dict) -> Dict:
        """
        Use OpenAI GPT to enrich a single node
        
        Args:
            node_id: The node identifier
            node_data: The node data dictionary
            
        Returns:
            Enriched node data dictionary
        """
        # Skip non-object nodes (like locations, receptacles without specific items)
        if node_data.get('type') in ['location']:
            return None
            
        try:
            prompt = self.create_enrichment_prompt(node_id, node_data)
            
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",  # or "gpt-4o" for better quality
                messages=[
                    {"role": "system", "content": "You are a helpful assistant that provides structured information about household objects in JSON format. Always return valid JSON without markdown formatting."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=500
            )
            
            # Extract the response
            content = response.choices[0].message.content.strip()
            
            # Remove markdown code blocks if present
            if content.startswith('```json'):
                content = content[7:]
            elif content.startswith('```'):
                content = content[3:]
            if content.endswith('```'):
                content = content[:-3]
            content = content.strip()
            
            # Parse JSON
            enriched_data = json.loads(content)
            
            # Merge with original node data
            enriched_node = {**node_data, **enriched_data}
            
            print(f"✓ Enriched: {node_id}")
            return enriched_node
            
        except json.JSONDecodeError as e:
            print(f"✗ JSON parsing error for {node_id}: {e}")
            print(f"  Response content: {content[:200]}...")
            return node_data  # Return original data if parsing fails
            
        except Exception as e:
            print(f"✗ Error enriching {node_id}: {e}")
            return node_data  # Return original data if enrichment fails
    
    def enrich_all_nodes(self, batch_size: int = 10, delay: float = 0.5):
        """
        Enrich all nodes in the graph
        
        Args:
            batch_size: Number of nodes to process before a longer pause
            delay: Delay between API calls in seconds
        """
        if self.graph is None:
            self.load_graph()
        
        nodes = self.graph['nodes']
        total = len(nodes)
        processed = 0
        
        print(f"\nStarting enrichment of {total} nodes...")
        print("=" * 60)
        
        for idx, (node_id, node_data) in enumerate(nodes.items(), 1):
            enriched = self.enrich_node_with_gpt(node_id, node_data)
            
            if enriched:
                self.enriched_nodes[node_id] = enriched
            else:
                self.enriched_nodes[node_id] = node_data
            
            processed += 1
            
            # Progress update
            if processed % 10 == 0:
                print(f"Progress: {processed}/{total} ({(processed/total)*100:.1f}%)")
            
            # Rate limiting
            time.sleep(delay)
            
            # Longer pause after each batch
            if processed % batch_size == 0 and processed < total:
                print(f"Batch complete. Pausing for 2 seconds...")
                time.sleep(2)
        
        print("=" * 60)
        print(f"✓ Enrichment complete! Processed {processed} nodes")
    
    def save_enriched_graph(self, output_path: str):
        """
        Save the enriched graph to a JSON file
        
        Args:
            output_path: Path to save the enriched graph
        """
        enriched_graph = {
            'nodes': self.enriched_nodes,
            'edges': self.graph['edges']
        }
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(enriched_graph, f, indent=2)
        
        print(f"\n✓ Enriched graph saved to: {output_path}")
        
        return enriched_graph
    
    def get_statistics(self):
        """Print statistics about the enriched graph"""
        if not self.enriched_nodes:
            print("No enriched nodes yet!")
            return
        
        categories = {}
        effort_levels = {}
        risk_levels = {}
        
        for node_id, node_data in self.enriched_nodes.items():
            # Count categories
            category = node_data.get('category', 'Unknown')
            categories[category] = categories.get(category, 0) + 1
            
            # Count effort levels
            effort = node_data.get('effort_level', 'Unknown')
            effort_levels[effort] = effort_levels.get(effort, 0) + 1
            
            # Count risk levels
            safety = node_data.get('safety', {})
            risk = safety.get('risk_level', 'Unknown')
            risk_levels[risk] = risk_levels.get(risk, 0) + 1
        
        print("\n" + "=" * 60)
        print("ENRICHED GRAPH STATISTICS")
        print("=" * 60)
        
        print(f"\nTotal Enriched Nodes: {len(self.enriched_nodes)}")
        
        print("\nCategories:")
        for category, count in sorted(categories.items(), key=lambda x: x[1], reverse=True):
            print(f"  {category}: {count}")
        
        print("\nEffort Levels:")
        for effort, count in sorted(effort_levels.items()):
            print(f"  {effort}: {count}")
        
        print("\nRisk Levels:")
        for risk, count in sorted(risk_levels.items()):
            print(f"  {risk}: {count}")
        
        print("=" * 60)
    
    def display_sample_enriched_nodes(self, num_samples: int = 3):
        """
        Display sample enriched nodes
        
        Args:
            num_samples: Number of sample nodes to display
        """
        print("\n" + "=" * 60)
        print("SAMPLE ENRICHED NODES")
        print("=" * 60)
        
        # Filter only object type nodes for better examples
        object_nodes = {k: v for k, v in self.enriched_nodes.items() 
                       if v.get('type') == 'object'}
        
        samples = list(object_nodes.items())[:num_samples]
        
        for node_id, node_data in samples:
            print(f"\n--- {node_id} ---")
            print(json.dumps(node_data, indent=2))
        
        print("=" * 60)


def main():
    """Main execution function"""
    import sys
    
    # Configuration
    GRAPH_INPUT_FILE = 'environment_graph.json'
    ENRICHED_OUTPUT_FILE = 'enriched_environment_graph.json'
    
    # Check for API key
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("ERROR: OPENAI_API_KEY environment variable not set!")
        print("Please set it with: export OPENAI_API_KEY='your-api-key-here'")
        sys.exit(1)
    
    # Initialize enricher
    print("Initializing Graph Enricher...")
    enricher = GraphEnricher(GRAPH_INPUT_FILE, api_key)
    
    # Load graph
    enricher.load_graph()
    
    # Enrich all nodes
    enricher.enrich_all_nodes(batch_size=10, delay=0.5)
    
    # Save enriched graph
    enricher.save_enriched_graph(ENRICHED_OUTPUT_FILE)
    
    # Display statistics
    enricher.get_statistics()
    
    # Display sample enriched nodes
    enricher.display_sample_enriched_nodes(num_samples=5)
    
    print("\n✓ All done! Your enriched graph is ready to use.")


if __name__ == "__main__":
    main()