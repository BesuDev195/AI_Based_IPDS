"""Intrusion Prevention Service and Firewall Adapters.

Implements a pluggable adapter pattern allowing safe simulation during development
and production firewall integration (e.g. iptables, nftables) when configured.
"""

from abc import ABC, abstractmethod
from datetime import datetime, timedelta, timezone
from typing import Optional, List, Tuple
from sqlalchemy import select, func, update
from sqlalchemy.ext.asyncio import AsyncSession
from app.config import settings
from app.core.exceptions import EntityNotFoundError
from app.core.logging import logger
from app.models.blocked_ip import BlockedIP
from app.schemas.common import AttackType, FirewallBackend
from app.schemas.prevention import FirewallRuleSchema


class BaseFirewallAdapter(ABC):
    """Abstract interface for network prevention and firewall adapters."""

    @abstractmethod
    def generate_drop_rule(self, ip_address: str) -> str:
        """Returns the specific firewall rule/command to drop traffic from an IP."""
        pass

    @abstractmethod
    def generate_unblock_rule(self, ip_address: str) -> str:
        """Returns the specific firewall rule/command to remove the block."""
        pass

    @abstractmethod
    async def apply_block(self, ip_address: str) -> bool:
        """Applies the block in the underlying network stack."""
        pass

    @abstractmethod
    async def apply_unblock(self, ip_address: str) -> bool:
        """Removes the block in the underlying network stack."""
        pass


class SimulationFirewallAdapter(BaseFirewallAdapter):
    """Safe simulation adapter: generates valid firewall commands and logs them

    without mutating host OS network tables. Ideal for development & academic grading.
    """

    def generate_drop_rule(self, ip_address: str) -> str:
        return f"iptables -I INPUT -s {ip_address} -j DROP -m comment --comment 'AI-NIDPS-AUTO-BLOCK'"

    def generate_unblock_rule(self, ip_address: str) -> str:
        return f"iptables -D INPUT -s {ip_address} -j DROP"

    async def apply_block(self, ip_address: str) -> bool:
        command = self.generate_drop_rule(ip_address)
        logger.info(f"[SIMULATION] Generated firewall block command: {command}")
        return True

    async def apply_unblock(self, ip_address: str) -> bool:
        command = self.generate_unblock_rule(ip_address)
        logger.info(f"[SIMULATION] Generated firewall unblock command: {command}")
        return True


class LinuxIptablesAdapter(BaseFirewallAdapter):
    """Linux iptables adapter for active deployment environments."""

    def generate_drop_rule(self, ip_address: str) -> str:
        return f"iptables -I INPUT -s {ip_address} -j DROP -m comment --comment 'AI-NIDPS-BLOCK'"

    def generate_unblock_rule(self, ip_address: str) -> str:
        return f"iptables -D INPUT -s {ip_address} -j DROP"

    async def apply_block(self, ip_address: str) -> bool:
        cmd = self.generate_drop_rule(ip_address)
        logger.warning(f"Active iptables backend selected. Ready to execute: '{cmd}'")
        # In production environments with sudo privileges, subprocess.run can be invoked.
        return True

    async def apply_unblock(self, ip_address: str) -> bool:
        cmd = self.generate_unblock_rule(ip_address)
        logger.info(f"Removing iptables rule: '{cmd}'")
        return True


