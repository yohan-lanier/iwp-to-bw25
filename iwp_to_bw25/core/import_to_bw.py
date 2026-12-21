import logging
import re
from pathlib import Path
from typing import Any, Dict, Literal, Tuple, cast

import bw2data as bd
import pandas as pd
from tqdm import tqdm

from iwp_to_bw25.core.constants import (
    CC_CATEGORIES,
    CC_CATEGORIES_SUFFIXES,
    EI_SUPPORTED_VERSIONS,
    EXIOBASE_SUPPORTED_VERSIONS,
    INCLUDE_CO2_UPTAKE,
    IWP_ECOINVENT_USEFUL_COLUMNS,
    IWP_TOTAL_CAT_TO_UNIT,
)
from iwp_to_bw25.core.download_iwp import download_iwp_xlsx_files
from iwp_to_bw25.core.utils import (
    BiosphereMetadata,
    DataForMethodWriting,
    assert_method_is_not_already_imported,
    check_biosphere_metadata,
    get_data_for_method_writing,
    get_exiobase_suffix_from_version,
    get_impact_cat_name_and_unit_from_exio_label,
    iwp_file_name_from_parameters,
)


def import_iwp_to_bw25(
    version: Literal["2.2.1", "2.1"],
    variant: Literal["expert", "footprint"],
    ecoinvent_biosphere: BiosphereMetadata | None = None,
    exiobase_biosphere: BiosphereMetadata | None = None,
    *,
    output_dir: Path | str = ".",
    include_co2_uptake: bool = False,
    overwrite_existing_method: bool = False,
) -> str:
    if not ecoinvent_biosphere and not exiobase_biosphere:
        raise ValueError(
            "An ecoinvent and/or exiobase version must be specified to"
            "use this module."
        )
    ecoinvent_biosphere = check_biosphere_metadata(
        ecoinvent_biosphere, EI_SUPPORTED_VERSIONS, "ecoinvent", iwp_version=version
    )
    exiobase_biosphere = check_biosphere_metadata(
        exiobase_biosphere, EXIOBASE_SUPPORTED_VERSIONS, "exiobase", iwp_version=version
    )

    ei_version = ecoinvent_biosphere["version"] if ecoinvent_biosphere else None
    exio_version = exiobase_biosphere["version"] if exiobase_biosphere else None

    download_iwp_xlsx_files(
        version=version,
        variant=variant,
        ecoinvent_version=ei_version,
        exiobase_version=exio_version,
        output_dir=output_dir,
        include_co2_uptake=include_co2_uptake,
    )

    ei_cfs, exio_cfs = load_cfs(
        file_dir=output_dir,
        iwp_version=version,
        iwp_variant=variant,
        ecoinvent_version=ei_version,
        exiobase_version=exio_version,
        include_co2_uptake=include_co2_uptake,
    )

    return write_iwp_method_to_bw(
        version=version,
        variant=variant,
        ei_data=get_data_for_method_writing(ei_cfs, ecoinvent_biosphere),
        exio_data=get_data_for_method_writing(exio_cfs, exiobase_biosphere),
        overwrite_existing_method=overwrite_existing_method,
        include_co2_uptake=include_co2_uptake,
    )


def load_cfs(
    file_dir: Path | str,
    iwp_version: Literal["2.2.1", "2.1"],
    iwp_variant: Literal["expert", "footprint"],
    ecoinvent_version: str | None,
    exiobase_version: str | None,
    *,
    include_co2_uptake: bool = False,
) -> Tuple[pd.DataFrame | None, pd.Series | None]:

    if ecoinvent_version:
        ei_cfs = cast(
            pd.DataFrame,
            load_cfs_for_a_source_biosphere(
                file_dir=file_dir,
                iwp_version=iwp_version,
                iwp_variant=iwp_variant,
                source_biosphere="ecoinvent",
                source_biosphere_version=ecoinvent_version,
                include_co2_uptake=include_co2_uptake,
            ),
        )
    if exiobase_version:
        exio_cfs = cast(
            pd.Series,
            load_cfs_for_a_source_biosphere(
                file_dir=file_dir,
                iwp_version=iwp_version,
                iwp_variant=iwp_variant,
                source_biosphere="exiobase",
                source_biosphere_version=exiobase_version,
                include_co2_uptake=include_co2_uptake,
            ),
        )

    return ei_cfs if ecoinvent_version else None, exio_cfs if exiobase_version else None


