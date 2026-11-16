"""Target Server IPDS Agent Service.

Manages agent registration, authentication key verification, heartbeat tracking,
and agent system health telemetry.
"""

import asyncio
from datetime import datetime, timezone, timedelta
from typing import Optional, List, Tuple, Dict, Any
from sqlalchemy import select, func, update
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.exceptions import EntityNotFoundError, AuthenticationError
from app.core.logging import logger
from app.core.security import generate_agent_credentials, hash_agent_key
from app.models.agent import Agent
from app.schemas.common import AgentStatus
from app.core.ping import ping_host
from app.config import settings


class AgentService:
    """Orchestrates IPDS Agent registration, authentication, and status monitoring."""

    async def register_agent(
        self,
        session: AsyncSession,
        name: str,
        ip_address: str,
        hostname: Optional[str] = None,
        system_info: Optional[Dict[str, Any]] = None
    ) -> Tuple[Agent, str]:
        """Registers a new IPDS Agent, testing ping reachability and generating a secure API key.
        
        Returns:
            Tuple[Agent record, plaintext_api_key]
        """
        agent_uuid, plaintext_key = generate_agent_credentials()
        key_hash = hash_agent_key(plaintext_key)

        now = datetime.now(timezone.utc)
        
        # Check target IP reachability via ICMP ping
        is_reachable = await ping_host(ip_address.strip(), timeout_seconds=settings.AGENT_PING_TIMEOUT_SECONDS)
        initial_status = AgentStatus.ACTIVE.value if is_reachable else AgentStatus.OFF.value

        agent = Agent(
            agent_uuid=agent_uuid,
            name=name.strip(),
            hostname=hostname.strip() if hostname else None,
            ip_address=ip_address.strip(),
            api_key_hash=key_hash,
            status=initial_status,
            last_heartbeat=now if is_reachable else None,
            system_info=system_info,
            is_active=True
        )

        session.add(agent)
        await session.commit()
        await session.refresh(agent)

        logger.info(
            f"Registered new IPDS Agent '{name}' ({agent_uuid}) at {ip_address} "
            f"[Ping reachable: {is_reachable} -> status: {initial_status}]"
        )
        return agent, plaintext_key

    async def authenticate_agent(
        self,
        session: AsyncSession,
        api_key: str
    ) -> Optional[Agent]:
        """Validates an incoming agent API key using its SHA-256 hash."""
        if not api_key:
            return None

        key_hash = hash_agent_key(api_key.strip())
        stmt = select(Agent).where(
            Agent.api_key_hash == key_hash,
            Agent.is_active.is_(True)
        )
        result = await session.execute(stmt)
        return result.scalars().first()

    async def record_heartbeat(
        self,
        session: AsyncSession,
        agent: Agent,
        system_info: Optional[Dict[str, Any]] = None
    ) -> Agent:
        """Updates agent last heartbeat timestamp and telemetry."""
        now = datetime.now(timezone.utc)
        agent.last_heartbeat = now
        agent.status = AgentStatus.ACTIVE.value
        if system_info:
            current_info = agent.system_info or {}
            current_info.update(system_info)
            agent.system_info = current_info

        await session.commit()
        await session.refresh(agent)
        return agent

    async def get_agent_by_id(self, session: AsyncSession, agent_id: int) -> Optional[Agent]:
        stmt = select(Agent).where(Agent.id == agent_id)
        return (await session.execute(stmt)).scalars().first()

    async def get_agent_by_uuid(self, session: AsyncSession, agent_uuid: str) -> Optional[Agent]:
        stmt = select(Agent).where(Agent.agent_uuid == agent_uuid)
        return (await session.execute(stmt)).scalars().first()

    async def list_agents(
        self,
        session: AsyncSession,
        status: Optional[str] = None,
        page: int = 1,
        page_size: int = 20
    ) -> Tuple[List[Agent], int]:
        """Lists registered agents with dynamic status computation."""
        await self.sync_agent_statuses(session)
        now = datetime.now(timezone.utc)
        disconnect_threshold = now - timedelta(minutes=5)

        query = select(Agent)
        count_query = select(func.count(Agent.id))

        if status:
            query = query.where(Agent.status == status)
            count_query = count_query.where(Agent.status == status)

        total = (await session.execute(count_query)).scalar() or 0
        offset = (page - 1) * page_size
        items = list(
            (await session.execute(query.order_by(Agent.created_at.desc()).offset(offset).limit(page_size))).scalars().all()
        )

        return items, total

    async def deactivate_agent(self, session: AsyncSession, agent_id: int) -> Agent:
        agent = await self.get_agent_by_id(session, agent_id)
        if not agent:
            raise EntityNotFoundError(f"Agent with ID {agent_id} not found.")

        agent.is_active = False
        agent.status = AgentStatus.OFF.value
        await session.delete(agent)
        await session.commit()
        logger.info(f"Deactivated agent #{agent_id} ({agent.name})")
        return agent

    async def sync_agent_statuses(self, session: AsyncSession) -> None:
        """Synchronizes agent statuses to the database based on heartbeat thresholds."""
        now = datetime.now(timezone.utc)
        disconnect_threshold = now - timedelta(minutes=5)

        stmt = select(Agent).where(
            Agent.is_active.is_(True),
            Agent.status == AgentStatus.ACTIVE.value
        )
        active_agents = (await session.execute(stmt)).scalars().all()

        for ag in active_agents:
            if ag.last_heartbeat:
                hb = ag.last_heartbeat
                if hb.tzinfo is None:
                    hb = hb.replace(tzinfo=timezone.utc)
                if hb < disconnect_threshold:
                    ag.status = AgentStatus.DISCONNECTED.value

    async def ping_agent(self, session: AsyncSession, agent_id: int) -> Tuple[Agent, bool]:
        """Pings a specific agent's IP address and updates its status to ACTIVE or OFF."""
        agent = await self.get_agent_by_id(session, agent_id)
        if not agent:
            raise EntityNotFoundError(f"Agent with ID {agent_id} not found.")

        is_reachable = await ping_host(agent.ip_address, timeout_seconds=settings.AGENT_PING_TIMEOUT_SECONDS)
        now = datetime.now(timezone.utc)

        if is_reachable:
            agent.status = AgentStatus.ACTIVE.value
            agent.last_heartbeat = now
        else:
            # If ping was not answered, check if the agent sent a recent heartbeat (within 2 minutes)
            is_recently_active = False
            if agent.last_heartbeat:
                hb = agent.last_heartbeat if agent.last_heartbeat.tzinfo else agent.last_heartbeat.replace(tzinfo=timezone.utc)
                if now - hb < timedelta(minutes=2):
                    is_recently_active = True

            agent.status = AgentStatus.ACTIVE.value if is_recently_active else AgentStatus.OFF.value

        await session.commit()
        await session.refresh(agent)
        logger.info(f"Ping checked Agent #{agent_id} ({agent.name} - {agent.ip_address}): reachable={is_reachable} -> status={agent.status}")
        return agent, is_reachable

    async def ping_all_agents(self, session: AsyncSession) -> Dict[str, Any]:
        """Concurrently pings all enrolled target agent devices (servers, PCs, etc.) and updates their statuses."""
        stmt = select(Agent).where(Agent.is_active.is_(True))
        agents = list((await session.execute(stmt)).scalars().all())

        if not agents:
            return {"total": 0, "active": 0, "off": 0}

        now = datetime.now(timezone.utc)

        async def check_single(ag: Agent) -> bool:
            try:
                reachable = await ping_host(ag.ip_address, timeout_seconds=settings.AGENT_PING_TIMEOUT_SECONDS)
                if reachable:
                    ag.status = AgentStatus.ACTIVE.value
                    ag.last_heartbeat = now
                    return True

                # If ping failed, check if the agent actively sent telemetry / heartbeat within 2 minutes
                if ag.last_heartbeat:
                    hb = ag.last_heartbeat if ag.last_heartbeat.tzinfo else ag.last_heartbeat.replace(tzinfo=timezone.utc)
                    if now - hb < timedelta(minutes=2):
                        ag.status = AgentStatus.ACTIVE.value
                        return True

                ag.status = AgentStatus.OFF.value
                return False
            except Exception as exc:
                logger.debug(f"Error pinging agent #{ag.id} ({ag.ip_address}): {exc}")
                ag.status = AgentStatus.OFF.value
                return False

        results = await asyncio.gather(*(check_single(ag) for ag in agents))
        await session.commit()

        active_count = sum(1 for r in results if r is True)
        off_count = len(agents) - active_count
        return {
            "total": len(agents),
            "active": active_count,
            "off": off_count
        }


_agent_service_instance: Optional[AgentService] = None


def get_agent_service() -> AgentService:
    global _agent_service_instance
    if _agent_service_instance is None:
        _agent_service_instance = AgentService()
    return _agent_service_instance
