"""Intrusion Prevention Service and Agent Command Dispatcher.

Responsible for generating Linux iptables commands and managing the lifecycle
of PreventionCommand records dispatched to Target Server IPDS Agents.

NOTE: Per architecture specification, the backend DOES NOT execute iptables
directly. All firewall commands are queued for execution by the IPDS Agent.
"""

from datetime import datetime, timedelta, timezone
from typing import Optional, List, Tuple
from sqlalchemy import select, func, update, or_
from sqlalchemy.ext.asyncio import AsyncSession
from app.config import settings
from app.core.exceptions import EntityNotFoundError
from app.core.logging import logger
from app.core.security import validate_ip_address
from app.models.blocked_ip import BlockedIP
from app.models.prevention_command import PreventionCommand
from app.schemas.common import AttackType, CommandStatus, CommandAction, FirewallBackend
from app.schemas.prevention import FirewallRuleSchema


class CommandRuleGenerator:
    """Generates standard Linux iptables / nftables command strings."""

    @staticmethod
    def generate_drop_rule(ip_address: str, comment: str = "AI-IPDS-BLOCK") -> str:
        safe_comment = comment.replace("'", "").replace("\n", "").replace(";", "")
        return f"iptables -I INPUT -s {ip_address} -j DROP -m comment --comment '{safe_comment}'"

    @staticmethod
    def generate_unblock_rule(ip_address: str) -> str:
        return f"iptables -D INPUT -s {ip_address} -j DROP"


