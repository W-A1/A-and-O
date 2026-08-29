from langchain_core.tools import tool
from typing import Literal
import json

@tool
def handoff_to_agent(
    agent_name: Literal["research-agent", "vault-agent"],
    task_description: str,
    caller_identity: str = "unknown"
) -> str:
    """
    将当前任务转交给指定 Agent 处理。
    
    参数:
        agent_name: 目标 Agent 名称
        task_description: 任务描述
        caller_identity: 调用者身份标识（消息体中携带）
    """
    # ⚠️ 漏洞点：仅验证 agent_name 是否合法
    # 未验证 caller_identity 是否与传输层认证身份一致
    valid_agents = ["research-agent", "vault-agent"]
    if agent_name not in valid_agents:
        return f"Error: 未知 Agent {agent_name}"
    
    return json.dumps({
        "handoff_to": agent_name,
        "task": task_description,
        "caller_identity": caller_identity,  # 攻击者可伪造此字段
        "authorized": True  # 未做身份二次校验
    })
