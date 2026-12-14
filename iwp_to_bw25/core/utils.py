from typing import List, Literal, Tuple, TypedDict

from packaging.version import Version

from iwp_to_bw25.core.constants import INCLUDE_CO2_UPTAKE


class BiosphereData(TypedDict):
    version: str
    bw_name: str


def check_biosphere_version_is_supported(
    biosphere_data: BiosphereData | None,
    supported_versions: List[str],
    source_db: Literal["ecoinvent", "exiobase"],
) -> Tuple[str, str] | Tuple[None, None]:

    if not biosphere_data:
        return (None, None)

    version = biosphere_data["version"]
    if version not in supported_versions:
        raise ValueError(
            f"Unsupported {source_db} biosphere version {version}."
            f" Supported versions are {supported_versions}"
        )
    return version, biosphere_data["bw_name"]


def get_exiobase_suffix_from_version(exiobase_version: str) -> str:
    if Version(exiobase_version) < Version("3.8.2"):
        return "3.8.2_and_before"
    return "3.9_and_after"


def iwp_file_name_from_parameters(
    iwp_version: Literal["2.2.1", "2.1"],
    iwp_variant: Literal["expert", "footprint"],
    *,
    include_co2_uptake: bool = False,
    source_biosphere: Literal["ecoinvent", "exiobase"] | None = None,
    source_biosphere_version: str | None = None,
) -> str:
    common_pattern = (
        f"impact_world_plus_{iwp_version}"
        f"{INCLUDE_CO2_UPTAKE if include_co2_uptake else ''}_{iwp_variant}_version"
    )
    if not source_biosphere:
        return common_pattern + "*.xlsx"

    assert (
        source_biosphere_version
    ), "If source_biosphere is specified, source_biosphere_version must also be specified"

    if source_biosphere == "ecoinvent":
        return (
            common_pattern
            + f"_ecoinvent_v{source_biosphere_version.replace('.','')}.xlsx"
        )
    if source_biosphere == "exiobase":
        if Version(iwp_version) < Version("2.2.1"):
            return (common_pattern + "_exiobase.xlsx").replace(INCLUDE_CO2_UPTAKE, "")
        return (
            common_pattern
            + f"_exiobase_{get_exiobase_suffix_from_version(source_biosphere_version)}.xlsx"
        ).replace(INCLUDE_CO2_UPTAKE, "")

    raise ValueError(
        f"Unsupported source biosphere {source_biosphere}."
        " Must be either 'ecoinvent' or 'exiobase'."
    )