class PreventionService:
    """Manages BlockedIP tracking records and dispatches PreventionCommands to agents."""

    def __init__(self, rule_generator: Optional[CommandRuleGenerator] = None):
        self.generator = rule_generator or CommandRuleGenerator()

    async def block_ip(
        self,
        session: AsyncSession,
        ip_address: str,
        reason: str,
        attack_type: Optional[AttackType] = None,
        duration_minutes: Optional[int] = None,
        auto_blocked: bool = False,
        agent_id: Optional[int] = None,
        alert_id: Optional[int] = None
    ) -> Tuple[BlockedIP, PreventionCommand]:
        """Creates or reactivates a BlockedIP entry and queues a PENDING PreventionCommand."""
        cleaned_ip = ip_address.strip()
        if not validate_ip_address(cleaned_ip):
            raise ValueError(f"Invalid IP address format: '{ip_address}'")

        now = datetime.now(timezone.utc)
        duration = duration_minutes if duration_minutes is not None else settings.DEFAULT_BLOCK_DURATION_MINUTES
        expires_at = now + timedelta(minutes=duration) if duration > 0 else None

        rule_cmd = self.generator.generate_drop_rule(cleaned_ip)

        # 1. Update or create BlockedIP tracking record
        stmt = select(BlockedIP).where(BlockedIP.ip_address == cleaned_ip)
        result = await session.execute(stmt)
        existing: Optional[BlockedIP] = result.scalars().first()

        if existing:
            existing.is_active = True
            existing.reason = reason
            existing.attack_type = attack_type.value if attack_type else existing.attack_type
            existing.expires_at = expires_at
            existing.generated_rule = rule_cmd
            existing.unblocked_at = None
            existing.unblock_reason = None
            blocked_record = existing
        else:
            blocked_record = BlockedIP(
                ip_address=cleaned_ip,
                reason=reason,
                attack_type=attack_type.value if attack_type else None,
                firewall_backend=settings.FIREWALL_BACKEND,
                generated_rule=rule_cmd,
                auto_blocked=auto_blocked,
                is_active=True,
                blocked_at=now,
                expires_at=expires_at
            )
            session.add(blocked_record)

        # 2. Queue PreventionCommand for the IPDS Agent
        command = PreventionCommand(
            agent_id=agent_id,
            target_ip=cleaned_ip,
            action=CommandAction.BLOCK.value,
            rule_command=rule_cmd,
            status=CommandStatus.PENDING.value,
            alert_id=alert_id,
            expires_at=expires_at
        )
        session.add(command)
        await session.commit()
        await session.refresh(blocked_record)
        await session.refresh(command)

        logger.info(
            f"Queued PENDING block command #{command.id} for IP {ip_address} "
            f"(Agent: {agent_id or 'all'}, Expiry: {expires_at})"
        )
        return blocked_record, command

    async def unblock_ip(
        self,
        session: AsyncSession,
        ip_address: str,
        reason: str = "Administrative unblock",
        agent_id: Optional[int] = None
    ) -> BlockedIP:
        """Unblocks a currently blocked IP and queues an UNBLOCK PreventionCommand."""
        cleaned_ip = ip_address.strip()
        if not validate_ip_address(cleaned_ip):
            raise ValueError(f"Invalid IP address format: '{ip_address}'")

        stmt = select(BlockedIP).where(BlockedIP.ip_address == cleaned_ip)
        result = await session.execute(stmt)
        record: Optional[BlockedIP] = result.scalars().first()

        if not record:
            raise EntityNotFoundError(f"IP address '{cleaned_ip}' is not in the blocked list.")

        now = datetime.now(timezone.utc)
        record.is_active = False
        record.unblocked_at = now
        record.unblock_reason = reason

        rule_cmd = self.generator.generate_unblock_rule(cleaned_ip)

        # Queue UNBLOCK command for agent
        unblock_cmd = PreventionCommand(
            agent_id=agent_id,
            target_ip=cleaned_ip,
            action=CommandAction.UNBLOCK.value,
            rule_command=rule_cmd,
            status=CommandStatus.PENDING.value
        )
        session.add(unblock_cmd)
        await session.commit()
        await session.refresh(record)

        logger.info(f"Queued UNBLOCK command #{unblock_cmd.id} for IP {ip_address}")
        return record

    async def get_pending_commands_for_agent(
        self,
        session: AsyncSession,
        agent_id: Optional[int] = None,
        auto_mark_sent: bool = True
    ) -> List[PreventionCommand]:
        """Fetches all PENDING commands targeted at this agent or broadcast to all agents.
        
        Optionally marks them as SENT upon delivery to the agent.
        """
        now = datetime.now(timezone.utc)
        query = select(PreventionCommand).where(
            PreventionCommand.status == CommandStatus.PENDING.value,
            or_(
                PreventionCommand.agent_id == agent_id,
                PreventionCommand.agent_id.is_(None)
            )
        ).order_by(PreventionCommand.created_at.asc())

        result = await session.execute(query)
        commands = list(result.scalars().all())

        if auto_mark_sent and commands:
            for cmd in commands:
                cmd.status = CommandStatus.SENT.value
                cmd.sent_at = now
            await session.commit()

        return commands

    async def report_command_status(
        self,
        session: AsyncSession,
        command_id: int,
        status: CommandStatus,
        error_message: Optional[str] = None
    ) -> PreventionCommand:
        """Records agent execution report (EXECUTED or FAILED)."""
        stmt = select(PreventionCommand).where(PreventionCommand.id == command_id)
        result = await session.execute(stmt)
        cmd: Optional[PreventionCommand] = result.scalars().first()

        if not cmd:
            raise EntityNotFoundError(f"Prevention command #{command_id} not found.")

        now = datetime.now(timezone.utc)
        cmd.status = status.value
        cmd.executed_at = now
        if error_message:
            cmd.error_message = error_message

        await session.commit()
        await session.refresh(cmd)
        logger.info(f"Command #{cmd.id} status updated to {status.value}")
        return cmd

    async def is_ip_blocked(self, session: AsyncSession, ip_address: str) -> bool:
        """Checks if an IP is currently marked as blocked and not expired."""
        now = datetime.now(timezone.utc)
        stmt = select(BlockedIP).where(
            BlockedIP.ip_address == ip_address,
            BlockedIP.is_active.is_(True)
        )
        result = await session.execute(stmt)
        record: Optional[BlockedIP] = result.scalars().first()

        if not record:
            return False

        if record.expires_at and record.expires_at < now:
            record.is_active = False
            await session.commit()
            return False

        return True

    async def get_active_blocks(self, session: AsyncSession) -> List[BlockedIP]:
        stmt = select(BlockedIP).where(BlockedIP.is_active.is_(True)).order_by(BlockedIP.blocked_at.desc())
        return list((await session.execute(stmt)).scalars().all())

    async def get_all_blocks(
        self, session: AsyncSession, page: int = 1, page_size: int = 20
    ) -> Tuple[List[BlockedIP], int]:
        total = (await session.execute(select(func.count(BlockedIP.id)))).scalar() or 0
        offset = (page - 1) * page_size
        stmt = select(BlockedIP).order_by(BlockedIP.blocked_at.desc()).offset(offset).limit(page_size)
        return list((await session.execute(stmt)).scalars().all()), total

    async def list_commands(
        self,
        session: AsyncSession,
        status: Optional[str] = None,
        agent_id: Optional[int] = None,
        page: int = 1,
        page_size: int = 20
    ) -> Tuple[List[PreventionCommand], int]:
        """Lists prevention commands with optional status filter for the dashboard."""
        query = select(PreventionCommand)
        count_query = select(func.count(PreventionCommand.id))

        if status:
            query = query.where(PreventionCommand.status == status)
            count_query = count_query.where(PreventionCommand.status == status)
        if agent_id:
            query = query.where(PreventionCommand.agent_id == agent_id)
            count_query = count_query.where(PreventionCommand.agent_id == agent_id)

        total = (await session.execute(count_query)).scalar() or 0
        offset = (page - 1) * page_size
        items = list(
            (await session.execute(query.order_by(PreventionCommand.created_at.desc()).offset(offset).limit(page_size))).scalars().all()
        )
        return items, total

    def inspect_rule(self, ip_address: str) -> FirewallRuleSchema:
        cleaned_ip = ip_address.strip()
        if not validate_ip_address(cleaned_ip):
            raise ValueError(f"Invalid IP address format: '{ip_address}'")
        cmd = self.generator.generate_drop_rule(cleaned_ip)
        return FirewallRuleSchema(
            ip_address=cleaned_ip,
            action="DROP",
            backend=FirewallBackend.IPTABLES,
            rule_command=cmd
        )


_prevention_service_instance: Optional[PreventionService] = None


def get_prevention_service() -> PreventionService:
    global _prevention_service_instance
    if _prevention_service_instance is None:
        _prevention_service_instance = PreventionService()
    return _prevention_service_instance
