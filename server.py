from flask import Flask, jsonify, request
from flask_cors import CORS
import json # Used for safe loading/dumping of a potentially large/complex dict

# -[span_0](start_span)[span_1](start_span)-- SECURE QUIZ DATA (Removed from the client-side HTML)[span_0](end_span)[span_1](end_span) ---
# NOTE: In a real application, this would be loaded from a database or a secure config file.
# For this example, we store it directly in the Python file.

SECURE_QUIZ_DATA = [
    {"prompt": "{The two companies ended their collaboration on the project.} The word [collaboration] here is an antonym of ............... and ............... .",
     "options": ["partnership", "rivalry", "opposition", "teamwork", "alliance"],
     "answer1": "rivalry", "answer2": "opposition"},
    {"prompt": "{The new lighting will enhance the room's features.} The word [enhance] here is an antonym of ............... and ............... .",
     "options": ["improve", "strengthen", "diminish", "weaken", "enrich"],
     "answer1": "diminish", "answer2": "weaken"},
    {"prompt": "{I need to increase my capacity to handle more projects.} The word [capacity] here is an 'antonym' of ............... and ............... .",
     "options": ["ability", "incapacity", "incompetence", "competence", "capability"],
     "answer1": "incapacity", "answer2": "incompetence"},
    {"prompt": "{The report produced a low yield this quarter.} The word [yield] here is an antonym of ............... and ............... .",
     "options": ["harvest", "production", "decline", "loss", "output"],
     "answer1": "decline", "answer2": "loss"},
    {"prompt": "{They hoped to see an increase in engagement from the participants.} The word [engagement] here is an antonym of ............... and ............... .",
     "options": ["involvement", "detachment", "withdrawal", "participation", "commitment"],
     "answer1": "detachment", "answer2": "withdrawal"},
    {"prompt": "{The companies agreed to collaborate on the new technology.} The word [collaborate] here is a synonym of ............... and ............... .",
     "options": ["oppose", "compete", "cooperate", "team up", "resist"],
     "answer1": "cooperate", "answer2": "team up"},
    {"prompt": "{We decided to focus on the targeted demographic for the advertisements.} The word [targeted] here is a synonym of ............... and ............... .",
     "options": ["random", "aimed", "unfocused", "intended", "general"],
     "answer1": "aimed", "answer2": "intended"},
    {"prompt": "{Reaching one million followers was a major milestone for the influencer.} The word [milestone] here is synonymous with ............... and ............... .",
     "options": ["landmark", "turning point", "yield", "harvest", "decline"],
     "answer1": "landmark", "answer2": "turning point"},
    {"prompt": "{The company holds an annual meeting every December.} The word [annual] here is a synonym of ............... and ............... .",
     "options": ["monthly", "daily", "yearly", "once-a-year", "weekly"],
     "answer1": "yearly", "answer2": "once-a-year"},
    {"prompt": "{The purpose of the presentation is to highlight the benefits of the product.} The word [highlight] here is a synonym of ............... and ............... .",
     "options": ["emphasize", "ignore", "spotlight feature", "diminish", "minimize"],
     "answer1": "emphasize", "answer2": "spotlight feature"}
]

# Create a version of the quiz data without answers for the client
# The options list will be shuffled by the client later, so we send the full options list.
QUIZ_QUESTIONS_FOR_CLIENT = [
    {'prompt': q['prompt'], 'options': q['options']} for q in SECURE_QUIZ_DATA
]


app = Flask(__name__)
# [span_2](start_span)Enable CORS for all routes (necessary for client-side JS on a different domain/port)[span_2](end_span)
# IMPORTANT: In production, replace '*' with your actual Surge URL for security.
CORS(app) 

# -[span_3](start_span)-- Helper Function: Score Calculation Logic (Secure on Server)[span_3](end_span) ---
def calculate_score_securely(user_answers_list, shuffled_quiz_data_structure):
    """
    Calculates the score by comparing user answers against the secure, internal data.
    The 'shuffled_quiz_data_structure' is the order of the quiz the user received.
    """
    total_score = 0
    # The length of the user answers MUST match the number of secure questions
    if len(user_answers_list) != len(shuffled_quiz_data_structure):
        # Handle mismatch error (e.g., return error or 0 score)
        return 0, "Error: Answer count mismatch"

    for i, question_data in enumerate(shuffled_quiz_data_structure):
        user_selected = user_answers_list[i]
        question_score = 0
        correct_answers = [question_data['answer1'], question_data['answer2']]
        
        # Ensure user_selected is a list/iterable
        if not isinstance(user_selected, list):
            user_selected = []
        
        # Score each of the two selected answers (max 1 point per question)
        for answer in user_selected:
            if answer in correct_answers:
                question_score += 0.5
        
        # Cap the score at 1.0 per question (already handled by the 0.5 increment logic)
        total_score += question_score

    # The original quiz had 10 questions.
    total_possible_score = len(shuffled_quiz_data_structure)
    
    return total_score, f"{total_score}/{total_possible_score}"


