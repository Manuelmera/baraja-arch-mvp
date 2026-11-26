import ast
import pathlib

SRC_ROOT = pathlib.Path("src")


def _get_imports(package_rel_path: str) -> set[str]:
    imports: set[str] = set()
    target = SRC_ROOT / package_rel_path
    for py_file in target.rglob("*.py"):
        tree = ast.parse(py_file.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imports.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imports.add(node.module)
    return imports


def test_rule_plugins_have_no_cross_coupling():
    """Prueba 1: Aislamiento estricto entre plug-ins de reglas (ADR-02 / ADR-03)."""
    clasica_imports = _get_imports("plugins/rules/clasica")
    apuntado_imports = _get_imports("plugins/rules/apuntado")
    assert not any("plugins.rules.apuntado" in imp for imp in clasica_imports)
    assert not any("plugins.rules.clasica" in imp for imp in apuntado_imports)


def test_presentation_isolated_from_persistence():
    """Prueba 2: La capa Presentation/API nunca accede directamente a SQLiteGameStateRepository."""
    presentation_imports = _get_imports("presentation")
    assert not any("core.persistence" in imp for imp in presentation_imports)
    assert not any("sqlalchemy" in imp for imp in presentation_imports)


def test_orchestration_decoupled_from_concrete_plugins():
    """Prueba 3: TurnOrchestrator solo depende del contrato IGameModePlugin y GameModeRegistry."""
    orch_imports = _get_imports("core/orchestration")
    assert not any("plugins.rules" in imp for imp in orch_imports)


def test_core_rules_pure_without_outbound_project_dependencies():
    """Prueba 4: El núcleo puro de reglas (core.rules) tiene Ce = 0 hacia otros paquetes del sistema."""
    rules_imports = _get_imports("core/rules")
    assert not any(imp.startswith("src.") and not imp.startswith("src.core.rules") for imp in rules_imports)


def test_no_cyclic_dependencies_in_packages():
    """Prueba 5: Ausencia de dependencias cíclicas entre los paquetes arquitectónicos."""
    packages = [
        "presentation",
        "core.orchestration",
        "core.rules",
        "core.persistence",
        "plugins.rules.clasica",
        "plugins.rules.apuntado",
        "sync",
    ]
    graph: dict[str, set[str]] = {pkg: set() for pkg in packages}
    for pkg in packages:
        imports = _get_imports(pkg.replace(".", "/"))
        for imp in imports:
            for other in packages:
                if other != pkg and imp.startswith(f"src.{other}"):
                    graph[pkg].add(other)

    visited: set[str] = set()
    rec_stack: set[str] = set()

    def has_cycle(node: str) -> bool:
        visited.add(node)
        rec_stack.add(node)
        for neighbor in graph[node]:
            if neighbor not in visited and has_cycle(neighbor):
                return True
            if neighbor in rec_stack:
                return True
        rec_stack.remove(node)
        return False

    for pkg in packages:
        if pkg not in visited:
            assert not has_cycle(pkg), f"Ciclo de dependencias detectado involucrando a {pkg}"
