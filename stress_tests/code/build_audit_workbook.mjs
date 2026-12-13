/* Create the NEW follow-up workbook. This never edits supplied workbooks.
   Authoring requires the ChatGPT bundled @oai/artifact-tool runtime.
   Scientific analyses themselves use only the Python requirements file. */
import fs from 'node:fs/promises';
import path from 'node:path';
import { Workbook, SpreadsheetFile, FileBlob } from '@oai/artifact-tool';

const root = path.resolve(process.argv[2] || '.');
const payload = JSON.parse(await fs.readFile(path.join(root, 'checks/workbook_data.json'), 'utf8'));
const outPath = path.join(root, 'CKU_Followup_Audit.xlsx');
const previewDir = path.join(root, 'checks/workbook_previews');
await fs.mkdir(previewDir, {recursive:true});
const wb = Workbook.create();
const overview = wb.worksheets.add('Overview');
for (const spec of payload.sheets) wb.worksheets.add(spec.name);
const font = 'Helvetica Neue';
const links = [];
const col = (n) => {let s='';for(;n>0;n=Math.floor((n-1)/26))s=String.fromCharCode(65+(n-1)%26)+s;return s;};
const safe = x => typeof x === 'string' && x.startsWith('=') ? "'"+x : x;

function base(sheet, title, lastCol, lastRow) {
  sheet.showGridLines = false;
  const area=sheet.getRange(`A1:${lastCol}${lastRow}`);
  area.format.font={name:font,size:10,color:'#20252A'};
  area.format.verticalAlignment='center';
  area.format.rowHeight=14;
  sheet.getRange(`A1:A${lastRow}`).format.columnWidth=2.83203125;
  sheet.getRange('B2').values=[[title]];
  sheet.getRange(`B2:${lastCol}2`).format.font={name:font,size:14,color:'#233B50'};
  sheet.getRange(`B2:${lastCol}2`).format.borders={bottom:{style:'thin',color:'#A9BDC8'}};
  sheet.getRange(`B2:${lastCol}2`).format.rowHeight=23;
  sheet.getRange('B3').values=[[sheet.name]];
  sheet.getRange('B3').format.font.color='#5B6570';
}
function header(sheet,address){
  const r=sheet.getRange(address);r.format.fill='#F2F2F2';r.format.font.bold=true;
  r.format.horizontalAlignment='center';r.format.wrapText=true;
  r.format.rowHeight=14;
}
function rowHeight(values,widths){
  let maxLines=1;
  values.forEach((v,j)=>{
    const text=String(v??''); const cap=Math.max(9,Math.floor(widths[j]*1.12));
    const lines=text.split('\n').reduce((n,line)=>n+Math.max(1,Math.ceil(line.length/cap)),0);
    maxLines=Math.max(maxLines,lines);
  });
  return maxLines===1 ? 14 : Math.min(409,14*maxLines+2);
}
for (let s=0;s<payload.sheets.length;s++) {
  const spec=payload.sheets[s],sheet=wb.worksheets.getItem(spec.name);
  const lastCol=col(spec.headers.length+1), lastRow=spec.rows.length+6;
  base(sheet,spec.title,lastCol,lastRow);
  spec.widths.forEach((w,i)=>sheet.getRange(`${col(i+2)}1:${col(i+2)}${lastRow}`).format.columnWidth=w);
  sheet.getRange('B5').values=[[spec.note]];
  sheet.getRange('B5').format.font={name:font,size:10,italic:true,color:'#525C66'};
  sheet.getRange(`B6:${lastCol}6`).values=[spec.headers];
  sheet.getRange(`B7:${lastCol}${lastRow}`).values=spec.rows.map(row=>row.map(safe));
  sheet.getRange(`B7:${lastCol}${lastRow}`).format.wrapText=true;
  sheet.getRange(`B7:${lastCol}${lastRow}`).format.horizontalAlignment='left';
  const table=sheet.tables.add(`B6:${lastCol}${lastRow}`,true,`FollowupTable${s+1}`);
  table.style='TableStyleLight1'; table.showFilterButton=true;
  header(sheet,`B6:${lastCol}6`);
  spec.rows.forEach((row,i)=>sheet.getRange(`B${i+7}:${lastCol}${i+7}`).format.rowHeight=rowHeight(row,spec.widths));
  for (const index of spec.editable || []) {
    const c=col(index+1);
    sheet.getRange(`${c}7:${c}${lastRow}`).format.fill='#FFF2CC';
  }
  if(spec.name==='Issues'){
    sheet.getRange(`I7:I${lastRow}`).dataValidation={rule:{type:'list',values:['Open','In progress','Resolved by author','Deferred with reason']}};
    sheet.getRange(`I7:I${lastRow}`).conditionalFormats.addCustom('=$I7="Open"',{fill:'#FFF2CC'});
    sheet.getRange(`C7:C${lastRow}`).conditionalFormats.addCustom('=OR($C7="high",$C7="critical")',{fill:'#FBE2D5',font:{color:'#9C2222',bold:true}});
  }
  if(spec.name==='Reviewer coverage'){
    sheet.getRange(`K7:K${lastRow}`).dataValidation={rule:{type:'list',values:['Review follow-up findings','Administrative action open','Resolved by author','Deferred with reason']}};
    sheet.getRange(`H7:H${lastRow}`).conditionalFormats.addCustom('=$H7=FALSE',{fill:'#FBE2D5',font:{color:'#9C2222'}});
  }
  if(spec.name==='Numeric records'){
    sheet.getRange(`H7:H${lastRow}`).conditionalFormats.addCustom('=$H7="no"',{fill:'#FBE2D5',font:{color:'#9C2222',bold:true}});
    sheet.getRange(`I7:I${lastRow}`).conditionalFormats.addCustom('=$I7="UNVERIFIED_CHRONOLOGY"',{fill:'#FFF2CC'});
  }
  if(spec.name==='Citation use')sheet.getRange(`E7:E${lastRow}`).conditionalFormats.addCustom('=$E7="no"',{fill:'#FBE2D5',font:{color:'#9C2222'}});
  if(spec.name==='Run inventory')sheet.getRange(`G7:G${lastRow}`).setNumberFormat('0.00');
  if(spec.name==='References')sheet.getRange(`B7:B${lastRow}`).setNumberFormat('0');
  if(spec.name==='New data candidates'){
    sheet.getRange(`E7:F${lastRow}`).setNumberFormat('#,##0');
    const dates=spec.rows.map(r=>[new Date(r[5])]);
    sheet.getRange(`G7:G${lastRow}`).values=dates;
    sheet.getRange(`G7:G${lastRow}`).setNumberFormat('yyyy-mm-dd hh:mm');
  }
  sheet.freezePanes.freezeRows(6); sheet.freezePanes.freezeColumns(2);
  spec.rows.forEach((row,i)=>row.forEach((value,j)=>{
    if(typeof value==='string' && /^https:\/\//.test(value)) {
      const cell=`${col(j+2)}${i+7}`;links.push({sheet:spec.name,cell,target:value});
      sheet.getRange(cell).format.font={name:font,size:10,color:'#23658A',underline:'single'};
    }
  }));
}

