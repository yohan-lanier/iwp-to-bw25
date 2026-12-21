EI_SUPPORTED_VERSIONS = ["3.8", "3.9", "3.10", "3.11", "3.12"]
EXIOBASE_SUPPORTED_VERSIONS = [
    "3.7",
    "3.8",
    "3.8.1",
    "3.8.2",
    "3.9.4",
    "3.9.5",
    "3.9.6",
    "3.10.1",
    "3.10.2",
    "3.11.2",
]

IWP_VERSION_ZENODO_ID = {
    "2.2.1": "10.5281/zenodo.1488368",
    "2.1": "10.5281/zenodo.14041258",
}

IWP_EI_COMPATIBILITY = {
    "2.2.1": ["3.12", "3.11", "3.10"],
    "2.1": ["3.11", "3.10", "3.9", "3.8"],
}

INCLUDE_CO2_UPTAKE = " (incl. CO2 uptake)"

IWP_ECOINVENT_USEFUL_COLUMNS = [
    "Impact category",
    "CF unit",
    "CF value",
    "MP or Damage",
    "ID",
]

IWP_TOTAL_CAT_TO_UNIT = {
    "Total ecosystem quality": "PDF.m2.yr",
    "Total human health": "DALY",
    "Total ecosystem quality, without beta": "PDF.m2.yr",
    "Total human health, without beta": "DALY",
}

CC_CATEGORIES = [
    "Climate change, short term",
    "Climate change, long term",
    "Climate change, human health, short term",
    "Climate change, human health, long term",
    "Climate change, ecosystem quality, terrestrial ecosystem, short term",
    "Climate change, ecosystem quality, terrestrial ecosystem, long term",
    "Climate change, ecosystem quality, marine ecosystem, short term (beta)",
    "Climate change, ecosystem quality, marine ecosystem, long term (beta)",
]

CC_CATEGORIES_SUFFIXES = ["CO2 uptake", "biogenic", "fossil", "land transformation"]
