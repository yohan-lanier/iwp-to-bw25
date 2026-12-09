from pathlib import Path
from typing import Literal

from packaging.version import Version
from zenodo_get import download

from iwp_to_bw25.constants import (
    INCLUDE_CO2_UPTAKE,
    IWP_EI_COMPATIBILITY,
    IWP_VERSION_ZENODO_ID,
)


def download_iwp_xlsx_files(
    version: Literal["2.2.1", "2.1"],
    variant: Literal["expert", "footprint"],
    *,
    output_dir: Path | str = ".",
    include_co2_uptake: bool = False,
    ecoinvent_version: Literal["3.8", "3.9", "3.10", "3.11", "3.12"] | None = None,
    exiobase_version: Literal["3.8.2_and_before", "3.9_and_after"] | None = None,
):
    zenodo_record = IWP_VERSION_ZENODO_ID.get(version)
    if not zenodo_record:
        raise KeyError(
            f"Version {version} of Impact World+ is either not "
            "handled by this package or does not exist"
        )
    common_pattern = (
        f"impact_world_plus_{version}"
        f"{INCLUDE_CO2_UPTAKE if include_co2_uptake else ""}_{variant}_version"
    )

    file_glob = []
    if ecoinvent_version:
        assert ecoinvent_version in IWP_EI_COMPATIBILITY[version], (
            f"ecoinvent version {ecoinvent_version} is incompatible with"
            f" Impact World+ version {version}"
        )
        file_glob.append(
            common_pattern + f"_ecoinvent_v{ecoinvent_version.replace(".","")}.xlsx"
        )
    if exiobase_version:
        if Version(version) < Version("2.2.1"):
            file_glob.append(
                (common_pattern + "_exiobase.xlsx").replace(INCLUDE_CO2_UPTAKE, "")
            )
        else:
            file_glob.append(
                (common_pattern + f"_exiobase_{exiobase_version}.xlsx").replace(
                    INCLUDE_CO2_UPTAKE, ""
                )
            )

    download(
        zenodo_record,
        file_glob=tuple(file_glob) if file_glob else common_pattern + "*.xlsx",
        output_dir=output_dir,
    )
