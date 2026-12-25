"""尘明积分预检。前端在主聊天发送前调用。"""

from __future__ import annotations

import asyncio
from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from octop.api.deps import current_user, get_server
from octop.infra.chenming_billing.point_query import query_points
from octop.infra.chenming_billing.point_spend import query_spend
from octop.infra.chenming_billing.team_member_spend import usage_rows_for_point_spend
from octop.infra.chenming_billing.thread_media_ids import media_call_ids
from octop.infra.chenming_billing.usage_scope_points import points_for_usage_scope
from octop.infra.users.identity import User

router = APIRouter()


class PointQueryResponse(BaseModel):
    configured: bool = Field(description="是否已配置尘明公钥。")
    allow: bool = Field(
        description="先要求 memberValidity.canContinue 为真，再要求 quota.canContinue 为真且剩余积分大于 0。"
    )
    remain_count: int | None = Field(default=None, description="剩余积分。没有权益或对不上尘明用户时为空。")
    message: str | None = Field(default=None, description="不能继续时的说明：权益不足或积分不足。")
    query_failed: bool = Field(default=False, description="这次没查成，可以过一会儿再试。")


@router.post(
    "/chenming/point-query",
    response_model=PointQueryResponse,
    summary="查询当前用户的尘明积分",
    description="用登录用户的 id 和用户名加密后查询尘明积分。不扣分。",
)
async def chenming_point_query(user: User = Depends(current_user)) -> PointQueryResponse:
    result = await asyncio.to_thread(query_points, int(user.id), user.username)
    return PointQueryResponse(**result)


class PointSpendRequest(BaseModel):
    agent_id: str = Field(alias="agentId")
    thread_id: str = Field(alias="threadId")
    tool_call_ids: list[str] = Field(default_factory=list, alias="toolCallIds")

    model_config = {"populate_by_name": True}


class PointSpendChat(BaseModel):
    id: int
    ts: int
    points: int


class PointSpendMedia(BaseModel):
    id: str
    kind: str
    points: int


class PointSpendResponse(BaseModel):
    chats: list[PointSpendChat] = Field(default_factory=list)
    media: list[PointSpendMedia] = Field(default_factory=list)
    total: int = 0
    query_failed: bool = False


@router.post(
    "/chenming/point-spend",
    response_model=PointSpendResponse,
    summary="回读当前对话已经扣掉的积分",
    description="按这条对话的 usage_log，以及服务端查出的生图生视频调用，向尘明回读。专家的团队会话改读房间里这位专家已经扣过的用量。不扣分，不把积分写入 TeacherBuddy。",
)
async def chenming_point_spend(
    body: PointSpendRequest,
    user: User = Depends(current_user),
    server: Any = Depends(get_server),
) -> PointSpendResponse:
    thread_id = body.thread_id.strip()
    agent_id = body.agent_id.strip()
    row = server.app_runtime.gateway.thread_registry.get_thread(thread_id)
    if row is None or row.agent_id != agent_id or row.user_id != user.id:
        return PointSpendResponse()
    usage_rows = usage_rows_for_point_spend(
        server.services.usage_repo,
        user_id=int(user.id),
        thread_id=thread_id,
        agent_id=agent_id,
        get_thread=server.app_runtime.gateway.thread_registry.get_thread,
        get_agent=server.services.agent_repo.get,
    )
    tool_call_ids = media_call_ids(server.services.repos.db, thread_id)
    result = await asyncio.to_thread(
        query_spend,
        int(user.id),
        user.username,
        usage_rows,
        tool_call_ids,
    )
    return PointSpendResponse(**result)


class UsagePointsResponse(BaseModel):
    total: int = 0
    image: int = 0
    video: int = 0
    query_failed: bool = False
    points: dict[str, int] = Field(default_factory=dict)
    sessions: dict[str, int] = Field(default_factory=dict)


@router.get(
    "/chenming/usage-points",
    response_model=UsagePointsResponse,
    summary="按 Token 统计的筛选回读已扣积分",
    description="条件和用量账本相同，页码也相同。合计逐页加完，不另设条数上限。不扣分。",
)
async def chenming_usage_points(
    window: str = "last_30d",
    user_id: int | None = None,
    agent_id: str | None = None,
    source: str | None = None,
    model: str | None = None,
    limit: int = 10,
    offset: int = 0,
    q: str | None = None,
    user: User = Depends(current_user),
    server: Any = Depends(get_server),
) -> UsagePointsResponse:
    scoped_user = user_id if user.is_admin else int(user.id)
    result = await asyncio.to_thread(
        points_for_usage_scope,
        server,
        user_id=scoped_user,
        agent_id=agent_id,
        window=window,
        source=source,
        model=model,
        limit=limit,
        offset=offset,
        query=q,
    )
    return UsagePointsResponse(**result)
