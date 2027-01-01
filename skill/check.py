"""Report long Python functions and exact repeated bodies of three or more statements."""
import ast
import sys
from pathlib import Path

def issues(path, seen, strict=False):
    source = Path(path).read_text(encoding='utf8')
    for node in ast.walk(ast.parse(source)):
        if not isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)):
            continue
        label = f'{path}:{node.lineno} {node.name}'
        if strict and node.end_lineno-node.lineno+1 > 15:
            yield label+' exceeds 15 lines'
        body = tuple(map(ast.dump,node.body))
        if len(body)>=3 and body in seen:
            yield label+' duplicates '+seen[body]
        seen[body] = label

if __name__ == '__main__':
    cache = {}
    args = [arg for arg in sys.argv[1:] if arg!='--strict-length']
    paths = sorted(Path.cwd().glob('*.py')) if args==['--project'] else args
    if not paths:
        raise SystemExit('Supply Python files or --project in a Python project')
    warnings = [msg for path in paths for msg in issues(path,cache,'--strict-length' in sys.argv)]
    for warning in warnings:
        print(warning)
    sys.exit(bool(warnings))
