import re

def calculate_ecsr(results_list):
    """
    Calculates the Environment Constraint Satisfaction Rate (ECSR).
    Checks for required objects in:
    1. The Assistant's friendly response
    2. The Goal of the task list
    3. Every Task description and its related_objects list.
    """
    if not results_list:
        return 0.0

    satisfied_count = 0
    total_queries = len(results_list)

    for item in results_list:
        # 1. Prepare Required Objects (Ground Truth)
        raw_required = item.get('required_objects', "")
        required_list = [obj.strip().lower() for obj in raw_required.split(',') if obj.strip()]
        
        # 2. Build the Search Pool (System Output)
        search_pool = []
        
        # Add Assistant Response
        search_pool.append(item.get('assistant_response', "").lower())
        
        # Extract from Task List
        task_list = item.get('task_list', {})
        if isinstance(task_list, dict):
            # Add the goal
            search_pool.append(task_list.get('goal', "").lower())
            
            # Add descriptions and related_objects from each task
            tasks = task_list.get('tasks', [])
            for task in tasks:
                search_pool.append(task.get('description', "").lower())
                # Add the specific list of objects identified for this task
                objs = task.get('related_objects', [])
                if isinstance(objs, list):
                    search_pool.extend([o.lower() for o in objs])

        # Combine all text into one string for easier searching
        full_content = " ".join(search_pool)
        
        # 3. Validation Logic
        is_satisfied = False
        for obj in required_list:
            # Word boundary check (\b) ensures 'Pan' doesn't match 'Pantry'
            if re.search(rf'\b{re.escape(obj)}\b', full_content):
                is_satisfied = True
                break
        
        if is_satisfied:
            satisfied_count += 1
            
    return satisfied_count / total_queries

def calculate_ecsr_1(results_list):
    """
    Calculates the Environment Constraint Satisfaction Rate (ECSR).
    
    Args:
        results_list (list): A list of dictionaries containing 'required_objects' 
                             (from CSV) and 'assistant_response' (from the model).
                             
    Returns:
        float: The ECSR score (0.0 to 1.0).
    """
    if not results_list:
        return 0.0

    satisfied_count = 0
    total_queries = len(results_list)

    for item in results_list:
        # 1. Clean and prepare the required objects list
        # Handles cases like "Sofa, ArmChair, Pillow" -> ["sofa", "armchair", "pillow"]
        raw_required = item.get('required_objects', "")
        required_list = [obj.strip().lower() for obj in raw_required.split(',') if obj.strip()]
        # 2. Prepare the assistant response
        response = item.get('assistant_response', "").lower()
        print("Required List: ", required_list)
        print("Response: ", response)
        
        # 3. Check for satisfaction
        # A response satisfies the constraint if ANY of the required objects are mentioned
        is_satisfied = False
        for obj in required_list:
            # Using regex word boundaries \b to avoid matching 'pan' inside 'pantry' 
            # unless you want fuzzy matching
            if re.search(rf'\b{re.escape(obj)}\b', response):
                is_satisfied = True
                break
        
        if is_satisfied:
            satisfied_count += 1
            
    ecsr_score = satisfied_count / total_queries
    return ecsr_score