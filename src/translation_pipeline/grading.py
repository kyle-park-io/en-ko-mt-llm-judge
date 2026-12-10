"""GEMBA-MQM grading: one prompt, three fixed examples, errors with a severity (arXiv 2310.13988).

The prompt and the three examples are copied from the paper's Figure 1 (general prompt, without
the locale-convention part the paper left out) and Figure 2. Severity weights 25, 5, 1 are the
paper's. A translation passes when it has no critical and no major error (PLAN.md 5.1).
"""
from __future__ import annotations

import re
from dataclasses import dataclass

SYSTEM = ("You are an annotator for the quality of machine translation. Your task is to identify "
          "errors and assess the quality of the translation.")

INSTRUCTION = (
    "Based on the source segment and machine translation surrounded with triple backticks, identify "
    "error types in the translation and classify them. The categories of errors are: accuracy "
    "(addition, mistranslation, omission, untranslated text), fluency (character encoding, grammar, "
    "inconsistency, punctuation, register, spelling), style (awkward), terminology (inappropriate for "
    "context, inconsistent use), non-translation, other, or no-error.\n"
    "Each error is classified as one of three categories: critical, major, and minor. Critical errors "
    "inhibit comprehension of the text. Major errors disrupt the flow, but what the text is trying to "
    "say is still understandable. Minor errors are technically errors, but do not disrupt the flow or "
    "hinder comprehension.")

EXAMPLES = [
    ("English", "German",
     "I do apologise about this, we must gain permission from the account holder to discuss an order "
     "with another person, I apologise if this was done previously, however, I would not be able to "
     "discuss this with yourself without the account holders permission.",
     "Ich entschuldige mich dafür, wir müssen die Erlaubnis einholen, um eine Bestellung mit einer "
     "anderen Person zu besprechen. Ich entschuldige mich, falls dies zuvor geschehen wäre, aber ohne "
     "die Erlaubnis des Kontoinhabers wäre ich nicht in der Lage, dies mit dir involvement.",
     'Critical:\nno-error\nMajor:\naccuracy/mistranslation - "involvement"\naccuracy/omission - '
     '"the account holder"\nMinor:\nfluency/grammar - "wäre"\nfluency/register - "dir"\n'),
    ("English", "Czech",
     "Talks have resumed in Vienna to try to revive the nuclear pact, with both sides trying to gauge "
     "the prospects of success after the latest exchanges in the stop-start negotiations.",
     "Ve Vídni se ve Vídni obnovily rozhovory o oživení jaderného paktu, přičemže obě partaje se snaží "
     "posoudit vyhlídky na úspěch po posledních výměnách v jednáních.",
     'Critical:\nno-error\nMajor:\naccuracy/addition - "ve Vídni"\naccuracy/omission - "the stop-start"\n'
     'Minor:\nterminology/inappropriate for context - "partaje"\n'),
    ("Chinese", "English",
     "大众点评乌鲁木齐家居商场频道为您提供高铁居然之家地址，电话，营业时间等最新商户信息，找装修公司，就上大众点评",
     "Urumqi Home Furnishing Store Channel provides you with the latest business information such as "
     "the address, telephone number, business hours, etc., of high-speed rail, and find a decoration "
     "company, and go to the reviews.",
     'Critical:\naccuracy/addition - "of high-speed rail"\nMajor:\naccuracy/mistranslation - '
     '"go to the reviews"\nMinor:\nstyle/awkward - "etc.,"\n'),
]

WEIGHTS = {"critical": 25, "major": 5, "minor": 1}
LINE = re.compile(r'^\s*[-*]?\s*([a-z][a-z\- ]*(?:/[a-z][a-z\- ]*)?)\s*[-:]\s*(.*)$', re.I)
# The top-level error categories the instruction lists (GEMBA-MQM, Figure 1). A line under a
# severity heading whose label is not one of these (a "Notes:" paragraph, "overall assessment")
# is commentary, not an error; the 133-post run had 34 such lines counted as minor errors.
CATEGORIES = ("accuracy", "fluency", "style", "terminology", "non-translation", "other")
QUOTED = re.compile(r'"([^"]*)"|“([^”]*)”')


def user_turn(src_lang: str, tgt_lang: str, source: str, target: str) -> str:
    return (f"{src_lang} source:\n```{source}```\n{tgt_lang} translation:\n```{target}```\n\n"
            + INSTRUCTION)


def contents(src_lang: str, tgt_lang: str, source: str, target: str) -> list[dict]:
    turns = []
    for sl, tl, s, t, answer in EXAMPLES:
        turns.append({"role": "user", "parts": [{"text": user_turn(sl, tl, s, t)}]})
        turns.append({"role": "model", "parts": [{"text": answer}]})
    turns.append({"role": "user", "parts": [{"text": user_turn(src_lang, tgt_lang, source, target)}]})
    return turns


@dataclass
class Error:
    severity: str
    category: str
    span: str


def parse(answer: str) -> list[Error] | None:
    """Parse the Critical:/Major:/Minor: answer. None when no severity heading is found."""
    severity, errors, seen = None, [], False
    for raw in answer.splitlines():
        line = raw.replace("**", "").strip()
        head = line.rstrip(":").lower()
        if head in WEIGHTS and line.endswith(":"):
            severity, seen = head, True
            continue
        if not line or severity is None or line.lower().startswith("no-error"):
            continue
        if line.lower().rstrip(":") in ("notes", "note", "overall assessment", "overall"):
            severity = None  # commentary after the annotations
            continue
        m = LINE.match(line)
        if m and m.group(1).strip().lower().split("/")[0].strip() in CATEGORIES:
            q = QUOTED.search(m.group(2))  # the span; any explanation after it is dropped
            span = (q.group(1) if q.group(1) is not None else q.group(2)) if q else m.group(2).strip()
            errors.append(Error(severity, m.group(1).strip().lower(), span))
    return errors if seen else None


def score(errors: list[Error]) -> int:
    return -sum(WEIGHTS[e.severity] for e in errors)


def passes(errors: list[Error]) -> bool:
    return not any(e.severity in ("critical", "major") for e in errors)


def flat_prompt(src_lang: str, tgt_lang: str, source: str, target: str) -> str:
    """The same three examples and case as `contents`, in one prompt for a single-turn CLI.

    `claude -p` takes one prompt, so each example's user turn is followed by its answer under
    "MQM annotations:", the label the paper's Figure 2 uses.
    """
    parts = []
    for sl, tl, s, t, answer in EXAMPLES:
        parts.append(user_turn(sl, tl, s, t) + "\n\nMQM annotations:\n" + answer)
    parts.append(user_turn(src_lang, tgt_lang, source, target) + "\n\nMQM annotations:\n")
    return "\n\n".join(parts)