base(overview,'CKU follow-up audit and author actions','D',34);
overview.getRange('B1:B34').format.columnWidth=59;
overview.getRange('C1:C34').format.columnWidth=16;
overview.getRange('D1:D34').format.columnWidth=91;
overview.getRange('B5').values=[['Exploratory follow-up. Supplied documents and reported numbers are unchanged.']];
overview.getRange('B5').format.font.italic=true;
overview.getRange('B6:D6').values=[['Audit measure','Count','Interpretation']];header(overview,'B6:D6');
const numerical=payload.sheets.find(s=>s.name==='Numeric records').rows.length+6;
const issueEnd=payload.sheets.find(s=>s.name==='Issues').rows.length+6;
const coverageEnd=payload.sheets.find(s=>s.name==='Reviewer coverage').rows.length+6;
const citationEnd=payload.sheets.find(s=>s.name==='Citation use').rows.length+6;
const overviewRows=[
 ['Numeric occurrences inventoried',`=COUNTA('Numeric records'!B7:B${numerical})`,'Body text, native equations and table cells. Occurrences are not independent results.'],
 ['Explicit source comparisons matching',`=COUNTIFS('Numeric records'!H7:H${numerical},"yes")`,'A documented source field and comparison support each counted occurrence.'],
 ['Numerical mismatches',`=COUNTIFS('Numeric records'!H7:H${numerical},"no")`,'Two underlying rounding errors appear repeatedly. Proposed changes are unapplied.'],
 ['Separately classified occurrences',`=COUNTIFS('Numeric records'!H7:H${numerical},"not applicable")`,'Definitions, settings, citations, quotations and locators are not counted as passes.'],
 ['Timeline dates not independently verified',`=COUNTIFS('Numeric records'!I7:I${numerical},"UNVERIFIED_CHRONOLOGY")`,'Included in the preceding classification total.'],
 ['Unresolved in-text citation occurrences',`=COUNTIFS('Citation use'!E7:E${citationEnd},"no")`,'All occur in the supplement, which lacks its locally numbered bibliography.'],
 ['Supplied comments missing a response identifier',`=COUNTIFS('Reviewer coverage'!H7:H${coverageEnd},FALSE)`,'The administrative deadline item. No scientific reviewer identifier is missing.'],
 ['Follow-up issues still open',`=COUNTIFS(Issues!B7:B${issueEnd},"<>",Issues!I7:I${issueEnd},"Open")`,'Update Author status and Author notes after taking each action.']
];
overviewRows.forEach((r,i)=>{
  overview.getRange(`B${i+7}`).values=[[r[0]]];overview.getRange(`C${i+7}`).formulas=[[r[1]]];overview.getRange(`D${i+7}`).values=[[r[2]]];
});
overview.getRange('B7:D14').format.wrapText=true;
overview.getRange('B7:D14').format.rowHeight=14;
overview.getRange('C7:C14').setNumberFormat('#,##0');overview.getRange('C7:C14').format.horizontalAlignment='right';
overview.getRange('C9').conditionalFormats.addCustom('=C9>0',{fill:'#FBE2D5',font:{color:'#9C2222',bold:true}});
overview.getRange('C12').conditionalFormats.addCustom('=C12>0',{fill:'#FBE2D5',font:{color:'#9C2222',bold:true}});
overview.getRange('B17:D17').values=[['Priority before resubmission','Order','Reason']];header(overview,'B17:D17');
overview.getRange('B18:D23').values=[
 ['Restore the supplement bibliography',1,'Use the proposed local-numbering repair map. Review each citation in context.'],
 ['Correct the five rounded values',2,'Apply direct rounding from the exact stored values. Preserve the underlying results.'],
 ['Narrow the causal and theoretical claims',3,'Unsupported P1 evidence and an uninformative P3 manipulation do not establish three falsifications.'],
 ['Run and inspect the released stress tests',4,'Placebo, spline, subset and recalibration results are mixed. Report both directions.'],
 ['Reconcile response promises and timeline',5,'Record what is supported, what is pending and which dates cannot be reconstructed.'],
 ['Refresh the submission manifest',6,'The supplied manifest predates the updated documents. Preserve the new provenance record.']
];
overview.getRange('B18:D23').format.wrapText=true;overview.getRange('B18:D23').format.rowHeight=14;
overview.getRange('C18:C23').format.horizontalAlignment='right';
overview.getRange('B26:D26').values=[['Work requiring further data','Status','Implication']];header(overview,'B26:D26');
overview.getRange('B27:D30').values=[
 ['Cochanged-file false-positive simulation','NOT RUN','A reviewed candidate pool is required. False-negative sensitivities have run.'],
 ['Full-panel ordinary bug-fix outcome','NOT RUN','Selected matched controls cannot define all forward-window outcomes.'],
 ['Python / Go training-language interactions','Not estimable','The supplied development panel contains only C-family source files.'],
 ['New-data confirmatory study','Not registered','Metadata candidates and simulation planning are available. Author freeze and new outcomes remain pending.']
];
overview.getRange('B27:D30').format.wrapText=true;overview.getRange('B27:D30').format.rowHeight=14;
overview.getRange('B33').values=[['Detailed scripts, exact values and evidence paths are in the accompanying ZIP.']];
overview.getRange('B33').format.font.italic=true;

