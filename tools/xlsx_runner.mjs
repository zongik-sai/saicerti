// 컴활 실기 검수용: 브라우저와 같은 Pyodide + openpyxl(wheel zip) + src/grader/xlsxcheck.py로 파일을 확인한다.
//   node tools/xlsx_runner.mjs <checks.json> <file.xlsx> [values.xlsx]  → 결과 JSON 한 줄
// 여러 개: node tools/xlsx_runner.mjs --batch <jobs.json>  (jobs: [{checks, file, values?}]) → 결과 JSON 배열
import { readFileSync, readdirSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { loadPyodide } from 'pyodide';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const core = join(root, 'node_modules', 'pyodide');
const vendor = join(root, 'src', 'grader', 'vendor');
const py = await loadPyodide({ indexURL: core + '/', stdout: () => {}, stderr: () => {} });
py.FS.mkdirTree('/saicerti');
const paths = [];
for (const w of readdirSync(vendor).filter((f) => /^(openpyxl|et_xmlfile)-.*\.whl$/.test(f))) {
  py.FS.writeFile('/saicerti/' + w, readFileSync(join(vendor, w)));
  paths.push('/saicerti/' + w);
}
py.FS.writeFile('/saicerti/xlsxcheck.py', readFileSync(join(root, 'src', 'grader', 'xlsxcheck.py')));
py.runPython('import sys\nfor p in ' + JSON.stringify(paths.concat(['/saicerti'])) + ':\n    p in sys.path or sys.path.insert(0, p)\nimport xlsxcheck');
const check = py.pyimport('xlsxcheck').check;
function one(checks, file, values) {
  py.FS.writeFile('/tmp/a.xlsx', readFileSync(file));
  if (values) py.FS.writeFile('/tmp/v.xlsx', readFileSync(values));
  const a = py.runPython("open('/tmp/a.xlsx','rb').read()");
  const v = values ? py.runPython("open('/tmp/v.xlsx','rb').read()") : undefined;
  return JSON.parse(check(a, JSON.stringify(checks), v));
}
const args = process.argv.slice(2);
if (args[0] === '--batch') {
  const jobs = JSON.parse(readFileSync(args[1], 'utf8'));
  console.log(JSON.stringify(jobs.map((j) => one(j.checks, j.file, j.values))));
} else {
  console.log(JSON.stringify(one(JSON.parse(readFileSync(args[0], 'utf8')), args[1], args[2])));
}
