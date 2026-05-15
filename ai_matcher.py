"""
NOTE:
KINDLY use your own API Key while testing or running this codebase in your system.
The API key is removed due to some reasons:
1. The quota for free Gemini API keys for the one who wrote this code is expired and API key usage is over.
2. Ethical concerns: Since the github repository will be public, any one can use the API key and can increase the billing of the original creator of this project.
"""
import pandas as pd
import random
import json
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder
from google import genai
class LearnLoopAIMatcher:
    def __init__(self):
        self.model = RandomForestClassifier(random_state=42)
        self.le_subject = LabelEncoder()
        self.le_language = LabelEncoder()
        self.le_style = LabelEncoder()
        self._train_model()

    def _generate_training_data(self):
        data = []
        subjects = ["C++", "Mathematics", "Trigonometry"]
        languages = ["English", "Hindi", "Spanish"]
        styles = ["Visual", "Practical", "Theoretical"]
        
        for _ in range(500):
            subj = random.choice(subjects)
            lang_match = random.choice([0, 1])
            style_match = random.choice([0, 1])
            tutor_rating = round(random.uniform(2.5, 5.0), 1)
            success_prob = (tutor_rating / 5.0) * 0.4 + (lang_match * 0.4) + (style_match * 0.2)
            is_success = 1 if success_prob > 0.6 else 0
            data.append([subj, lang_match, style_match, tutor_rating, is_success])
            
        return pd.DataFrame(data, columns=["Subject", "Lang_Match", "Style_Match", "Tutor_Rating", "Success"])

    def _train_model(self):
        df = self._generate_training_data()
        df['Subject'] = self.le_subject.fit_transform(df['Subject'])
        self.model.fit(df[["Subject", "Lang_Match", "Style_Match", "Tutor_Rating"]], df["Success"])

    def find_best_tutors(self, student_request, available_tutors):
        req_subj_encoded = self.le_subject.transform([student_request["subject"]])[0]
        predictions = []
        for tutor in available_tutors:
            lang_match = 1 if student_request["language"] == tutor["language"] else 0
            style_match = 1 if student_request["learning_style"] == tutor["learning_style"] else 0
            success_probability = self.model.predict_proba([[req_subj_encoded, lang_match, style_match, tutor["rating"]]])[0][1]
            predictions.append({
                "tutor_name": tutor["name"],
                "match_score": round(success_probability * 100, 2),
                "rating": tutor["rating"]
            })
        return sorted(predictions, key=lambda x: x["match_score"], reverse=True)
class LearnLoopAIAssessor:
    def __init__(self):
        self.client = genai.Client(api_key="<paste_your_api_key_here>")
        self.fallback_models = ["gemini-1.5-pro","gemini-2.5-flash", "gemini-3.0-flash"]

    def evaluate(self, user_answer, reference_answer):
        prompt = f"""
        You are a strict but fair AI grader for a college peer-learning app.
        
        Reference Answer: "{reference_answer}"
        Student Answer: "{user_answer}"
        
        Task: Grade the student's answer on a scale of 0 to 10 based on how accurately it captures the core concept of the reference answer. Ignore minor grammar issues. 0 means completely wrong or negative intent ("I don't know").
        
        Respond STRICTLY in valid JSON format exactly like this:
        {{"score": 8, "feedback": "Excellent explanation! You captured the core concept well."}}
        """
        last_error = None        
        for model_name in self.fallback_models:
            try:
                response = self.client.models.generate_content(
                    model=model_name,
                    contents=prompt
                )
                clean_text = response.text.replace("```json", "").replace("```", "").strip()
                result = json.loads(clean_text)
                score = float(result.get("score", 0))
                return score, f"🤖 AI Grader (Score: {score}/10): {result.get('feedback', 'Evaluated.')}"
                
            except Exception as e:
                last_error = e
                continue 
                
        return 0.0, f"AI Moderator Error: Could not evaluate answer. All fallback models failed. Last Error: ({str(last_error)})"

class LearnLoopAutoTutor:
    def __init__(self):
        self.client = genai.Client(api_key="<paste_your_api_key_here>")
        self.fallback_models = ["gemini-1.5-pro","gemini-2.5-flash", "gemini-3.0-flash"]

    def generate_response(self, subject, topic):
        prompt = f"""
        You are an expert, friendly peer tutor on a college learning platform called LearnLoop.
        A student has asked for help with the following topic: "{topic}" in the subject of "{subject}".
        
        Please provide a highly accurate, easy-to-understand explanation. 
        Format your response beautifully using Markdown. Include:
        1. A clear, simple definition.
        2. An easy-to-understand analogy.
        3. A brief code snippet or mathematical example if applicable.
        
        Keep it concise—under 250 words so it fits nicely on the screen.
        """
        
        last_error = None
        
        for model_name in self.fallback_models:
            try:
                response = self.client.models.generate_content(
                    model=model_name,
                    contents=prompt
                )
                return response.text
            except Exception as e:
                last_error = e
                continue 
                
        return f"**Network Error:** Could not reach the AI Tutor. All fallback models failed. Please check your internet connection. (Last Error: {last_error})"