wb.recalculate();
const originalOpen=overview.getRange('C14').values[0][0];
const issueSheet=wb.worksheets.getItem('Issues');
const oldStatus=issueSheet.getRange('I7').values[0][0];
issueSheet.getRange('I7').values=[['Resolved by author']];wb.recalculate();
const changedOpen=overview.getRange('C14').values[0][0];
issueSheet.getRange('I7').values=[[oldStatus]];wb.recalculate();
if(changedOpen!==originalOpen-1 || overview.getRange('C14').values[0][0]!==originalOpen)throw new Error('Editable status did not update and restore the overview');
const expected=[payload.audit_summary.numeric_occurrences,payload.audit_summary.match_counts.yes,payload.audit_summary.match_counts.no,payload.audit_summary.match_counts['not applicable'],payload.audit_summary.status_counts.UNVERIFIED_CHRONOLOGY];
const actual=overview.getRange('C7:C11').values.flat();
if(JSON.stringify(actual)!==JSON.stringify(expected))throw new Error(`Count mismatch ${actual} vs ${expected}`);
const scan=await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:50},maxChars:3000});
await fs.writeFile(path.join(root,'checks/workbook_formula_scan.txt'),scan.ndjson);
await fs.writeFile(path.join(root,'checks/workbook_hyperlinks.json'),JSON.stringify(links,null,2));
await fs.writeFile(path.join(root,'checks/workbook_counts.json'),JSON.stringify({expected,actual,author_status_change_test:{before:originalOpen,changed:changedOpen,restored:overview.getRange('C14').values[0][0]},sheets:payload.sheets.map(s=>({name:s.name,records:s.rows.length}))},null,2));

