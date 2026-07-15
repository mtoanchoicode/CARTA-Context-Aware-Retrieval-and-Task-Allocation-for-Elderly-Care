import json
import os
from openai import OpenAI
from typing import Dict, List, Any
import csv

class TaskGenerator:
    def __init__(self, api_key: str = None):
        """
        Initialize the TaskGenerator
        
        Args:
            api_key: OpenAI API key (if None, will look for OPENAI_API_KEY env variable)
        """
        self.api_key = api_key or os.getenv('OPENAI_API_KEY')
        self.client = OpenAI(api_key=self.api_key)
    
    def create_task_generation_prompt(self, query_data: Dict[str, Any]) -> str:
        """
        Create a prompt for generating tasks based on intent and retrieved objects
        
        Args:
            query_data: Complete query data with intent and retrieved objects
            
        Returns:
            Prompt string for LLM
        """
        intent = query_data.get('intent', {})
        retrieved = query_data.get('retrieved_objects', {})
        constraints = query_data.get('constraints', {})
        
        primary_objects = retrieved.get('primary', [])
        secondary_objects = retrieved.get('secondary', [])
        location = retrieved.get('location', 'Unknown')
        
        prompt = f"""You are an expert task planner for home automation and assistance.

Based on the user's intent and available objects, generate a structured task list of 3 task for the Robot to help them (not task for user to do).

User Intent:
- Category: {intent.get('intent_category')}
- Goal: {intent.get('goal_description')}
- User State: Physical={intent.get('user_state', {}).get('physical')}, Emotional={intent.get('user_state', {}).get('emotional')}

Available Objects:
- Primary Objects: {', '.join(primary_objects) if primary_objects else 'None'}
- Secondary Objects: {', '.join(secondary_objects) if secondary_objects else 'None'}
- Location: {location}

Constraints:
- Effort Level: {constraints.get('effort_level')}
- Safety Sensitive: {constraints.get('safety_sensitive')}
- Time Sensitive: {constraints.get('time_sensitive')}

Generate a task list that:
1. Addresses the user's goal
2. Uses the available objects appropriately
3. Respects the constraints (especially effort level)
4. Includes preparatory tasks (e.g., opening doors, cleaning)
5. Orders tasks logically
6. Considers safety

Return the output in STRICT JSON format (no markdown, no code blocks):

{{
  "goal": "brief goal summary",
  "tasks": [
    {{
      "task_id": 1,
      "description": "detailed task description",
      "related_objects": ["list of object IDs from available objects"],
      "effort": "low/medium/high",
      "safety_notes": "optional safety notes"
    }}
  ],
  "estimated_duration": "time estimate in minutes",
  "success_criteria": "how to know when goal is achieved"
}}

Important:
- Order tasks logically (preparation → main action → completion)
- Use actual object IDs from the available objects list
- Keep effort level aligned with user's constraints
- Include safety notes for any risky tasks
- Be practical and actionable

Return ONLY the JSON object, no additional text."""

        return prompt
    
    def generate_tasks(self, query_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate tasks based on intent and retrieved objects
        
        Args:
            query_data: Complete query data with intent and retrieved objects
            
        Returns:
            Task list dictionary
        """
        try:
            prompt = self.create_task_generation_prompt(query_data)
            
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {
                        "role": "system",
                        "content": "You are a helpful task planning assistant that generates structured task lists in JSON format. Always return valid JSON without markdown formatting."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.4,
                max_tokens=800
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
            task_list = json.loads(content)
            
            print(f"✓ Generated {len(task_list.get('tasks', []))} tasks")
            return task_list
            
        except json.JSONDecodeError as e:
            print(f"✗ JSON parsing error: {e}")
            print(f"  Response: {content[:200]}...")
            return self._default_tasks()
            
        except Exception as e:
            print(f"✗ Error generating tasks: {e}")
            return self._default_tasks()
    
    def _default_tasks(self) -> Dict[str, Any]:
        """Return default task structure when generation fails"""
        return {
            "goal": "assist_user",
            "tasks": [
                {
                    "task_id": 1,
                    "description": "Assess the situation",
                    "related_objects": [],
                    "effort": "low",
                    "safety_notes": ""
                }
            ],
            "estimated_duration": "5 minutes",
            "success_criteria": "User needs addressed"
        }
    
    def display_tasks(self, task_list: Dict[str, Any]):
        """
        Display generated tasks in a readable format
        
        Args:
            task_list: Task list dictionary
        """
        print("\n" + "=" * 70)
        print("GENERATED TASK LIST")
        print("=" * 70)
        print(f"Goal: {task_list.get('goal')}")
        print(f"Estimated Duration: {task_list.get('estimated_duration')}")
        print(f"Success Criteria: {task_list.get('success_criteria')}")
        print("\nTasks:")
        print("-" * 70)
        
        for task in task_list.get('tasks', []):
            print(f"\nTask {task.get('task_id')}:")
            print(f"  Description: {task.get('description')}")
            print(f"  Related Objects: {', '.join(task.get('related_objects', []))}")
            print(f"  Effort: {task.get('effort', 'N/A')}")
            if task.get('safety_notes'):
                print(f"  Safety: {task.get('safety_notes')}")
        
        print("=" * 70)


class ResponseGenerator:
    def __init__(self, api_key: str = None):
        """
        Initialize the ResponseGenerator
        
        Args:
            api_key: OpenAI API key
        """
        self.api_key = api_key or os.getenv('OPENAI_API_KEY')
        self.client = OpenAI(api_key=self.api_key)
    
    def generate_friendly_response(self, original_query: str, task_list: Dict[str, Any]) -> str:
        """
        Generate a friendly, empathetic response to the user
        
        Args:
            original_query: User's original query
            task_list: Generated task list
            
        Returns:
            Friendly response string
        """
        try:
            tasks_summary = "\n".join([
                f"- {task.get('description')}"
                for task in task_list.get('tasks', [])
            ])
            
            prompt = f"""You are a caring and helpful home assistant. 

The user said: "{original_query}"

You have created the following plan for other ROBOT to help them:
{tasks_summary}

Generate a warm, empathetic response that:
1. Acknowledges their situation/feelings
2. Briefly explains what you'll help them with
3. Makes them feel cared for and supported
4. Is conversational and friendly (not robotic)

Keep it concise (2-3 sentences).

Return ONLY the response text, no JSON, no quotes."""

            response = self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {
                        "role": "system",
                        "content": "You are a warm, empathetic home assistant that cares about the user's wellbeing."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.7,
                max_tokens=150
            )
            
            friendly_response = response.choices[0].message.content.strip()
            
            # Remove quotes if present
            if friendly_response.startswith('"') and friendly_response.endswith('"'):
                friendly_response = friendly_response[1:-1]
            
            return friendly_response
            
        except Exception as e:
            print(f"✗ Error generating friendly response: {e}")
            return "I understand you need help. Let me assist you with that."
    
    def display_response(self, response: str):
        """Display the friendly response"""
        print("\n" + "=" * 70)
        print("ASSISTANT RESPONSE")
        print("=" * 70)
        print(f"\n{response}\n")
        print("=" * 70)

from eval_calculate import calculate_ecsr

def main():
    """Test the task generator and response generator"""
    import sys
    from query_parser import QueryParser
    from graph_retriever import GraphRetriever
    
    # Check for API key
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("ERROR: OPENAI_API_KEY environment variable not set!")
        sys.exit(1)
    
    # Initialize components
    parser = QueryParser(api_key)
    
    try:
        retriever = GraphRetriever('enriched_environment_graph.json')
        retriever.load_graph()
    except FileNotFoundError:
        print("ERROR: enriched_environment_graph.json not found!")
        sys.exit(1)
    
    task_gen = TaskGenerator(api_key)
    response_gen = ResponseGenerator(api_key)
    
    # Test queries
    # test_queries = [
    #     "I feel exhausted and hungry"
    # ]

    test_queries = []
        
    with open("ecsr_dataset.csv", 'r', encoding='utf-8') as csvfile:
        reader = csv.DictReader(csvfile)
        for row in reader:
            if row["location"] == "kitchen":
                test_queries.append(row)
    
    print("=" * 70)
    print("COMPLETE TASK GENERATION PIPELINE TEST")
    print("=" * 70)

    evaluation_results = []
    
    for test_row in test_queries:
        test_query = test_row["query"]
        required_objs = test_row["required_objects"]
        print(f"\n\n{'='*70}")
        print(f"Processing Query: '{test_query}'")
        print('='*70)
        
        # Step 1: Parse intent
        print("\n[1] Parsing intent...")
        intent = parser.parse_query_to_intent(test_query)
        
        # Step 2: Retrieve objects
        print("\n[2] Retrieving objects...")
        retrieved_objects = retriever.retrieve_objects(intent)
        
        # Step 3: Format query data
        query_data = retriever.format_full_output(intent, retrieved_objects)
        
        # Step 4: Generate tasks
        print("\n[3] Generating tasks...")
        task_list = task_gen.generate_tasks(query_data)
        # task_gen.display_tasks(task_list)
        # Step 5: Generate friendly response
        print("\n[4] Generating friendly response...")
        friendly_response = response_gen.generate_friendly_response(test_query, task_list)
        # response_gen.display_response(friendly_response)
        
        # Store data for metric calculation
        evaluation_results.append({
            "required_objects": test_row["required_objects"], # From CSV
            "task_list": task_list,                           # Dictionary from Step 4
            "assistant_response": friendly_response           # String from Step 5
        })

        # Save complete output
        complete_output = {
            "query": test_query,
            "intent": intent,
            "retrieved_objects": retrieved_objects,
            "task_list": task_list,
            "assistant_response": friendly_response
        }
        
        # filename = f"complete_output_{test_query[:20].replace(' ', '_')}.json"
        # with open(filename, 'w', encoding='utf-8') as f:
        #     json.dump(complete_output, f, indent=2)
        
        # print(f"\n✓ Complete output saved to '{filename}'")
        print("Completed")
    
    final_ecsr = calculate_ecsr(evaluation_results)

    print("\n\n" + "=" * 70)
    print("✓ ALL TESTS COMPLETE")
    print(f"Environment Constraint Satisfaction Rate (ECSR): {final_ecsr:.2%}")
    print("=" * 70)


if __name__ == "__main__":
    main()