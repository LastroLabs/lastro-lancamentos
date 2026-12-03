// Fichas de features/*.json, lidas do retrato src/data/status.json (gerado por scripts/gerar-status.mjs).
// A data e o commit da coleta ficam em `coleta`. Só metadados; critérios e testes ficam nas fichas.
import status from './status.json';

export interface Ficha {
	id: string;
	titulo: string;
	modulo: string;
	requisitos: string[];
	onda: number;
	estado: string;
	responsavel: string | null;
	dependeDe: string[];
	/** Sempre false: o retrato lê a developer. Mantido para os componentes que ainda o consultam. */
	emRevisao: boolean;
}

export const coleta = status.coleta;

export const fichas: Ficha[] = status.fichas.map((f) => ({
	id: f.id,
	titulo: f.titulo,
	modulo: f.modulo,
	requisitos: f.requisitos,
	onda: f.onda,
	estado: f.estado,
	responsavel: f.responsavel,
	dependeDe: f.dependeDe,
	emRevisao: false,
}));

/** Fichas que citam o requisito em `requisitos`. */
export const fichasDoRequisito = (id: string) => fichas.filter((f) => f.requisitos.includes(id));
