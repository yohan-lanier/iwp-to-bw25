from typing import List, Literal, Tuple, TypedDict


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
