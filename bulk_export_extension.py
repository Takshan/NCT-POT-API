
# ============================================================================
# BULK EXPORT MODULE (Add to nct_pot_api.py)
# ============================================================================

import csv
import io
from fastapi import Response
from fastapi.responses import StreamingResponse

class BulkExporter:
    """Export query results to CSV, TSV, or JSON formats."""

    def __init__(self, data_store: NCTPOTDataStore):
        self.store = data_store

    def export_drugs_by_target(self, target_symbol: str, format: str = "csv") -> Response:
        """Export all drugs targeting a specific gene to CSV/TSV/JSON."""
        results = self.store.search_by_target(target_symbol)

        if format.lower() == "json":
            data = [
                {
                    "drug_id": r.drug.id,
                    "drug_name": r.drug.name,
                    "drug_usage": r.drug.usage,
                    "drug_classes": [dc.name for dc in r.drug_classes],
                    "targets": [
                        {
                            "target_name": t.name,
                            "hgnc_symbol": t.symbol_hgncGene,
                            "target_class": t.class_
                        }
                        for t in r.targets
                    ]
                }
                for r in results
            ]
            return Response(
                content=json.dumps(data, indent=2),
                media_type="application/json",
                headers={"Content-Disposition": f"attachment; filename=drugs_targeting_{target_symbol}.json"}
            )

        elif format.lower() in ["csv", "tsv"]:
            delimiter = "," if format.lower() == "csv" else "\t"
            extension = "csv" if format.lower() == "csv" else "tsv"

            output = io.StringIO()
            writer = csv.writer(output, delimiter=delimiter)

            # Write header
            writer.writerow([
                "drug_id", "drug_name", "drug_usage", "drug_classes",
                "target_name", "target_hgnc", "target_class", "target_mutation"
            ])

            # Write rows (flatten targets)
            for r in results:
                classes = ";".join([dc.name for dc in r.drug_classes])
                if r.targets:
                    for t in r.targets:
                        writer.writerow([
                            r.drug.id, r.drug.name, r.drug.usage or "",
                            classes, t.name, t.symbol_hgncGene or "",
                            t.class_ or "", t.proteinGeneMutation or ""
                        ])
                else:
                    writer.writerow([
                        r.drug.id, r.drug.name, r.drug.usage or "",
                        classes, "", "", "", ""
                    ])

            content = output.getvalue()
            output.close()

            return Response(
                content=content,
                media_type="text/plain",
                headers={"Content-Disposition": f"attachment; filename=drugs_targeting_{target_symbol}.{extension}"}
            )

        else:
            raise ValueError(f"Unsupported format: {format}. Use csv, tsv, or json.")

    def export_biomarker_landscape(self, cancer_type: Optional[str] = None, format: str = "csv") -> Response:
        """Export full biomarker-drug-approval landscape."""

        # Collect all biomarker-approval-drug relationships
        rows = []
        app_bio = self.store.tables['approval_approvalBiomarker']

        if not app_bio.empty:
            for _, row in app_bio.iterrows():
                app_id = row.get('id_approval')
                bio_id = row.get('id_approvalBiomarker')

                # Get approval details
                app = self.store.approval_by_id.get(app_id)
                bio = self.store.biomarker_by_id.get(bio_id)

                if not app or not bio:
                    continue

                # Get cancer types
                app_tree = self.store.tables['approval_oncotree']
                cancer_types = []
                if not app_tree.empty:
                    cancer_types = app_tree[
                        app_tree['id_approval'] == app_id
                    ]['id_oncotree'].tolist()

                # Filter by cancer type if specified
                if cancer_type and not any(cancer_type.upper() in ct.upper() for ct in cancer_types):
                    continue

                rows.append({
                    "approval_id": app_id,
                    "authority": app.authority,
                    "approval_date": app.date,
                    "biomarker_id": bio_id,
                    "biomarker_name": bio.name,
                    "gene_symbol": bio.symbol_geneHgnc,
                    "protein_variant": bio.proteinAlteringVariant,
                    "functional_effect": bio.functionalEffect_id@seqOnt,
                    "cancer_types": ";".join(cancer_types)
                })

        if format.lower() == "json":
            return Response(
                content=json.dumps(rows, indent=2),
                media_type="application/json",
                headers={"Content-Disposition": "attachment; filename=biomarker_landscape.json"}
            )

        else:
            delimiter = "," if format.lower() == "csv" else "\t"
            extension = "csv" if format.lower() == "csv" else "tsv"

            output = io.StringIO()
            if rows:
                writer = csv.DictWriter(output, fieldnames=rows[0].keys(), delimiter=delimiter)
                writer.writeheader()
                writer.writerows(rows)

            content = output.getvalue()
            output.close()

            return Response(
                content=content,
                media_type="text/plain",
                headers={"Content-Disposition": f"attachment; filename=biomarker_landscape.{extension}"}
            )

    def export_drug_class_matrix(self, format: str = "csv") -> Response:
        """Export drug × class × target matrix for network analysis."""

        rows = []
        for drug_id, drug in self.store.drug_by_id.items():
            # Get classes
            dd_class = self.store.tables['drug_drugClass']
            class_ids = []
            if not dd_class.empty:
                class_ids = dd_class[dd_class['id_drug'] == drug_id]['id_drugClass'].unique()

            # Get targets
            dd_target = self.store.tables['drug_drugTarget']
            target_ids = []
            if not dd_target.empty:
                target_ids = dd_target[dd_target['id_drug'] == drug_id]['id_drugTarget'].unique()

            classes = [self.store.drugClass_by_id.get(cid).name for cid in class_ids if cid in self.store.drugClass_by_id]
            targets = [self.store.target_by_id.get(tid).name for tid in target_ids if tid in self.store.target_by_id]

            rows.append({
                "drug_id": drug_id,
                "drug_name": drug.name,
                "drug_usage": drug.usage,
                "drug_classes": ";".join(classes),
                "targets": ";".join(targets),
                "class_count": len(classes),
                "target_count": len(targets)
            })

        if format.lower() == "json":
            return Response(
                content=json.dumps(rows, indent=2),
                media_type="application/json",
                headers={"Content-Disposition": "attachment; filename=drug_class_matrix.json"}
            )

        else:
            delimiter = "," if format.lower() == "csv" else "\t"
            extension = "csv" if format.lower() == "csv" else "tsv"

            output = io.StringIO()
            if rows:
                writer = csv.DictWriter(output, fieldnames=rows[0].keys(), delimiter=delimiter)
                writer.writeheader()
                writer.writerows(rows)

            return Response(
                content=output.getvalue(),
                media_type="text/plain",
                headers={"Content-Disposition": f"attachment; filename=drug_class_matrix.{extension}"}
            )