def load_cfs_for_a_source_biosphere(
    file_dir: Path | str,
    iwp_version: Literal["2.2.1", "2.1"],
    iwp_variant: Literal["expert", "footprint"],
    source_biosphere: Literal["ecoinvent", "exiobase"],
    source_biosphere_version: str,
    *,
    include_co2_uptake: bool = False,
) -> pd.DataFrame | pd.Series:
    cfs = pd.read_excel(
        Path(file_dir)
        / iwp_file_name_from_parameters(
            iwp_version=iwp_version,
            iwp_variant=iwp_variant,
            include_co2_uptake=include_co2_uptake,
            source_biosphere=source_biosphere,
            source_biosphere_version=source_biosphere_version,
        ),
        index_col=0 if source_biosphere == "exiobase" else None,
        usecols=(
            IWP_ECOINVENT_USEFUL_COLUMNS if source_biosphere == "ecoinvent" else None
        ),
    ).drop_duplicates()

    if source_biosphere == "ecoinvent":
        cfs = cfs.dropna(subset=IWP_ECOINVENT_USEFUL_COLUMNS).copy()
        cfs["CF value"] = pd.to_numeric(cfs["CF value"])
        cfs = cfs.loc[cfs["CF value"] != 0]
        cfs = add_total_impacts_cat_to_ei(cfs.copy())
        if include_co2_uptake:
            # add cc method after total aop categories are computed to avoid double counting
            return add_total_ei_cc_methods_for_include_co2_uptake_case(
                cfs.copy()
            ).rename(columns={"ID": "code"})
        return cfs.rename(columns={"ID": "code"})

    if source_biosphere == "exiobase":
        cfs_serie = cast(pd.Series, cfs.stack())
        cfs_serie = cfs_serie[cfs_serie != 0]
        cfs_serie = cfs_serie.astype(float)
        return add_total_impacts_cat_to_exio(cfs_serie.copy())

    raise ValueError(f"Unsupported source biosphere {source_biosphere}.")


def add_total_impacts_cat_to_exio(exio_cfs: pd.Series) -> pd.Series:
    new_total_cfs = []

    for cat_name, unit in IWP_TOTAL_CAT_TO_UNIT.items():
        if "without beta" in cat_name:
            exio_cfs = exio_cfs[
                ~exio_cfs.index.get_level_values(0).str.contains("(beta)", regex=False)
            ]
            total_cat_impact = exio_cfs.filter(like=unit).groupby(level=1).sum()
        else:
            total_cat_impact = exio_cfs.filter(like=unit).groupby(level=1).sum()
        total_cat_impact.index = pd.MultiIndex.from_product(
            [[cat_name + f" ({unit})"], total_cat_impact.index]
        )
        new_total_cfs.append(total_cat_impact)

    return pd.concat([exio_cfs] + new_total_cfs)


def add_total_impacts_cat_to_ei(ei_cfs: pd.DataFrame) -> pd.DataFrame:
    new_total_cfs = []
    for cat_name, unit in IWP_TOTAL_CAT_TO_UNIT.items():
        if "without beta" in cat_name:
            total_cat_impact = (
                ei_cfs[
                    (ei_cfs["CF unit"] == unit)
                    & (~ei_cfs["Impact category"].str.contains("(beta)", regex=False))
                ]
                .groupby("ID")
                .agg({"CF value": "sum"})
                .reset_index()
            )
        else:
            total_cat_impact = (
                ei_cfs[ei_cfs["CF unit"] == unit]
                .groupby("ID")
                .agg({"CF value": "sum"})
                .reset_index()
            )
        total_cat_impact["CF unit"] = unit
        total_cat_impact["MP or Damage"] = "Damage"
        total_cat_impact["Impact category"] = cat_name
        new_total_cfs.append(total_cat_impact)

    return pd.concat([ei_cfs] + new_total_cfs)


