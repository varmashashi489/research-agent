"""Stage 4: research a topic, write a cited Markdown report, and save it.
Usage: python report.py "your topic"
"""
import datetime
import json
import os
import re
import sys

from dotenv import load_dotenv
from google import genai
from google.genai import types

from safety import contains_secret
from agent import ModelUnavailable, generate, run_agent, with_backup_models

load_dotenv()

WRITER_INSTRUCTIONS = """You write clear, honest research reports in Markdown.
Use ONLY the research notes you are given. Do not add facts from your own memory.
Cite sources with numbers in square brackets like [1] or [2][3], using only the
numbered sources provided. If a claim in the notes has no matching numbered
source, leave that claim out.
Structure:
# <Title>
## Summary (3 to 4 sentences)
## Key findings (a bulleted list, each bullet cited)
## Details (a few short paragraphs, cited)
## Limitations and open questions (what the sources did not cover or disagreed on)
Do not write a Sources section. It is added automatically."""


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:50] or "report"


def write_report(topic: str, findings: str, sources: list[str], log=print) -> str:
    client = genai.Client()
    numbered = "\n".join(f"[{i}] {url}" for i, url in enumerate(sources, 1))
    prompt = f"Topic: {topic}\n\nNumbered sources:\n{numbered}\n\nResearch notes:\n{findings}"
    response = with_backup_models(lambda model: generate(
        client, log, model=model, contents=prompt,
        config=types.GenerateContentConfig(system_instruction=WRITER_INSTRUCTIONS),
    ), log)
    body = (response.text or "").strip()
    if not body:
        raise RuntimeError("The model returned an empty report.")

    cited = {int(n) for n in re.findall(r"\[(\d+)\]", body)}
    bad = sorted(n for n in cited if not 1 <= n <= len(sources))
    if bad:
        log(f"Warning: the report cites source numbers that don't exist: {bad}. Check it by hand.")
    if not cited:
        log("Warning: the report has no citations. Check it by hand.")

    # The Sources list is built by our code, so links can never be invented.
    lines = "\n".join(f"{i}. <{url}>" for i, url in enumerate(sources, 1))
    markdown = f"{body}\n\n## Sources\n\n{lines}\n"
    if contains_secret(markdown):
        raise RuntimeError("Report blocked: it contained one of your API keys.")
    return markdown


def save_report(topic: str, markdown: str) -> str:
    os.makedirs("reports", exist_ok=True)
    path = os.path.join("reports", f"{datetime.date.today()}-{slugify(topic)}.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write(markdown)
    return path


STATE_FILE = os.path.join("reports", "last_run.json")


def save_state(topic, findings, sources):
    """Keep the research notes, so a failed report step never wastes the research."""
    os.makedirs("reports", exist_ok=True)
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump({"topic": topic, "findings": findings, "sources": sources}, f)


def make_report(topic: str, log=print, resume=False):
    if resume:
        with open(STATE_FILE, encoding="utf-8") as f:
            state = json.load(f)
        topic, findings, sources = state["topic"], state["findings"], state["sources"]
        log(f"Resuming the saved research on: {topic}")
    else:
        findings, sources = run_agent(topic, log)
        if sources:
            save_state(topic, findings, sources)
    if not sources:
        log("The agent didn't read any pages, so there is nothing reliable to cite. Try again or rephrase.")
        return None, None
    log("Writing the report...")
    markdown = write_report(topic, findings, sources, log)
    return save_report(topic, markdown), markdown


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--resume"]
    resume = "--resume" in sys.argv
    topic = " ".join(args) or ("" if resume else input("Topic to research: "))
    try:
        path, markdown = make_report(topic, resume=resume)
    except ModelUnavailable as err:
        sys.exit(f"\n{err}")
    except ValueError as err:
        sys.exit(f"\n{err}")
    except RuntimeError as err:
        sys.exit(f"\n{err}")
    except FileNotFoundError:
        sys.exit("No saved research found. Run: python report.py \"your topic\"")
    if path:
        print(f"\nSaved to {path}\n")
        print(markdown)
