// Executa o JavaScript isoladamente com os controles mínimos do relatório.
const fs = require("node:fs");
const vm = require("node:vm");
const assert = require("node:assert/strict");
const html = fs.readFileSync("docs/index.html", "utf8");
const controls = Object.fromEntries([...html.matchAll(/id="([^"]+)"/g)].map(m=>[m[1],{}]));
controls.tri.value = "0";
controls.usd.value = "10000";
vm.runInNewContext(html.match(/<script>([\s\S]*?)<\/script>/)[1], {
  document: { getElementById: id => controls[id] }
}, {timeout:3000});
assert.match(controls.res.innerHTML, /252/);
controls.tri.value = "3";
controls.tri.onchange();
assert.match(controls.res.innerHTML, /3\.596\.237,00/);
controls.usd.value = "0";
controls.usd.oninput();
assert.match(controls.res.innerHTML, /inválido/);
console.log("Filtros validados.");