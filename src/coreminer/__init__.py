"""API Python pública e estável do CoreMiner-Sim (sem dependência de FastAPI/UI).

Toda integração (CLI, REST, MCP, scripts ou agentes de IA) deve importar daqui para
reutilizar o núcleo oficial e o solver Wegstein sem duplicação.
"""

from importlib.metadata import PackageNotFoundError, version

from coreminer.analysis import SensitivityPoint, SensitivityResult, run_sensitivity
from coreminer.calibration import (
    CycloneObservation,
    ProjectCalibration,
    calibrate_cyclone,
    fit_plitt_factors,
)
from coreminer.design.concentration_memory import concentration_memory
from coreminer.design.concentration_schema import ConcentrationRequest, ConcentrationResult
from coreminer.design.memory import calc_memory
from coreminer.design.optimize import design_grinding
from coreminer.design.schema import DesignRequest, DesignResult, Sourced
from coreminer.design.synthesize import synthesize_circuit
from coreminer.equipment import Equipment, EquipmentParams, load_equipment_types
from coreminer.example import example_project, iron_ore_project, pelletizing_project
from coreminer.importers import (
    CellProvenance,
    DatasetInspection,
    ImportedPsdDataset,
    ValidationIssue,
    import_psd_dataset,
    inspect_dataset,
    regrid_passing_to_classes,
    validate_psd_values,
)
from coreminer.mapping import Mapping, SheetView, inspect_sheet, read_mapped
from coreminer.project import (
    SUPPORTED_FORMAT_VERSION,
    ConnectionSpec,
    FeedSpec,
    Measurement,
    PortRef,
    Project,
    SimulationResult,
    SpeciesSpec,
    StreamResult,
    UnitSpec,
    build_units,
    simulate,
    solve,
)
from coreminer.sizing import SizeGrid
from coreminer.solver.circuit import CircuitResult, Connection, Port, Residual, UnitError
from coreminer.solver.circuit import solve_circuit as solve_circuit
from coreminer.solver.fixed_point import ConvergenceError, FixedPointResult, solve_fixed_point
from coreminer.spreadsheet import to_csv, to_xlsx
from coreminer.stream import WATER_DENSITY_T_M3, Species, Stream, mix
from coreminer.template import ImportPreview, build_template, read_template

try:
    __version__ = version("coreminer")
except PackageNotFoundError:  # pragma: no cover
    __version__ = "0.0.0"

__all__ = [
    "SUPPORTED_FORMAT_VERSION",
    "WATER_DENSITY_T_M3",
    "CellProvenance",
    "CircuitResult",
    "ConcentrationRequest",
    "ConcentrationResult",
    "Connection",
    "ConnectionSpec",
    "ConvergenceError",
    "CycloneObservation",
    "DatasetInspection",
    "DesignRequest",
    "DesignResult",
    "Equipment",
    "EquipmentParams",
    "FeedSpec",
    "FixedPointResult",
    "ImportPreview",
    "ImportedPsdDataset",
    "Mapping",
    "Measurement",
    "Port",
    "PortRef",
    "Project",
    "ProjectCalibration",
    "Residual",
    "SensitivityPoint",
    "SensitivityResult",
    "SheetView",
    "SimulationResult",
    "SizeGrid",
    "Sourced",
    "Species",
    "SpeciesSpec",
    "Stream",
    "StreamResult",
    "UnitError",
    "UnitSpec",
    "ValidationIssue",
    "__version__",
    "build_template",
    "build_units",
    "calc_memory",
    "calibrate_cyclone",
    "concentration_memory",
    "design_grinding",
    "example_project",
    "fit_plitt_factors",
    "import_psd_dataset",
    "inspect_dataset",
    "inspect_sheet",
    "iron_ore_project",
    "load_equipment_types",
    "mix",
    "pelletizing_project",
    "read_mapped",
    "read_template",
    "regrid_passing_to_classes",
    "run_sensitivity",
    "simulate",
    "solve",
    "solve_circuit",
    "solve_fixed_point",
    "synthesize_circuit",
    "to_csv",
    "to_xlsx",
    "validate_psd_values",
]
