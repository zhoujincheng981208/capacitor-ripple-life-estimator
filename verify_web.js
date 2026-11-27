// 交叉验证：抽取 index.html 的 JS core，跑与 export_core.py 相同的 5 组工况，逐项对拍
const fs = require('fs');
const vm = require('vm');

const html = fs.readFileSync(__dirname + '/index.html', 'utf8');
const m = html.match(/<script id="core">([\s\S]*?)<\/script>/);
if (!m) { console.error('未找到 core 脚本'); process.exit(1); }
const ctx = {};
vm.createContext(ctx);
vm.runInContext(m[1] + '\nthis.solve=solve;', ctx);

const CASES = [
  {candidates: [
    {type:'electrolytic',L0:'2000',T0:'105',Ta:'45',Irms:'3.2',esr:'0.045',rth:'8',target:'1500'},
    {type:'film',L0:'10000',T0:'85',Ta:'45',V:'600',V0:'800',n:'7',target:'20000'},
    {type:'electrolytic'},
  ]},
  {candidates: [
    {type:'electrolytic',L0:'2000',T0:'85',Ta:'55',Irms:'6',esr:'0.08',rth:'12',target:'8000'},
  ]},
  {candidates: [
    {type:'film',L0:'10000',T0:'70',Ta:'50',V:'780',V0:'800',n:'9',target:'60000'},
  ]},
  {candidates: [
    {type:'electrolytic',L0:'',T0:'105',Ta:'45',Irms:'3',esr:'0.05',rth:'8',target:'1000'},
    {type:'film',L0:'10000',T0:'85',Ta:'45',V:'600',V0:'',n:'7',target:'1000'},
    {type:'electrolytic',L0:'-5',T0:'105',Ta:'45',Irms:'3',esr:'0.05',rth:'8',target:'1000'},
    {type:'unknown',L0:'1000'},
  ]},
  {candidates: [
    {type:'electrolytic',L0:'1000',T0:'105',Ta:'105',Irms:'0',esr:'0.05',rth:'8',target:'1000'},
  ]},
];

const P = JSON.parse(fs.readFileSync(__dirname + '/_py_out.json', 'utf8'));

let pass = 0, fail = 0;
function cmp(label, a, b) {
  if (typeof a === 'number' && typeof b === 'number') {
    if (Math.abs(a - b) <= 1e-7 * Math.max(1, Math.abs(a), Math.abs(b))) { pass++; return; }
  } else if (a === b) { pass++; return; }
  fail++;
  console.error(`FAIL ${label}: web=${a} py=${b}`);
}

CASES.forEach((c, ci) => {
  const w = ctx.solve(c), p = P[ci];
  const tag = `case${ci}`;
  ['overall'].forEach(k => cmp(`${tag}.${k}`, w[k], p[k]));
  ['n','pass','fail','na'].forEach(k => cmp(`${tag}.stats.${k}`, w.stats[k], p.stats[k]));
  cmp(`${tag}.report`, w.report, p.report);
  w.results.forEach((r, i) => {
    const pr = p.results[i], rt = `${tag}.r${i}`;
    ['type','verdict','valid'].forEach(k => cmp(`${rt}.${k}`, r[k], pr[k]));
    ['life','target','margin','p_loss','delta_t','tc','ratio','f_volt','f_temp']
      .forEach(k => cmp(`${rt}.${k}`, r[k], pr[k]));
  });
});

console.log(`\n===== ${CASES.length} 组工况，合计 ${pass} 通过 / ${fail} 失败 =====`);
process.exit(fail ? 1 : 0);
