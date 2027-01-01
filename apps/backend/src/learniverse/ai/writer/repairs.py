"""What a second order says about the first draft: which rules were broken, never what was written."""

from collections.abc import Mapping, Sequence

AGAIN = "A first draft was refused. Write a new one, and take care of this:"
# A wrong shape can have as many faults as the model wrote things.
MOST_FAULTS = 10

# One sentence for each code of `BadDraft`.
SENTENCES: Mapping[str, str] = {
    "sign": "Use letters, spaces and plain punctuation only. No digit, no symbol, no markup.",
    "link": "Write no address, and put a space after each full stop.",
    "no_letter": "The objective and each explanation are sentences.",
    "unknown_evidence": "In `evidence`, use only handles of the material.",
    "page_alone": "In `evidence`, name a fact too. A page from school is never enough alone.",
    "answer_shown": "The explanations name both numbers of a question. Name one number at most.",
    "same_numbers": "In each pair, the two numbers are different.",
    "pair_used_twice": "The nine pairs are all different, even turned around. The example is one of them.",
}


def repairs(wrong: Sequence[str]) -> list[str]:
    """`wrong` comes from `Misshapen` or from `BadDraft`: a place, then a code."""
    said = dict.fromkeys(SENTENCES.get(one.rpartition(": ")[2], f"Wrong shape, {one}.") for one in wrong)
    return [AGAIN, *(f"- {one}" for one in [*said][:MOST_FAULTS])]
