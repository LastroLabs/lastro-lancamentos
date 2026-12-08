"""Demo material (HAR-06): registry through the API, refusal PDF, AI preview and score.

Standard library only: `hx` runs on the developer's Python, without the `lastro` package.
Everything that touches the outside world (the API, the command that creates a firm, the
anonymizer) is injected, so the tests drive the same functions the `hx demo` commands run.

Never print a password or a CNPJ: the password comes only from `LASTRO_DEMO_SENHA` and goes to
the firm command only through its environment; CNPJs come from `cnpjs_dos_clientes`, in memory.

The preview needs `lastro.ai`, which only the container has: `hx demo preview` runs this file
there (`python tools/demo.py previa ...`); see `main`.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
import unicodedata
import urllib.error
import urllib.request
import uuid
from collections import defaultdict, deque
from collections.abc import Callable, Iterable, Mapping, Sequence
from pathlib import Path
from typing import Protocol, TextIO

import pdf_sintetico  # tools/pdf_sintetico.py: same folder, standard library only

API_PREFIX = "/api/v1"
VARIAVEL_DE_ACESSO = "LASTRO_DEMO_SENHA"
VARIAVEL_API = "LASTRO_DEMO_API"
API_PADRAO = "http://localhost:8000"
COOKIE_DE_SESSAO = "lastro_session"
TRANSITORIA = "9.9.99"  # the same as fixtures_sinteticas.TRANSITORIA (HAR-03)

SAIDA_FALHA = 1
SAIDA_USO = 2

MSG_SEM_SENHA = "Defina a senha da demo na variável LASTRO_DEMO_SENHA."
MSG_PRONTO = "O ambiente já está pronto. Nada foi alterado."
MSG_FALHA = "Não consegui {passo} (erro {status}). Nada mais foi feito."
# The same text as `lastro.parsing.service.PDF_UNKNOWN` (NUC-05): copied, because this file
# runs without the `lastro` package.
MSG_PDF_RECUSADO = (
    "Não reconhecemos este PDF. Envie o extrato em OFX ou o PDF do extrato mensal do Inter"
    " ou do Santander."
)
CLIENTE_DA_DEMO = "EMP-1"
COMPETENCIA_DA_DEMO = "10/2026"
COMPETENCIA_FINAL = "11/2026"  # mês dos PDFs e do gabarito da demo final (HAR-07)
CONTAS_DAS_REGRAS = (("tarifa_bancaria", "4101"), ("imposto", "2102"))  # EMP-1 (D-E)
CONTAS_FINAIS = (
    *CONTAS_DAS_REGRAS,
    ("iof", "4101"),
    ("aplicacao", "1102"),
    ("maquininha", "3101"),
    ("transferencia", "1101"),
    ("receita", "3101"),
    ("despesa", "2101"),
    ("emprestimo", "2101"),
)
CONTAS_DOS_SOCIOS = (("entrada", "2101"), ("saida", "4104"))
ESPERA_DA_CLASSIFICACAO = 30.0
MSG_PELA_METADE = (
    "O ambiente está pela metade: {chefe} entra, mas faltam clientes. Zere o banco "
    "(docker compose down -v e docker compose up -d --wait) e rode hx demo setup de novo."
)

Resposta = tuple[int, dict[str, str], object | None]
CriarEscritorio = Callable[
    [str, str, str, str], None
]  # (escritório, usuário, nome, senha)
Anonimizar = Callable[[list[str]], list[str]]
GravarContaDaRegra = Callable[
    [str, str, str, str], None
]  # (firm_id, client_id, tipo, conta)
GravarContaDoSocio = Callable[
    [str, str, str, str], None
]  # (firm_id, client_id, entrada|saida, conta)

_COOKIE = re.compile(rf"(?:^|[\s,;]){COOKIE_DE_SESSAO}=([^;,\s]+)")
_ORIGENS = (
    ("regra", "Regra"),
    ("historico", "Histórico"),
    ("parecidas", "Parecidas"),
    ("ia", "IA"),
    ("cliente", "Cliente"),
)


class DemoErro(Exception):
    """A demo step failed: `mensagem` is for the user, `codigo` is the exit code."""

    def __init__(self, mensagem: str, codigo: int = SAIDA_FALHA) -> None:
        super().__init__(mensagem)
        self.mensagem = mensagem
        self.codigo = codigo


def _tres_linhas(erro: str, motivo: str, correcao: str) -> str:
    """Error text in the `hx` format: ERRO / MOTIVO / CORREÇÃO."""
    return f"ERRO: {erro}\nMOTIVO: {motivo}\nCORREÇÃO: {correcao}"


class ApiIndisponivel(Exception):
    """The API did not answer at `base` (down, wrong port, Docker off)."""

    def __init__(self, base: str) -> None:
        super().__init__(base)
        self.base = base


class Api(Protocol):
    """One HTTP call to the Lastro API; headers come back with lower-case names."""

    def request(
        self,
        method: str,
        path: str,
        *,
        json: object | None = None,
        cookie: str | None = None,
        corpo: bytes | None = None,
        tipo_conteudo: str | None = None,
    ) -> Resposta: ...


class UrllibApi:
    """`Api` over `urllib`, for a running API (`LASTRO_DEMO_API`, default localhost:8000).

    The session cookie is `Secure`, and `http.cookiejar` does not send it back over plain
    http. So the caller reads it from `Set-Cookie` and passes it in `cookie` by hand.
    """

    def __init__(self, base: str = API_PADRAO, timeout: float = 30.0) -> None:
        self.base = base.rstrip("/")
        self.timeout = timeout

    def request(
        self,
        method: str,
        path: str,
        *,
        json: object | None = None,
        cookie: str | None = None,
        corpo: bytes | None = None,
        tipo_conteudo: str | None = None,
    ) -> Resposta:
        headers = {"Accept": "application/json"}
        data = corpo
        if corpo is not None and tipo_conteudo:
            headers["Content-Type"] = tipo_conteudo
        if json is not None:
            data = _json_dumps(json)
            headers["Content-Type"] = "application/json"
        if cookie:
            headers["Cookie"] = f"{COOKIE_DE_SESSAO}={cookie}"
        pedido = urllib.request.Request(
            self.base + path, data=data, headers=headers, method=method
        )
        try:
            with urllib.request.urlopen(pedido, timeout=self.timeout) as resposta:
                return (
                    resposta.status,
                    _cabecalhos(resposta.headers),
                    _corpo(resposta.read()),
                )
        except urllib.error.HTTPError as erro:
            return erro.code, _cabecalhos(erro.headers), _corpo(erro.read())
        except (urllib.error.URLError, OSError) as erro:
            raise ApiIndisponivel(self.base) from erro


def _json_dumps(valor: object) -> bytes:
    return json.dumps(valor, ensure_ascii=False).encode("utf-8")


def _cabecalhos(mensagem) -> dict[str, str]:
    """Header names in lower case; repeated `Set-Cookie` lines joined with ', '."""
    juntos: dict[str, list[str]] = defaultdict(list)
    for nome, valor in mensagem.items():
        juntos[nome.lower()].append(valor)
    return {nome: ", ".join(valores) for nome, valores in juntos.items()}


def _corpo(bruto: bytes) -> object | None:
    if not bruto:
        return None
    try:
        return json.loads(bruto)
    except ValueError:
        return None


# ---------------------------------------------------------------------------
# Registry through the API (`hx demo setup`)
# ---------------------------------------------------------------------------


def nome_de_exibicao(handle: str) -> str:
    """`chefe_1` → "Chefe 1", `contador_a` → "Contador A": invented, never a real name."""
    prefixo, _, sufixo = handle.partition("_")
    return f"{prefixo.capitalize()} {sufixo.upper()}".strip()


def argumentos_criar_escritorio(escritorio: str, usuario: str, nome: str) -> list[str]:
    """Arguments of `python -m lastro.access.admin`: never the password (ADM-01)."""
    return [
        "criar-escritorio",
        "--escritorio",
        escritorio,
        "--usuario",
        usuario,
        "--nome",
        nome,
    ]


def criar_escritorio_no_docker(
    escritorio: str, usuario: str, nome: str, senha: str
) -> None:
    """Run the ADM-01 command in the `api` container; the password only in its environment."""
    comando = [
        "docker", "compose", "exec", "-T", "-e", "LASTRO_SENHA_CHEFE", "api",
        "python", "-m", "lastro.access.admin",
        *argumentos_criar_escritorio(escritorio, usuario, nome),
    ]  # fmt: skip
    resultado = subprocess.run(
        comando,
        env={**os.environ, "LASTRO_SENHA_CHEFE": senha},
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    if resultado.returncode != 0:
        detalhe = (resultado.stderr or resultado.stdout).strip().splitlines()
        mensagem = MSG_FALHA.format(
            passo=f"criar o escritório {escritorio}", status=resultado.returncode
        )
        raise DemoErro("\n".join([mensagem, *detalhe[-1:]]))


def gravar_conta_da_regra_no_docker(
    firm_id: str, client_id: str, tipo: str, conta: str
) -> None:
    """Run the rule-account command in the `api` container (no route exists yet, CAD-09)."""
    comando = [
        "docker", "compose", "exec", "-T", "api",
        "python", "-m", "lastro.registry.rule_accounts",
        "--escritorio-id", firm_id, "--cliente-id", client_id,
        "--tipo", tipo, "--conta", conta,
    ]  # fmt: skip
    resultado = subprocess.run(
        comando, capture_output=True, text=True, timeout=120, check=False
    )
    if resultado.returncode != 0:
        detalhe = (resultado.stderr or resultado.stdout).strip().splitlines()
        mensagem = MSG_FALHA.format(
            passo=f"gravar a conta da regra {tipo}", status=resultado.returncode
        )
        raise DemoErro("\n".join([mensagem, *detalhe[-1:]]))


def gravar_conta_do_socio_no_docker(
    firm_id: str, client_id: str, sentido: str, conta: str
) -> None:
    """Run the existing partner-account command in the API container."""
    comando = [
        "docker", "compose", "exec", "-T", "api",
        "python", "-m", "lastro.registry.rule_accounts",
        "--escritorio-id", firm_id, "--cliente-id", client_id,
        "--socio", sentido, "--conta", conta,
    ]  # fmt: skip
    resultado = subprocess.run(
        comando, capture_output=True, text=True, timeout=120, check=False
    )
    if resultado.returncode != 0:
        raise DemoErro(
            MSG_FALHA.format(
                passo=f"gravar a conta do sócio ({sentido})",
                status=resultado.returncode,
            )
        )


class _Montagem:
    """Calls of one `setup` run: each step checks its status or stops everything."""

    def __init__(self, api: Api, senha: str) -> None:
        self.api = api
        self.senha = senha
        self._sessoes: dict[str, str] = {}
        self._ultimo_status_de_entrada = 0

    def chamar(
        self,
        passo: str,
        metodo: str,
        caminho: str,
        esperado: int,
        *,
        corpo: object | None = None,
        como: str | None = None,
        bruto: bytes | None = None,
        tipo_conteudo: str | None = None,
    ) -> object | None:
        cookie = self.sessao(como) if como else None
        extras = {}  # only a raw body adds keywords, so simpler `Api`s keep working
        if bruto is not None:
            extras = {"corpo": bruto, "tipo_conteudo": tipo_conteudo}
        status, _, resposta = self.api.request(
            metodo, API_PREFIX + caminho, json=corpo, cookie=cookie, **extras
        )
        if status != esperado:
            raise DemoErro(MSG_FALHA.format(passo=passo, status=status))
        return resposta

    def tentar_entrar(self, usuario: str) -> str | None:
        status, cabecalhos, _ = self.api.request(
            "POST",
            f"{API_PREFIX}/session",
            json={"username": usuario, "password": self.senha},
        )
        self._ultimo_status_de_entrada = status
        achado = (
            _COOKIE.search(cabecalhos.get("set-cookie", "")) if status == 200 else None
        )
        if achado is None:
            return None
        self._sessoes[usuario] = achado.group(1)
        return achado.group(1)

    def sessao(self, usuario: str) -> str:
        if usuario not in self._sessoes and self.tentar_entrar(usuario) is None:
            raise DemoErro(
                MSG_FALHA.format(
                    passo=f"entrar como {usuario}",
                    status=self._ultimo_status_de_entrada,
                )
            )
        return self._sessoes[usuario]


def _chefe(escritorio: Mapping) -> str:
    return next(p["handle"] for p in escritorio["usuarios"] if p["papel"] == "chefe")


def _ja_pronto(montagem: _Montagem, escritorio: Mapping) -> bool:
    """True when the manager of the first firm signs in and sees all of its clients."""
    chefe = _chefe(escritorio)
    if montagem.tentar_entrar(chefe) is None:
        return False
    clientes = montagem.chamar(
        f"conferir os clientes de {chefe}", "GET", "/clients", 200, como=chefe
    )
    vistos = {item["name"] for item in clientes or []}
    esperados = {cliente["nome"] for cliente in escritorio["clientes"]}
    if esperados <= vistos:
        return True
    raise DemoErro(MSG_PELA_METADE.format(chefe=chefe))


def _montar_escritorio(
    montagem: _Montagem,
    escritorio: Mapping,
    cnpjs: Mapping[str, str],
    criar_escritorio: CriarEscritorio,
) -> str:
    nome = escritorio["id"]
    chefe = _chefe(escritorio)
    criar_escritorio(nome, chefe, nome_de_exibicao(chefe), montagem.senha)

    contadores = [p["handle"] for p in escritorio["usuarios"] if p["papel"] != "chefe"]
    for handle in contadores:
        convite = montagem.chamar(
            f"cadastrar o contador {handle}",
            "POST",
            "/accountants",
            201,
            corpo={"name": nome_de_exibicao(handle), "username": handle},
            como=chefe,
        )
        montagem.chamar(
            f"aceitar o convite de {handle}",
            "POST",
            "/invitations/accept",
            200,
            corpo={
                "invitation_code": convite["invitation_code"],
                "username": handle,
                "password": montagem.senha,
            },
        )
    equipe = montagem.chamar(
        f"listar a equipe do {nome}", "GET", "/accountants", 200, como=chefe
    )
    membro = {pessoa["username"]: pessoa["id"] for pessoa in equipe}

    contas = socios = 0
    for cliente in escritorio["clientes"]:
        chave, responsavel = cliente["id"], cliente["responsavel"]
        criado = montagem.chamar(
            f"criar o cliente {chave}",
            "POST",
            "/clients",
            201,
            corpo={"name": cliente["nome"], "cnpj": cnpjs[chave]},
            como=chefe,
        )
        caminho = f"/clients/{criado['id']}"
        montagem.chamar(
            f"atribuir o cliente {chave}",
            "POST",
            f"{caminho}/assignment",
            201,
            corpo={"member_id": membro[responsavel]},
            como=chefe,
        )
        for conta in cliente["contas_bancarias"]:
            montagem.chamar(
                f"cadastrar a conta {conta['apelido']} do {chave}",
                "POST",
                f"{caminho}/bank-accounts",
                201,
                corpo={"bank": conta["banco"], "nickname": conta["apelido"]},
                como=responsavel,
            )
            contas += 1
        for socio in cliente["socios"]:
            montagem.chamar(
                f"cadastrar os sócios do {chave}",
                "POST",
                f"{caminho}/partners",
                201,
                corpo={"name": socio["nome"]},
                como=responsavel,
            )
            socios += 1
    return (
        f"{nome}: {chefe} e {len(contadores)} contador(es), "
        f"{len(escritorio['clientes'])} cliente(s), {contas} conta(s) e {socios} sócio(s)."
    )


def multipart(nome_do_arquivo: str, conteudo: bytes, campos: Mapping[str, str] | None = None) -> tuple[bytes, str]:
    """Body and Content-Type of a multipart form with one `file` part, built by hand."""
    fronteira = "lastro" + uuid.uuid4().hex
    partes: list[bytes] = []
    for nome, valor in (campos or {}).items():
        partes.append(
            f'--{fronteira}\r\nContent-Disposition: form-data; name="{nome}"\r\n\r\n'.encode()
            + valor.encode("utf-8")
            + b"\r\n"
        )
    partes.append(
        (
            f'--{fronteira}\r\nContent-Disposition: form-data; name="file"; '
            f'filename="{nome_do_arquivo}"\r\nContent-Type: application/octet-stream\r\n\r\n'
        ).encode()
        + conteudo
        + b"\r\n"
    )
    partes.append(f"--{fronteira}--\r\n".encode())
    return b"".join(partes), f"multipart/form-data; boundary={fronteira}"


def _ids_dos_clientes(montagem: _Montagem, chefe: str) -> dict[str, str]:
    lista = montagem.chamar(
        f"listar os clientes de {chefe}", "GET", "/clients", 200, como=chefe
    )
    return {item["name"]: item["id"] for item in lista or []}


def _completar(
    montagem: _Montagem,
    cadastro: Mapping,
    gravar_conta_da_regra: GravarContaDaRegra | None,
    pasta_fixtures: Path,
    forcar_contas: bool,
) -> list[str]:
    """Load the chart of every client that has none and write the rule accounts of EMP-1.

    No route reads the rule accounts yet (CAD-09), so "ready" is judged by the charts alone.
    That is why the rule accounts are written while at least one chart is still missing: the
    EMP-1 chart goes first and the accounts right after it (or before any chart, when the EMP-1
    one is already there). If writing them fails, a chart is still missing, so the next run is
    not "ready" and writes them again (the command is idempotent).

    Returns the lines of what changed; empty when the charts were all there and
    `forcar_contas` is false (nothing was written).
    """
    faltando: list[tuple[str, str, Mapping, str]] = []  # (chefe, client_id, cliente, caminho)
    for escritorio in cadastro["escritorios"]:
        chefe = _chefe(escritorio)
        ids = _ids_dos_clientes(montagem, chefe)
        for cliente in escritorio["clientes"]:
            client_id = ids[cliente["nome"]]
            caminho = f"/clients/{client_id}/chart-of-accounts"
            plano = montagem.chamar(
                f"conferir o plano de contas do {cliente['id']}",
                "GET",
                caminho,
                200,
                como=cliente["responsavel"],
            )
            if not plano:
                faltando.append((chefe, client_id, cliente, caminho))
    faltando.sort(key=lambda item: item[2]["id"] != CLIENTE_DA_DEMO)  # EMP-1 first

    linhas: list[str] = []
    escrever = gravar_conta_da_regra is not None and (bool(faltando) or forcar_contas)

    def gravar_contas() -> None:
        assert gravar_conta_da_regra is not None
        for escritorio in cadastro["escritorios"]:
            cliente = next(
                (c for c in escritorio["clientes"] if c["id"] == CLIENTE_DA_DEMO), None
            )
            if cliente is None:
                continue
            chefe = _chefe(escritorio)
            firm_id = montagem.chamar(
                f"ler o escritório de {chefe}", "GET", "/session", 200, como=chefe
            )["firm_id"]
            client_id = _ids_dos_clientes(montagem, chefe)[cliente["nome"]]
            for tipo_da_regra, conta in CONTAS_DAS_REGRAS:
                gravar_conta_da_regra(firm_id, client_id, tipo_da_regra, conta)
            linhas.append(f"Contas das regras do {CLIENTE_DA_DEMO} gravadas.")

    if escrever and not any(c["id"] == CLIENTE_DA_DEMO for _, _, c, _ in faltando):
        gravar_contas()
    for _, _, cliente, caminho in faltando:
        arquivo = pasta_fixtures / cliente["plano_txt"]
        corpo, tipo = multipart(arquivo.name, arquivo.read_bytes())
        montagem.chamar(
            f"carregar o plano de contas do {cliente['id']}",
            "POST",
            caminho,
            201,
            como=cliente["responsavel"],
            bruto=corpo,
            tipo_conteudo=tipo,
        )
        if escrever and cliente["id"] == CLIENTE_DA_DEMO:
            gravar_contas()
    if faltando:
        linhas.insert(0, f"Plano de contas carregado em {len(faltando)} cliente(s).")
    return linhas


def _ensinar_historico(
    montagem: _Montagem,
    client_id: str,
    responsavel: str,
    conta_bancaria_id: str,
    pasta_fixtures: Path,
) -> bool:
    """Review one October line once, so November has real history and similar layers."""
    raiz = f"/clients/{client_id}"
    extratos = montagem.chamar(
        "conferir o extrato anterior", "GET",
        f"{raiz}/statements?period={COMPETENCIA_DA_DEMO}", 200,
        como=responsavel,
    )
    if not extratos:
        link = montagem.chamar(
            "gerar o link do mês anterior", "POST", f"{raiz}/links", 201,
            corpo={"period": COMPETENCIA_DA_DEMO}, como=responsavel,
        )
        arquivo = pasta_fixtures / "ofx" / f"{CLIENTE_DA_DEMO}-01.ofx"
        corpo, tipo = multipart(
            arquivo.name, arquivo.read_bytes(), {"bank_account_id": conta_bancaria_id}
        )
        montagem.chamar(
            "enviar o extrato anterior", "POST",
            f"/publico/{link['code']}/statements", 201,
            bruto=corpo, tipo_conteudo=tipo,
        )

    limite = time.monotonic() + ESPERA_DA_CLASSIFICACAO
    while True:
        quadro = montagem.chamar(
            "conferir a revisão do mês anterior", "GET",
            f"{raiz}/review?period={COMPETENCIA_DA_DEMO}", 200,
            como=responsavel,
        )
        extratos = quadro.get("statements", [])
        if extratos and all(item["classification"] == "concluida" for item in extratos):
            break
        if time.monotonic() >= limite:
            raise DemoErro(
                _tres_linhas(
                    f"a classificação do extrato sintético de {COMPETENCIA_DA_DEMO} não terminou",
                    f"o quadro da revisão não mostrou a classificação concluída em "
                    f"{ESPERA_DA_CLASSIFICACAO:.0f} segundos",
                    "confira se a API está no ar e rode hx demo setup de novo",
                )
            )
        time.sleep(1)

    candidatos = [
        item for item in _itens(quadro) if item["description"] == "CONTA ENERGIA"
    ]
    if not candidatos:
        raise DemoErro(
            _tres_linhas(
                f"o extrato de {COMPETENCIA_DA_DEMO} do {CLIENTE_DA_DEMO} não tem a linha "
                "CONTA ENERGIA",
                "o histórico sintético é ensinado nessa linha, e o extrato no ambiente não é "
                "o sintético esperado",
                "rode hx fixtures build, zere o banco (docker compose down -v e docker "
                "compose up -d --wait) e rode hx demo setup de novo",
            )
        )
    escolhido = candidatos[0]
    if escolhido["state"] != "a_revisar":
        return False
    montagem.chamar(
        "ensinar o histórico sintético", "POST",
        f"{raiz}/transactions/{escolhido['transaction_id']}/review", 200,
        corpo={"action": "trocar", "account_code": "4103"},
        como=responsavel,
    )
    return True


def _completar_final(
    montagem: _Montagem,
    cadastro: Mapping,
    gravar_conta_da_regra: GravarContaDaRegra | None,
    gravar_conta_do_socio: GravarContaDoSocio | None,
    pasta_fixtures: Path,
) -> list[str]:
    """Complete the final demo with account 033, rule and partner accounts, and history."""
    if gravar_conta_da_regra is None or gravar_conta_do_socio is None:
        raise DemoErro(
            _tres_linhas(
                "faltam os comandos que gravam as contas das regras e dos sócios",
                "o modo final do setup precisa de gravar_conta_da_regra e "
                "gravar_conta_do_socio, e quem chamou não passou os dois",
                "rode hx demo setup, que passa os dois comandos",
            ),
            SAIDA_USO,
        )
    encontrado = next(
        (
            (e, c)
            for e in cadastro["escritorios"]
            for c in e["clientes"]
            if c["id"] == CLIENTE_DA_DEMO
        ),
        None,
    )
    if encontrado is None:
        raise DemoErro(
            _tres_linhas(
                f"o cliente {CLIENTE_DA_DEMO} não está no cadastro sintético",
                "o modo final do setup completa esse cliente e ele não veio em cadastro.json",
                "rode hx fixtures build e depois hx demo setup",
            ),
            SAIDA_USO,
        )
    escritorio, cliente = encontrado
    chefe, responsavel = _chefe(escritorio), cliente["responsavel"]
    firm_id = montagem.chamar(
        "ler o escritório da demo", "GET", "/session", 200, como=chefe
    )["firm_id"]
    client_id = _ids_dos_clientes(montagem, chefe)[cliente["nome"]]
    raiz = f"/clients/{client_id}"
    contas = montagem.chamar(
        "conferir as contas bancárias", "GET", f"{raiz}/bank-accounts", 200,
        como=responsavel,
    )
    linhas: list[str] = []
    if not any(item["bank"] == "033" for item in contas):
        montagem.chamar(
            "cadastrar a conta Santander da demo", "POST", f"{raiz}/bank-accounts",
            201, corpo={"bank": "033", "nickname": "Conta sintética 033"},
            como=responsavel,
        )
        linhas.append("Conta Santander sintética cadastrada no EMP-1.")
        contas = montagem.chamar(
            "conferir as contas bancárias", "GET", f"{raiz}/bank-accounts", 200,
            como=responsavel,
        )
    transitoria = montagem.chamar(
        "conferir a transitória", "GET", f"{raiz}/transitory-account", 200,
        como=responsavel,
    )["account"]
    prontidao = montagem.chamar(
        "conferir as contas contábeis", "GET",
        f"{raiz}/exports/readiness?period={COMPETENCIA_FINAL}", 200,
        como=responsavel,
    )
    contas_contabeis = {
        item["bank_account_id"]: item["account_code"]
        for item in prontidao["bank_accounts"]
    }
    pendentes = [
        item for item in contas if contas_contabeis.get(item["id"]) != "1102"
    ]
    if transitoria is None or pendentes:
        for tipo, conta in CONTAS_FINAIS:
            gravar_conta_da_regra(firm_id, client_id, tipo, conta)
        for sentido, conta in CONTAS_DOS_SOCIOS:
            gravar_conta_do_socio(firm_id, client_id, sentido, conta)
        linhas.append("Regras e contas dos sócios configuradas no EMP-1.")
        if transitoria is None:
            montagem.chamar(
                "indicar a transitória", "PUT", f"{raiz}/transitory-account", 200,
                corpo={"classification": "9999"}, como=responsavel,
            )
        for item in pendentes:
            montagem.chamar(
                "indicar a conta contábil do banco", "PUT",
                f"{raiz}/bank-accounts/{item['id']}/ledger-account", 200,
                corpo={"account_code": "1102"}, como=responsavel,
            )
        linhas.append("Transitória e contas contábeis dos bancos conferidas.")
    primeira = next((item for item in contas if item["bank"] == "001"), None)
    if primeira is None:
        raise DemoErro(
            _tres_linhas(
                f"o {CLIENTE_DA_DEMO} não tem a conta do banco 001",
                "o histórico de outubro é enviado por essa conta e ela não foi cadastrada",
                "zere o banco (docker compose down -v e docker compose up -d --wait) e rode "
                "hx demo setup de novo",
            )
        )
    if _ensinar_historico(
        montagem, client_id, responsavel, primeira["id"], pasta_fixtures
    ):
        linhas.append("Histórico sintético do mês anterior preparado.")
    return linhas


def setup(
    api: Api,
    cadastro: Mapping,
    cnpjs: Mapping[str, str],
    senha: str,
    criar_escritorio: CriarEscritorio,
    *,
    gravar_conta_da_regra: GravarContaDaRegra | None = None,
    pasta_fixtures: Path | None = None,
    gravar_conta_do_socio: GravarContaDoSocio | None = None,
    modo_final: bool = False,
) -> list[str]:
    """Build the registry of `cadastro.json` through the API, or say it is already there.

    Order per firm: firm and manager (ADM-01 command) → accountants (register, invitation,
    accept) → clients → assignments → bank accounts and partners, as the responsible (the
    partner route accepts only them). With `pasta_fixtures`, each client then gets its chart
    of accounts (only if it has none) and the EMP-1 its rule accounts (`gravar_conta_da_regra`).
    The first unexpected status stops everything.

    Raises:
        DemoErro: a step answered with an unexpected status, or the environment is half built.
        ApiIndisponivel: the API did not answer.
    """
    montagem = _Montagem(api, senha)
    escritorios = cadastro["escritorios"]
    pronto = _ja_pronto(montagem, escritorios[0])
    linhas: list[str] = []
    if not pronto:
        linhas = [
            _montar_escritorio(montagem, e, cnpjs, criar_escritorio)
            for e in escritorios
        ]
    if pasta_fixtures is not None:
        linhas += _completar(
            montagem, cadastro, gravar_conta_da_regra, pasta_fixtures, not pronto
        )
        if modo_final:
            linhas += _completar_final(
                montagem, cadastro, gravar_conta_da_regra,
                gravar_conta_do_socio, pasta_fixtures,
            )
    elif modo_final:
        raise DemoErro(
            _tres_linhas(
                "faltou a pasta das fixtures sintéticas",
                f"o modo final do setup envia o extrato sintético de {COMPETENCIA_DA_DEMO} "
                "que fica em fixtures/ofx/",
                "rode hx fixtures build e depois hx demo setup",
            ),
            SAIDA_USO,
        )
    if not linhas:
        return [MSG_PRONTO]
    linhas.append("Pronto. Cada pessoa entra com o próprio usuário e a senha da demo.")
    return linhas


def comando_setup(
    ambiente: Mapping[str, str],
    api: Api,
    cadastro: Mapping,
    cnpjs: Mapping[str, str],
    criar_escritorio: CriarEscritorio,
    saida: TextIO | None = None,
    erro: TextIO | None = None,
    *,
    gravar_conta_da_regra: GravarContaDaRegra | None = None,
    pasta_fixtures: Path | None = None,
    gravar_conta_do_socio: GravarContaDoSocio | None = None,
    modo_final: bool = False,
) -> int:
    """`hx demo setup`: password from the environment, lines to `saida`, error to `erro`."""
    saida = saida or sys.stdout
    erro = erro or sys.stderr
    senha = ambiente.get(VARIAVEL_DE_ACESSO, "")
    if not senha:
        print(MSG_SEM_SENHA, file=erro)
        return SAIDA_USO
    try:
        linhas = setup(
            api,
            cadastro,
            cnpjs,
            senha,
            criar_escritorio,
            gravar_conta_da_regra=gravar_conta_da_regra,
            pasta_fixtures=pasta_fixtures,
            gravar_conta_do_socio=gravar_conta_do_socio,
            modo_final=modo_final,
        )
    except DemoErro as falha:
        print(falha.mensagem, file=erro)
        return falha.codigo
    for linha in linhas:
        print(linha, file=saida)
    return 0


# ---------------------------------------------------------------------------
# Smoke of the demo flow (`hx demo smoke`)
# ---------------------------------------------------------------------------


class _Parou(Exception):
    """A smoke step failed: `texto` is what comes after "FALHOU no passo N: "."""

    def __init__(self, texto: str) -> None:
        super().__init__(texto)
        self.texto = texto


def _estado(status: int, esperado: tuple[int, ...], nome: str) -> None:
    if status not in esperado:
        raise _Parou(f"{nome} (erro {status})")


def smoke(
    api: Api,
    cadastro: Mapping,
    cnpjs: Mapping[str, str],
    senha: str,
    criar_escritorio: CriarEscritorio,
    *,
    gravar_conta_da_regra: GravarContaDaRegra | None = None,
    pasta_fixtures: Path,
    espera: float = ESPERA_DA_CLASSIFICACAO,
) -> tuple[list[str], int]:
    """Walk the demo flow and say where it stopped: `(lines, exit_code)`.

    Steps: 1 API up · 2 environment ready · 3 link · 4 PDF refused · 5 statement received ·
    6 classification done · 7 review board (OK or PULADO). Stops at the first FALHOU. The
    lines never carry the link code, the password, a CNPJ or a description.
    """
    linhas: list[str] = []
    passo = 0
    nome_do_passo = ""
    montagem = _Montagem(api, senha)
    try:
        passo, nome_do_passo = 1, "API no ar"
        try:
            status, _, _ = api.request("GET", f"{API_PREFIX}/health")
        except ApiIndisponivel as falha:
            raise _Parou("API no ar (a API não respondeu)") from falha
        _estado(status, (200,), nome_do_passo)
        linhas.append("1. API no ar: OK")

        passo, nome_do_passo = 2, "ambiente pronto"
        try:
            setup(
                api,
                cadastro,
                cnpjs,
                senha,
                criar_escritorio,
                gravar_conta_da_regra=gravar_conta_da_regra,
                pasta_fixtures=pasta_fixtures,
            )
        except DemoErro as falha:
            raise _Parou(f"{nome_do_passo} ({falha.mensagem})") from falha
        linhas.append("2. Ambiente pronto: OK")

        responsavel, nome_do_cliente = next(
            (c["responsavel"], c["nome"])
            for e in cadastro["escritorios"]
            for c in e["clientes"]
            if c["id"] == CLIENTE_DA_DEMO
        )
        chefe = next(_chefe(e) for e in cadastro["escritorios"] if any(
            c["id"] == CLIENTE_DA_DEMO for c in e["clientes"]
        ))
        client_id = _ids_dos_clientes(montagem, chefe)[nome_do_cliente]
        cookie = montagem.sessao(responsavel)
        caminho_cliente = f"{API_PREFIX}/clients/{client_id}"

        passo, nome_do_passo = 3, "geração do link"
        status, _, corpo = api.request(
            "POST",
            f"{caminho_cliente}/links",
            json={"period": COMPETENCIA_DA_DEMO},
            cookie=cookie,
        )
        _estado(status, (201,), nome_do_passo)
        codigo = corpo["code"]
        linhas.append("3. Link gerado: OK")

        contas = montagem.chamar(
            "listar as contas bancárias", "GET", f"/clients/{client_id}/bank-accounts",
            200, como=responsavel,
        )
        conta_id = contas[0]["id"]
        publico = f"{API_PREFIX}/publico/{codigo}/statements"

        passo, nome_do_passo = 4, "envio do PDF"
        pdf = (pasta_fixtures / "demo" / f"{CLIENTE_DA_DEMO}-01.pdf").read_bytes()
        corpo_pdf, tipo = multipart(
            f"{CLIENTE_DA_DEMO}-01.pdf", pdf, {"bank_account_id": conta_id}
        )
        status, _, resposta = api.request(
            "POST", publico, corpo=corpo_pdf, tipo_conteudo=tipo
        )
        _estado(status, (422,), nome_do_passo)
        detalhe = resposta.get("detail") if isinstance(resposta, dict) else None
        if detalhe != MSG_PDF_RECUSADO:
            raise _Parou("recusa do PDF (a mensagem não é a esperada)")
        linhas.append("4. PDF recusado com a mensagem certa: OK")

        passo, nome_do_passo = 5, "envio do extrato"
        ofx = (pasta_fixtures / "ofx" / f"{CLIENTE_DA_DEMO}-01.ofx").read_bytes()
        corpo_ofx, tipo = multipart(
            f"{CLIENTE_DA_DEMO}-01.ofx", ofx, {"bank_account_id": conta_id}
        )
        status, _, resposta = api.request(
            "POST", publico, corpo=corpo_ofx, tipo_conteudo=tipo
        )
        _estado(status, (201, 409), nome_do_passo)
        if status == 201:
            total = resposta["transaction_count"]
            linhas.append(f"5. Extrato recebido: {total} movimentações: OK")
        else:
            linhas.append("5. Extrato recebido: OK (já recebido antes)")

        passo, nome_do_passo = 6, "classificação"
        limite = time.monotonic() + espera
        while True:
            status, _, lista = api.request(
                "GET",
                f"{caminho_cliente}/statements?period={COMPETENCIA_DA_DEMO}",
                cookie=cookie,
            )
            _estado(status, (200,), nome_do_passo)
            situacao = lista[0]["classification"] if lista else "aguardando"
            if situacao == "concluida":
                break
            if situacao == "falhou":
                raise _Parou("classificação (o servidor marcou falha)")
            if time.monotonic() >= limite:
                raise _Parou(f"classificação (não concluiu em {espera:.0f} s)")
            time.sleep(1)
        linhas.append("6. Classificação concluída: OK")

        passo, nome_do_passo = 7, "quadro da revisão"
        status, _, _ = api.request(
            "GET",
            f"{caminho_cliente}/review?period={COMPETENCIA_DA_DEMO}",
            cookie=cookie,
        )
        if status in (404, 405):
            linhas.append("7. Quadro da revisão: PULADO (a revisão ainda não está na API)")
        else:
            _estado(status, (200,), nome_do_passo)
            linhas.append("7. Quadro da revisão: OK")
    except _Parou as falha:
        linhas.append(f"FALHOU no passo {passo}: {falha.texto}")
        return linhas, SAIDA_FALHA
    except DemoErro as falha:
        linhas.append(f"FALHOU no passo {passo}: {nome_do_passo} ({falha.mensagem})")
        return linhas, SAIDA_FALHA
    except ApiIndisponivel:
        linhas.append(f"FALHOU no passo {passo}: {nome_do_passo} (a API não respondeu)")
        return linhas, SAIDA_FALHA
    linhas.append("Tudo certo: o fluxo da demo passou.")
    return linhas, 0


# ---------------------------------------------------------------------------
# Refusal PDF (`hx demo pdf`)
# ---------------------------------------------------------------------------

_PDF_LINHAS = (
    (18, "Extrato sintético - demonstração"),
    (12, "Arquivo de teste do Lastro, sem dados reais."),
    (12, "O Lastro lê o extrato em OFX: este PDF existe para mostrar a recusa."),
)


def pdf_de_demonstracao() -> bytes:
    """A one-page PDF 1.4 written by hand: no library, no date, no random ID (c5).

    The pieces come from `tools/pdf_sintetico.py` (NUC-05); the bytes are the same as before.
    """
    itens = []
    altura = 770
    for tamanho, texto in _PDF_LINHAS:
        itens.append((72, altura, tamanho, texto))
        altura -= 2 * tamanho
    objetos = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        (
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
            b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>"
        ),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
        pdf_sintetico.fluxo(pdf_sintetico.conteudo_de_texto(itens)),
    ]
    return pdf_sintetico.montar_pdf(objetos)


def escrever_pdf(destino: Path) -> None:
    """Write the demo PDF; the same bytes every time."""
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(pdf_de_demonstracao())


# ---------------------------------------------------------------------------
# What the AI receives (`hx demo preview`)
# ---------------------------------------------------------------------------


def linhas_da_previa(descricoes: Sequence[str], anonimizar: Anonimizar) -> list[str]:
    """`" 1 | PIX RECEBIDO PESSOA_001"`, one line per description, in the input order."""
    anonimizadas = anonimizar(list(descricoes))
    if len(anonimizadas) != len(descricoes):
        raise DemoErro("A anonimização devolveu um número diferente de descrições.")
    return [
        f"{numero:>2} | {texto}" for numero, texto in enumerate(anonimizadas, start=1)
    ]


# ---------------------------------------------------------------------------
# Score of the review board (`hx demo score`)
# ---------------------------------------------------------------------------


def _codigo(conta: object) -> str | None:
    """Ledger code compared without dots: `2.1.02` and `2102` are the same account."""
    return None if conta in (None, "") else str(conta).replace(".", "")


def _origem(valor: object) -> str:
    texto = unicodedata.normalize("NFKD", str(valor or "")).lower()
    return "".join(c for c in texto if not unicodedata.combining(c))


def _chave(data: object, valor: object, descricao: object) -> tuple[str, int, str]:
    return str(data)[:10], int(valor), " ".join(str(descricao).split())


def _itens(quadro: Mapping) -> Iterable[Mapping]:
    for grupo in quadro.get("groups", {}).values():
        yield from grupo.get("items", [])


def ler_quadro(
    api: Api, responsavel: str, senha: str, cliente: str, competencia: str
) -> Mapping:
    """The review board of one client and period, read as its responsible (REV-01 route).

    Raises:
        DemoErro: sign-in or a call failed, or the client does not show up for the person.
        ApiIndisponivel: the API did not answer.
    """
    montagem = _Montagem(api, senha)
    clientes = montagem.chamar(
        f"listar os clientes de {responsavel}", "GET", "/clients", 200, como=responsavel
    )
    ids = [item["id"] for item in clientes or [] if item["name"] == cliente]
    if not ids:
        raise DemoErro(
            f"O cliente {cliente} não aparece para {responsavel}. Rode hx demo setup antes."
        )
    return montagem.chamar(
        f"ler o quadro da revisão de {competencia}",
        "GET",
        f"/clients/{ids[0]}/review?period={competencia}",
        200,
        como=responsavel,
    )


def placar(quadro: Mapping, gabarito: Mapping) -> str:
    """Hits per source of the review board against the answer key (c7).

    Each board item is matched with an answer-key line by (date, amount, description);
    repeated lines are matched one to one. A hit is the account of the key, without dots.
    "Transitória sem chute": key lines that belong in the transitory account and stayed
    without an account. "Total": hits of every source plus those, over every key line.
    """
    linhas = gabarito["movimentacoes"]
    livres: dict[tuple[str, int, str], deque[Mapping]] = defaultdict(deque)
    for linha in linhas:
        livres[
            _chave(linha["data"], linha["valor_centavos"], linha["descricao"])
        ].append(linha)

    acertos: dict[str, int] = defaultdict(int)
    totais: dict[str, int] = defaultdict(int)
    transitoria_sem_chute = 0
    for item in _itens(quadro):
        chave = _chave(item["posted_on"], item["amount_cents"], item["description"])
        if not livres[chave]:
            continue
        linha = livres[chave].popleft()
        certa = _codigo(linha["conta_correta"])
        sugerida = _codigo(item.get("account_code"))
        if certa == _codigo(TRANSITORIA) and sugerida is None:
            transitoria_sem_chute += 1
        origem = _origem(item.get("source"))
        if origem in dict(_ORIGENS):
            totais[origem] += 1
            acertos[origem] += int(sugerida == certa)

    total_transitoria = sum(
        1 for linha in linhas if linha["conta_correta"] == TRANSITORIA
    )
    # Parecidas and Cliente show up only when the answer key expects them or the board
    # used them: the HAR-06 October key predates these layers and keeps its display.
    esperadas = {linha.get("origem_esperada") for linha in linhas}
    origens = tuple(
        (chave, rotulo)
        for chave, rotulo in _ORIGENS
        if chave not in ("parecidas", "cliente") or chave in esperadas or totais[chave]
    )
    partes = [
        f"{rotulo} {acertos[chave]}/{totais[chave]}" for chave, rotulo in origens
    ]
    partes.append(f"Transitória sem chute {transitoria_sem_chute}/{total_transitoria}")
    certas = sum(acertos.values()) + transitoria_sem_chute
    partes.append(f"Total {certas}/{len(linhas)}")
    return " · ".join(partes)


# ---------------------------------------------------------------------------
# Inside the container: `python tools/demo.py previa ...`
# ---------------------------------------------------------------------------


def _socios(cadastro: Mapping, cliente: str) -> list[str]:
    for escritorio in cadastro["escritorios"]:
        for item in escritorio["clientes"]:
            if item["id"] == cliente:
                return [socio["nome"] for socio in item["socios"]]
    raise DemoErro(f"O cliente {cliente} não está no cadastro.", SAIDA_USO)


def main(argv: Sequence[str] | None = None) -> int:
    """Entry point used by `hx demo preview` inside the `dev` container."""
    parser = argparse.ArgumentParser(prog="demo")
    sub = parser.add_subparsers(dest="comando", required=True)
    previa = sub.add_parser("previa", help="mostra as descrições como a IA as recebe")
    previa.add_argument("--cadastro", type=Path, required=True)
    previa.add_argument("--gabarito", type=Path, required=True)
    previa.add_argument("--cliente", required=True)
    args = parser.parse_args(argv)

    from lastro.ai.service import anonymize  # only the container has the package

    try:
        cadastro = json.loads(args.cadastro.read_text(encoding="utf-8"))
        gabarito = json.loads(args.gabarito.read_text(encoding="utf-8"))
        socios = _socios(cadastro, args.cliente)
        descricoes = [linha["descricao"] for linha in gabarito["movimentacoes"]]
        for linha in linhas_da_previa(
            descricoes, lambda lote: anonymize(lote, partners=socios)
        ):
            print(linha)
    except DemoErro as falha:
        print(falha.mensagem, file=sys.stderr)
        return falha.codigo
    return 0


if __name__ == "__main__":
    for _fluxo in (sys.stdout, sys.stderr):
        _fluxo.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
