from __future__ import annotations

import ast
import operator
import os
import re
import sys
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass
from itertools import groupby

from .guard_runner import Finding

ScopeNode = ast.Module | ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef

CONSTANT_NAME = re.compile(r"^[A-Z0-9_]*[A-Z0-9][A-Z0-9_]*$")
MESSAGE = "constant {name} is reassigned; a constant is assigned once"
PLATFORM = sys.platform
OS_NAME = os.name
VERSION_INFO: tuple[int, ...] = tuple(sys.version_info[:3])
COMPARISONS: dict[
    type[ast.cmpop], Callable[[tuple[int, ...], tuple[int, ...]], bool]
] = {
    ast.Eq: operator.eq,
    ast.NotEq: operator.ne,
    ast.Lt: operator.lt,
    ast.LtE: operator.le,
    ast.Gt: operator.gt,
    ast.GtE: operator.ge,
}
EQUALITY = (ast.Eq, ast.NotEq)


@dataclass(frozen=True, slots=True)
class Binding:
    name: str
    line: int
    column: int
    definition: bool = False


@dataclass(frozen=True, slots=True)
class Placed:
    scope: ast.AST
    binding: Binding


def _binding(name: str, node: ast.AST, definition: bool = False) -> Binding:
    return Binding(
        name, getattr(node, "lineno", 0), getattr(node, "col_offset", 0), definition
    )


def _target_names(target: ast.expr) -> Iterator[Binding]:
    if isinstance(target, ast.Name):
        yield _binding(target.id, target)
    elif isinstance(target, (ast.Tuple, ast.List)):
        for element in target.elts:
            yield from _target_names(element)
    elif isinstance(target, ast.Starred):
        yield from _target_names(target.value)


def _walrus(node: ast.AST | None) -> Iterator[Binding]:
    if node is None or isinstance(node, ast.Lambda):
        return
    if isinstance(node, ast.NamedExpr):
        yield _binding(node.target.id, node.target)
    for child in ast.iter_child_nodes(node):
        yield from _walrus(child)


def _pattern_names(pattern: ast.pattern) -> Iterator[Binding]:
    if isinstance(pattern, (ast.MatchAs, ast.MatchStar)) and pattern.name:
        yield _binding(pattern.name, pattern)
    if isinstance(pattern, ast.MatchMapping) and pattern.rest:
        yield _binding(pattern.rest, pattern)
    for child in ast.iter_child_nodes(pattern):
        if isinstance(child, ast.pattern):
            yield from _pattern_names(child)


def _is_attribute(node: ast.expr, owner: str, attribute: str) -> bool:
    return (
        isinstance(node, ast.Attribute)
        and node.attr == attribute
        and isinstance(node.value, ast.Name)
        and node.value.id == owner
    )


def _host_text(node: ast.expr) -> str | None:
    if _is_attribute(node, "sys", "platform"):
        return PLATFORM
    if _is_attribute(node, "os", "name"):
        return OS_NAME
    return None


def _int(node: ast.expr) -> int | None:
    return (
        node.value
        if isinstance(node, ast.Constant) and type(node.value) is int
        else None
    )


def _ints(node: ast.expr) -> tuple[int, ...] | None:
    if not isinstance(node, ast.Tuple):
        return None
    values = tuple(value for value in map(_int, node.elts) if value is not None)
    return values if len(values) == len(node.elts) else None


def _version_pair(
    left: ast.expr, right: ast.expr
) -> tuple[tuple[int, ...], tuple[int, ...]] | None:
    if _is_attribute(left, "sys", "version_info"):
        literal = _ints(right)
        return None if literal is None else (VERSION_INFO[: len(literal)], literal)
    if isinstance(left, ast.Subscript) and _is_attribute(
        left.value, "sys", "version_info"
    ):
        index, value = _int(left.slice), _int(right)
        if index is None or value is None or not 0 <= index < len(VERSION_INFO):
            return None
        return (VERSION_INFO[index],), (value,)
    return None


def _compare(test: ast.Compare) -> bool | None:
    if len(test.ops) != 1:
        return None
    op, right = test.ops[0], test.comparators[0]
    text = _host_text(test.left)
    if text is not None:
        literal = right.value if isinstance(right, ast.Constant) else None
        if not isinstance(literal, str) or not isinstance(op, EQUALITY):
            return None
        return (text == literal) == isinstance(op, ast.Eq)
    pair = _version_pair(test.left, right)
    compare = COMPARISONS.get(type(op))
    if pair is None or compare is None:
        return None
    return compare(*pair)


def _static(test: ast.expr) -> bool | None:
    if isinstance(test, ast.Constant):
        return bool(test.value)
    if isinstance(test, ast.Name) or isinstance(test, ast.Attribute):
        name = test.id if isinstance(test, ast.Name) else test.attr
        return True if name == "TYPE_CHECKING" else None
    if isinstance(test, ast.UnaryOp) and isinstance(test.op, ast.Not):
        inner = _static(test.operand)
        return None if inner is None else not inner
    if isinstance(test, ast.BoolOp):
        values = tuple(_static(value) for value in test.values)
        if any(value is None for value in values):
            return None
        return all(values) if isinstance(test.op, ast.And) else any(values)
    return _compare(test) if isinstance(test, ast.Compare) else None


