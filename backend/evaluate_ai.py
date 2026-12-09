import os
import statistics
from datetime import datetime
from ai_writer import CONTACT_PATTERN, MAX_LENGTH, MIN_LENGTH, write_description, words_from
from demo_data import ITEMS, CONDITIONS


def checks(text, name, condition):
    words = words_from(name)
    return {
        "length": MIN_LENGTH <= len(text) <= MAX_LENGTH,
        "names the item": any(word in text.lower() for word in words),
        "honest condition": condition != "Needs repair" or "repair" in text.lower(),
        "no contact or price": not CONTACT_PATTERN.search(text),
    }


def run(use_ai):
    rows = []
    for number, (name, description, category, price, topic) in enumerate(ITEMS):
        condition = CONDITIONS[number % len(CONDITIONS)]
        saved_key = None if use_ai else os.environ.pop("ANTHROPIC_API_KEY", None)
        result = write_description(name, category, condition, "")
        if saved_key:
            os.environ["ANTHROPIC_API_KEY"] = saved_key
        rows.append((name, condition, result, checks(result["description"], name, condition)))
    return rows


def summary(title, rows):
    names = list(rows[0][3])
    lines = [f"### {title}", "", "| Check | Passed |", "|---|---|"]
    for check in names:
        passed = sum(1 for row in rows if row[3][check])
        lines.append(f"| {check} | {passed} / {len(rows)} |")
    times = [row[2]["ms"] for row in rows]
    sources = sum(1 for row in rows if row[2]["source"] == "ai")
    lines += [
        f"| written by the AI (not the fallback) | {sources} / {len(rows)} |",
        "",
        f"Time per description: median {statistics.median(times):.0f} ms, slowest {max(times)} ms.",
        "",
    ]
    return lines


def main():
    lines = [
        "# AI description evaluation",
        "",
        f"Run on {datetime.now():%Y-%m-%d %H:%M} with `python evaluate_ai.py` on the {len(ITEMS)} demo items.",
        "",
        "Each description is checked for: a length of 40 to 500 characters, naming the item, saying "
        "\"repair\" when the item needs repair, and having no phone number, email, link or price.",
        "",
    ]
    lines += summary("Built-in fallback (no AI)", run(False))

    if os.getenv("ANTHROPIC_API_KEY"):
        ai_rows = run(True)
        lines += summary(f"Claude ({os.getenv('AI_MODEL', 'claude-haiku-5-5')})", ai_rows)
        lines += ["### Three AI examples", ""]
        for name, condition, result, _ in ai_rows[:3]:
            lines.append(f"- **{name}** ({condition}): {result['description']}")
        lines.append("")
    else:
        lines += ["Claude was not tested because `ANTHROPIC_API_KEY` is not set in `.env`.", ""]

    output = os.path.join(os.path.dirname(__file__), "ai_evaluation_results.md")
    with open(output, "w") as f:
        f.write("\n".join(lines))
    print("\n".join(lines))
    print(f"Saved to {output}")


if __name__ == "__main__":
    main()
