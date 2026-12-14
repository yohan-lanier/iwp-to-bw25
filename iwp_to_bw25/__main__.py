from pathlib import Path
from typing import Literal

from iwp_to_bw25.constants import EI_SUPPORTED_VERSIONS, EXIOBASE_SUPPORTED_VERSIONS
from iwp_to_bw25.download_iwp import download_iwp_xlsx_files
from iwp_to_bw25.utils import BiosphereData, check_biosphere_version_is_supported


def import_iwp_to_bw25(
    version: Literal["2.2.1", "2.1"],
    variant: Literal["expert", "footprint"],
    ecoinvent_biosphere: BiosphereData | None = None,
    exiobase_biosphere: BiosphereData | None = None,
    *,
    output_dir: Path | str = ".",
    include_co2_uptake: bool = False,
) -> None:
    if not ecoinvent_biosphere and not exiobase_biosphere:
        raise ValueError(
            "An ecoinvent and/or exiobase version must be specified to"
            "use this module."
        )
    ei_version, ei_name = check_biosphere_version_is_supported(
        ecoinvent_biosphere, EI_SUPPORTED_VERSIONS, "ecoinvent"
    )
    exio_version, exio_name = check_biosphere_version_is_supported(
        exiobase_biosphere, EXIOBASE_SUPPORTED_VERSIONS, "exiobase"
    )

    download_iwp_xlsx_files(
        version=version,
        variant=variant,
        ecoinvent_version=ei_version,
        exiobase_version=exio_version,
        output_dir=output_dir,
        include_co2_uptake=include_co2_uptake,
    )


if __name__ == "__main__":
    download_iwp_xlsx_files(
        version="2.1",
        variant="expert",
        ecoinvent_version="3.9",
        exiobase_version="3.8.2_and_before",
        include_co2_uptake=True,
    )
