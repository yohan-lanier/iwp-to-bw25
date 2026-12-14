from pathlib import Path
from typing import Literal, cast

import pandas as pd

from iwp_to_bw25.core.constants import (
    EI_SUPPORTED_VERSIONS,
    EXIOBASE_SUPPORTED_VERSIONS,
    IWP_ECOINVENT_USEFUL_COLUMNS,
    IWP_TOTAL_CAT_TO_UNIT,
)
from iwp_to_bw25.core.download_iwp import download_iwp_xlsx_files
from iwp_to_bw25.core.utils import (
    BiosphereData,
    check_biosphere_version_is_supported,
    iwp_file_name_from_parameters,
)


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

    ei_cfs = (
        load_cfs(
            file_dir=output_dir,
            iwp_version=version,
            iwp_variant=variant,
            source_biosphere="ecoinvent",
            source_biosphere_version=ei_version,
            include_co2_uptake=include_co2_uptake,
        )
        if ei_version
        else None
    )
    exio_cfs = (
        load_cfs(
            file_dir=output_dir,
            iwp_version=version,
            iwp_variant=variant,
            source_biosphere="exiobase",
            source_biosphere_version=exio_version,
            include_co2_uptake=include_co2_uptake,
        )
        if exio_version
        else None
    )


def load_cfs(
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
    )

    if source_biosphere == "ecoinvent":
        cfs = cfs.dropna(subset=IWP_ECOINVENT_USEFUL_COLUMNS).copy()
        cfs["CF value"] = pd.to_numeric(cfs["CF value"])
        cfs = cfs.loc[cfs["CF value"] != 0]
        return add_total_impacts_cat_to_ei(cfs.copy()).rename(columns={"ID": "code"})

    if source_biosphere == "exiobase":
        cfs_serie = cast(pd.Series, cfs.stack())
        cfs_serie = cfs_serie[cfs_serie != 0]
        cfs_serie = cfs_serie.astype(float)
        return add_total_impacts_cat_to_exio(cfs_serie.copy())

    raise ValueError(f"Unsupported source biosphere {source_biosphere}.")


def add_total_impacts_cat_to_exio(exio_cfs: pd.Series) -> pd.Series:
    new_total_cfs = []

    for cat_name, unit in IWP_TOTAL_CAT_TO_UNIT.items():
        total_cat_impact = exio_cfs.filter(like=unit).groupby(level=1).sum()
        total_cat_impact.index = pd.MultiIndex.from_product(
            [[cat_name + f" ({unit})"], total_cat_impact.index]
        )
        new_total_cfs.append(total_cat_impact)

    return pd.concat([exio_cfs] + new_total_cfs)


def add_total_impacts_cat_to_ei(ei_cfs: pd.DataFrame) -> pd.DataFrame:
    new_total_cfs = []
    for cat_name, unit in IWP_TOTAL_CAT_TO_UNIT.items():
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
