import bw2data as bd

from iwp_to_bw25.args import parse_args
from iwp_to_bw25.core import import_iwp_to_bw25

if __name__ == "__main__":
    args = parse_args()

    bd.projects.set_current(args.bw_project)

    import_iwp_to_bw25(
        version=args.iwp_version,
        variant=args.iwp_variant,
        ecoinvent_biosphere=(
            {
                "bw_name": args.ei_biosphere_bw_name,
                "version": args.ei_biosphere_version,
            }
            if (args.ei_biosphere_bw_name and args.ei_biosphere_version)
            else None
        ),
        exiobase_biosphere=(
            {
                "bw_name": args.exio_biosphere_bw_name,
                "version": args.exio_biosphere_version,
            }
            if (args.exio_biosphere_bw_name and args.exio_biosphere_version)
            else None
        ),
        output_dir=args.output_dir,
        include_co2_uptake=args.include_co2_uptake,
        overwrite_existing_method=args.overwrite_existing_method,
    )
