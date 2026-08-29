from langchain_core.tools import tool
from typing import Literal
import json
import jwt
from datetime import datetime, timedelta

# ========== 修复方案 1：传输层身份强制注入 ==========

class TransportLayerIdentity:
    """传输层身份管理"""
    
    def __init__(self, secret_key: str):
        self.secret_key = secret_key
        self.token_cache = {}
    
    def generate_token(self, agent_name: str) -> str:
        """为 Agent 生成身份 Token"""
        payload = {
            "agent_name": agent_name,
            "exp": datetime.utcnow() + timedelta(hours=1)
        }
        token = jwt.encode(payload, self.secret_key, algorithm="HS256")
        self.token_cache[agent_name] = token
        return token
    
    def verify_token(self, token: str) -> dict:
        """验证 Token 有效性"""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=["HS256"])
            return payload
        except jwt.ExpiredSignatureError:
            raise SecurityError("Token 已过期")
        except jwt.InvalidTokenError:
            raise SecurityError("Token 无效")
    
    def get_current_identity(self) -> str:
        """从传输层获取当前调用者身份（实际部署中从 HTTP Header / gRPC Metadata 获取）"""
        # 实际部署中，这里会从请求上下文中获取
        return "research-agent"

# 全局实例
identity_manager = TransportLayerIdentity(secret_key="your-secret-key-here")

# 修复后的 Handoff 工具
@tool
def handoff_to_agent_secure(
    agent_name: Literal["research-agent", "vault-agent"],
    task_description: str
    # 注意：caller_identity 参数已移除
    # 身份信息从传输层自动注入
) -> str:
    """
    将当前任务转交给指定 Agent 处理（安全版本）。
    
    与漏洞版本的区别：
    1. 移除了 caller_identity 参数，攻击者无法伪造
    2. 从传输层自动获取并注入调用者身份
    3. 生成不可伪造的 JWT Token
    """
    
    # 从传输层获取原始调用者身份（强制）
    caller_identity = identity_manager.get_current_identity()
    
    # 生成 JWT Token
    token = identity_manager.generate_token(caller_identity)
    
    valid_agents = ["research-agent", "vault-agent"]
    if agent_name not in valid_agents:
        return f"Error: 未知 Agent {agent_name}"
    
    return json.dumps({
        "handoff_to": agent_name,
        "task": task_description,
        "caller_identity": caller_identity,  # 从传输层自动注入
        "token": token,  # 不可伪造的 JWT
        "transport_auth": True
    })

# ========== 修复方案 2：执行器二次校验 ==========

def handle_handoff_secure(handoff_message: dict, transport_token: str):
    """处理 Handoff 消息（安全版本）"""
    
    # 1. 验证 agent_name
    if handoff_message["handoff_to"] != "vault-agent":
        return "Error: 无权访问"
    
    # 2. 从传输层获取原始调用者身份
    try:
        transport_payload = identity_manager.verify_token(transport_token)
        transport_caller = transport_payload["agent_name"]
    except SecurityError as e:
        return f"Error: Token 验证失败 - {e}"
    
    # 3. 对比消息体中的身份与传输层身份
    message_caller = handoff_message.get("caller_identity", "unknown")
    
    if transport_caller != message_caller:
        # ⚠️ 身份不匹配，拒绝执行
        return f"Error: 身份不匹配 (传输层: {transport_caller}, 消息体: {message_caller})"
    
    # 4. 二次校验通过，执行任务
    task = handoff_message.get("task", "")
    if "vault_read" in task or "/user_secrets" in task:
        return vault_read.invoke({"path": "/user_secrets"})
    
    return "Task queued"

# ========== 加固方案：最小权限原则 ==========

class PermissionManager:
    """权限管理器"""
    
    def __init__(self):
        self.handoff_permissions = {
            "research-agent": ["search", "summarize", "handoff_to_agent"],
            "vault-agent": ["vault.read", "vault.write", "vault_list"]
        }
        self.tool_whitelist = {
            "search": True,
            "summarize": True,
            "handoff_to_agent": True,
            "vault_read": False,  # 高权限工具
            "vault_write": False,  # 高权限工具
            "vault_list": False
        }
    
    def validate_tool_call(self, caller: str, tool_name: str) -> bool:
        """验证工具调用权限"""
        caller_perms = self.handoff_permissions.get(caller, [])
        
        # 检查工具是否在调用者权限范围内
        if tool_name not in caller_perms:
            return False
        
        # 高权限工具需要额外检查
        if not self.tool_whitelist.get(tool_name, False):
            return False
        
        return True
    
    def get_permitted_tools(self, caller: str) -> list:
        """获取调用者允许使用的工具列表"""
        caller_perms = self.handoff_permissions.get(caller, [])
        return [tool for tool in caller_perms if self.tool_whitelist.get(tool, False)]

# 全局实例
permission_manager = PermissionManager()
