from typing import List, Literal, Tuple, TypedDict

from packaging.version import Version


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
