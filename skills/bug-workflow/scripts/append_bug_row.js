#!/usr/bin/env node
/*
 * Safely edit an already-unzipped OneView_BugSheet.xlsx to add one new row.
 *
 * This script does ONLY the XML editing step. Unzipping, rezipping, and
 * validation are separate Bash/PowerShell steps in SKILL.md — nesting a
 * PowerShell shell-out inside this script hits sandbox permission
 * restrictions that a direct tool call doesn't, so don't add one back in.
 *
 * Usage:
 *   node append_bug_row.js <unzipped-dir> <row-data.json>
 *
 * <unzipped-dir>   an already-unzipped copy of OneView_BugSheet.xlsx (i.e.
 *                  you ran `unzip -o -q source.xlsx -d <unzipped-dir>` first)
 * <row-data.json>  a JSON object with the 18 column values, e.g.:
 *   {
 *     "date": "23/09/2026",
 *     "defectId": "DEF_87",
 *     "title": "...",
 *     "description": "...",
 *     "stepsToReproduce": "1. ...\n2. ...",
 *     "testData": "...",
 *     "expectedResult": "...",
 *     "actualResult": "...",
 *     "severity": "Medium",
 *     "priority": "",
 *     "environment": "UAT",
 *     "moduleAffected": "Skill Catalogue",
 *     "attachments": "",
 *     "status": "OPEN",
 *     "reportedBy": "Purva Bhosale",
 *     "assignedTo": "Sanskruti Bhartal, Vaidehi Deoghare",
 *     "comments": "",
 *     "labels": "Bug, Frontend, Medium"
 *   }
 *
 * Edits <unzipped-dir>/xl/worksheets/sheet1.xml and
 * <unzipped-dir>/xl/sharedStrings.xml in place, and prints a JSON report
 * naming the row number it used. After this, follow SKILL.md's own
 * rezip → diff-check → OPC-validate → backup → deploy sequence — the same
 * one used throughout this project — rather than trusting the edit blind.
 */

const fs = require('fs');
const path = require('path');

const [, , unzippedDir, rowJsonPath] = process.argv;
if (!unzippedDir || !rowJsonPath) {
  console.error('Usage: node append_bug_row.js <unzipped-dir> <row-data.json>');
  process.exit(1);
}

const row = JSON.parse(fs.readFileSync(rowJsonPath, 'utf8'));
const COLS = ['date','defectId','title','description','stepsToReproduce','testData',
  'expectedResult','actualResult','severity','priority','environment','moduleAffected',
  'attachments','status','reportedBy','assignedTo','comments','labels'];
const COL_LETTERS = ['A','B','C','D','E','F','G','H','I','J','K','L','M','N','O','P','Q','R'];

for (const c of COLS) {
  if (!(c in row)) { console.error('Missing field in row-data.json: ' + c); process.exit(1); }
}

// ---- shared strings ----
const sstPath = path.join(unzippedDir, 'xl/sharedStrings.xml');
let sstXml = fs.readFileSync(sstPath, 'utf8');
const siBlocks = [...sstXml.matchAll(/<si>([\s\S]*?)<\/si>/g)].map(m => m[0]);
function textOf(b) {
  const tm = [...b.matchAll(/<t[^>]*>([\s\S]*?)<\/t>/g)].map(x => x[1]).join('');
  return tm.replace(/&amp;/g,'&').replace(/&lt;/g,'<').replace(/&gt;/g,'>').replace(/&quot;/g,'"').replace(/&apos;/g,"'");
}
const strToIdx = new Map();
siBlocks.forEach((b, i) => { const t = textOf(b); if (!strToIdx.has(t)) strToIdx.set(t, i); });
let nextIdx = siBlocks.length;
const newSiBlocks = [];
function esc(s) { return String(s == null ? '' : s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;'); }
function addStr(s) {
  s = String(s);
  if (strToIdx.has(s)) return strToIdx.get(s);
  const idx = nextIdx++;
  strToIdx.set(s, idx);
  newSiBlocks.push('<si><t xml:space="preserve">' + esc(s) + '</t></si>');
  return idx;
}

// ---- find the target row: first blank placeholder row on sheet1 ----
const sheetPath = path.join(unzippedDir, 'xl/worksheets/sheet1.xml');
let sheetXml = fs.readFileSync(sheetPath, 'utf8');
const rowNums = [...sheetXml.matchAll(/<row r="(\d+)"/g)].map(m => parseInt(m[1], 10));
const maxRow = Math.max(...rowNums);
let targetRow = null;
for (let n = 2; n <= maxRow; n++) {
  const start = sheetXml.indexOf(`<row r="${n}"`);
  const gt = sheetXml.indexOf('>', start);
  const isSelfClosed = sheetXml.slice(start, gt + 1).endsWith('/>');
  const rowBody = sheetXml.slice(start, sheetXml.indexOf('</row>', start));
  const hasDefectId = !isSelfClosed && /<c r="B\d+" s="\d+" t="s">/.test(rowBody);
  if (!hasDefectId) { targetRow = n; break; }
}
if (targetRow === null) throw new Error('No blank placeholder row found — sheet may need more rows appended first.');

let newCellRefs = 0;
function cellXml(colLetter, rowNum, text, style) {
  if (text === null || text === undefined || text === '') return `<c r="${colLetter}${rowNum}" s="${style}"/>`;
  const idx = addStr(text);
  newCellRefs++;
  return `<c r="${colLetter}${rowNum}" s="${style}" t="s"><v>${idx}</v></c>`;
}

// style ids follow this sheet's own convention: 19 for populated data cells,
// 21 for the Attachments column (M). Confirm these still match a recently
// populated row in the live sheet before trusting them blindly — sheet
// styling has been hand-edited before.
let rowXmlNew = `<row r="${targetRow}" ht="15.75" customHeight="1">`;
COL_LETTERS.forEach((letter, i) => {
  const style = letter === 'M' ? 21 : 19;
  rowXmlNew += cellXml(letter, targetRow, row[COLS[i]], style);
});
rowXmlNew += `</row>`;

const oldRowStart = sheetXml.indexOf(`<row r="${targetRow}"`);
const oldRowEnd = sheetXml.indexOf('</row>', oldRowStart) + 6;
sheetXml = sheetXml.slice(0, oldRowStart) + rowXmlNew + sheetXml.slice(oldRowEnd);
fs.writeFileSync(sheetPath, sheetXml);

// ---- finalize sharedStrings.xml ----
const oldCountMatch = sstXml.match(/count="(\d+)" uniqueCount="(\d+)"/);
const oldCount = parseInt(oldCountMatch[1], 10);
const oldUnique = parseInt(oldCountMatch[2], 10);
const newUnique = oldUnique + newSiBlocks.length;
const newCount = oldCount + newCellRefs;
sstXml = sstXml.replace(/count="\d+" uniqueCount="\d+"/, `count="${newCount}" uniqueCount="${newUnique}"`);
sstXml = sstXml.replace('</sst>', newSiBlocks.join('') + '</sst>');
fs.writeFileSync(sstPath, sstXml);

console.log(JSON.stringify({
  targetRow,
  defectId: row.defectId,
  newSharedStringsAdded: newSiBlocks.length,
  newCellRefs,
  nextStep: 'Rezip <unzipped-dir> with forward-slash paths, diff against a fresh unzip of the original (only xl/sharedStrings.xml and xl/worksheets/sheet1.xml should differ, and sheet1.xml should differ only at this row), validate as an OPC package, then back up and deploy.',
}, null, 2));
