#!/usr/bin/env python3
import os
import re
import shutil
import subprocess
import sys
import termios
import tty

HINT_KEYS = "asdfghjklqwertyuiopzxcvbnm"

# WezTerm-style hint letters, with matched text highlighted separately.
HINT_COLOR = "\033[1;31m"  # Bold bright red
MATCH_COLOR = "\033[1;36m"  # Bold bright cyan
RESET = "\033[0m"
UPPERCASE_LABELS = False  # Display hint letters in uppercase (e.g. 'A', 'S')


def generate_hints(count):
    if count <= len(HINT_KEYS):
        return list(HINT_KEYS[:count])
    hints = []
    for k1 in HINT_KEYS:
        for k2 in HINT_KEYS:
            hints.append(k1 + k2)
            if len(hints) == count:
                return hints
    return hints


def copy_to_clipboard(text):
    try:
        p = subprocess.Popen(["pbcopy"], stdin=subprocess.PIPE)
        p.communicate(text.encode("utf-8"))
    except Exception:
        pass


def paste_to_terminal(block_id, text):
    if not block_id:
        return
    rex_bin = (
        shutil.which("rex")
        or "/Users/adam/Library/Application Support/com.superlogical.rex/RexServer/Versions/Current/Rex Server.app/Contents/MacOS/rex"
    )
    try:
        subprocess.run([rex_bin, "block", "send", "-b", block_id, text], check=True)
    except Exception:
        pass