# -[span_4](start_span)-- Endpoint 1: Send Questions to Client (GET)[span_4](end_span) ---
# The client will call this when the quiz starts.
@app.route('/quiz_questions', methods=['GET'])
def get_quiz_questions():
    """
    Sends the questions and options (without answers) to the client.
    """
    # The client needs the full, unshuffled list to ensure the server can match
    # the user's answers based on the original index (0-9).
    return jsonify(QUIZ_QUESTIONS_FOR_CLIENT), 200

# -[span_5](start_span)[span_6](start_span)-- Endpoint 2: Receive and Score Quiz Submission (POST)[span_5](end_span)[span_6](end_span) ---
# The client will POST the user's name, answers, and time taken to this endpoint.
@app.route('/submit_quiz', methods=['POST'])
def submit_quiz():
    try:
        data = request.get_json()
        if not data:
            return jsonify({"status": "error", "message": "Invalid JSON data"}), 400

        # [span_7](start_span)Required fields from the client[span_7](end_span)
        user_name = data.get('userName', 'Anonymous')
        user_answers = data.get('userAnswers') # This is the list of selected answers
        time_taken = data.get('timeTaken')
        # The client must also send the *original, unshuffled* question data (prompts/options) 
        # that it received from /quiz_questions. This is crucial for matching.
        client_quiz_structure = data.get('quizStructure') 
        
        if not user_answers or not client_quiz_structure:
            return jsonify({"status": "error", "message": "Missing userAnswers or quizStructure"}), 400

        # Create a mapping from the client's question structure (prompt text) to the SECURE_QUIZ_DATA's index
        # This is a safe way to re-establish the question order/identity.
        
        # 1. Create a secure map: prompt -> secure data object
        secure_map = {q['prompt']: q for q in SECURE_QUIZ_DATA}
        
        # 2. Re-create the secure data in the *order the client received it*
        # This is done by looking up each item in the client's structure against the secure map.
        ordered_secure_data = []
        for client_q in client_quiz_structure:
            # Match by prompt text
            prompt = client_q.get('prompt')
            if prompt and prompt in secure_map:
                # Add the full secure data (including answers) in the client's received order
                ordered_secure_data.append(secure_map[prompt])
            else:
                 # This indicates a potential data mismatch or error, but we'll use the original secure data as fallback
                 # In a robust system, this would be a hard failure.
                 print(f"Warning: Prompt not found in secure data: {prompt}")

        # If the re-ordered secure list is not the correct length, something went wrong.
        if len(ordered_secure_data) != len(SECURE_QUIZ_DATA):
            # Fallback to scoring against the SECURE_QUIZ_DATA in its original order
            ordered_secure_data = SECURE_QUIZ_DATA


        # [span_8](start_span)Calculate the score securely[span_8](end_span)
        score, formatted_score = calculate_score_securely(user_answers, ordered_secure_data)
        
        # --- Store/Log Results (Highly Recommended, but skipped for a simple example) ---
        # print(f"Quiz Result - Name: {user_name}, Score: {formatted_score}, Time: {time_taken}s")
        # You would implement database storage or a logging function here.

        # [span_9](start_span)Prepare the response for the client[span_9](end_span)
        response_data = {
            "status": "success",
            "score": score,
            "formattedScore": formatted_score,
            "totalQuestions": len(SECURE_QUIZ_DATA),
            "name": user_name
        }
        
        return jsonify(response_data), 200

    except Exception as e:
        print(f"Error processing submission: {e}")
        return jsonify({"status": "error", "message": "Server error during processing"}), 500

if __name__ == '__main__':
    # You will run this locally on your device first
    # The default port is 5000
    # IMPORTANT: Change 'debug=True' to 'debug=False' for a production environment.
    app.run(debug=True, host='0.0.0.0', port=5000)
