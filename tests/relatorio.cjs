// Testa o mesmo JavaScript usado pelo HTML, sem rede ou navegador.
const fs = require("node:fs");
const vm = require("node:vm");
const assert = require("node:assert/strict");
const html = fs.readFileSync("docs/index.html", "utf8");
const controls = Object.fromEntries([...html.matchAll(/id="([^"]+)"/g)].map(m=>[m[1],{}]));
controls.tri.value = "0";
controls.usd.value = "10000";
const location = {hash: "#cotacoes"};
const window = {};
vm.runInNewContext(html.match(/<script>([\s\S]*?)<\/script>/)[1], {
  document: { getElementById: id => controls[id] }, location, window
}, {timeout:3000});
assert.match(controls.res.innerHTML, /252/);
assert.match(controls.res.innerHTML, /5,5855/);
assert.equal((controls.grafico.innerHTML.match(/<circle/g)||[]).length,252);
controls.tri.value = "3";
controls.tri.onchange();
assert.match(controls.res.innerHTML, /5,4488/);
assert.equal((controls.grafico.innerHTML.match(/<circle/g)||[]).length,66);
location.hash="#caixa";
window.onhashchange();
assert.match(controls.res.innerHTML, /14\.075\.460,00/);
assert.match(controls.grafico.innerHTML, /3\.596\.237,00/);
controls.usd.value="5000";
controls.usd.oninput();
assert.match(controls.res.innerHTML, /7\.037\.730,00/);
controls.usd.value="0";
controls.usd.oninput();
assert.match(controls.res.innerHTML, /inválido/);
location.hash="#estimativas";
window.onhashchange();
assert.match(controls.res.innerHTML,/236,34/);
assert.match(controls.grafico.innerHTML,/<rect [^>]*fill="#177c69"\/><text [^>]*>0,02363/);
console.log("Cotações, simulação e teste temporal validados.");
