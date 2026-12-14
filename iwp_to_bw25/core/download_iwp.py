from pathlib import Path
from typing import Literal

from zenodo_get import download

from iwp_to_bw25.core.constants import IWP_EI_COMPATIBILITY, IWP_VERSION_ZENODO_ID
from iwp_to_bw25.core.utils import iwp_file_name_from_parameters


def download_iwp_xlsx_files(
    version: Literal["2.2.1", "2.1"],
    variant: Literal["expert", "footprint"],
    *,
    output_dir: Path | str = ".",
    include_co2_uptake: bool = False,
    ecoinvent_version: str | None = None,
    exiobase_version: str | None = None,
):
    zenodo_record = IWP_VERSION_ZENODO_ID.get(version)
    if not zenodo_record:
        raise KeyError(
            f"Version {version} of Impact World+ is either not "
            "handled by this package or does not exist"
        )

    file_glob = []
    if ecoinvent_version:
        assert ecoinvent_version in IWP_EI_COMPATIBILITY[version], (
            f"ecoinvent version {ecoinvent_version} is incompatible with"
            f" Impact World+ version {version}"
        )
        file_glob.append(
            iwp_file_name_from_parameters(
                iwp_version=version,
                iwp_variant=variant,
                include_co2_uptake=include_co2_uptake,
                source_biosphere="ecoinvent",
                source_biosphere_version=ecoinvent_version,
            )
        )
    if exiobase_version:
        file_glob.append(
            iwp_file_name_from_parameters(
                iwp_version=version,
                iwp_variant=variant,
                include_co2_uptake=include_co2_uptake,
                source_biosphere="exiobase",
                source_biosphere_version=exiobase_version,
            )
        )

    if not file_glob:
        raise ValueError(
            "An ecoinvent and/or exiobase version must be specified to"
            "download files."
        )
    download(
        zenodo_record,
        file_glob=(
            tuple(file_glob)
            if file_glob
            else iwp_file_name_from_parameters(
                iwp_version=version,
                iwp_variant=variant,
                include_co2_uptake=include_co2_uptake,
            )
        ),
        output_dir=output_dir,
    )
