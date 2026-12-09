"""A reader for the small subset of Lean that lean-us-law's generated files use.

It reads the value of each top-level `def` (structures, records, lists, anonymous
constructors, strings, names, enum tags, none/some, numbers, booleans) into
Python values, so the rules and references can be extracted exactly instead of
pattern-matched. Anything it does not understand raises an error.
"""
import re

class Name(str):
    """A Lean constant, e.g. UsLaw.Cfr.T21.«s1.1»."""

class Tag(str):
    """An enum constructor written with a leading dot, e.g. .duty."""

_ws = re.compile(r"(?:\s+|--[^\n]*|/-.*?-/)+", re.S)
_num = re.compile(r"\d+")
_ident = re.compile(r"(?:[A-Za-z_][A-Za-z0-9_'!?]*|«[^»]*»)(?:\.(?:[A-Za-z_][A-Za-z0-9_'!?]*|«[^»]*»))*")
_field = re.compile(r"([A-Za-z_][A-Za-z0-9_]*)\s*:=")
_def = re.compile(r"^(?:noncomputable\s+)?def\s+(«[^»]*»|\S+)\s*:\s*([^\n]*?)\s*:=", re.M)

class ParseError(Exception):
    pass

def _string(s, i):
    # s[i] == '"'
    out, i, n = [], i + 1, len(s)
    while i < n:
        c = s[i]
        if c == '"':
            return "".join(out), i + 1
        if c == "\\":
            d = s[i + 1]
            if d == "n": out.append("\n"); i += 2
            elif d == "t": out.append("\t"); i += 2
            elif d == "\\": out.append("\\"); i += 2
            elif d == '"': out.append('"'); i += 2
            elif d == "'": out.append("'"); i += 2
            elif d == "r": out.append("\r"); i += 2
            elif d == "x":
                out.append(chr(int(s[i + 2:i + 4], 16))); i += 4
            elif d == "u":
                j = s.index("}", i)
                out.append(chr(int(s[i + 3:j], 16))); i = j + 1
            else:
                raise ParseError(f"unknown escape \\{d} at {i}")
        else:
            j = i
            while j < n and s[j] not in '"\\':
                j += 1
            out.append(s[i:j]); i = j
    raise ParseError("unterminated string")

def _skip(s, i):
    m = _ws.match(s, i)
    return m.end() if m else i

def _seq(s, i, close):
    items = []
    i = _skip(s, i)
    if s.startswith(close, i):
        return items, i + len(close)
    while True:
        v, i = value(s, i)
        items.append(v)
        i = _skip(s, i)
        if s.startswith(",", i):
            i = _skip(s, i + 1)
            continue
        if s.startswith(close, i):
            return items, i + len(close)
        raise ParseError(f"expected , or {close} at {i}: {s[i:i+60]!r}")

def value(s, i):
    i = _skip(s, i)
    c = s[i]
    if c == '"':
        return _string(s, i)
    if c == "[":
        return _seq(s, i + 1, "]")
    if c == "⟨":
        v, j = _seq(s, i + 1, "⟩")
        return tuple(v), j
    if c == "(":
        v, j = _seq(s, i + 1, ")")
        return (tuple(v) if len(v) != 1 else v[0]), j
    if c == "{":
        rec, i = {}, _skip(s, i + 1)
        if s.startswith("}", i):
            return rec, i + 1
        while True:
            m = _field.match(s, i)
            if not m:
                raise ParseError(f"expected field at {i}: {s[i:i+60]!r}")
            rec[m.group(1)], i = value(s, m.end())
            i = _skip(s, i)
            if s.startswith(",", i):
                i = _skip(s, i + 1); continue
            if s.startswith("}", i):
                return rec, i + 1
            raise ParseError(f"expected , or }} at {i}: {s[i:i+60]!r}")
    if c == ".":
        m = _ident.match(s, i + 1)
        return Tag(m.group()), m.end()
    if c.isdigit():
        m = _num.match(s, i)
        return int(m.group()), m.end()
    m = _ident.match(s, i)
    if not m:
        raise ParseError(f"unexpected {s[i:i+60]!r} at {i}")
    word, j = m.group(), m.end()
    if word == "none":
        return None, j
    if word == "true":
        return True, j
    if word == "false":
        return False, j
    if word == "some":
        return value(s, j)
    return Name(word), j

def defs(text, types=None):
    """Yield (name, type, value) for every top-level def in a file whose type is
    in `types` (all defs when None)."""
    for m in _def.finditer(text):
        if types is not None and m.group(2) not in types:
            continue
        v, _ = value(text, m.end())
        yield m.group(1), m.group(2), v

def namespace(text):
    m = re.search(r"^namespace\s+(\S+)", text, re.M)
    return m.group(1) if m else ""
