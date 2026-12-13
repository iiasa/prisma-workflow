from pathlib import Path

import pyam
from nomenclature import DataStructureDefinition, RegionProcessor, process
from scenariocompass import ScenarioCompassProcessor

try:
    from climate_processor import MAGICCProcessor, MAGICCRunType, Workflow
    from climate_processor.gcages_wrapper import SCI_OUTPUT_VARIABLES_DIAGNOSTIC

    FOUND_MAGICC = True
except ImportError:
    FOUND_MAGICC = False

here = Path(__file__).absolute().parent


def main(df: pyam.IamDataFrame) -> pyam.IamDataFrame:
    """Project/instance-specific workflow for scenario processing"""

    # Run the validation and region-processing
    definition = DataStructureDefinition(here / "definitions")
    processor = [
        RegionProcessor.from_directory(here / "mappings", definition),
        ScenarioCompassProcessor(),
    ]

    df = process(df, definition, processor=processor)

    # Run climate-processing
    if FOUND_MAGICC:
        df = df.filter(region="World", keep=False).append(
            MAGICCProcessor(
                workflow=Workflow.SCI_V1_1,
                run_type=MAGICCRunType.COMPLETE,
                magicc_worker_number=4,
                magicc_variables=SCI_OUTPUT_VARIABLES_DIAGNOSTIC,
                include_input_data=True,
            ).apply(df.filter(region="World"))
        )

    return df
