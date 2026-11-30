"""Chamadas HTTP aos outros serviços (com timeout e erro 503 se estiverem fora do ar)."""
import os
from types import SimpleNamespace

import httpx
from fastapi import HTTPException

from app.erros import NaoEncontrado, RegraDeNegocio

USUARIOS_URL = os.getenv("USUARIOS_URL", "http://usuarios:8000")
INVENTARIO_URL = os.getenv("INVENTARIO_URL", "http://inventario:8000")
TIMEOUT = float(os.getenv("TIMEOUT_SEGUNDOS", "3"))


def _buscar(url: str, token: str, nome_servico: str) -> httpx.Response:
    try:
        return httpx.get(url, headers={"Authorization": f"Bearer {token}"}, timeout=TIMEOUT)
    except httpx.RequestError:
        raise HTTPException(status_code=503, detail=f"Serviço de {nome_servico} indisponível. Tente novamente em instantes.")


def obter_ativo(ativo_id: int, token: str) -> dict:
    resp = _buscar(f"{INVENTARIO_URL}/ativos/{ativo_id}", token, "inventário")
    if resp.status_code == 404:
        raise NaoEncontrado(f"Ativo {ativo_id} não encontrado.")
    if resp.status_code != 200:
        raise HTTPException(status_code=503, detail="Serviço de inventário respondeu com erro.")
    return resp.json()


def obter_tecnico(usuario_id: int, token: str) -> SimpleNamespace:
    resp = _buscar(f"{USUARIOS_URL}/usuarios/{usuario_id}", token, "usuários")
    if resp.status_code == 404:
        raise NaoEncontrado(f"Usuário {usuario_id} não encontrado.")
    if resp.status_code != 200:
        raise HTTPException(status_code=503, detail="Serviço de usuários respondeu com erro.")
    dados = resp.json()
    if dados["perfil"] != "tecnico":
        raise RegraDeNegocio(f"Usuário {usuario_id} não é técnico.")
    return SimpleNamespace(**dados)