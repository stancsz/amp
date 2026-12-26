"""Conservative research-only detection of newly unresolved Python globals."""
import ast
import builtins
import symtable


def unresolved(source, filename):
    tree = ast.parse(source, filename)
    # Dynamic namespaces can supply names that static analysis cannot see.
    if any(isinstance(n, ast.ImportFrom) and any(a.name == "*" for a in n.names)
           or isinstance(n, ast.Name) and n.id in {"exec", "eval", "globals", "locals", "__getattr__"}
           for n in ast.walk(tree)):
        return None
    table = symtable.symtable(source, filename, "exec")
    defined = {s.get_name() for s in table.get_symbols()
               if s.is_assigned() or s.is_imported() or s.is_namespace()}
    def referenced(scope):
        found = {s.get_name() for s in scope.get_symbols()
                 if s.is_global() and s.is_referenced()}
        for child in scope.get_children():
            found.update(referenced(child))
        return found
    return referenced(table) - defined - set(dir(builtins)) - {
        "__name__", "__file__", "__package__", "__doc__", "__spec__", "__loader__", "__builtins__",
        "__annotations__", "__cached__"}


def check_pair(name, original, changed):
    if len(original) > 1048576 or len(changed) > 1048576:
        return []
    try:
        before = unresolved(original, name)
        after = unresolved(changed, name)
    except (SyntaxError, ValueError, UnicodeError):
        return []  # Syntax guard handles invalid files.
    if before is None or after is None:
        return []
    return [{"path": name, "error": "new unresolved global", "name": n}
            for n in sorted(after - before)][:8]