const renders=[['Overview','A1:D33']];
for(const spec of payload.sheets){
  renders.push([spec.name,`A1:${col(Math.min(spec.headers.length+1,6))}${Math.min(spec.rows.length+6,10)}`]);
  if(spec.headers.length>6)renders.push([spec.name,`G6:${col(spec.headers.length+1)}${Math.min(spec.rows.length+6,9)}`]);
}
for(let i=0;i<renders.length;i++){
  const [sheetName,range]=renders[i];
  const blob=await wb.render({sheetName,range,scale:1,format:'png'});
  await fs.writeFile(path.join(previewDir,`${String(i+1).padStart(2,'0')}_${sheetName.replaceAll(' ','_')}.png`),new Uint8Array(await blob.arrayBuffer()));
}
const file=await SpreadsheetFile.exportXlsx(wb);await file.save(outPath);
const reopened=await SpreadsheetFile.importXlsx(await FileBlob.load(outPath));
const readback=reopened.worksheets.getItem('Overview').getRange('C7:C14').values.flat();
await fs.writeFile(path.join(root,'checks/workbook_readback.json'),JSON.stringify({overview_counts:readback,expected:overview.getRange('C7:C14').values.flat(),status:'Exported and reimported with artifact-tool. Native Excel application not executed.'},null,2));
console.log(JSON.stringify({output:outPath,counts:readback,previews:renders.length}));
