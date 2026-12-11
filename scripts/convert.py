#!/usr/bin/env python3

import json
import re
import sys
from pathlib import Path

TOKEN_RE = re.compile(r"""
    \s+ |
    --[^\n]* |
    "(?:\\.|[^"\\])*" |
    '(?:\\.|[^'\\])*' |
    -?\d+\.\d+ |
    -?\d+ |
    [A-Za-z_]\w* |
    [{}\[\],=;]
""", re.VERBOSE)

ESCAPES = {"n": "\n", "t": "\t", "r": "\r", "\\": "\\", '"': '"', "'": "'"}


def unescape(s: str) -> str:
    return re.sub(r"\\(.)", lambda m: ESCAPES.get(m[1], m[1]), s)


def tokenize(src: str) -> list[str]:
    return [t for t in TOKEN_RE.findall(src) if not t.isspace() and not t.startswith("--")]


class Parser:
    def __init__(self, tokens: list[str]):
        self.t = tokens
        self.i = 0

    def peek(self) -> str | None:
        return self.t[self.i] if self.i < len(self.t) else None

    def take(self) -> str:
        tok = self.t[self.i]
        self.i += 1
        return tok

    def value(self):
        tok = self.peek()
        if tok is None:
            raise SyntaxError("unexpected EOF")
        if tok.startswith(('"', "'")):
            return unescape(self.take()[1:-1])
        if tok == "{":
            return self.table()
        if tok in ("true", "false"):
            return self.take() == "true"
        if tok == "nil":
            self.take()
            return None
        if tok[0].isdigit() or tok[0] == "-":
            self.take()
            return float(tok) if "." in tok else int(tok)
        raise SyntaxError(f"unexpected {tok!r}")

    def table(self):
        self.take()
        obj, arr = {}, []
        while self.peek() != "}":
            tok = self.peek()
            if tok in (",", ";"):
                self.take()
                continue
            if tok == "[":
                self.take()
                key = str(self.value())
                self.take()
                self.take()
                obj[key] = self.value()
            elif self.i + 1 < len(self.t) and self.t[self.i + 1] == "=":
                key = self.take()
                self.take()
                obj[key] = self.value()
            else:
                arr.append(self.value())
        self.take()
        return arr if arr and not obj else obj


def main():
    if len(sys.argv) < 2:
        sys.exit("Usage: python lua_to_json.py input.txt [output.json]")

    src_path = Path(sys.argv[1])
    out_path = Path(sys.argv[2]) if len(sys.argv) > 2 else src_path.with_suffix(".json")

    tokens = tokenize(src_path.read_text(encoding="utf-8"))
    start = tokens.index("{", tokens.index("return"))
    data = Parser(tokens[start:]).value()

    out_path.write_text(json.dumps(data, ensure_ascii=False, indent="\t"), encoding="utf-8")
    print(f"Wrote {out_path} ({len(data)} entries)")


if __name__ == "__main__":
    main()