def add_total_ei_cc_methods_for_include_co2_uptake_case(
    ei_cfs: pd.DataFrame,
) -> pd.DataFrame:
    """
    In incl. CO2 uptake versions, all climate change methods (midpoint and endpoint)
    are divided into 4 subcategories (co2 uptake, fossil, biogenic, luluc) which do
    not overlap.
    For each climate change indicator, this methods sums the 4 subcategories to create
    a "total" indicator.
    """
    new_total_cfs = []
    for cc_cat in CC_CATEGORIES:
        all_cfs = ei_cfs.copy()
        cc_cat_cfs = all_cfs[
            all_cfs["Impact category"].isin(
                [f"{cc_cat}, {suffix}" for suffix in CC_CATEGORIES_SUFFIXES]
            )
        ]
        assert (
            not cc_cat_cfs.empty
        ), f"Ouups, must be an error in cc cat '{cc_cat}' name dict"
        cc_cat_cfs["Impact category"] = cc_cat
        new_total_cfs.append(cc_cat_cfs.drop_duplicates())

    return pd.concat([ei_cfs] + new_total_cfs).drop_duplicates()


def match_impact_cat_label_to_exio_cf_values(
    exio_biosphere_name: str, exio_cfs: pd.Series
) -> Dict[Any, Any]:
    # first match elementary flow names to their id in the bw db
    exio_biosphere_name_to_id_mapping = {
        act.as_dict()["name"]: act.as_dict()[
            "id"
        ]  # -> bw25 defining method through elem flow ids
        for act in bd.Database(
            exio_biosphere_name
        )  # pyright: ignore[reportGeneralTypeIssues]
    }
    flow_names = exio_cfs.index.get_level_values(1).unique()
    missing = [n for n in flow_names if n not in exio_biosphere_name_to_id_mapping]
    if missing:
        raise ValueError(
            f"{len(missing)} elementary flows could from IWP were not found in"
            f"the exiobase biosphere database. Missing flows: {missing}"
        )
    # then match impact cat label to a list containing a tuple ("elem_flow_id", cf_value)
    # this tuple is what brightway 2.5 needs to write the method
    return {
        impact_cat: list(
            zip(
                map(
                    exio_biosphere_name_to_id_mapping.get,
                    cat_cf_values.index.get_level_values(1),
                ),
                cat_cf_values.values,
            )
        )
        for impact_cat, cat_cf_values in exio_cfs.groupby(level=0)
    }


def get_ecoinvent_elementary_flow_ids_from_code(
    ei_cfs: pd.DataFrame, ei_biosphere_name: str
) -> pd.DataFrame:
    """
    The initial Impact World+ method for ecoinvent was built using the flow
    code of the ecoinvent biosphere. However, in brightway 2.5, methods are
    defined through the flow id of the biosphere. This function takes the
    characterization factors dataframe and replaces the flow code with the
    corresponding flow id.
    """
    ei_biosphere_code_to_id_mapping = {
        act.as_dict()["code"]: str(
            act.as_dict()["id"]
        )  # -> bw25 defining method through elem flow ids
        for act in bd.Database(
            ei_biosphere_name
        )  # pyright: ignore[reportGeneralTypeIssues]
    }
    ei_cfs = ei_cfs.copy()
    ei_cfs["ID"] = ei_cfs["code"].map(ei_biosphere_code_to_id_mapping)
    nan_values = ei_cfs[pd.isna(ei_cfs["ID"])]
    if not nan_values.empty:
        logging.warning(
            "The following flow codes could not be matched to a flow id "
            "in the ecoinvent biosphere: %s",
            nan_values["code"].unique().tolist(),
        )
        ei_cfs = ei_cfs.dropna(subset=["ID"])
    ei_cfs["ID"] = ei_cfs["ID"].astype(str)
    return ei_cfs


