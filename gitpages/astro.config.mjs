// @ts-check

import starlight from "@astrojs/starlight";
import { defineConfig } from "astro/config";
import starlightThemeRapidePlugin from "starlight-theme-rapide";

export default defineConfig({
	site: "https://lastrolabs.github.io",
	base: "/lastro-lancamentos/",
	// Starlight 0.43 now follows Astro's default ("attribute"); keep the old CSS specificity.
	scopedStyleStrategy: "where",
	markdown:{
		gfm:true,
	},
	integrations: [
		starlight({
			plugins: [starlightThemeRapidePlugin()],
			title: "Lastro",
			defaultLocale: "root",
			locales: {
				root: { label: "Português", lang: "pt-BR" },
			},
			description:
				"Documentação do Lastro: do extrato bancário ao lançamento contábil pronto para importar no Domínio.",
			social: [
				{
					icon: "github",
					label: "GitHub",
					href: "https://github.com/LastroLabs/lastro-lancamentos",
				},
			],
			customCss: ['./src/styles/custom.css'],
			sidebar: [
				{
					label: "Início",
					items: [
						{ label: "O que é o Lastro", slug: "home/sobre" },
						{ label: "Equipe", slug: "home/equipe" },
						{ label: "Status da implementação", slug: "status/implementacao", badge: { text: "02/12", variant: "tip" } },
					],
				},
				{
					label: "Visão de produto e projeto",
					items: [
						{ label: "Cenário e dor", slug: "visao/cenario" },
						{ label: "Solução", slug: "visao/solucao" },
						{ label: "Escopo do MVP", slug: "visao/escopo-mvp" },
						{ label: "Cronograma", slug: "visao/cronograma" },
					],
				},
				{
					label: "Engenharia de requisitos",
					items: [
						{ label: "Processo", slug: "requisitos/engenharia-de-requisitos" },
						{
							label: "Requisitos de Software",
							slug: "visao/requisitos",
							badge: { text: "v0.2", variant: "note" },
						},
						{ label: "Rastreabilidade", slug: "requisitos/rastreabilidade" },
						{ label: "Backlog", slug: "requisitos/backlog" },
						{ label: "DoR e DoD", slug: "requisitos/dor-dod" },
					],
				},
				{
					label: "Fluxo de desenvolvimento",
					items: [
						{ label: "Orquestração", slug: "fluxo/orquestracao", badge: { text: "comece aqui", variant: "tip" } },
						{ label: "Por que um harness", slug: "fluxo/visao-geral" },
						{ label: "O ritmo da semana", slug: "fluxo/semana" },
						{ label: "Ciclo de uma feature", slug: "fluxo/ciclo-da-feature" },
						{ label: "Quando algo trava", slug: "fluxo/quando-trava" },
					],
				},
				{
					label: "Decisões",
					items: [
						{ label: "Índice de decisões", slug: "decisoes" },
						{ label: "Arquitetura do sistema", slug: "decisoes/arquitetura" },
						{ label: "Banco de dados", slug: "decisoes/banco-de-dados" },
						{ label: "Processo e fichas", slug: "decisoes/processo" },
						{ label: "Acesso e cadastro", slug: "decisoes/acesso-e-cadastro" },
						{ label: "Avaliação com LLM e modelos", slug: "decisoes/avaliacao-llm" },
						{ label: "UX/UI", slug: "decisoes/ux-ui" },
					],
				},
				{
					label: "Arquitetura",
					items: [
						{ label: "Visão geral", slug: "arquitetura/visao-geral" },
						{ label: "Stack", slug: "arquitetura/stack" },
						{ label: "Dados", slug: "arquitetura/dados" },
						{ label: "IA", slug: "arquitetura/ia" },
						{ label: "Segurança e LGPD", slug: "arquitetura/seguranca" },
					],
				},
				{
					label: "Modelagem de dados",
					items: [
						{ label: "Visão geral", slug: "modelagem" },
						{ label: "Entidades e atributos", slug: "modelagem/entidades" },
						{ label: "Diagramas", slug: "modelagem/diagramas" },
						{ label: "Modelo lógico", slug: "modelagem/modelo-logico" },
						{ label: "Modelo físico e operações", slug: "modelagem/modelo-fisico" },
						{ label: "Premissas e decisões", slug: "modelagem/decisoes" },
						{ label: "Rastreabilidade", slug: "modelagem/rastreabilidade" },
					],
				},
				{
					label: "Harness",
					items: [
						{ label: "Documentos e comandos", slug: "harness/documentos-e-comandos" },
						{ label: "Regras e revisão de PR", slug: "harness/regras" },
					],
				},
			],
		}),
	],
});
