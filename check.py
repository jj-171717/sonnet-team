"""Report long Python functions and exact repeated bodies of three or more statements."""
import ast
import sys
from pathlib import Path

def issues(path, seen):
    source = Path(path).read_text(encoding='utf8')
    for node in ast.walk(ast.parse(source)):
        if not isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)):
            continue
        label = f'{path}:{node.lineno} {node.name}'
        if node.end_lineno-node.lineno+1 > 15:
            yield label+' exceeds 15 lines'
        body = tuple(map(ast.dump,node.body))
        if len(body)>=3 and body in seen:
            yield label+' duplicates '+seen[body]
        seen[body] = label

if __name__ == '__main__':
    cache = {}
    warnings = [msg for path in sys.argv[1:] for msg in issues(path,cache)]
    for warning in warnings:
        print(warning)
    sys.exit(bool(warnings))
