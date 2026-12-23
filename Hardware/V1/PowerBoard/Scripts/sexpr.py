"""Minimal S-expression reader/writer for KiCad files (our own code)."""
import re

class Sym(str):
    """An unquoted atom."""
    pass

_tok = re.compile(r'\s*(?:(\()|(\))|"((?:[^"\\]|\\.)*)"|([^\s()"]+))', re.S)

def parse(text):
    stack = [[]]
    pos = 0
    n = len(text)
    while True:
        m = _tok.match(text, pos)
        if not m:
            if text[pos:].strip():
                raise ValueError("parse error at %d" % pos)
            break
        pos = m.end()
        if m.group(1):
            stack.append([])
        elif m.group(2):
            lst = stack.pop()
            stack[-1].append(lst)
        elif m.group(3) is not None:
            stack[-1].append(m.group(3).replace('\\"', '"').replace('\\\\', '\\'))
        else:
            stack[-1].append(Sym(m.group(4)))
        if pos >= n:
            break
    return stack[0]

def q(s):
    return '"' + str(s).replace('\\', '\\\\').replace('"', '\\"') + '"'

def dump(x, indent=0):
    """Serialise; lists of atoms stay on one line."""
    if isinstance(x, list):
        if all(not isinstance(e, list) for e in x):
            return "(" + " ".join(dump(e) for e in x) + ")"
        parts = []
        head = []
        for e in x:
            if isinstance(e, list):
                break
            head.append(dump(e))
        out = "(" + " ".join(head)
        for e in x[len(head):]:
            out += "\n" + "\t" * (indent + 1) + dump(e, indent + 1)
        out += "\n" + "\t" * indent + ")"
        return out
    if isinstance(x, Sym):
        return str(x)
    if isinstance(x, bool):
        return "yes" if x else "no"
    if isinstance(x, (int,)):
        return str(x)
    if isinstance(x, float):
        s = ("%.4f" % x).rstrip("0").rstrip(".")
        return s if s not in ("-0", "") else "0"
    return q(x)

def find(lst, key):
    for e in lst:
        if isinstance(e, list) and e and e[0] == key:
            return e
    return None

def findall(lst, key):
    return [e for e in lst if isinstance(e, list) and e and e[0] == key]