def _reachable(node: ast.If) -> tuple[ast.stmt, ...]:
    verdict = _static(node.test)
    if verdict is None:
        return (*node.body, *node.orelse)
    return tuple(node.body if verdict else node.orelse)


def _import_names(node: ast.Import | ast.ImportFrom) -> Iterator[Binding]:
    for alias in node.names:
        if alias.name != "*":
            yield _binding(alias.asname or alias.name.split(".")[0], alias)


def _if(node: ast.If) -> Iterator[Binding | ScopeNode]:
    yield from _walrus(node.test)
    yield from _block(_reachable(node))


def _loop(node: ast.For | ast.AsyncFor | ast.While) -> Iterator[Binding | ScopeNode]:
    if isinstance(node, ast.While):
        yield from _walrus(node.test)
    else:
        yield from _walrus(node.iter)
        yield from _target_names(node.target)
    yield from _block((*node.body, *node.orelse))


def _with(node: ast.With | ast.AsyncWith) -> Iterator[Binding | ScopeNode]:
    for item in node.items:
        yield from _walrus(item.context_expr)
        if item.optional_vars is not None:
            yield from _target_names(item.optional_vars)
    yield from _block(node.body)


def _try(node: ast.Try | ast.TryStar) -> Iterator[Binding | ScopeNode]:
    yield from _block(node.body)
    for handler in node.handlers:
        if handler.name:
            yield _binding(handler.name, handler)
        yield from _block(handler.body)
    yield from _block((*node.orelse, *node.finalbody))


def _match(node: ast.Match) -> Iterator[Binding | ScopeNode]:
    yield from _walrus(node.subject)
    for case in node.cases:
        yield from _pattern_names(case.pattern)
        yield from _walrus(case.guard)
        yield from _block(case.body)


def _simple(node: ast.stmt) -> Iterator[Binding]:
    if isinstance(node, ast.Assign):
        for target in node.targets:
            yield from _target_names(target)
    elif isinstance(node, (ast.AnnAssign, ast.AugAssign)):
        yield from _target_names(node.target)
    elif isinstance(node, (ast.Import, ast.ImportFrom)):
        yield from _import_names(node)
    yield from _walrus(node)


def _block(body: Iterable[ast.stmt]) -> Iterator[Binding | ScopeNode]:
    for node in body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            yield _binding(node.name, node, definition=True)
            yield node
        elif isinstance(node, ast.If):
            yield from _if(node)
        elif isinstance(node, (ast.For, ast.AsyncFor, ast.While)):
            yield from _loop(node)
        elif isinstance(node, (ast.With, ast.AsyncWith)):
            yield from _with(node)
        elif isinstance(node, (ast.Try, ast.TryStar)):
            yield from _try(node)
        elif isinstance(node, ast.Match):
            yield from _match(node)
        else:
            yield from _simple(node)


def _declarations(node: ScopeNode) -> Iterator[ast.Global | ast.Nonlocal]:
    pending: tuple[ast.AST, ...] = tuple(node.body)
    while pending:
        current, pending = pending[0], pending[1:]
        if isinstance(current, (ast.Global, ast.Nonlocal)):
            yield current
        if not isinstance(
            current, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)
        ):
            pending = (*ast.iter_child_nodes(current), *pending)


def _owners(node: ScopeNode, functions: tuple[ast.AST, ...]) -> dict[str, ast.AST]:
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return {}
    enclosing = functions[-2] if len(functions) > 1 else node
    nonlocal_owner = (
        enclosing
        if isinstance(enclosing, (ast.FunctionDef, ast.AsyncFunctionDef))
        else node
    )
    return {
        name: functions[0] if isinstance(statement, ast.Global) else nonlocal_owner
        for statement in _declarations(node)
        for name in statement.names
    }


def _scope(node: ScopeNode, functions: tuple[ast.AST, ...]) -> Iterator[Placed]:
    owners = _owners(node, functions)
    for event in _block(node.body):
        if isinstance(event, Binding):
            yield Placed(owners.get(event.name, node), event)
        elif isinstance(event, ast.ClassDef):
            yield from _scope(event, functions)
        else:
            yield from _scope(event, (*functions, event))


def _redefinitions(group: tuple[Placed, ...]) -> Iterator[Finding]:
    variables = tuple(
        placed.binding for placed in group if not placed.binding.definition
    )
    flagged = variables if len(variables) < len(group) else variables[1:]
    for binding in flagged:
        yield Finding(line=binding.line, message=MESSAGE.format(name=binding.name))


def _group_key(placed: Placed) -> tuple[int, str]:
    return id(placed.scope), placed.binding.name


def constant_redefinition_findings(tree: ast.Module) -> tuple[Finding, ...]:
    placed = sorted(
        (
            item
            for item in _scope(tree, (tree,))
            if CONSTANT_NAME.match(item.binding.name)
        ),
        key=lambda item: (*_group_key(item), item.binding.line, item.binding.column),
    )
    findings = (
        finding
        for _, group in groupby(placed, key=_group_key)
        for finding in _redefinitions(tuple(group))
    )
    return tuple(sorted(findings, key=lambda finding: finding.line))