def write_iwp_method_to_bw(
    version: Literal["2.2.1", "2.1"],
    variant: Literal["expert", "footprint"],
    *,
    ei_data: DataForMethodWriting | None,
    exio_data: DataForMethodWriting | None,
    overwrite_existing_method: bool = False,
    include_co2_uptake: bool = False,
) -> str:
    if not exio_data and not ei_data:
        raise ValueError

    method_name = f"IMPACT World+ v{version}, {variant}"
    if include_co2_uptake:
        method_name += INCLUDE_CO2_UPTAKE
    exio_cat_name_to_cfs_dict = (
        match_impact_cat_label_to_exio_cf_values(
            exio_data["bw_name"], cast(pd.Series, exio_data["cf_data"])
        )
        if exio_data
        else None
    )
    ei_version = None
    exio_version = None

    sources = []
    if ei_data:
        ei_version = ei_data["version"]
        sources.append(f"ecoinvent-{ei_version}")
    if exio_data:
        exio_version = exio_data["version"]
        sources.append(f"exiobase-{get_exiobase_suffix_from_version(exio_version)}")
    method_source = "; ".join(sources)

    if assert_method_is_not_already_imported(
        method_name,
        ei_version,
        exio_version,
        overwrite_existing_method=overwrite_existing_method,
    ):
        if ei_data:
            write_ecoinvent_methods(
                method_name, ei_data, exio_cat_name_to_cfs_dict, source=method_source
            )
        else:
            # At this point it's certain exio_cat_name_to_cfs_dict is not None
            write_exiobase_methods(
                method_name,
                cast(Dict[Any, Any], exio_cat_name_to_cfs_dict),
                source=method_source,
            )
        logging.info("✅ Successfully imported Impact World+")

    return method_name


def write_ecoinvent_methods(
    method_name: str,
    ei_data: DataForMethodWriting,
    exio_cat_name_to_cfs_dict: dict | None,
    source: str,
) -> None:
    ei_cfs = get_ecoinvent_elementary_flow_ids_from_code(
        ei_cfs=cast(pd.DataFrame, ei_data["cf_data"]),
        ei_biosphere_name=ei_data["bw_name"],
    )
    method_groups = ei_cfs.groupby(
        ["MP or Damage", "Impact category", "CF unit"], sort=False
    )
    for (impact_level, impact_cat, unit), method_cfs in tqdm(
        method_groups, desc="Creating IWP method"
    ):
        data = [
            (int(flow_id), cf_value)
            for flow_id, cf_value in zip(method_cfs["ID"], method_cfs["CF value"])
        ]
        if exio_cat_name_to_cfs_dict:
            impact_cat_label = f"{impact_cat} ({unit})"
            data.extend(exio_cat_name_to_cfs_dict.get(impact_cat_label, []))
        write_lcia_method(
            source, method_name, str(impact_cat), str(impact_level), str(unit), data
        )


def write_lcia_method(
    source: str, method_name: str, impact_cat: str, impact_level: str, unit: str, data
) -> None:
    """Register and write a single LCIA method to Brightway."""
    lcia_method = bd.Method((source, method_name, impact_cat, impact_level))
    lcia_method.register()
    lcia_method.metadata["unit"] = unit
    lcia_method.write(data)


def write_exiobase_methods(
    method_name: str, exio_cat_name_to_cfs_dict: dict, source: str
) -> None:
    name_and_unit_pattern = re.compile(r"^(?P<name>.*?)\s*\((?P<unit>[^)]+)\)\s*$")
    for impact_cat_label, method_cfs in tqdm(exio_cat_name_to_cfs_dict.items()):
        impact_cat, unit = get_impact_cat_name_and_unit_from_exio_label(
            impact_cat_label, name_and_unit_pattern
        )
        impact_level = "Damage" if unit in ["DALY", "PDF.m2.yr"] else "Midpoint"
        write_lcia_method(
            source, method_name, impact_cat, impact_level, unit, method_cfs
        )
