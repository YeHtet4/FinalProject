"""
File: vocab_quest.py
Author: Ye Htet
Date: December 2026
Description: Vocabulary Quest - the main program with the Tkinter GUI.
             The user picks a language and topic, Gemini makes 10
             vocabulary words, the user takes a quiz, and the results
             are saved in SQLite so they can be reviewed later.
             Run this file to start the app:  python vocab_quest.py
"""

from tkinter import *
from tkinter import messagebox

import gemini_helper
import database


def check_answers(questions, user_answers):
    """
    Compare the user's answers to the correct answers and count the score.

    Parameters:
        questions (list): list of question dictionaries
        user_answers (list): the option the user picked for each question
                             ("" if they skipped it)
    Returns:
        tuple: (score, results) where score is an int and results is a list
               of dictionaries with "question", "your_answer", "answer",
               and "correct"
    """
    score = 0
    results = []
    for i in range(len(questions)):
        q = questions[i]
        your_answer = user_answers[i]
        correct = (your_answer == q["answer"])
        if correct:
            score += 1
        results.append({
            "question": q["question"],
            "your_answer": your_answer,
            "answer": q["answer"],
            "correct": correct,
        })
    return score, results


def format_words(words):
    """
    Turn a list of word dictionaries into nice text to show in the window.

    Parameters:
        words (list): list of word dictionaries
    Returns:
        str: the words as readable text
    """
    text = ""
    number = 1
    for w in words:
        text += f"{number}. {w['word']}  =  {w['translation']}\n"
        text += f"     Example: {w['sentence']}\n"
        text += f"     English: {w['sentence_translation']}\n\n"
        number += 1
    return text


