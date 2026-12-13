from tests.support.architecture.config import config_problems, project_config
from tests.support.architecture.demeter import demeter_findings, demeter_violations
from tests.support.architecture.files import PACKAGE, ROOT, fixture_tree, python_files
from tests.support.architecture.gate_files import gate_file_problems, ignored_text, stray_gate_files
from tests.support.architecture.imports import (
    import_problems,
    layer_import_findings,
    module_imports,
)
from tests.support.architecture.jscpd import jscpd_problems, repo_jscpd_problems
from tests.support.architecture.layout import layout_problems, source_entries
from tests.support.architecture.mocks import mock_findings, mock_problems
from tests.support.architecture.names import vendor_findings, vendor_problems

__all__ = [
    "PACKAGE",
    "ROOT",
    "config_problems",
    "demeter_findings",
    "demeter_violations",
    "fixture_tree",
    "gate_file_problems",
    "ignored_text",
    "import_problems",
    "jscpd_problems",
    "layer_import_findings",
    "layout_problems",
    "mock_findings",
    "mock_problems",
    "module_imports",
    "project_config",
    "python_files",
    "repo_jscpd_problems",
    "source_entries",
    "stray_gate_files",
    "vendor_findings",
    "vendor_problems",
]
