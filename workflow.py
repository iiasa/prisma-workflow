from pathlib import Path
from typing import Any

import pyam
from nomenclature import (
    DataStructureDefinition,
    RegionAggregationMapping,
    RegionProcessor,
    process,
)
from nomenclature.processor import Processor
from pydantic import ConfigDict
from scenariocompass import ScenarioCompassProcessor

try:
    from climate_processor import MAGICCProcessor, MAGICCRunType, Workflow
    from climate_processor.gcages_wrapper import SCI_OUTPUT_VARIABLES_DIAGNOSTIC

    FOUND_MAGICC = True
except ImportError:
    FOUND_MAGICC = False

here = Path(__file__).absolute().parent


class ClusterRegionProcessor(Processor):
    definition: DataStructureDefinition
    processor: RegionProcessor
    append: bool = True

    model_config = ConfigDict(arbitrary_types_allowed=True)

    def __init__(self, /, definition: DataStructureDefinition, **kwargs: Any) -> None:
        super().__init__(
            definition=definition,
            processor=RegionProcessor(
                region_codelist=definition.region,
                variable_codelist=definition.variable,
                mappings={
                    "*": RegionAggregationMapping.from_yaml(
                        here / "mappings/cluster_regions_mapping.yaml"
                    )
                },
            ),
            **kwargs,
        )

    def apply(self, df: pyam.IamDataFrame) -> pyam.IamDataFrame:

        for model in df.model:
            self.processor.mappings[model] = self.processor.mappings["*"]

        res = self.processor.apply(df.filter(region="*(R10)"))
        return df.append(res) if self.append else res


def main(df: pyam.IamDataFrame) -> pyam.IamDataFrame:
    """Project/instance-specific workflow for scenario processing"""

    # Run the validation and region-processing
    definition = DataStructureDefinition(here / "definitions")
    processor = [
        RegionProcessor.from_directory(here / "mappings", definition),
        ClusterRegionProcessor(definition=definition),
        ScenarioCompassProcessor(),
    ]

    df = process(df, definition, processor=processor)

    # Run climate-processing
    if FOUND_MAGICC:
        df = MAGICCProcessor(
            workflow=Workflow.SCI_V1_1,
            run_type=MAGICCRunType.COMPLETE,
            magicc_worker_number=4,
            magicc_variables=SCI_OUTPUT_VARIABLES_DIAGNOSTIC,
            include_input_data=True,
        ).apply(df)

    return df
