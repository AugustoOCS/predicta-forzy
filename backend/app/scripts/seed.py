"""Seed inicial do catalogo: planta, area, motor MTR-001 e usuarios.

Idempotente - pode ser executado multiplas vezes com seguranca:

    python -m app.scripts.seed
"""

from __future__ import annotations

import argparse
import asyncio
import logging
import os

from sqlalchemy import select

from app.core.logging import configure_logging
from app.core.security import hash_password
from app.infra.db.base import catalog_session_factory
from app.modules.assets.models import Area, Asset, Plant
from app.modules.auth.models import User

logger = logging.getLogger("forzy.seed")

# Contas provisionadas somente com senhas locais, nunca com defaults publicados.
_SEED_USERS: tuple[tuple[str, str, str], ...] = (
    ("admin", "admin", "Administrador do Sistema"),
    ("gestor", "engineer", "Gestor de Planta"),
    ("operador", "operator", "Tecnico de Operacao"),
    ("auditor", "auditor", "Auditor de Seguranca"),
    ("viewer", "viewer", "Visualizador"),
)


async def seed(*, rotate_passwords: bool = False) -> None:
    """Cria a planta, a area e o motor MTR-001 se ainda nao existirem."""
    async with catalog_session_factory() as session:
        plant = (
            await session.execute(select(Plant).where(Plant.code == "PLANT-SP"))
        ).scalar_one_or_none()
        if plant is None:
            plant = Plant(
                name="Planta Sao Paulo",
                code="PLANT-SP",
                location="Sao Paulo - SP, Brasil",
            )
            session.add(plant)
            await session.flush()
            logger.info("Planta criada: %s", plant.code)

        area = (
            await session.execute(select(Area).where(Area.code == "AREA-BOMBAS"))
        ).scalar_one_or_none()
        if area is None:
            area = Area(plant_id=plant.id, name="Sala de Bombas", code="AREA-BOMBAS")
            session.add(area)
            await session.flush()
            logger.info("Area criada: %s", area.code)

        asset = (
            await session.execute(select(Asset).where(Asset.tag == "MTR-001"))
        ).scalar_one_or_none()
        if asset is None:
            asset = Asset(
                tag="MTR-001",
                asset_type="motor",
                name="Motor da bomba de teste",
                manufacturer="WEG",
                model="W22 IR3 Premium",
                serial_number="WEG-2024-0001",
                power_kw=7.5,
                voltage_v=220.0,
                nominal_current_a=25.4,
                nominal_rpm=1755,
                connection_type="triangulo",
                insulation_class="F",
                ip_rating="IP55",
                weight_kg=62.0,
                plant_id=plant.id,
                area_id=area.id,
                position_x=0.5,
                position_y=0.42,
                status="ok",
                datasheet_url="/docs/sensor_vibracao_pepperl_fuchs.pdf",
            )
            session.add(asset)
            logger.info("Ativo criado: %s", asset.tag)

        # Pontos de medicao da BANCADA DE BOMBA DE TESTE da Forzy.
        #
        # CORRECAO DE MODELAGEM: MTR-F01 e MTR-F02 NAO sao dois motores. Sao os
        # DOIS MANCAIS do MESMO conjunto motor-bomba - as unicas duas pecas
        # identicas do CAD (⌀89,6 x 19,2 mm), simetricas em torno do eixo
        # central. Um equipamento, dois pontos de medicao IO-Link (Porta 1 ->
        # mancal lado bomba, Porta 2 -> mancal lado motor).
        # Limiares por percentil do contrato de metricas (governanca, Tabela 9).
        BENCH_MODEL = "Bancada bomba de teste R11.06-2130-B01A"
        BENCH_TAG = "MTR-F00"  # o conjunto; F01/F02 sao seus pontos de medicao

        # O EQUIPAMENTO em si. Nao tem telemetria propria: quem mede sao os
        # mancais. Fica sem position_x/y para nao virar uma terceira maquina na
        # planta (a planta ja agrupa os dois mancais numa bancada so).
        bench = (
            await session.execute(select(Asset).where(Asset.tag == BENCH_TAG))
        ).scalar_one_or_none()
        if bench is None:
            session.add(
                Asset(
                    tag=BENCH_TAG,
                    asset_type="motor",
                    name="Motor-bomba Forzy — bancada de teste",
                    manufacturer="Forzy",
                    model=BENCH_MODEL,
                    voltage_v=220.0,
                    plant_id=plant.id,
                    area_id=area.id,
                    status="unknown",
                    data_origin="importacao",
                )
            )
            logger.info("Ativo criado: %s (conjunto)", BENCH_TAG)
        else:
            bench.name = "Motor-bomba Forzy — bancada de teste"
            bench.model = BENCH_MODEL

        for tag, point_name, pos_x, thresholds in (
            (
                "MTR-F01",
                "Bancada de teste — mancal lado bomba",
                0.32,
                {
                    "vib_warning": 6.38,
                    "vib_critical": 6.92,
                    "temp_warning": 34.0,
                    "temp_critical": 41.0,
                },
            ),
            (
                "MTR-F02",
                "Bancada de teste — mancal lado motor",
                0.68,
                {
                    "vib_warning": 6.43,
                    "vib_critical": 7.33,
                    "temp_warning": 39.0,
                    "temp_critical": 46.0,
                },
            ),
        ):
            existing = (
                await session.execute(select(Asset).where(Asset.tag == tag))
            ).scalar_one_or_none()
            if existing is None:
                session.add(
                    Asset(
                        tag=tag,
                        asset_type="mancal",
                        parent_tag=BENCH_TAG,
                        name=point_name,
                        manufacturer="Forzy",
                        model=BENCH_MODEL,
                        voltage_v=220.0,
                        plant_id=plant.id,
                        area_id=area.id,
                        position_x=pos_x,
                        position_y=0.68,
                        status="unknown",
                        data_origin="importacao",
                        **thresholds,
                    )
                )
                logger.info("Ativo criado: %s", tag)
            else:
                # Idempotente: corrige a nomenclatura antiga ("Motor fisico ...
                # sensor S1/S2"), que reforcava o erro de "dois motores".
                existing.name = point_name
                existing.model = BENCH_MODEL
                existing.asset_type = "mancal"
                existing.parent_tag = BENCH_TAG
                logger.info("Ativo atualizado (ponto de medicao de %s): %s", BENCH_TAG, tag)

        for username, role, full_name in _SEED_USERS:
            user = (
                await session.execute(select(User).where(User.username == username))
            ).scalar_one_or_none()
            password = os.environ.get(f"SEED_{username.upper()}_PASSWORD", "")
            if not password:
                if username == "admin" and user is None:
                    raise ValueError("Defina SEED_ADMIN_PASSWORD antes do primeiro seed")
                continue
            if len(password) < 16:
                raise ValueError(f"SEED_{username.upper()}_PASSWORD exige ao menos 16 caracteres")
            if user is not None and rotate_passwords:
                user.password_hash = hash_password(password)
                logger.info("Senha atualizada: %s", username)
            if user is None:
                session.add(
                    User(
                        username=username,
                        password_hash=hash_password(password),
                        role=role,
                        full_name=full_name,
                    )
                )
                logger.info("Usuario criado: %s (papel: %s)", username, role)

        await session.commit()
    logger.info("Seed concluido com sucesso.")


def main() -> None:
    configure_logging()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rotate-passwords", action="store_true",
                        help="Atualiza senhas das contas existentes a partir de SEED_*_PASSWORD")
    args = parser.parse_args()
    asyncio.run(seed(rotate_passwords=args.rotate_passwords))


if __name__ == "__main__":
    main()
