const Kit = require('./kit.js');
const id = Number(process.argv[2]);

function first(s, kind, perkId, max = 1500) {
  for (let L = 1; L <= max; L++) {
    if (kind === 'p' && s[L].perks.includes(perkId)) return L;
    if (kind === 's' && s[L].skillIds.includes(perkId)) return L;
  }
  return null;
}

let s;
try { s = Kit.series(id, 1500); } catch (e) {
  console.log(JSON.stringify({ tier: null, error: String(e) }));
  process.exit(0);
}
const n100 = s[100], n1100 = s[1100];
const felina = first(s, 'p', 1);
const hercules = first(s, 'p', 0);
const req = [
  ['Intocable', 'p', 13], ['Implacable', 'p', 17], ['Supervivencia', 'p', 18],
  ['Sabotaje', 'p', 14], ['Pugnaz', 'p', 8], ['Choque', 'p', 15],
  ['Tornado', 'p', 9], ['Pocion', 's', 2],
];
const levels = {};
const missing = [];
let maxSkill = 0;
for (const [name, kind, perkId] of req) {
  const L = first(s, kind, perkId);
  if (L == null) { missing.push(name); continue; }
  levels[name] = L;
  if (L > maxSkill) maxSkill = L;
}
if (felina == null || felina > 1100) missing.push('Felina');
if (hercules == null || hercules > 1100) missing.push('Hércules');
const all8 = missing.length === 0;
const skills1100 = all8 && maxSkill <= 1100;
let tier = null;
if (skills1100) {
  if (n1100.agi > 800 && n1100.str >= 300) tier = 'S';
  else if (n1100.agi >= 750) tier = 'A';
  else if (n1100.agi >= 700) tier = 'B';
}
console.log(JSON.stringify({
  tier,
  agi100: n100.agi, str100: n100.str, spd100: n100.spd,
  agi1100: n1100.agi, str1100: n1100.str, spd1100: n1100.spd,
  agi_str_1100: n1100.agi - n1100.str,
  str_spd_1100: n1100.str - n1100.spd,
  felina, hercules, max_skill: maxSkill, skills1100, missing,
  niveles: levels,
}));
