"""Turn recognised signs into a readable English sentence for a help desk.

This is rule-based: known sign combinations map to natural sentences, anything else is joined in order.
ASL grammar differs from English, so these are suggestions that the visitor can confirm."""

PHRASES = {
    ("HELLO",): "Hello!",
    ("GOODBYE",): "Goodbye!",
    ("THANK YOU",): "Thank you!",
    ("YES",): "Yes.",
    ("NO",): "No.",
    ("HELP",): "I need help.",
    ("WATER",): "May I have some water?",
    ("WHERE",): "Where is it?",
    ("COME",): "Please come here.",
    ("GO",): "I need to go.",
    ("STOP",): "Please stop.",
    ("PLEASE",): "Please.",
    ("PLEASE", "HELP"): "Please help me.",
    ("HELP", "PLEASE"): "Please help me.",
    ("PLEASE", "WATER"): "Water, please.",
    ("WATER", "PLEASE"): "Water, please.",
    ("WHERE", "WATER"): "Where can I get water?",
    ("WATER", "WHERE"): "Where can I get water?",
    ("WHERE", "GO"): "Where should I go?",
    ("GO", "WHERE"): "Where should I go?",
    ("WHERE", "HELP"): "Where can I get help?",
    ("HELP", "WHERE"): "Where can I get help?",
    ("PLEASE", "COME"): "Please come with me.",
    ("COME", "PLEASE"): "Please come with me.",
    ("COME", "HELP"): "Please come and help me.",
    ("PLEASE", "STOP"): "Please stop.",
    ("PLEASE", "GO"): "May I go, please?",
    ("NO", "THANK YOU"): "No, thank you.",
    ("YES", "PLEASE"): "Yes, please.",
    ("NO", "WATER"): "No water, thank you.",
    ("YES", "WATER"): "Yes, I would like some water.",
}
OPENERS = {"HELLO": "Hello!"}
CLOSERS = {"THANK YOU": "Thank you.", "GOODBYE": "Goodbye!"}


def _word(text, lower=False):
    """Spelled words: short ones are usually abbreviations (ID, ATM), keep them in capitals."""
    if len(text) <= 3:
        return text
    return text.lower() if lower else text.capitalize()


def _body(tokens):
    """tokens: list of (kind, text). Greedy longest known phrase first."""
    out, i = [], 0
    while i < len(tokens):
        for size in (3, 2):
            chunk = tokens[i:i + size]
            key = tuple(t for k, t in chunk if k == "sign")
            if len(chunk) == size and len(key) == size and key in PHRASES:
                out.append(PHRASES[key])
                i += size
                break
        else:
            kind, text = tokens[i]
            nxt = tokens[i + 1] if i + 1 < len(tokens) else None
            if kind == "sign" and text == "WHERE" and nxt and nxt[0] == "spelled":
                out.append(f"Where is {_word(nxt[1])}?")
                i += 2
                continue
            if kind == "sign" and text == "HELP" and nxt and nxt[0] == "spelled":
                out.append(f"I need help with {_word(nxt[1], True)}.")
                i += 2
                continue
            if kind == "sign":
                out.append(PHRASES.get((text,), text.capitalize() + "."))
            else:
                out.append(_word(text) + ".")
            i += 1
    return out


def build(items):
    """items: [{"kind": "sign"|"spelled", "text": str}, ...] -> sentence string."""
    tokens = [(i["kind"], i["text"].strip().upper()) for i in items if i.get("text", "").strip()]
    if not tokens:
        return ""
    start, end = [], []
    if len(tokens) > 1 and tokens[0][0] == "sign" and tokens[0][1] in OPENERS:
        start.append(OPENERS[tokens.pop(0)[1]])
    while len(tokens) > 1 and tokens[-1][0] == "sign" and tokens[-1][1] in CLOSERS:
        if tuple(t for _, t in tokens[-2:]) in PHRASES:
            break
        end.insert(0, CLOSERS[tokens.pop()[1]])
    return " ".join(start + _body(tokens) + end)
