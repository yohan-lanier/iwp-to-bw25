from typing import Literal

from tap import Tap


class IwpToBw25Args(Tap):
    """Command line arguments for the iwp_to_bw25 package."""

    bw_project: str
    iwp_version: Literal["2.2.1", "2.1"]
    iwp_variant: Literal["expert", "footprint"]
    ei_biosphere_version: str | None = None
    ei_biosphere_bw_name: str | None = None
    exio_biosphere_version: str | None = None
    exio_biosphere_bw_name: str | None = None
    include_co2_uptake: bool = False
    output_dir: str = "./data"
    overwrite_existing_method: bool = False

    def configure(self) -> None:

        self.add_argument(
            "-p",
            "--bw-project",
            help="Brightway25 project to use.",
            dest="bw_project",
            required=True,
        )
        self.add_argument(
            "-v",
            "--iwp-version",
            choices=["2.2.1", "2.1"],
            help="Version of Impact World+ to import.",
            dest="iwp_version",
            required=True,
        )
        self.add_argument(
            "-w",
            "--iwp-variant",
            choices=["expert", "footprint"],
            help="Variant of Impact World+ to import.",
            dest="iwp_variant",
            required=True,
        )
        self.add_argument(
            "-eiv",
            "--ei-biosphere-version",
            help="Version of the ecoinvent biosphere database to use.",
            dest="ei_biosphere_version",
            required=False,
        )
        self.add_argument(
            "-eibw",
            "--ei-biosphere-bw-name",
            help="Brightway25 name of the ecoinvent biosphere database to use.",
            dest="ei_biosphere_bw_name",
            required=False,
        )
        self.add_argument(
            "-exv",
            "--exio-biosphere-version",
            help="Version of the exiobase biosphere database to use.",
            dest="exio_biosphere_version",
            required=False,
        )
        self.add_argument(
            "-exbw",
            "--exio-biosphere-bw-name",
            help="Brightway25 name of the exiobase biosphere database to use.",
            dest="exio_biosphere_bw_name",
            required=False,
        )
        self.add_argument(
            "-co2",
            "--include-co2-uptake",
            action="store_true",
            help="Include CO2 uptake in the import.",
            dest="include_co2_uptake",
            required=False,
            default=False,
        )
        self.add_argument(
            "-o",
            "--output-dir",
            help="Directory to save the output files.",
            dest="output_dir",
            required=False,
            default="./data",
        )
        self.add_argument(
            "-o",
            "--overwrite-existing-method",
            action="store_true",
            help="Overwrite existing Impact World+ method in Brightway25 if it exists.",
            dest="overwrite_existing_method",
            required=False,
            default=False,
        )


def parse_args() -> IwpToBw25Args:
    """Parse command line arguments."""
    args = IwpToBw25Args(
        description="Import Impact World+ data into Brightway25."
    ).parse_args()
    assert_at_least_one_biosphere_specified(args)
    return args


def assert_at_least_one_biosphere_specified(args: IwpToBw25Args) -> None:
    """Assert that at least one biosphere is specified in the command line arguments."""
    if (
        not args.ei_biosphere_version
        and not args.ei_biosphere_bw_name
        and not args.exio_biosphere_version
        and not args.exio_biosphere_bw_name
    ):
        raise ValueError("At least one biosphere must be specified.")
    assert_both_biosphere_args_are_valid(
        args.ei_biosphere_version, args.ei_biosphere_bw_name, "ecoinvent"
    )
    assert_both_biosphere_args_are_valid(
        args.exio_biosphere_version, args.exio_biosphere_bw_name, "exiobase"
    )


def assert_both_biosphere_args_are_valid(
    version: str | None, name: str | None, biosphere_type: str
) -> None:
    """Assert that both biosphere version and Brightway25 name are specified
    for a given biosphere type."""
    if (version and not name) or (name and not version):
        raise ValueError(
            f"Both {biosphere_type} biosphere version and Brightway25 name must be specified."
        )
