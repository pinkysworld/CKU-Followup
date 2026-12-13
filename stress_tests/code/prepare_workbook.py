#!/usr/bin/env python3
"""Prepare tidy JSON for the delivered audit workbook; original docs unchanged."""
from __future__ import annotations
import json, math, re, hashlib
from pathlib import Path
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]


def load(name):return pd.read_csv(ROOT/name).fillna("")
def clean(value):
    if isinstance(value,dict):return {k:clean(v) for k,v in value.items()}
    if isinstance(value,list):return [clean(v) for v in value]
    if isinstance(value,float) and not math.isfinite(value):return None
    if hasattr(value,"item"):return value.item()
    return value


def make_sheet(name,title,frame,cols,widths,source,note="",status_col=None,editable=None):
    rows=[]
    for record in frame.to_dict("records"):
        rows.append([record.get(key,"") for key,label in cols])
    return {"name":name,"title":title,"headers":[label for key,label in cols],"rows":rows,"widths":widths,"source":source,"note":note,"status_col":status_col,"editable":editable}


def main():
    d=load("results/task_d/numeric_occurrences.csv")
    d["document"]=d.document.str.replace("Manuscript_Revised_Anonymous","Manuscript",regex=False).str.replace("Supplementary_Methods_and_Results","Supplement",regex=False).str.replace("Response_to_Reviewers","Response",regex=False)
    d["context_excerpt"]=d.context.str.slice(0,240)
    d["source_reference"]=d.file_path.astype(str)+d.source_locator.astype(str).apply(lambda s:" | "+s if s else "")
    issues=load("results/task_d/claims_and_promises.csv")
    issues["author_status"]="Open";issues["author_notes"]=""
    checks=load("results/task_d/numeric_discrepancies.csv")
    # Keep errors visible in the main issue register as individual occurrences.
    for row in checks.to_dict("records"):
        fields={"issue_id":row.get("occurrence_id","Numeric discrepancy"),"severity":"medium","location":row.get("document","")+" "+row.get("location",""),"claim":"Printed value "+str(row.get("value_in_text","")),"evidence_path":row.get("file_path",""),"status":"NUMERIC_MISMATCH","assessment":"Proposed display: "+str(row.get("recommended_display",""))+". Exact source: "+str(row.get("value_in_file",""))+". Apply direct rounding; source manuscript remains unchanged.","author_status":"Open","author_notes":""}
        issues=pd.concat([issues,pd.DataFrame([fields])],ignore_index=True)
    cov=load("results/task_d/response_comment_coverage.csv")
    originals=pd.DataFrame(json.loads((ROOT/"inputs/blinded_package/reports/comments_raw.json").read_text()))
    cov=cov.merge(originals[["id","reviewer","original_comment","source_report_status"]],left_on="comment_id",right_on="id",how="left",validate="one_to_one")
    blocks=load("results/task_d/document_blocks.csv")
    response_records={};active=None
    heading_locations={str(row["v2_location"]):row["comment_id"] for row in cov.to_dict("records") if str(row["v2_location"])}
    for row in blocks[blocks.document.eq("Response_to_Reviewers")].to_dict("records"):
        if row["location"] in heading_locations:
            active=heading_locations[row["location"]];response_records[active]={"existing_response":"","claimed_manuscript_location":""}
        elif active and row["text"].startswith("Response:"):
            response_records[active]["existing_response"]+=row["text"][len("Response:"):].strip()
        elif active and row["text"].startswith("Location in revised manuscript:"):
            response_records[active]["claimed_manuscript_location"]+=row["text"].split(":",1)[1].strip()
    for field in ["existing_response","claimed_manuscript_location"]:
        cov[field]=cov.comment_id.map(lambda key:response_records.get(key,{}).get(field,"No corresponding response located"))
    found=cov.found_in_v2_response.astype(str).str.lower().eq("true")
    assert cov.loc[found,"existing_response"].str.len().gt(0).all(), "A located response was not extracted"
    (ROOT/"results/workbook_sources").mkdir(exist_ok=True)
    cov.to_csv(ROOT/"results/workbook_sources/reviewer_responses.csv",index=False)
    cov["author_status"]="Review follow-up findings";cov["author_notes"]=""
    cov.loc[~cov.found_in_v2_response.astype(str).str.lower().eq("true"),"author_status"]="Administrative action open"
    refs=load("results/task_d/reference_entry_audit.csv")
    if (ROOT/"results/reference_metadata/final_reference_checks.csv").exists():
        fresh=load("results/reference_metadata/final_reference_checks.csv")
        refs=refs.merge(fresh[["reference_number","final_status","primary_source_url","reconciliation"]],on="reference_number",how="left")
    else:
        refs["final_status"]="See fresh metadata audit";refs["primary_source_url"]="";refs["reconciliation"]=""
    citations=load("results/task_d/intext_citation_resolution.csv")
    citations["context_excerpt"]=citations.context.str.slice(0,260)
    if (ROOT/"results/reference_metadata/citation_claim_checks.csv").exists():
        claims=load("results/reference_metadata/citation_claim_checks.csv")
        citations=citations.merge(claims[["document","location","citation_number","claim_support_status","claim_assessment","primary_source_url"]],on=["document","location","citation_number"],how="left",validate="one_to_one")
        ap_claim=claims[claims.document.eq("Supplementary_Methods_and_Results") & claims.location.eq("P0045") & claims.citation_number.eq(7)]
        if len(ap_claim)==1:
            record=ap_claim.iloc[0]
            issues=pd.concat([issues,pd.DataFrame([{"issue_id":"F-CITE-AP","severity":"medium","location":"Supplement P0045, local [7]","claim":"Attribution of the exact non-interpolated average-precision formula","assessment":record["claim_assessment"],"evidence_path":"results/reference_metadata/citation_claim_checks.csv","status":record["claim_support_status"],"author_status":"Open","author_notes":""}])],ignore_index=True)
    else:
        citations["claim_support_status"]="See claim review";citations["claim_assessment"]="";citations["primary_source_url"]=""
    citations["first_primary_source"]=citations.primary_source_url.astype(str).str.split(r";\s+(?=https?://)",regex=True).str[0]
    issues.to_csv(ROOT/"results/workbook_sources/followup_issues.csv",index=False)
    annotations=load("results/task_d_figures/figure_scientific_annotations.csv")
    plotted=load("results/task_d_figures/figure_plot_data_checks.csv")
    figure_rows=[]
    for row in annotations.to_dict("records"):
        figure_rows.append({"figure":row["figure"],"check_type":"Scientific annotation","quantity":row["quantity"],"value_in_figure":row["value_in_figure"],"value_in_source":row["value_in_source_or_recomputed"],"match":row["match"],"source":row["source_path"],"locator":str(row["source_selector"])+" "+str(row["source_column"]),"transformation":row["transformation"],"scope":row["verification_scope"]+" Visible text: "+row["visible_annotation_text"]})
    for row in plotted.to_dict("records"):
        figure_rows.append({"figure":row["figure"],"check_type":"Plot-data export","quantity":row["field"],"value_in_figure":row["plot_export_value"],"value_in_source":row["source_value"],"match":row["match"],"source":row["source_path"],"locator":row["selector"],"transformation":"Plot-axis scale factor: "+str(row["plot_scale_factor"]),"scope":row["scope"]+" Export: "+row["plot_export_path"]})
    selection=pd.concat([load("results/task_b_selection/selected_holdout.csv"),load("results/task_b_selection/selected_development.csv"),load("results/task_b_selection/reserves.csv")],ignore_index=True)
    runs=[]
    for folder in sorted((ROOT/"results/task_a").glob("a?")):
        status=json.loads((folder/"status.json").read_text());receipt=json.loads((folder/"run_receipt.json").read_text())
        runs.append({"task":folder.name.upper(),"status":status["status"],"classification":"a: exploratory existing holdout","script":"code/task_a.py","output":str(folder.relative_to(ROOT)),"seconds":receipt["elapsed_seconds"],"author_status":"Author rerun pending"})
    for task,status,script,output in [("B selection","Metadata selection RUN; author commit and registration pending","code/task_b_selection.py","results/task_b_selection"),("B power","Simulation planning RUN; author higher-precision rerun pending","code/task_b_power.py","results/task_b_power"),("B analyser study","NOT RUN; new observations required","reports/preregistration_osf_draft.md",""),("D audit","RUN; identified corrections remain unapplied","code/task_d_audit.py","results/task_d")]:
        runs.append({"task":task,"status":status,"classification":"b: design only, not registered confirmation" if task.startswith("B") else "a: audit of existing evidence","script":script,"output":output,"seconds":"","author_status":"Open"})
    sheets=[]
    sheets.append(make_sheet("Issues","Follow-up issues requiring author action",issues,[("issue_id","Issue ID"),("severity","Severity"),("location","Document location"),("claim","Claim / item"),("assessment","Assessment and required action"),("evidence_path","Evidence"),("status","Audit status"),("author_status","Author status"),("author_notes","Author notes")],[20,12,32,55,80,55,38,26,50],"results/task_d/claims_and_promises.csv; numeric_discrepancies.csv","The supplied manuscript is unchanged. Status cells record later author decisions.",status_col=7,editable=[8,9]))
    sheets.append(make_sheet("Reviewer coverage","Coverage of supplied editor and reviewer comments",cov,[("comment_id","Comment ID"),("reviewer","Reviewer"),("topic","Topic"),("original_comment","Supplied comment"),("existing_response","Existing response and reported work"),("claimed_manuscript_location","Claimed manuscript locations"),("found_in_v2_response","Response identifier present"),("v2_location","Response location"),("source_report_status","Report provenance"),("author_status","Follow-up status"),("author_notes","Author notes")],[15,15,32,85,105,65,28,20,42,30,50],"results/workbook_sources/reviewer_responses.csv; inputs/blinded_package/reports/comments_raw.json","Existing responses are transcribed claims. Identifier presence does not certify resolution; follow-up findings remain separate.",status_col=7,editable=[10,11]))
    sheets.append(make_sheet("Numeric records","Numerical occurrences in Word text, equations and tables",d,[("occurrence_id","Occurrence ID"),("document","Document"),("section","Section"),("location","Paragraph / cell"),("value_in_text","Value in text"),("value_in_file","Value in evidence"),("match","Match"),("status","Audit status"),("source_reference","File and source field"),("transformation","Calculation / comparison"),("note","Scope / qualification"),("context_excerpt","Context excerpt")],[35,17,45,24,18,24,16,30,95,60,75,85],"results/task_d/numeric_occurrences.csv","Full context and all provenance fields are retained in the CSV. 'Not applicable' is not a numerical pass.",status_col=7))
    sheets.append(make_sheet("References","Reference entries and fresh metadata checks",refs,[("reference_number","Reference"),("entry","Entry in manuscript"),("intext_occurrences","In-text occurrences"),("prior_registry_exact_entry_match","Prior entry unchanged"),("final_status","Fresh check status"),("primary_source_url","Primary source / registry"),("reconciliation","Qualification / reconciliation")],[12,105,18,20,45,65,90],"results/task_d/reference_entry_audit.csv; results/reference_metadata/final_reference_checks.csv","Metadata checks do not certify every inferential use of a paper. Missing supplement bibliography is an open issue.",status_col=5))
    sheets.append(make_sheet("Figure values","Scientific annotations and released plot-data values",pd.DataFrame(figure_rows),[("figure","Figure"),("check_type","Check type"),("quantity","Quantity"),("value_in_figure","Annotation / plot export"),("value_in_source","Source or recomputed value"),("match","Match"),("source","Source file"),("locator","Source field / selector"),("transformation","Calculation / scale"),("scope","Scope and exact annotation")],[40,28,40,28,28,12,100,75,65,105],"results/task_d_figures/figure_scientific_annotations.csv; figure_plot_data_checks.csv","Annotations and source-data exports are checked separately. Axis labels are scales. No complete OCR or pixel-coordinate audit is claimed.",status_col=6))
    sheets.append(make_sheet("Citation use","Resolution and claim support for each in-text citation",citations,[("document","Document"),("location","Location"),("citation_token","Citation"),("resolves","Resolves locally"),("reference","Reference entry"),("context_excerpt","Claim context"),("claim_support_status","Claim-support status"),("claim_assessment","Claim assessment"),("first_primary_source","First primary source URL")],[38,20,14,20,105,95,45,95,85],"results/task_d/intext_citation_resolution.csv; results/reference_metadata/citation_claim_checks.csv","Supplement citations retain their local numbering and currently lack a local bibliography. Content checks record their source scope. Full source lists are retained in the CSV.",status_col=4))
    sheets.append(make_sheet("Run inventory","Executed analyses and explicitly unfinished work",pd.DataFrame(runs),[("task","Task"),("status","Execution status"),("classification","Analysis class"),("script","Script / protocol"),("output","Output directory"),("seconds","Observed runtime (s)"),("author_status","Author follow-up")],[18,85,50,45,45,24,35],"results/task_a/*/run_receipt.json; results/task_b_power/run_manifest_all.json","Runtime excludes package setup and reporting. NOT RUN tasks have no inferred results.",status_col=2))
    sheets.append(make_sheet("New data candidates","Metadata-only candidates for a future study",selection,[("repository","Repository"),("language","Language"),("role","Proposed role"),("size_kib","GitHub size (KiB)"),("stars","Stars"),("pushed_at","Last pushed (UTC)"),("selection_hash","Deterministic selection hash"),("metadata_url","Metadata source"),("advisory_source","Advisory source eligibility")],[42,15,30,22,18,32,78,70,78],"results/task_b_selection/selected_holdout.csv; selected_development.csv; reserves.csv","Candidate hashes are not an OSF registration or an author commit. Advisory completeness has not been measured."))
    source_files=["results/task_d/audit_summary.json","results/task_d/integrity_summary.json","results/task_d/numeric_occurrences.csv","results/task_d/claims_and_promises.csv","results/reference_metadata/final_reference_checks.csv","results/task_d/document_blocks.csv","results/workbook_sources/reviewer_responses.csv","results/workbook_sources/followup_issues.csv"]
    if (ROOT/"results/reference_metadata/citation_claim_checks.csv").exists():source_files.append("results/reference_metadata/citation_claim_checks.csv")
    source_files.extend(["results/task_d_figures/figure_scientific_annotations.csv","results/task_d_figures/figure_plot_data_checks.csv"])
    payload={"sheets":sheets,"audit_summary":json.loads((ROOT/source_files[0]).read_text()),"integrity_summary":json.loads((ROOT/source_files[1]).read_text()),"input_sha256":{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in source_files},"scope":"New follow-up workbook only. Supplied manuscripts, workbook, and reported numbers remain unchanged."}
    out=ROOT/"checks/workbook_data.json";out.write_text(json.dumps(clean(payload),ensure_ascii=False,indent=2,allow_nan=False)+"\n")
    print(out)


if __name__=="__main__":main()