class Window():
    """The main window of the Vocabulary Quest app."""

    def __init__(self):
        """Build all the parts of the main window and start the app."""
        database.create_tables()

        # Data the app remembers while it is running
        self.language = ""
        self.topic = ""
        self.words = []          # list of word dictionaries
        self.questions = []      # list of quiz question dictionaries
        self.session_id = None   # id of the current session in the database

        self.window = Tk()
        self.window.title("Vocabulary Quest")

        Label(self.window, text="Vocabulary Quest",
              font=("Arial", 16, "bold")).grid(row=0, column=0, columnspan=4, sticky=W, pady=5)

        # Language entry
        Label(self.window, text="Enter language (ex: Spanish, French): ").grid(row=1, column=0, sticky=W)
        self.language_entry = Entry(self.window, width=25)
        self.language_entry.grid(row=2, column=0, sticky=W)

        # Topic entry
        Label(self.window, text="Enter topic (ex: food, travel, school): ").grid(row=3, column=0, sticky=W)
        self.topic_entry = Entry(self.window, width=25)
        self.topic_entry.grid(row=4, column=0, sticky=W)

        # Buttons
        button_frame = Frame(self.window)
        button_frame.grid(row=5, column=0, columnspan=4, sticky=W, pady=5)
        Button(button_frame, text="LEARN WORDS", width=12, command=self.handle_learn).grid(row=0, column=0, padx=2)
        Button(button_frame, text="TAKE QUIZ", width=12, command=self.handle_quiz).grid(row=0, column=1, padx=2)
        Button(button_frame, text="VIEW HISTORY", width=12, command=self.handle_history).grid(row=0, column=2, padx=2)
        Button(button_frame, text="CLEAR", width=12, command=self.clear_output).grid(row=0, column=3, padx=2)

        # Output box with a scrollbar
        self.output = Text(self.window, width=80, height=25, wrap=WORD)
        self.output.grid(row=6, column=0, columnspan=4, sticky=W)
        scrollbar = Scrollbar(self.window, command=self.output.yview)
        scrollbar.grid(row=6, column=4, sticky=N + S)
        self.output.config(yscrollcommand=scrollbar.set)

        self.window.mainloop()

    def show(self, text):
        """
        Add text to the output box and scroll to the bottom.

        Parameters:
            text (str): the text to show
        """
        self.output.insert(END, text)
        self.output.see(END)

    def clear_output(self):
        """Erase everything in the output box."""
        self.output.delete("1.0", END)

    def handle_learn(self):
        """
        Called when LEARN WORDS is clicked. Gets 10 words from Gemini,
        shows them, and saves them in the database.
        """
        language = self.language_entry.get().strip()
        topic = self.topic_entry.get().strip()
        if language == "" or topic == "":
            messagebox.showwarning("Missing info", "Please enter a language AND a topic.")
            return

        self.clear_output()
        self.show(f"Asking Gemini for {language} words about {topic}... please wait.\n\n")
        self.window.update()  # refresh the window so the message shows now

        try:
            words = gemini_helper.generate_vocabulary(language, topic)
        except Exception as error:
            messagebox.showerror("Error", f"Could not get words from Gemini:\n{error}")
            return

        if len(words) == 0:
            messagebox.showerror("Error", "Gemini did not return any words. Try again.")
            return

        # Remember the words and save them
        self.language = language
        self.topic = topic
        self.words = words
        self.questions = []
        self.session_id = database.save_session(language, topic, words)

        self.clear_output()
        self.show(f"=== {len(words)} {language} words about {topic} ===\n\n")
        self.show(format_words(words))
        self.show("Saved! When you are ready, click TAKE QUIZ.\n")

    def handle_quiz(self):
        """
        Called when TAKE QUIZ is clicked. Gets a quiz from Gemini and
        opens a new window with the questions.
        """
        if len(self.words) == 0:
            messagebox.showwarning("No words yet", "Click LEARN WORDS first.")
            return

        self.show("\nMaking your quiz... please wait.\n")
        self.window.update()

        try:
            self.questions = gemini_helper.generate_quiz(self.language, self.words)
        except Exception as error:
            messagebox.showerror("Error", f"Could not get the quiz from Gemini:\n{error}")
            return

        if len(self.questions) == 0:
            messagebox.showerror("Error", "Gemini did not return a quiz. Try again.")
            return

        self.open_quiz_window()

    def open_quiz_window(self):
        """Open a new window that shows each question with radio buttons."""
        self.quiz_window = Toplevel(self.window)
        self.quiz_window.title(f"Quiz: {self.language} - {self.topic}")

        # One StringVar per question holds the option the user picks
        self.answer_vars = []
        row = 0
        for i in range(len(self.questions)):
            q = self.questions[i]
            Label(self.quiz_window, text=f"{i + 1}. {q['question']}",
                  font=("Arial", 11, "bold"), wraplength=550, justify=LEFT).grid(row=row, column=0, sticky=W, pady=(8, 0))
            row += 1

            choice = StringVar(value="")
            self.answer_vars.append(choice)
            for option in q["options"]:
                Radiobutton(self.quiz_window, text=option, variable=choice,
                            value=option).grid(row=row, column=0, sticky=W, padx=20)
                row += 1

        Button(self.quiz_window, text="SUBMIT ANSWERS", command=self.handle_submit).grid(row=row, column=0, pady=10)

    def handle_submit(self):
        """
        Called when SUBMIT ANSWERS is clicked. Scores the quiz, shows the
        correct answers and the score, and saves the score.
        """
        user_answers = []
        for choice in self.answer_vars:
            user_answers.append(choice.get())

        if "" in user_answers:
            if not messagebox.askyesno("Unanswered", "Some questions are blank. Submit anyway?"):
                return

        score, results = check_answers(self.questions, user_answers)
        total = len(self.questions)
        database.save_score(self.session_id, score, total)
        self.quiz_window.destroy()

        # Show the results in the main window
        self.show("\n=== Quiz Results ===\n\n")
        for i in range(len(results)):
            r = results[i]
            mark = "CORRECT" if r["correct"] else "WRONG"
            your_answer = r["your_answer"] if r["your_answer"] != "" else "(no answer)"
            self.show(f"{i + 1}. {r['question']}\n")
            self.show(f"   Your answer: {your_answer}  -->  {mark}\n")
            self.show(f"   Correct answer: {r['answer']}\n\n")

        percent = round(score / total * 100)
        self.show(f"FINAL SCORE: {score} / {total}  ({percent}%)\n")
        self.show("Your score was saved. Click VIEW HISTORY to see past results.\n")

    def handle_history(self):
        """
        Called when VIEW HISTORY is clicked. Shows every saved session
        with its words and quiz scores.
        """
        sessions = database.get_sessions()
        self.clear_output()
        if len(sessions) == 0:
            self.show("Nothing saved yet. Click LEARN WORDS to start!\n")
            return

        self.show("=== Your Saved Vocabulary and Quiz Results ===\n\n")
        for s in sessions:
            self.show(f"--- {s['language']} - {s['topic']}  ({s['date']}) ---\n")

            scores = database.get_scores(s["id"])
            if len(scores) == 0:
                self.show("Quiz scores: no quiz taken yet\n")
            else:
                for sc in scores:
                    self.show(f"Quiz score: {sc['score']} / {sc['total']}  ({sc['date']})\n")

            self.show("\n")
            self.show(format_words(database.get_words(s["id"])))


if __name__ == "__main__":
    main_window = Window()
