import logging
from re import Pattern
from typing import List, Literal, Tuple, TypedDict

import bw2data as bd
import pandas as pd
from packaging.version import Version
from pandas import DataFrame, Series

from iwp_to_bw25.core.constants import INCLUDE_CO2_UPTAKE, IWP_EI_COMPATIBILITY


class BiosphereMetadata(TypedDict):
    version: str
    bw_name: str


class DataForMethodWriting(BiosphereMetadata):
    cf_data: DataFrame | Series


def check_biosphere_metadata(
    biosphere_metadata: BiosphereMetadata | None,
    supported_versions: List[str],
    source_db: Literal["ecoinvent", "exiobase"],
    iwp_version: Literal["2.2.1", "2.1"],
) -> BiosphereMetadata | None:
    if not biosphere_metadata:
        return None

    check_biosphere_db_exists(biosphere_metadata["bw_name"])
    check_biosphere_version_is_supported(
        biosphere_metadata["version"], supported_versions, source_db
    )
    check_biosphere_version_is_compatible_with_iwp(
        biosphere_metadata["version"], source_db, iwp_version
    )
    return biosphere_metadata


def check_biosphere_version_is_supported(
    biosphere_version: str,
    supported_versions: List[str],
    source_db: Literal["ecoinvent", "exiobase"],
) -> None:

    if biosphere_version not in supported_versions:
        raise ValueError(
            f"Unsupported {source_db} biosphere version {biosphere_version}."
            f" Supported versions are {supported_versions}"
        )


def check_biosphere_version_is_compatible_with_iwp(
    biosphere_version: str,
    source_db: Literal["ecoinvent", "exiobase"],
    iwp_version: Literal["2.2.1", "2.1"],
):
    if source_db == "ecoinvent":
        if biosphere_version not in IWP_EI_COMPATIBILITY[iwp_version]:
            raise ValueError(
                f"ecoinvent version {biosphere_version} is incompatible with"
                f" Impact World+ version {iwp_version}. Compatible versions are"
                f" {IWP_EI_COMPATIBILITY[iwp_version]}"
            )
    elif source_db == "exiobase":
        if Version(iwp_version) < Version("2.2.1"):
            if Version(biosphere_version) > Version("3.8.2"):
                raise ValueError(
                    f"exiobase version {biosphere_version} is incompatible with"
                    f" Impact World+ version {iwp_version}. Compatible versions are"
                    " 3.8.2 and before."
                )


def check_biosphere_db_exists(biosphere_name: str):
    if not biosphere_name in bd.databases:
        raise ValueError(
            f"Database {biosphere_name} is not in brightway. Make sure to use"
            " a biosphere database that is already imported in your project."
        )


def get_exiobase_suffix_from_version(exiobase_version: str) -> str:
    if Version(exiobase_version) <= Version("3.8.2"):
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


def get_data_for_method_writing(
    cfs: pd.DataFrame | pd.Series | None, biosphere_data: BiosphereMetadata | None
) -> DataForMethodWriting | None:
    if biosphere_data is None:
        return None
    if cfs is None and biosphere_data:
        raise ValueError
    return {"cf_data": cfs, **biosphere_data}


def get_impact_cat_name_and_unit_from_exio_label(
    label: str, pattern: Pattern
) -> Tuple[str, str]:

    name_and_unit_match = pattern.match(label.strip())
    if name_and_unit_match:
        return name_and_unit_match.group("name"), name_and_unit_match.group("unit")

    raise ValueError(f"Could not extract name and unit from label {label}")


def assert_method_is_not_already_imported(
    matching_pattern: str,
    ei_version: str | None,
    exio_version: str | None,
    overwrite_existing_method: bool = False,
) -> bool:
    ei_source = f"ecoinvent-{ei_version}"
    exio_source = ""
    if exio_version:
        exio_source = f"exiobase-{get_exiobase_suffix_from_version(exio_version)}"
    if ei_version:
        if exio_version:
            matching_methods = [
                m
                for m in bd.methods
                if (matching_pattern == m[1])
                and ("; ".join([ei_source, exio_source]) == m[0])
            ]
        else:
            matching_methods = [
                m for m in bd.methods if matching_pattern == m[1] and ei_source == m[0]
            ]
    elif exio_version:
        matching_methods = [
            m for m in bd.methods if matching_pattern == m[1] and exio_source == m[0]
        ]
    else:
        raise ValueError()

    if matching_methods:
        logging.warning(
            "Found %i Impact World+ methods in your current brightway "
            "project that match your biosphere.",
            len(matching_methods),
        )
        if overwrite_existing_method:
            logging.warning(
                "method already exists and overwrite_existing_method is True. Overwriting."
            )
            for m in matching_methods:
                del bd.methods[m]
            return True

        logging.warning(
            "method already exists and overwrite_existing_method is False. Aborting import."
        )
        return False
    return True