# ============================================================================
# ADD THESE ENDPOINTS TO THE FASTAPI APP
# ============================================================================

# Initialize exporter
exporter: Optional[BulkExporter] = None

@app.on_event("startup")
async def load_exporter():
    global exporter
    exporter = BulkExporter(data_store)

@app.get("/export/target/{target_symbol}")
async def export_by_target(
    target_symbol: str,
    format: str = Query("csv", description="Export format: csv, tsv, or json")
):
    """Export all drugs targeting a specific gene/protein."""
    if not exporter:
        raise HTTPException(status_code=503, detail="Exporter not initialized")
    return exporter.export_drugs_by_target(target_symbol, format)

@app.get("/export/biomarker-landscape")
async def export_biomarker_landscape(
    cancer_type: Optional[str] = Query(None, description="Filter by cancer type (Oncotree code)"),
    format: str = Query("csv", description="Export format: csv, tsv, or json")
):
    """Export full biomarker-drug-approval landscape."""
    if not exporter:
        raise HTTPException(status_code=503, detail="Exporter not initialized")
    return exporter.export_biomarker_landscape(cancer_type, format)

@app.get("/export/drug-class-matrix")
async def export_drug_class_matrix(
    format: str = Query("csv", description="Export format: csv, tsv, or json")
):
    """Export drug × class × target matrix for network analysis."""
    if not exporter:
        raise HTTPException(status_code=503, detail="Exporter not initialized")
    return exporter.export_drug_class_matrix(format)

@app.get("/export/all-drugs")
async def export_all_drugs(
    format: str = Query("csv", description="Export format: csv, tsv, or json")
):
    """Export complete drug catalog with classes and targets."""
    if not data_store:
        raise HTTPException(status_code=503, detail="Data not loaded")

    rows = []
    for drug_id, drug in data_store.drug_by_id.items():
        result = data_store._build_drug_result(drug_id)
        if result:
            rows.append({
                "drug_id": drug_id,
                "drug_name": drug.name,
                "synonyms": drug.synonyms,
                "usage": drug.usage,
                "ncit_id": drug.id@ncit,
                "drug_classes": ";".join([dc.name for dc in result.drug_classes]),
                "targets": ";".join([t.name for t in result.targets]),
                "target_symbols": ";".join([t.symbol_hgncGene or "" for t in result.targets])
            })

    if format.lower() == "json":
        return Response(
            content=json.dumps(rows, indent=2),
            media_type="application/json",
            headers={"Content-Disposition": "attachment; filename=all_drugs.json"}
        )

    delimiter = "," if format.lower() == "csv" else "\t"
    extension = "csv" if format.lower() == "csv" else "tsv"

    output = io.StringIO()
    if rows:
        writer = csv.DictWriter(output, fieldnames=rows[0].keys(), delimiter=delimiter)
        writer.writeheader()
        writer.writerows(rows)

    return Response(
        content=output.getvalue(),
        media_type="text/plain",
        headers={"Content-Disposition": f"attachment; filename=all_drugs.{extension}"}
    )
