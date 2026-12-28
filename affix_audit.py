"""Find fixed-length byte-affix slice patterns missing from Ruff FURB188."""
import argparse
import ast
import json
import subprocess
import tokenize
from pathlib import Path


def candidates(text):
    for node in ast.walk(ast.parse(text)):
        match node:
            case ast.If(
                test=ast.Call(func=ast.Attribute(value=ast.Name(id=name), attr=operation),
                              args=[ast.Constant(value=bytes() as affix)], keywords=[]),
                body=[ast.Assign(targets=[ast.Name(id=target)],
                    value=ast.Subscript(value=ast.Name(id=source),
                                        slice=ast.Slice(lower=lower, upper=upper, step=None)))],
                orelse=[],
            ) if name == target == source and affix:
                match operation, lower, upper:
                    case 'startswith', ast.Constant(value=size), None:
                        method = 'removeprefix'
                    case 'endswith', None, ast.UnaryOp(op=ast.USub(), operand=ast.Constant(value=size)):
                        method = 'removesuffix'
                    case _:
                        continue
                if type(size) is int and size == len(affix):
                    yield node.lineno, f'{name}.{method}({affix!r})'


def missing(path, executable):
    with tokenize.open(path) as stream:
        text = stream.read()
    matches = list(candidates(text))
    if not matches:
        return []
    result = subprocess.run(
        [executable, 'check', '--isolated', '--no-cache', '--select', 'FURB188',
         '--target-version', 'py39', '--output-format', 'json', '--stdin-filename', str(path), '-'],
        input=text.encode('utf-8'), capture_output=True, timeout=30, check=False,
    )
    if result.returncode not in (0, 1):
        raise ValueError(result.stderr.decode('utf-8', errors='replace').strip() or 'Ruff failed')
    report = json.loads(result.stdout)
    if any(diagnostic['code'] != 'FURB188' for diagnostic in report):
        raise ValueError('Unexpected diagnostic returned by Ruff')
    reported = {diagnostic['location']['row'] for diagnostic in report}
    return sorted((row, hint) for row, hint in matches if row not in reported)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ruff', default='ruff', help='Ruff executable')
    parser.add_argument('files', type=Path, nargs='+', help='Python source files')
    args = parser.parse_args()
    count = 0
    try:
        for path in args.files:
            for row, hint in missing(path, args.ruff):
                print(f'{path}:{row}: review {hint}')
                count += 1
    except (OSError, SyntaxError, ValueError, subprocess.TimeoutExpired) as exc:
        parser.exit(2, f'audit failed: {exc}\n')
    print(f'{count} candidate(s) not reported by FURB188.')


if __name__ == '__main__':
    main()

