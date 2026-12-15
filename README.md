# iwp-to-bw25

A simple method to import Impact World+ to brightway25 for ecoinvent and/or exiobase.

## Context

Since bw25 life cycle impact assessment (lcia) methods are created in brightway using elementary flow `ids` (as opposed to previously using the `code` property). These `ids` are unique properties created when importing a database to a brightway project. This means that importing the same ecoinvent biosphere in two different brightway projects will create two different `ids` for the same elementary flow.

This new workflow makes it impossible to share an lcia method using a `bw2package` file as it was previously the case with brightway 2. The lcia method [Impact World+](https://link.springer.com/article/10.1007/s11367-019-01583-0) (IWP) was previously distributed for brightway using these types of files.

To use IWP in brightway 2.5, it is now required to generate your own `bw2package` everytime you want to import the method in a new project. This can be done using the [dedicated code from CIRAIG available on their github](https://github.com/CIRAIG/IWP_Reborn).

While this works, it can be time consuming and is hard to integrate in a proper workflow. **This package aims to provide a simple way to download IWP native file from their Zenodo archive and import the method to brightway25.**

## Getting started

This work is not yet distributed as a package. To use it as one:

```
pip install git+https://github.com/yohan-lanier/iwp-to-bw25.git
```

Then the following code can be used to import Impact World+ 2.2.1 expert version for ecoinvent 3.12, assuming a corresponding biosphere database named `ei-2.12-bio` is already in a brightway project called `example`.

```python
import bw2data as bd
from iwp_to_bw25 import import_iwp_to_bw25

bd.projects.set_current("example")

import_iwp_to_bw25(
        version="2.2.1",
        variant="expert",
        ecoinvent_biosphere={
            "bw_name": "ei-2.12-bio",
            "version": "3.12",
        },
    )
```

Other arguments are available, here is an example with all args used:

```python
import_iwp_to_bw25(
        version="2.2.1",
        variant="expert",
        ecoinvent_biosphere={
            "bw_name": "ei-2.12-bio",
            "version": "3.12",
        },
        exiobase_biosphere={
            "bw_name":"exio-3.8.2-bio",
            "version": "3.8.2"
        },
        output_dir="./data/lcia_methods/iwp",
        include_co2_uptake=False,
    )
```


Alternatively, clone the repository or download the code. Then run:
```pwsh
py -m venv your_venv_name
./your_venv_name/scripts/activate
pip install --upgrade build
pip install -e .
```

This will install it as an *egg* (see [this link](https://setuptools.pypa.io/en/latest/userguide/quickstart.html#development-mode))

This work can also be used as CLI:
```pwsh
python iwp_to_bw25 -p example -v 2.2.1 -w expert -eibw ei-3.12-bio -eiv 3.12
```

## Methodology

The code will download excel files containing IWP characterization factors from the [IWP zenodo archive](https://zenodo.org/records/18892673) using [zenodo-get](https://pypi.org/project/zenodo-get/). **The code will require that biosphere databases are already imported in a brightway project to work properly**.

All elementary flows from the excel files are then mapped to their ids, using `code > id` for ecoinvent and `name > id` for exiobase. An lcia method is created for each impact category of IWP. Additionally, two **Total** categories are created for the area of protection *Human Health* and *Ecosystem Quality*. These total categories contain both short term and long term damage categories.

The imported lcia methods are identified by a tuple `(method_name, impact_level, category_name)` where:
- `method_name` will look like `IMPACT World+ {version}, {variant}, ecoinvent v{ei_version}` if imported for ecoinvent. Name is similar for exiobase.
- `impact_level` is either midpoint or damage
- `category_name` is the name of the impact category

The lcia method can be created either for an ecoinvent biosphere, an exiobase biosphere or for both biospheres at the same time.

Supported versions of IWP are `2.2.1` and `2.1`. Exiobase and ecoinvent compatibility are determined by the versions that were available at the time the method was published.

## Sources

> Agez, M., Muller, E., Greffe, T., Loog, K., Bulle, C., Saadi, N., & Boulay, A.-M. (2026). IMPACT World+ / a globally regionalized method for life cycle impact assessment (2.2) [Data set]. Zenodo. https://doi.org/10.5281/zenodo.18200775

> IWP_Reborn, CIRAIT: https://github.com/CIRAIG/IWP_Reborn

> IMPACT World+ zenodo archive: 10.5281/zenodo.1488368

## Disclaimer

>[!WARNING]
>This work does not distribute ecoinvent and/or exiobase data