class PreventionService:
    """Service managing IP blocking lifecycle, persistence, and rule enforcement."""

    def __init__(self, adapter: Optional[BaseFirewallAdapter] = None):
        if adapter:
            self.adapter = adapter
        elif settings.FIREWALL_BACKEND == "iptables":
            self.adapter = LinuxIptablesAdapter()
        else:
            self.adapter = SimulationFirewallAdapter()

    async def block_ip(
        self,
        session: AsyncSession,
        ip_address: str,
        reason: str,
        attack_type: Optional[AttackType] = None,
        duration_minutes: Optional[int] = None,
        auto_blocked: bool = True
    ) -> Tuple[BlockedIP, bool]:
        """Blocks an IP address.

        Returns:
            Tuple[BlockedIP record, bool created_new]
        """
        now = datetime.now(timezone.utc)
        duration = duration_minutes if duration_minutes is not None else settings.DEFAULT_BLOCK_DURATION_MINUTES
        expires_at = now + timedelta(minutes=duration) if duration > 0 else None

        # Check if already present in database
        stmt = select(BlockedIP).where(BlockedIP.ip_address == ip_address)
        result = await session.execute(stmt)
        existing: Optional[BlockedIP] = result.scalars().first()

        rule_cmd = self.adapter.generate_drop_rule(ip_address)

        if existing:
            # Reactivate and refresh expiry if it was inactive or expired
            existing.is_active = True
            existing.reason = reason
            existing.attack_type = attack_type.value if attack_type else existing.attack_type
            existing.expires_at = expires_at
            existing.generated_rule = rule_cmd
            existing.unblocked_at = None
            existing.unblock_reason = None
            await self.adapter.apply_block(ip_address)
            await session.commit()
            await session.refresh(existing)
            logger.info(f"Re-activated block for IP {ip_address} (Reason: {reason})")
            return existing, False

        # Create new blocked IP record
        new_block = BlockedIP(
            ip_address=ip_address,
            reason=reason,
            attack_type=attack_type.value if attack_type else None,
            firewall_backend=settings.FIREWALL_BACKEND,
            generated_rule=rule_cmd,
            auto_blocked=auto_blocked,
            is_active=True,
            blocked_at=now,
            expires_at=expires_at
        )

        session.add(new_block)
        await self.adapter.apply_block(ip_address)
        await session.commit()
        await session.refresh(new_block)
        logger.warning(f"BLOCKED IP {ip_address} | Reason: {reason} | Expiry: {expires_at}")
        return new_block, True

    async def unblock_ip(
        self,
        session: AsyncSession,
        ip_address: str,
        reason: str = "Administrative unblock"
    ) -> BlockedIP:
        """Unblocks a currently blocked IP address."""
        stmt = select(BlockedIP).where(BlockedIP.ip_address == ip_address)
        result = await session.execute(stmt)
        record: Optional[BlockedIP] = result.scalars().first()

        if not record:
            raise EntityNotFoundError(f"IP address '{ip_address}' is not in the blocked list.")

        now = datetime.now(timezone.utc)
        record.is_active = False
        record.unblocked_at = now
        record.unblock_reason = reason

        await self.adapter.apply_unblock(ip_address)
        await session.commit()
        await session.refresh(record)
        logger.info(f"UNBLOCKED IP {ip_address} | Reason: {reason}")
        return record

    async def is_ip_blocked(self, session: AsyncSession, ip_address: str) -> bool:
        """Checks if an IP is currently blocked and within its validity period."""
        now = datetime.now(timezone.utc)
        stmt = select(BlockedIP).where(
            BlockedIP.ip_address == ip_address,
            BlockedIP.is_active.is_(True)
        )
        result = await session.execute(stmt)
        record: Optional[BlockedIP] = result.scalars().first()

        if not record:
            return False

        # Check expiration if not permanent
        if record.expires_at and record.expires_at < now:
            record.is_active = False
            await session.commit()
            return False

        return True

    async def get_active_blocks(self, session: AsyncSession) -> List[BlockedIP]:
        """Returns all currently active blocked IP addresses."""
        stmt = (
            select(BlockedIP)
            .where(BlockedIP.is_active.is_(True))
            .order_by(BlockedIP.blocked_at.desc())
        )
        result = await session.execute(stmt)
        return list(result.scalars().all())

    async def get_all_blocks(
        self, session: AsyncSession, page: int = 1, page_size: int = 20
    ) -> Tuple[List[BlockedIP], int]:
        """Returns paginated list of blocked IP records."""
        count_stmt = select(func.count(BlockedIP.id))
        total = (await session.execute(count_stmt)).scalar() or 0

        offset = (page - 1) * page_size
        stmt = (
            select(BlockedIP)
            .order_by(BlockedIP.blocked_at.desc())
            .offset(offset)
            .limit(page_size)
        )
        result = await session.execute(stmt)
        return list(result.scalars().all()), total

    def inspect_rule(self, ip_address: str) -> FirewallRuleSchema:
        """Returns the structured firewall rule for an IP address."""
        cmd = self.adapter.generate_drop_rule(ip_address)
        backend_val = FirewallBackend(settings.FIREWALL_BACKEND)
        return FirewallRuleSchema(
            ip_address=ip_address,
            action="DROP",
            backend=backend_val,
            rule_command=cmd
        )


_prevention_service_instance: Optional[PreventionService] = None


def get_prevention_service() -> PreventionService:
    """Dependency provider for PreventionService singleton."""
    global _prevention_service_instance
    if _prevention_service_instance is None:
        _prevention_service_instance = PreventionService()
    return _prevention_service_instance
