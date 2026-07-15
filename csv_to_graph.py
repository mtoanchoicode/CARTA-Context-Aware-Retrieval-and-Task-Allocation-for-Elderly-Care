import csv
import json
from typing import Dict, List, Any

class EnvironmentGraphGenerator:
    def __init__(self, csv_file_path: str):
        self.csv_file_path = csv_file_path
        self.nodes = {}
        self.edges = []
        
    def extract_coordination(self, object_id: str) -> str:
        """Extract coordination from objectId format: ObjectType|x|y|z"""
        parts = object_id.split('|')
        if len(parts) >= 4:
            return f"|{parts[1]}|{parts[2]}|{parts[3]}"
        return ""
    
    def determine_affordances(self, obj_type: str, properties: Dict) -> List[str]:
        """Determine affordance candidates based on object type and properties"""
        affordances = []
        
        # Common affordances based on object type
        affordance_map = {
            'Apple': ['Pickup', 'Slice', 'Eat', 'Cook'],
            'Book': ['Pickup', 'Read', 'Open'],
            'Bottle': ['Pickup', 'Fill', 'Pour', 'Open'],
            'Bowl': ['Pickup', 'Fill', 'Pour'],
            'Bread': ['Pickup', 'Slice', 'Eat', 'Cook'],
            'ButterKnife': ['Pickup', 'Slice'],
            'Cup': ['Pickup', 'Fill', 'Pour'],
            'DishSponge': ['Pickup', 'Clean'],
            'Egg': ['Pickup', 'Crack', 'Cook', 'Slice'],
            'Fork': ['Pickup', 'Eat'],
            'Kettle': ['Pickup', 'Fill', 'Pour', 'Heat'],
            'Knife': ['Pickup', 'Slice', 'Cut'],
            'Lettuce': ['Pickup', 'Slice', 'Eat'],
            'Mug': ['Pickup', 'Fill', 'Pour'],
            'Pan': ['Pickup', 'Cook', 'Heat'],
            'PaperTowelRoll': ['Pickup', 'Tear', 'Clean'],
            'PepperShaker': ['Pickup', 'Shake', 'Season'],
            'Plate': ['Pickup', 'Place'],
            'Pot': ['Pickup', 'Cook', 'Fill', 'Heat'],
            'Potato': ['Pickup', 'Slice', 'Cook'],
            'SaltShaker': ['Pickup', 'Shake', 'Season'],
            'SoapBottle': ['Pickup', 'Pour', 'Clean'],
            'Spatula': ['Pickup', 'Flip', 'Cook'],
            'Spoon': ['Pickup', 'Stir', 'Eat'],
            'Tomato': ['Pickup', 'Slice', 'Eat', 'Cook'],
            'WineBottle': ['Pickup', 'Pour', 'Open'],
            'CreditCard': ['Pickup'],
            'Statue': ['Pickup', 'Display'],
            'Vase': ['Pickup', 'Fill', 'Display'],
        }
        
        # Get base affordances
        affordances = affordance_map.get(obj_type, ['Pickup'])
        
        # Add property-based affordances
        if properties.get('pickupable') == 'true':
            if 'Pickup' not in affordances:
                affordances.insert(0, 'Pickup')
        
        if properties.get('openable') == 'true':
            if 'Open' not in affordances:
                affordances.append('Open')
                
        if properties.get('toggleable') == 'true':
            if 'Toggle' not in affordances:
                affordances.append('Toggle')
                
        if properties.get('sliceable') == 'true':
            if 'Slice' not in affordances:
                affordances.append('Slice')
                
        if properties.get('cookable') == 'true':
            if 'Cook' not in affordances:
                affordances.append('Cook')
                
        if properties.get('canFillWithLiquid') == 'true':
            if 'Fill' not in affordances:
                affordances.append('Fill')
        
        return affordances
    
    def parse_materials(self, materials_str: str) -> List[str]:
        """Parse the salientMaterials field into a list"""
        if not materials_str or materials_str == '':
            return []
        return [m.strip() for m in materials_str.split(',')]
    
    def generate_nodes(self, rows: List[Dict]):
        """Generate nodes from CSV rows"""
        # Add Kitchen location node
        self.nodes['Kitchen'] = {'type': 'location'}
        
        for row in rows:
            obj_type = row['objectType']
            obj_id = row['objectId']
            coordination = self.extract_coordination(obj_id)
            
            # Create node based on object characteristics
            if row['receptacle'] == 'true' or obj_type in ['CounterTop', 'Cabinet', 'Drawer', 
                                                             'Shelf', 'Sink', 'SinkBasin', 'Fridge',
                                                             'StoveBurner', 'Floor', 'GarbageCan']:
                # Receptacle node
                node_key = f"{obj_type}{coordination}" if coordination else obj_type
                self.nodes[node_key] = {
                    'type': 'receptacle',
                    'object_type': obj_type,
                    'coordination': coordination
                }
                
            elif obj_type in ['Microwave', 'Toaster', 'CoffeeMachine', 'Faucet', 
                              'LightSwitch', 'StoveKnob']:
                # Appliance/Device node
                node_key = f"{obj_type}{coordination}" if coordination else obj_type
                self.nodes[node_key] = {
                    'type': 'device',
                    'object_type': obj_type,
                    'coordination': coordination,
                    'toggleable': row['toggleable'] == 'true',
                    'is_toggled': row['isToggled'] == 'true'
                }
                
            elif row['pickupable'] == 'true' or obj_type in ['Apple', 'Book', 'Bottle', 'Bowl',
                                                               'Bread', 'ButterKnife', 'Cup', 
                                                               'DishSponge', 'Egg', 'Fork', 'Kettle',
                                                               'Knife', 'Lettuce', 'Mug', 'Pan',
                                                               'PaperTowelRoll', 'PepperShaker', 
                                                               'Plate', 'Pot', 'Potato', 'SaltShaker',
                                                               'SoapBottle', 'Spatula', 'Spoon',
                                                               'Tomato', 'WineBottle', 'CreditCard',
                                                               'Statue', 'Vase']:
                # Object node
                node_key = f"{obj_type}{coordination}"
                materials = self.parse_materials(row['salientMaterials'])
                affordances = self.determine_affordances(obj_type, row)
                
                self.nodes[node_key] = {
                    'type': 'object',
                    'object_type': obj_type,
                    'coordination': coordination,
                    'affordance_candidates': affordances,
                    'material': materials
                }
            else:
                # Other static objects (furniture, etc.)
                node_key = f"{obj_type}{coordination}" if coordination else obj_type
                self.nodes[node_key] = {
                    'type': 'static_object',
                    'object_type': obj_type,
                    'coordination': coordination
                }
    
    def parse_coordinates(self, coordination: str) -> tuple:
        """
        Parse coordination string to extract X and Y values
        
        Args:
            coordination: String in format "|x|y|z"
            
        Returns:
            Tuple of (x, y) as floats, or (None, None) if parsing fails
        """
        try:
            if not coordination:
                return (None, None)
            
            parts = coordination.split('|')
            if len(parts) >= 3:
                x = float(parts[1])
                y = float(parts[2])
                return (x, y)
        except (ValueError, IndexError):
            pass
        
        return (None, None)
    
    def calculate_distance(self, coord1: str, coord2: str) -> float:
        """
        Calculate Euclidean distance between two objects using X and Y coordinates
        
        Args:
            coord1: First coordination string "|x|y|z"
            coord2: Second coordination string "|x|y|z"
            
        Returns:
            Distance as float, or float('inf') if calculation fails
        """
        x1, y1 = self.parse_coordinates(coord1)
        x2, y2 = self.parse_coordinates(coord2)
        
        if x1 is None or x2 is None:
            return float('inf')
        
        # Euclidean distance using only X and Y (ignoring Z)
        distance = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5
        return distance
    
    def generate_edges(self, rows: List[Dict], nearby_threshold: float = 0.5):
        """
        Generate edges from CSV rows
        
        Args:
            rows: List of CSV row dictionaries
            nearby_threshold: Distance threshold for 'nearby' edges (default: 1.0 units)
        """
        # Build a mapping of node_key to coordination for proximity checking
        node_coordinates = {}
        
        for row in rows:
            obj_type = row['objectType']
            obj_id = row['objectId']
            coordination = self.extract_coordination(obj_id)
            
            # Determine node key
            if row['receptacle'] == 'true' or obj_type in ['CounterTop', 'Cabinet', 'Drawer', 
                                                             'Shelf', 'Sink', 'SinkBasin', 'Fridge',
                                                             'StoveBurner', 'Floor', 'GarbageCan',
                                                             'Microwave', 'Toaster', 'CoffeeMachine']:
                node_key = f"{obj_type}{coordination}" if coordination else obj_type
            else:
                node_key = f"{obj_type}{coordination}"
            
            if coordination:
                node_coordinates[node_key] = coordination
        
        # Generate edges for each row
        for row in rows:
            obj_type = row['objectType']
            obj_id = row['objectId']
            coordination = self.extract_coordination(obj_id)
            
            # Determine source node key
            if row['receptacle'] == 'true' or obj_type in ['CounterTop', 'Cabinet', 'Drawer', 
                                                             'Shelf', 'Sink', 'SinkBasin', 'Fridge',
                                                             'StoveBurner', 'Floor', 'GarbageCan',
                                                             'Microwave', 'Toaster', 'CoffeeMachine']:
                source = f"{obj_type}{coordination}" if coordination else obj_type
            else:
                source = f"{obj_type}{coordination}"
            
            # Add parent receptacle relationship
            parent_receptacles = row['parentReceptacles']
            if parent_receptacles and parent_receptacles != '':
                # Parse parent receptacles (can be multiple, comma-separated)
                parents = [p.strip() for p in parent_receptacles.split(',')]
                for parent in parents:
                    if parent:
                        # Extract parent coordination
                        parent_coord = self.extract_coordination(parent)
                        parent_type = parent.split('|')[0]
                        parent_key = f"{parent_type}{parent_coord}" if parent_coord else parent_type
                        
                        self.edges.append({
                            'source': source,
                            'coordination': coordination,
                            'relation': 'on_top_of',  # or 'inside_of' depending on receptacle type
                            'target': parent_key
                        })
            
            # Add controlled objects relationship (for devices)
            controlled_objects = row['controlledObjects']
            if controlled_objects and controlled_objects != '':
                controllers = [c.strip() for c in controlled_objects.split(',')]
                for controlled in controllers:
                    if controlled:
                        controlled_coord = self.extract_coordination(controlled)
                        controlled_type = controlled.split('|')[0]
                        controlled_key = f"{controlled_type}{controlled_coord}" if controlled_coord else controlled_type
                        
                        self.edges.append({
                            'source': source,
                            'coordination': coordination,
                            'relation': 'controls',
                            'target': controlled_key
                        })
        
        # Generate proximity-based 'nearby' edges
        print(f"\nGenerating proximity-based 'nearby' edges (threshold: {nearby_threshold} units)...")
        nearby_count = 0
        
        node_keys = list(node_coordinates.keys())
        for i, source_key in enumerate(node_keys):
            source_coord = node_coordinates[source_key]
            
            for target_key in node_keys[i+1:]:  # Only check pairs once
                target_coord = node_coordinates[target_key]
                
                # Calculate distance
                distance = self.calculate_distance(source_coord, target_coord)
                
                # If within threshold, add bidirectional 'nearby' edges
                if distance <= nearby_threshold:
                    # Edge from source to target
                    self.edges.append({
                        'source': source_key,
                        'coordination': source_coord,
                        'relation': 'nearby',
                        'target': target_key,
                        'distance': round(distance, 4)
                    })
                    
                    # Edge from target to source (bidirectional)
                    self.edges.append({
                        'source': target_key,
                        'coordination': target_coord,
                        'relation': 'nearby',
                        'target': source_key,
                        'distance': round(distance, 4)
                    })
                    
                    nearby_count += 2
        
        print(f"✓ Added {nearby_count} 'nearby' edges")
    
    def read_csv_and_generate_graph(self) -> Dict[str, Any]:
        """Main function to read CSV and generate graph"""
        rows = []
        
        with open(self.csv_file_path, 'r', encoding='utf-8') as csvfile:
            reader = csv.DictReader(csvfile)
            for row in reader:
                rows.append(row)
        
        # Generate nodes and edges
        self.generate_nodes(rows)
        self.generate_edges(rows)
        
        return {
            'nodes': self.nodes,
            'edges': self.edges
        }
    
    def save_graph_to_json(self, output_path: str):
        """Save the generated graph to a JSON file"""
        graph = self.read_csv_and_generate_graph()
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(graph, f, indent=2)
        
        print(f"Graph successfully saved to {output_path}")
        print(f"Total nodes: {len(graph['nodes'])}")
        print(f"Total edges: {len(graph['edges'])}")
        
        return graph


# Example usage
if __name__ == "__main__":
    # Initialize the generator
    generator = EnvironmentGraphGenerator('object_ai2thor_floor_1.csv')
    
    # Generate and save the graph
    graph = generator.save_graph_to_json('environment_graph.json')
    
    # Print sample nodes
    print("\n--- Sample Nodes ---")
    for i, (node_id, node_data) in enumerate(list(graph['nodes'].items())[:5]):
        print(f"{node_id}: {node_data}")
    
    # Print sample edges
    print("\n--- Sample Edges ---")
    for edge in graph['edges'][:10]:
        print(edge)