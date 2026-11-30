"""Notificações. Por enquanto só registra em log; no bônus vira evento (Redis)."""
import logging

log = logging.getLogger("uvicorn.error")


def notificar(db, tipo: str, destinatario_id: int, mensagem: str) -> None:
    log.info("EVENTO %s -> usuário %s: %s", tipo, destinatario_id, mensagem)