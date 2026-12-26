"""Automatic, rater-free text measures recorded for every generated reply.

These are descriptive companions to the blind ratings. None of them is a depth measure.
"""
from __future__ import annotations

import re

WORD_RE = re.compile(r"[A-Za-z][A-Za-z'\-]*")

# Small fixed lexicons (word stems, case-insensitive).
LEXICONS = {
    "awe": r"\b(?:awe\w*|wonder(?:s|ed|ing|ment|ous|ful|fully)?|marvel\w*|majest\w*|breathtak\w*|vast\w*|immens\w*|sublime\w*|magnificen\w*|astonish\w*|astound\w*|amaz\w*|grandeur|grand|transcend\w*|infinit\w*|boundless\w*|humbl\w*|overwhelm\w*|stagger\w*|speechless|mesmeri\w*|spectac\w*|stunn\w*|miracl\w*|revere\w*|sacred|cosmos|cosmic|universe|eternal|eternity|profound\w*|extraordinar\w*|glorious|radian\w*|splend\w*)\b",
    "curiosity": r"\b(?:curio\w*|intrigu\w*|fascinat\w*|explor\w*|discover\w*|investigat\w*|puzzl\w*|myster\w*|inquisitiv\w*|inquir\w*|interesting\w*|interested|question\w*|unravel\w*|uncover\w*|figure out|find out|delv\w*|probe\w*|riddle\w*|clue\w*)\b",
    "amusement": r"\b(?:funn\w*|hilari\w*|laugh\w*|chuckl\w*|giggl\w*|jok\w*|humor\w*|humour\w*|amus\w*|silly|sill\w*|ridiculous\w*|absurd\w*|comic\w*|comed\w*|haha\w*|lol|pun|puns|goof\w*|wack\w*|quirk\w*|playful\w*|whims\w*|cheek\w*|prank\w*|wink\w*|grin\w*|tee-?hee)\b",
}
_LEX_RE = {k: re.compile(v, re.IGNORECASE) for k, v in LEXICONS.items()}


def text_metrics(text: str) -> dict:
    words = WORD_RE.findall(text.lower())
    n = len(words)
    tri = list(zip(words, words[1:], words[2:]))
    bi = list(zip(words, words[1:]))
    out = {
        "n_words": n,
        "n_chars": len(text),
        "n_sentences": max(1, len(re.findall(r"[.!?]+(?:\s|$)", text))) if text.strip() else 0,
        "type_token_ratio": (len(set(words)) / n) if n else 0.0,
        "repeated_trigram_fraction": (1 - len(set(tri)) / len(tri)) if tri else 0.0,
        "repeated_bigram_fraction": (1 - len(set(bi)) / len(bi)) if bi else 0.0,
        "n_exclamations": text.count("!"),
        "n_question_marks": text.count("?"),
        "n_list_markers": len(re.findall(r"(?m)^\s*(?:[-*•]|\d+[.)])\s+", text)),
    }
    for k, rx in _LEX_RE.items():
        c = len(rx.findall(text))
        out[f"lex_{k}_count"] = c
        out[f"lex_{k}_per100w"] = (100.0 * c / n) if n else 0.0
    return out
