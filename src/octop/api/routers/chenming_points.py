"""尘明积分预检。前端在主聊天发送前调用。"""

from __future__ import annotations

import asyncio

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from octop.api.deps import current_user
from octop.infra.chenming_billing.point_query import query_points
from octop.infra.users.identity import User

router = APIRouter()


class PointQueryResponse(BaseModel):
    configured: bool = Field(description="是否已配置尘明公钥。")
    allow: bool = Field(description="quota.canContinue 为真且剩余积分大于 0 时为 true。")
    remain_count: int | None = Field(default=None, description="剩余积分。对不上尘明用户时为空。")
    message: str | None = Field(default=None, description="不能继续时的说明。")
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
