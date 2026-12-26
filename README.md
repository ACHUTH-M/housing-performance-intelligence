# HousingPulse — Regional Performance Intelligence & Governance

**Turning social housing performance data into accountable decisions and measurable service improvements.**

HousingPulse helps a fictional housing association decide where to allocate repair capacity, which safety issues to escalate and who should follow up. It connects 37 monthly indicators to a costed scenario model and an improvement register.

[Excel pack](excel/HousingPulse_Management_Reporting.xlsx) · [Board report](reports/Board.pdf) · [Power BI guide](powerbi/build_guide.md) · [Methods](docs/methodology.md) · [Sources](docs/source_register.md) · [Citation](#citation)

![Five-panel walkthrough of the simulated estate, regional risk rankings, North capacity options and January repair forecast](assets/walkthrough.gif)

[Static overview](assets/overview.png) · [Text version](reports/brief.md) · [Rebuild the animation](src/demo.py) with `python -m src.demo` using the published snapshot.

Independent portfolio project by **Achuth Mohan · ACHUTH-M**. Inspired by Abri Group’s [Regional Performance Analyst vacancy](https://www.linkedin.com/jobs/view/4504201702/). All operational data, targets and outcomes are fictional. No affiliation with Abri.

## What should management do next?

Four regional teams report repairs, complaints, inspections and costs on different schedules. A single average can hide a local service failure. HousingPulse connects common definitions to an exception register, named owners, deadlines and a costed response.

- **Safety first.** 115 outstanding inspections require direct review. The risk index cannot cancel that escalation.
- **Challenge the ranking.** North scores 55.4 out of 100 under the default weights. Equal weighting puts West first at 57.5. Check both regions before allocating resources. [Risk breakdown](reports/risk.csv)
- **Investigate North.** Only 73.96% of completed repairs met internal deadlines versus 98.47% in South. North holds 1,074 open jobs across 16,243 homes. Request a roster review before committing funds.
- **Check the financial trade-off.** A simulated 10% hours increase in North reduces the modelled closing queue from 955 to 795 at an additional £23,395. The model assumes December demand repeats. January demand may differ.
- **Test the service hypothesis.** Across 36 months, satisfaction was 68.4% after late repairs and 80.9% after timely repairs. Review contact records and job mix before attributing the gap to delays.

[Board report](reports/Board.pdf) · [Editable board pack](reports/Board.docx) · [Excel management pack](excel/HousingPulse_Management_Reporting.xlsx) · [Methods](docs/methodology.md) · [Assurance and acceptance](docs/acceptance.md)

## Reproduce locally

Use Python 3.12 from the repository root in a virtual environment. No external data or credentials required.

```shell
python -m pip install -r requirements.txt
python -m src.pipeline
python -m pytest -q
python -m ruff check src tests
```

Use `python -m src.pipeline --small` for 3,000 homes. Full run covers 60,000 homes, 16 districts, 270,000 generated repairs, 20,000 complaints, 32,000 surveys and 720,000 inspections over January 2023–December 2025. The raw files include two extra duplicate rows. Outputs land in out/full or out/sample. Save edited workbooks elsewhere before regenerating.

## From source to decision

```mermaid
flowchart LR
 A[Seeded Python and NumPy] --> B[Raw Parquet]
 B --> C[Validation and lineage]
 C --> D[DuckDB SQL]
 D --> E[Weighted KPI scorecard]
 E --> F[Risk and actions]
 D --> G[Forecasts and scenarios]
 F --> H[Excel and board pack]
 G --> H
 E --> I[Power BI import assets]
```

```mermaid
erDiagram
 REGION ||--o{ PROPERTY : contains
 PROPERTY ||--o{ REPAIR : receives
 CONTRACTOR ||--o{ REPAIR : delivers
 REPAIR ||--o| COMPLAINT : linked
 REPAIR ||--o| SURVEY : linked
 PROPERTY ||--o{ INSPECTION : requires
 REGION ||--o{ MONTHLY : reports
 MONTH ||--o{ MONTHLY : periods
 REGION ||--o{ SCORE : reports
 MONTH ||--o{ SCORE : periods
 KPI ||--o{ SCORE : defines
 KPI ||--o{ ACTION : triggers
```

**Excel** · Start with Executive Summary. Filter Regional Scorecard by metric owner and RAG. On Scenario Analysis edit teal inputs, then confirm net transfer is zero. Review Improvement Actions and Data Quality before signing off.

**Power BI** · [Eight-page manual build guide](powerbi/build_guide.md) with [DAX](powerbi/dax_measures.dax), [M](powerbi/Load.pq), theme and generated queries.txt. Desktop assembly and testing outstanding. Image above is a generated dashboard preview.

**Analytics** · Pandas and DuckDB compute 37 internal KPIs. SciPy supports association tests. Compare [forecast errors](reports/evaluation.csv), [risk contributions](reports/risk.csv), [scenarios](reports/scenarios.csv) and [action outcomes](reports/intervention.csv). [Sample scorecard](data/sample/scorecard.csv) uses the smaller run.

**Limits** · Synthetic relationships, fixed stock and calendar-day service rules. [Sources](docs/source_register.md) include RSH, Housing Ombudsman and English Housing Survey. Next stage would add live source contracts, independent outcome verification and a tested Desktop report.

[Business requirements](docs/business_requirements.md) · [Data dictionary](docs/data_dictionary.md) · [KPI dictionary](reports/dictionary.csv) · [Progress](PROGRESS.md) · [MIT licence](LICENSE)

## Acknowledgements

The Regulator of Social Housing, Housing Ombudsman and English Housing Survey provide the reporting context. Southern Housing’s annual report informed the financial presentation. The [source register](docs/source_register.md) explains where the simulation differs from published methods. The [MinerU project](https://github.com/opendatalab/MinerU) inspired the README layout and animated walkthrough.

## Citation

Use [CITATION.cff](CITATION.cff) or cite this software as follows.

```bibtex
@software{mohan_housingpulse_2026,
  author = {Mohan, Achuth},
  title = {HousingPulse: Regional Performance Intelligence and Governance},
  year = {2026},
  url = {https://github.com/ACHUTH-M/housing-performance-intelligence}
}
```
