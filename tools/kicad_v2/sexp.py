"""Minimal S-expression reader/writer for KiCad files (keeps strings quoted)."""
import re
TOK=re.compile(r'\s*(\(|\)|"(?:[^"\\]|\\.)*"|[^\s()"]+)',re.S)
class Q(str):
    """quoted string"""
def parse(text):
    stack=[[]]; pos=0; n=len(text)
    for m in TOK.finditer(text):
        t=m.group(1)
        if t=='(':
            stack.append([])
        elif t==')':
            x=stack.pop(); stack[-1].append(x)
        elif t[0]=='"':
            stack[-1].append(Q(t[1:-1]))
        else:
            stack[-1].append(t)
    return stack[0][0]
def dump(x,ind=0):
    if isinstance(x,list):
        simple=all(not isinstance(e,list) for e in x)
        if simple:
            return '('+' '.join(dump(e) for e in x)+')'
        out='('+' '.join(dump(e) for e in x if not isinstance(e,list))
        for e in x:
            if isinstance(e,list): out+='\n'+'\t'*(ind+1)+dump(e,ind+1)
        return out+'\n'+'\t'*ind+')'
    if isinstance(x,Q): return '"'+x+'"'
    return str(x)
def head(x): return x[0] if isinstance(x,list) and x else None
def find(x,name): return [e for e in x if isinstance(e,list) and e and e[0]==name]
def find1(x,name):
    r=find(x,name); return r[0] if r else None
def prop(sym,name):
    for p in find(sym,'property'):
        if p[1]==name: return p
    return None
def propval(sym,name):
    p=prop(sym,name); return str(p[2]) if p else None
def at(e):
    a=find1(e,'at'); return (float(a[1]),float(a[2]),float(a[3]) if len(a)>3 else 0.0) if a else None
