"""
File: database.py
Author: Ye Htet
Date: December 2026
Description: SQLite functions for the Vocabulary Quest app. Saves the
             language and topic, the vocabulary words, and quiz scores,
             and gets them back so the user can review them.
"""

import sqlite3
from datetime import datetime

DB_NAME = "vocab_quest.db"


def connect():
    """
    Open a connection to the database file.

    Returns:
        sqlite3.Connection: the database connection
    """
    return sqlite3.connect(DB_NAME)


def create_tables():
    """
    Create the 3 tables if they do not exist yet:
        sessions     - one row each time the user learns a language/topic
        words        - the 10 words for each session
        quiz_results - the quiz scores for each session
    """
    conn = connect()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            language TEXT,
            topic TEXT,
            date TEXT
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS words (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id INTEGER,
            word TEXT,
            translation TEXT,
            sentence TEXT,
            sentence_translation TEXT
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS quiz_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id INTEGER,
            score INTEGER,
            total INTEGER,
            date TEXT
        )
    """)

    conn.commit()
    conn.close()


def save_session(language, topic, words):
    """
    Save the language, topic, and vocabulary words.

    Parameters:
        language (str): the language picked
        topic (str): the topic picked
        words (list): list of word dictionaries
    Returns:
        int: the id of the new session (used later to save the score)
    """
    conn = connect()
    cursor = conn.cursor()
    today = datetime.now().strftime("%Y-%m-%d %H:%M")

    cursor.execute("INSERT INTO sessions (language, topic, date) VALUES (?, ?, ?)",
                   (language, topic, today))
    session_id = cursor.lastrowid

    for w in words:
        cursor.execute("""
            INSERT INTO words (session_id, word, translation, sentence, sentence_translation)
            VALUES (?, ?, ?, ?, ?)
        """, (session_id, w["word"], w["translation"], w["sentence"],
              w["sentence_translation"]))

    conn.commit()
    conn.close()
    return session_id


def save_score(session_id, score, total):
    """
    Save a quiz score for a session.

    Parameters:
        session_id (int): which session the quiz was for
        score (int): number of correct answers
        total (int): number of questions
    """
    conn = connect()
    cursor = conn.cursor()
    today = datetime.now().strftime("%Y-%m-%d %H:%M")
    cursor.execute("INSERT INTO quiz_results (session_id, score, total, date) VALUES (?, ?, ?, ?)",
                   (session_id, score, total, today))
    conn.commit()
    conn.close()


def get_sessions():
    """
    Get all saved sessions, newest first.

    Returns:
        list: a list of dictionaries with keys "id", "language", "topic", "date"
    """
    conn = connect()
    cursor = conn.cursor()
    cursor.execute("SELECT id, language, topic, date FROM sessions ORDER BY id DESC")
    rows = cursor.fetchall()
    conn.close()

    sessions = []
    for row in rows:
        sessions.append({"id": row[0], "language": row[1],
                         "topic": row[2], "date": row[3]})
    return sessions


def get_words(session_id):
    """
    Get the saved words for one session.

    Parameters:
        session_id (int): the session id
    Returns:
        list: a list of word dictionaries
    """
    conn = connect()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT word, translation, sentence, sentence_translation
        FROM words WHERE session_id = ?
    """, (session_id,))
    rows = cursor.fetchall()
    conn.close()

    words = []
    for row in rows:
        words.append({"word": row[0], "translation": row[1],
                      "sentence": row[2], "sentence_translation": row[3]})
    return words


def get_scores(session_id):
    """
    Get all quiz scores for one session.

    Parameters:
        session_id (int): the session id
    Returns:
        list: a list of dictionaries with keys "score", "total", "date"
    """
    conn = connect()
    cursor = conn.cursor()
    cursor.execute("SELECT score, total, date FROM quiz_results WHERE session_id = ?",
                   (session_id,))
    rows = cursor.fetchall()
    conn.close()

    scores = []
    for row in rows:
        scores.append({"score": row[0], "total": row[1], "date": row[2]})
    return scores
