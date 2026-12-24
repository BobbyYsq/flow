"""The status card as text: how it starts, where it ends, and which chat it names. Two sides share this and neither
knows the other: card.py writes the card, the chat list (board/chatlist.py) finds it again in old chats' records, where
the board had put it before his words. Changing how a card looks here changes both; cards already in records stay as
they were written, so a new way of writing must keep reading the old one."""
import re

import tools

HEAD = "[flow status card]"


def write(lines):
    """The card's lines as one text. It ends at the first empty line, so none may be inside it."""
    return "\n".join(x for line in (HEAD, *lines) for x in line.split("\n") if x.strip())


def before(card, text):
    """His words with the card in front, as an AI the board runs turn by turn gets them."""
    return card + "\n\n" + text


def split(text):
    """(the card, what came after it) of a turn's first message; ("", text) when no card stands in front."""
    if not text.startswith(HEAD):
        return "", text
    card, _, rest = text.partition("\n\n")
    return card, rest or card


def chat(card):
    """The board's own chat a card names (tools.board_chat), "" when it names none: found by that name alone, since the
    sentence around it is in his language."""
    m = re.search(rf"{re.escape(tools.BOARD)}[^\s（(，,、。]+", card)  # not shown to him
    return m.group(0) if m else ""
