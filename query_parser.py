import json
import os
from openai import OpenAI
from typing import Dict, List, Any, Optional

class QueryParser:
    def __init__(self, api_key: str = None):
        """
        Initialize the QueryParser
        
        Args:
            api_key: OpenAI API key (if None, will look for OPENAI_API_KEY env variable)
        """
        self.api_key = api_key or os.getenv('OPENAI_API_KEY')
        self.client = OpenAI(api_key=self.api_key)
        
    def create_intent_extraction_prompt(self, query: str) -> str:
        """
        Create a prompt for extracting intent from user query
        
        Args:
            query: User's natural language query
            
        Returns:
            Prompt string for LLM
        """
        prompt = f"""You are an expert in understanding human needs and intents in a home environment.

Analyze the following user query and extract the intent in a structured format.

User Query: "{query}"

Based on this query, determine:
1. The primary goal/intent
2. The emotional or physical state
3. What objects or locations would be needed
4. Any constraints (effort level, safety concerns, time sensitivity)

Available intent categories:
- relax_rest: User wants to relax or rest
- prepare_food: User wants to cook or prepare food
- clean_organize: User wants to clean or organize
- work_study: User wants to work or study
- entertainment: User wants entertainment
- sleep: User wants to sleep
- eat_drink: User wants to eat or drink
- socialize: User wants to socialize or host
- exercise: User wants to exercise
- other: Other intents

Available effort preferences:
- low: Minimal effort, user is tired or wants easy tasks
- medium: Moderate effort acceptable
- high: User has energy for complex tasks

Available safety sensitivities:
- true: User needs extra safety (tired, impaired, children present)
- false: Normal safety considerations

Provide the output in STRICT JSON format (no markdown, no code blocks):

{{
  "intent_category": "category from list above",
  "goal_description": "brief description of what user wants to achieve",
  "user_state": {{
    "physical": "tired/energetic/neutral/hungry/etc",
    "emotional": "stressed/relaxed/happy/neutral/etc"
  }},
  "desired_objects": ["list of object types user might need"],
  "desired_locations": ["list of location types user might need"],
  "constraints": {{
    "effort_level": "low/medium/high",
    "safety_sensitive": true/false,
    "time_sensitive": true/false,
    "quiet_needed": true/false
  }},
  "keywords": ["key words from the query"]
}}

Return ONLY the JSON object, no additional text."""

        return prompt
    
    def parse_query_to_intent(self, query: str) -> Dict[str, Any]:
        """
        Parse natural language query into structured intent
        
        Args:
            query: User's natural language query
            
        Returns:
            Intent dictionary
        """
        try:
            prompt = self.create_intent_extraction_prompt(query)
            
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {
                        "role": "system", 
                        "content": "You are a helpful assistant that understands user intents and returns structured JSON. Always return valid JSON without markdown formatting."
                    },
                    {
                        "role": "user", 
                        "content": prompt
                    }
                ],
                temperature=0.3,
                max_tokens=600
            )
            
            # Extract response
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
            intent = json.loads(content)
            
            print(f"✓ Intent extracted successfully")
            return intent
            
        except json.JSONDecodeError as e:
            print(f"✗ JSON parsing error: {e}")
            print(f"  Response: {content[:200]}...")
            # Return default intent
            return self._default_intent(query)
            
        except Exception as e:
            print(f"✗ Error parsing query: {e}")
            return self._default_intent(query)
    
    def _default_intent(self, query: str) -> Dict[str, Any]:
        """Return a default intent structure when parsing fails"""
        return {
            "intent_category": "other",
            "goal_description": query,
            "user_state": {
                "physical": "neutral",
                "emotional": "neutral"
            },
            "desired_objects": [],
            "desired_locations": [],
            "constraints": {
                "effort_level": "medium",
                "safety_sensitive": False,
                "time_sensitive": False,
                "quiet_needed": False
            },
            "keywords": query.split()
        }
    
    def display_intent(self, intent: Dict[str, Any]):
        """
        Display the extracted intent in a readable format
        
        Args:
            intent: Intent dictionary
        """
        print("\n" + "=" * 70)
        print("EXTRACTED INTENT")
        print("=" * 70)
        print(f"Category: {intent.get('intent_category')}")
        print(f"Goal: {intent.get('goal_description')}")
        print(f"\nUser State:")
        print(f"  Physical: {intent.get('user_state', {}).get('physical')}")
        print(f"  Emotional: {intent.get('user_state', {}).get('emotional')}")
        print(f"\nDesired Objects: {', '.join(intent.get('desired_objects', []))}")
        print(f"Desired Locations: {', '.join(intent.get('desired_locations', []))}")
        print(f"\nConstraints:")
        for key, value in intent.get('constraints', {}).items():
            print(f"  {key}: {value}")
        print(f"\nKeywords: {', '.join(intent.get('keywords', []))}")
        print("=" * 70)


def main():
    """Test the query parser"""
    import sys
    
    # Check for API key
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("ERROR: OPENAI_API_KEY environment variable not set!")
        print("Please set it with: export OPENAI_API_KEY='your-api-key-here'")
        sys.exit(1)
    
    # Initialize parser
    parser = QueryParser(api_key)
    
    # Test queries
    test_queries = [
        "I'm tired after a hardworking day.",
        "I'm hungry and want to make dinner",
        "The kitchen is a mess, I need to clean it",
        "I want to watch a movie and relax",
        "Help me prepare breakfast for my kids"
    ]
    
    print("=" * 70)
    print("QUERY PARSER TEST")
    print("=" * 70)
    
    results = []
    
    for query in test_queries:
        print(f"\n\n{'='*70}")
        print(f"Query: '{query}'")
        print('='*70)
        
        intent = parser.parse_query_to_intent(query)
        parser.display_intent(intent)
        
        results.append({
            "query": query,
            "intent": intent
        })
    
    # Save results
    with open('query_intent_results.json', 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2)
    
    print(f"\n\n✓ Results saved to 'query_intent_results.json'")


if __name__ == "__main__":
    main()