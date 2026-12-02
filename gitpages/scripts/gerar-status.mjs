// Gera src/data/status.json: o retrato do estado das fichas para a página "Status da implementação".
// Uso (dentro de gitpages/, com a branch developer atualizada): node scripts/gerar-status.mjs
//
// Fontes lidas (nada é transcrito à mão):
//   - ../features/*.json                         estado, módulo, onda, responsável e critérios de cada ficha
//   - ../docs/requisitos/requisitos_lastro.json  lista de requisitos e prioridade (MoSCoW)
//   - git rev-parse / git log                    commit e data de referência
//
// Não roda no build: o retrato é versionado, com a data e o commit da coleta, para que cada número
// da página seja auditável. Rode de novo e faça commit do JSON quando quiser atualizar a página.

import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const site = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const repo = path.resolve(site, '..');
const SAIDA = path.join(site, 'src/data/status.json');
const ESTADOS = ['passing', 'in_progress', 'regressed', 'blocked', 'not_started'];

const git = (...args) => execFileSync('git', ['-C', repo, ...args], { encoding: 'utf8' }).trim();

const dirFichas = path.join(repo, 'features');
const fichas = fs
	.readdirSync(dirFichas)
	.filter((f) => f.endsWith('.json'))
	.sort()
	.map((f) => JSON.parse(fs.readFileSync(path.join(dirFichas, f), 'utf8')));

const requisitos = JSON.parse(
	fs.readFileSync(path.join(repo, 'docs/requisitos/requisitos_lastro.json'), 'utf8'),
).requisitos;

if (fichas.length === 0) throw new Error('Nenhuma ficha em features/.');
for (const f of fichas) {
	if (!ESTADOS.includes(f.estado)) throw new Error(`${f.id}: estado desconhecido "${f.estado}".`);
	if (!Array.isArray(f.criterios)) throw new Error(`${f.id}: sem lista de critérios.`);
}

const pct = (a, b) => (b === 0 ? null : Math.round((1000 * a) / b) / 10);

/** Fichas e critérios `passing` sobre o total do grupo. */
function resumo(grupo) {
	const passing = grupo.filter((f) => f.estado === 'passing');
	const criterios = grupo.reduce((s, f) => s + f.criterios.length, 0);
	const criteriosPassing = passing.reduce((s, f) => s + f.criterios.length, 0);
	const porEstado = Object.fromEntries(ESTADOS.map((e) => [e, grupo.filter((f) => f.estado === e).length]));
	return {
		fichas: grupo.length,
		fichasPassing: passing.length,
		pctFichas: pct(passing.length, grupo.length),
		criterios,
		criteriosPassing,
		pctCriterios: pct(criteriosPassing, criterios),
		porEstado,
	};
}

const agrupar = (campo) =>
	[...new Set(fichas.map((f) => f[campo]))]
		.sort((a, b) => String(a).localeCompare(String(b), 'pt-BR', { numeric: true }))
		.map((valor) => ({ [campo]: valor, ...resumo(fichas.filter((f) => f[campo] === valor)) }));

// Escopo: requisitos Must e as fichas que os citam no campo `requisitos`.
const fichasDo = (id) => fichas.filter((f) => f.requisitos.includes(id));
const situacaoDoRequisito = (id) => {
	const fs_ = fichasDo(id);
	if (fs_.length === 0) return 'semFicha';
	if (fs_.every((f) => f.estado === 'passing')) return 'coberto';
	if (fs_.some((f) => f.estado === 'passing')) return 'parcial';
	return 'naoIniciado';
};
const must = requisitos.filter((r) => r.prioridade === 'Must');
const escopoMust = { total: must.length, coberto: 0, parcial: 0, naoIniciado: 0, semFicha: 0 };
const requisitosMust = must.map((r) => {
	const situacao = situacaoDoRequisito(r.id);
	escopoMust[situacao] += 1;
	return { id: r.id, area: r.area, situacao, fichas: fichasDo(r.id).map((f) => f.id) };
});
escopoMust.pctCoberto = pct(escopoMust.coberto, escopoMust.total);

const status = {
	_aviso: 'Arquivo gerado por scripts/gerar-status.mjs. Não edite à mão: rode o script de novo.',
	coleta: {
		geradoEm: new Date().toISOString(),
		branch: git('rev-parse', '--abbrev-ref', 'HEAD'),
		commit: git('rev-parse', '--short=7', 'HEAD'),
		dataDoCommit: git('log', '-1', '--format=%cI'),
		fontes: ['features/*.json', 'docs/requisitos/requisitos_lastro.json'],
		// Last commit that touched the sources: the numbers only change when this one changes.
		commitDasFontes: git('log', '-1', '--format=%h', '--abbrev=7', '--', 'features', 'docs/requisitos/requisitos_lastro.json'),
		dataDasFontes: git('log', '-1', '--format=%cI', '--', 'features', 'docs/requisitos/requisitos_lastro.json'),
	},
	formula: {
		principal: 'critérios das fichas passing ÷ total de critérios das fichas',
		fichas: 'fichas passing ÷ total de fichas',
		escopo: 'requisitos Must cujas fichas estão todas passing ÷ total de requisitos Must',
	},
	geral: resumo(fichas),
	porModulo: agrupar('modulo'),
	porOnda: agrupar('onda'),
	escopoMust,
	requisitosMust,
	fichas: fichas.map((f) => ({
		id: f.id,
		titulo: f.titulo,
		modulo: f.modulo,
		onda: f.onda,
		prioridade: f.prioridade,
		estado: f.estado,
		responsavel: f.responsavel ?? null,
		requisitos: f.requisitos,
		dependeDe: f.depende_de ?? [],
		criterios: f.criterios.length,
		evidencia: f.evidencia ? { commit: f.evidencia.commit ?? null, verificadoEm: f.evidencia.verificado_em ?? null } : null,
	})),
};

fs.writeFileSync(SAIDA, `${JSON.stringify(status, null, '\t')}\n`);
console.log(
	`status.json: ${status.geral.fichasPassing}/${status.geral.fichas} fichas, ` +
		`${status.geral.criteriosPassing}/${status.geral.criterios} critérios (${status.geral.pctCriterios}%), ` +
		`Must coberto ${escopoMust.coberto}/${escopoMust.total}; commit ${status.coleta.commit} (${status.coleta.branch}).`,
);
