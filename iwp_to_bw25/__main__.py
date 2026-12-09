from iwp_to_bw25.download_iwp import download_iwp_xlsx_files

if __name__ == "__main__":
    download_iwp_xlsx_files(
        version="2.1",
        variant="expert",
        ecoinvent_version="3.9",
        exiobase_version="3.8.2_and_before",
        include_co2_uptake=True,
    )
