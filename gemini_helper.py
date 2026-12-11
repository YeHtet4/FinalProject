"""
File: gemini_helper.py
Author: Ye Htet
Date: December 2026
Description: Functions that talk to the Gemini API for the Vocabulary Quest
             app. It asks Gemini for 10 vocabulary words and for a quiz,
             then turns Gemini's answer (JSON text) into Python lists and
             dictionaries.
"""

import json
import os

from google import genai
from google.genai import types

# Your Gemini API key. The best way is to set an environment variable named
# GEMINI_API_KEY. If you don't, you can paste the key in the quotes below
# (but remove it before you turn in your code!).
API_KEY = os.environ.get("GEMINI_API_KEY", "PASTE_YOUR_KEY_HERE")

# The Gemini model we use. Change this if your class uses a different one.
MODEL_NAME = "gemini-3.6-flash"


def ask_gemini(prompt):
    """
    Send a prompt to Gemini and return the reply as text.

    We ask Gemini to answer in JSON so Python can read it easily.

    Parameters:
        prompt (str): the instructions we send to Gemini
    Returns:
        str: Gemini's reply (JSON text)
    """
    if API_KEY == "PASTE_YOUR_KEY_HERE" or API_KEY == "":
        raise RuntimeError("No Gemini API key found. Set GEMINI_API_KEY "
                           "or paste your key in gemini_helper.py.")

    client = genai.Client(api_key=API_KEY)
    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json"
        ),
    )
    return response.text


def clean_json_text(text):
    """
    Remove extra markdown (like ```json ... ```) that Gemini sometimes adds.

    Parameters:
        text (str): the raw reply from Gemini
    Returns:
        str: text that json.loads() can read
    """
    text = text.strip()
    if text.startswith("```"):
        # Remove the first line (```json) and the last ```
        text = text.split("\n", 1)[1]
        text = text.rsplit("```", 1)[0]
    return text.strip()


def generate_vocabulary(language, topic):
    """
    Ask Gemini for 10 vocabulary words about a topic in a language.

    Parameters:
        language (str): the language to learn (ex: "Spanish")
        topic (str): the topic (ex: "food")
    Returns:
        list: a list of 10 dictionaries. Each dictionary has the keys
              "word", "translation", "sentence", "sentence_translation"
    """
    prompt = f"""
You are a friendly language teacher.
Give me exactly 10 beginner vocabulary words in {language} about the topic "{topic}".
Answer ONLY with a JSON list. Each item must look like this:
{{
  "word": "the word in {language}",
  "translation": "the English meaning",
  "sentence": "a short, simple sentence in {language} that uses the word",
  "sentence_translation": "the English translation of the sentence"
}}
"""
    reply = ask_gemini(prompt)
    data = json.loads(clean_json_text(reply))

    # Build our own clean list of dictionaries from Gemini's data
    words = []
    for item in data:
        word_info = {
            "word": item.get("word", ""),
            "translation": item.get("translation", ""),
            "sentence": item.get("sentence", ""),
            "sentence_translation": item.get("sentence_translation", ""),
        }
        words.append(word_info)

    return words[:10]  # make sure we only keep 10 words


def generate_quiz(language, words):
    """
    Ask Gemini to make a multiple-choice quiz from the vocabulary words.

    Parameters:
        language (str): the language being learned
        words (list): the list of word dictionaries from generate_vocabulary
    Returns:
        list: a list of question dictionaries. Each one has the keys
              "question" (str), "options" (list of 4 str), "answer" (str)
    """
    # Turn the word list into simple text lines for the prompt
    word_lines = ""
    for w in words:
        word_lines += f"- {w['word']} = {w['translation']}\n"

    prompt = f"""
Make a multiple-choice quiz with exactly 5 questions using ONLY these {language} words:
{word_lines}
Use a mix of these question types:
1. Pick the correct English translation of a {language} word.
2. Pick the word that completes a {language} sentence (use ___ for the blank).
3. Match a word with its meaning.
Each question must have exactly 4 options, and only one correct option.
Answer ONLY with a JSON list. Each item must look like this:
{{
  "question": "the question text",
  "options": ["option 1", "option 2", "option 3", "option 4"],
  "answer": "the correct option, copied exactly from options"
}}
"""
    reply = ask_gemini(prompt)
    data = json.loads(clean_json_text(reply))

    questions = []
    for item in data:
        question = item.get("question", "")
        options = item.get("options", [])
        answer = item.get("answer", "")

        # Sometimes the answer has different capital letters or spaces.
        # Find the option that matches it so scoring works.
        for option in options:
            if option.strip().lower() == answer.strip().lower():
                answer = option

        # Only keep questions that make sense
        if question != "" and len(options) >= 2 and answer in options:
            questions.append({
                "question": question,
                "options": options,
                "answer": answer,
            })

    return questions
