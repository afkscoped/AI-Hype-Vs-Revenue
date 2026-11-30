"""Fetch authoritative Crossref DOI records for the supplied reading list."""
import csv
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
DOIS = [
    "10.1145/3595863.3595866", "10.1080/0960085X.2023.2243892",
    "10.1109/WorldSUAS66815.2025.11198944", "10.1108/EJIM-03-2025-0279",
    "10.1108/CPOIB-12-2024-0171", "10.1186/s43093-025-00470-5",
    "10.1007/s10479-020-03862-8", "10.2308/isys-2025-056",
    "10.1016/j.jebo.2023.05.008", "10.3386/w35123",
    "10.18653/v1/2024.emnlp-main.818", "10.18653/v1/2025.findings-emnlp.167",
    "10.1093/rfs/hhq072", "10.1016/0304-405X(91)90032-F", "10.1016/0304-405X(85)90042-X",
    "10.1016/0304-405X(89)90064-0", "10.1111/j.1540-6261.1970.tb00518.x",
    "10.2307/1882010", "10.1093/rfs/hhm079", "10.1111/0022-1082.00408",
    "10.1287/mnsc.2019.3357", "10.1287/orsc.2025.21838",
]


def main():
    session = requests.Session()
    rows = []
    for doi in DOIS:
        source = "https://api.crossref.org/works/" + doi
        row = {"doi": doi, "metadata_source": source}
        try:
            response = session.get(source, timeout=12)
            response.raise_for_status()
            work = response.json()["message"]
            if work["DOI"].lower() != doi.lower():
                raise ValueError("DOI differs from request")
            row.update(
                title=work.get("title", [""])[0],
                authors=" and ".join(" ".join(filter(None, (a.get("given"), a.get("family"))))
                                     for a in work.get("author", [])),
                year=work.get("published", {}).get("date-parts", [[""]])[0][0],
                venue=(work.get("container-title") or work.get("institution", [{}]) and
                       [work.get("institution", [{}])[0].get("name", "")] or [""])[0],
                type=work["type"], verification_status="DOI metadata verified",
                publisher_url=work["URL"], full_text="not established by metadata",
            )
        except (requests.RequestException, KeyError, ValueError) as error:
            row["verification_status"] = str(error)
        rows.append(row)
        print(doi, row.get("title", row["verification_status"]), flush=True)
    fields = ["doi", "title", "authors", "year", "venue", "type", "publisher_url",
              "metadata_source", "verification_status", "full_text"]
    with (ROOT / "research/source_verification_log.csv").open("w", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(out, fields)
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