def restore_focus(session_id, block_id):
    if not session_id or not block_id:
        return
    rex_bin = shutil.which("rex") or "/Users/adam/Library/Application Support/com.superlogical.rex/RexServer/Versions/Current/Rex Server.app/Contents/MacOS/rex"
    try:
        subprocess.run(
            [rex_bin, "block", "focus", block_id, "--session", session_id],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except Exception:
        pass


def extract_matches_from_line(line):
    matches = []  # list of (start, end, text)

    # 1. URLs
    for m in re.finditer(
        r'(?:https?://|git@|git://|ssh://|ftp://|file://)[^\s\'"<>\)]+', line
    ):
        matches.append((m.start(), m.end(), m.group(0)))

    # 2. UUIDs
    for m in re.finditer(
        r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b",
        line,
    ):
        matches.append((m.start(), m.end(), m.group(0)))

    # 3. IP with port
    for m in re.finditer(r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}(?::\d+)?\b", line):
        matches.append((m.start(), m.end(), m.group(0)))

    # 4. Git diff paths: lines with "diff --git a/... b/...", "--- a/...", "+++ b/...", or "a/... b/..."
    # Matches the actual file path without the "a/" or "b/" prefix, as in WezTerm defaults
    for m in re.finditer(
        r"(?:(?<=--- a/)|(?<=\+\+\+ b/)|(?<=diff --git a/)|(?<=diff --git b/)|(?<=\s[ab]/)|(?<=^[ab]/))([a-zA-Z0-9_.-]+(?:/[a-zA-Z0-9_.-]+)+)",
        line,
    ):
        matches.append((m.start(1), m.end(1), m.group(1)))

    # 5. Full filesystem paths: absolute, home (~), or relative (./, ../, or word/word)
    # Greedy and non-overlapping: ensures ../bin/sb-bash is matched as one single full path
    for m in re.finditer(
        r"(?<![a-zA-Z0-9_./-])(?:~|\.{1,2}|[a-zA-Z0-9_.-]+)?(?:/[a-zA-Z0-9_.-]+)+", line
    ):
        text = m.group(0)
        # In git diff context (diff --git, ---, +++), skip if it still has a/ or b/ since rule 4 captured the clean path
        if text.startswith("a/") or text.startswith("b/"):
            if "diff --git" in line or line.startswith("---") or line.startswith("+++"):
                continue
        matches.append((m.start(), m.end(), text))

    # 6. Git commit hashes / SHA (7 to 40 hex chars)
    for m in re.finditer(r"\b[0-9a-f]{7,40}\b", line):
        matches.append((m.start(), m.end(), m.group(0)))

    # 7. Hex numbers
    for m in re.finditer(r"\b0x[0-9a-fA-F]+\b", line):
        matches.append((m.start(), m.end(), m.group(0)))

    # 8. Numeric IDs (4+ digits)
    for m in re.finditer(r"\b[0-9]{4,}\b", line):
        matches.append((m.start(), m.end(), m.group(0)))

    # Deduplicate and sort: keep the earliest / longest match, discarding overlapping sub-matches
    matches.sort(key=lambda x: (x[0], -(x[1] - x[0])))
    filtered = []
    last_end = -1
    for start, end, text in matches:
        if start >= last_end:
            filtered.append((start, end, text))
            last_end = end

    return filtered


def main():
    if len(sys.argv) < 2 or not os.path.exists(sys.argv[1]):
        return

    target_block_id = sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] else None
    target_session_id = sys.argv[3] if len(sys.argv) > 3 and sys.argv[3] else None

    with open(sys.argv[1], "r", encoding="utf-8", errors="replace") as f:
        content = f.read()

    lines = content.splitlines()

    try:
        term_height = os.get_terminal_size().lines
    except Exception:
        term_height = 24

    visible_lines = lines[-term_height:] if len(lines) > term_height else lines

    matches = []
    for line_idx, line in enumerate(visible_lines):
        line_matches = extract_matches_from_line(line)
        for start, end, text in line_matches:
            matches.append((line_idx, start, end, text))

    if not matches:
        sys.stdout.write("\a")  # subtle bell
        sys.stdout.flush()
        restore_focus(target_session_id, target_block_id)
        return

    hints = generate_hints(len(matches))
    match_hints = {}
    hint_to_text = {}

    # Assign home-row hints from bottom to top (closest to cursor/prompt first)
    for idx, hint in enumerate(hints):
        match_idx = len(matches) - 1 - idx
        match_hints[match_idx] = hint
        hint_to_text[hint] = matches[match_idx][3]

    matches_by_line = {}
    for idx, (line_idx, start, end, text) in enumerate(matches):
        matches_by_line.setdefault(line_idx, []).append(
            (start, end, match_hints[idx], text)
        )

    # Clear screen and render lines with WezTerm-style in-place colored hint letters
    sys.stdout.write("\033[H\033[2J")
    for line_idx, line in enumerate(visible_lines):
        if line_idx in matches_by_line:
            sorted_line_matches = sorted(
                matches_by_line[line_idx], key=lambda x: x[0], reverse=True
            )
            for start, end, hint, text in sorted_line_matches:
                label = hint.upper() if UPPERCASE_LABELS else hint
                hint_len = len(label)
                hint_tag = f"{HINT_COLOR}{label}{RESET}"
                # The hint replaces the match's first character(s); color the remainder
                # independently so the match stays distinguishable without a background.
                match_tail = f"{MATCH_COLOR}{text[hint_len:]}{RESET}"
                line = line[:start] + hint_tag + match_tail + line[end:]
        end_sep = "\r\n" if line_idx < len(visible_lines) - 1 else ""
        sys.stdout.write(line + end_sep)
    sys.stdout.flush()

    fd = sys.stdin.fileno()
    old_term = termios.tcgetattr(fd)
    typed = ""
    is_uppercase = False
    max_hint_len = max(len(h) for h in hint_to_text.keys())

    try:
        tty.setraw(fd)
        while True:
            ch = sys.stdin.read(1)
            if ch in ("\x1b", "\x03", "\x04"):  # Esc, Ctrl-C, Ctrl-D
                return
            if ch.isupper():
                is_uppercase = True
            typed += ch.lower()
            if typed in hint_to_text:
                selected = hint_to_text[typed]
                copy_to_clipboard(selected)
                if is_uppercase and target_block_id:
                    paste_to_terminal(target_block_id, selected)
                return
            if len(typed) >= max_hint_len or not any(
                h.startswith(typed) for h in hint_to_text
            ):
                return
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old_term)
        # Restore the source pane before this temporary layer's process exits.
        restore_focus(target_session_id, target_block_id)


if __name__ == "__main__":
    main()
