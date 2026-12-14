from iwp_to_bw25.core import import_iwp_to_bw25

if __name__ == "__main__":

    import_iwp_to_bw25(
        version="2.1",
        variant="expert",
        ecoinvent_biosphere={"bw_name": "ecoinvent-3.12-biosphere", "version": "3.12"},
        exiobase_biosphere={
            "bw_name": "exiobase-3.8.2_and_before-biosphere",
            "version": "3.8.2_and_before",
        },
        output_dir=".",
        include_co2_uptake=True,
    )
