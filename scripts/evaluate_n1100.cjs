const Kit = require('./kit.js');
const id = Number(process.argv[2]);
const AGI_MIN = Number(process.env.AGI_MIN || 760);
const STR_MIN = Number(process.env.STR_MIN || 280);
const SKILL_MAX = Number(process.env.SKILL_MAX || 1100);

function first(s, kind, perkId, max = 3000) {
  for (let L = 1; L <= max; L++) {
    if (kind === 'p' && s[L].perks.includes(perkId)) return L;
    if (kind === 's' && s[L].skillIds.includes(perkId)) return L;
  }
  return null;
}

let s;
try { s = Kit.series(id, 3000); } catch (e) {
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
const coreReq = [['Implacable', 'p', 17], ['Intocable', 'p', 13]];

const levels = {};
const missing = [];
const late = [];
const never = [];
let maxSkill = 0;
for (const [name, kind, perkId] of req) {
  const L = first(s, kind, perkId);
  if (L == null) { missing.push(name); never.push(name); continue; }
  levels[name] = L;
  if (L > maxSkill) maxSkill = L;
  if (L > SKILL_MAX) { missing.push(name); late.push(name); }
}
if (felina == null) { missing.push('Felina'); never.push('Felina'); }
else if (felina > SKILL_MAX) { missing.push('Felina'); late.push('Felina'); }
if (hercules == null) { missing.push('Hércules'); never.push('Hércules'); }
else if (hercules > SKILL_MAX) { missing.push('Hércules'); late.push('Hércules'); }

// "Completo" conserva el criterio viejo (las 8 críticas + Felina + Hércules <= 1100).
const skills1100 = missing.length === 0 && maxSkill <= SKILL_MAX;

// Nuevo mínimo para tier S: AGI/STR de siempre + Implacable e Intocable <= 1100.
const coreMissing = [];
const coreLate = [];
const coreNever = [];
const core = {};
let coreOk = true;
for (const [name, kind, perkId] of coreReq) {
  const L = levels[name] != null ? levels[name] : first(s, kind, perkId);
  core[name] = L;
  if (L == null) {
    coreMissing.push(name);
    coreNever.push(name);
    coreOk = false;
  } else if (L > SKILL_MAX) {
    coreMissing.push(name);
    coreLate.push(name);
    coreOk = false;
  }
}

const statsOk = n1100.agi >= AGI_MIN && n1100.str >= STR_MIN;
let tier = null;
if (statsOk && coreOk) tier = 'S';

console.log(JSON.stringify({
  tier,
  stats_ok: statsOk,
  core_ok: coreOk,
  completo: skills1100,
  agi_min: AGI_MIN, str_min: STR_MIN, skill_max: SKILL_MAX,
  agi100: n100.agi, str100: n100.str, spd100: n100.spd,
  agi1100: n1100.agi, str1100: n1100.str, spd1100: n1100.spd,
  agi_str_1100: n1100.agi - n1100.str,
  str_spd_1100: n1100.str - n1100.spd,
  felina, hercules, max_skill: maxSkill, skills1100,
  implacable: levels.Implacable != null ? levels.Implacable : null,
  intocable: levels.Intocable != null ? levels.Intocable : null,
  core_missing: coreMissing, core_late: coreLate, core_never: coreNever,
  missing, late, never, niveles: levels,
}));
