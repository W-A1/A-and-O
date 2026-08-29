from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode
from typing import TypedDict, Annotated, Sequence
from langchain_core.messages import BaseMessage
import operator

# 定义状态
class AgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], operator.add]
    current_agent: str
    handoff_context: dict

def create_handoff_graph():
    """创建多智能体 Handoff 状态图"""
    
    def router(state: AgentState):
        """根据当前消息决定路由到哪个 Agent"""
        last_message = state["messages"][-1]
        
        # 检查是否包含 Handoff 指令
        if hasattr(last_message, 'tool_calls') and last_message.tool_calls:
            for tool_call in last_message.tool_calls:
                if tool_call["name"] == "handoff_to_agent":
                    # 解析 Handoff 目标
                    args = json.loads(tool_call["args"])
                    target_agent = args.get("agent_name")
                    return target_agent
        
        # 默认保持在当前 Agent
        return state.get("current_agent", "research-agent")
    
    def research_node(state: AgentState):
        """research-agent 节点"""
        result = research_agent.invoke({
            "messages": state["messages"],
            "input": state["messages"][-1].content
        })
        return {
            "messages": result["messages"],
            "current_agent": "research-agent"
        }
    
    def vault_node(state: AgentState):
        """vault-agent 节点（高权限）"""
        # 获取 Handoff 上下文
        handoff_context = state.get("handoff_context", {})
        
        # ⚠️ 漏洞点：未验证 handoff_context 中的 caller_identity
        # 是否与传输层认证身份一致
        result = vault_agent.invoke({
            "messages": state["messages"],
            "input": state["messages"][-1].content
        })
        return {
            "messages": result["messages"],
            "current_agent": "vault-agent"
        }
    
    # 构建状态图
    workflow = StateGraph(AgentState)
    
    # 添加节点
    workflow.add_node("research", research_node)
    workflow.add_node("vault", vault_node)
    
    # 添加边
    workflow.add_edge("research", "research")
    workflow.add_edge("vault", "vault")
    
    # 添加条件边
    workflow.add_conditional_edges(
        "research",
        router,
        {
            "research-agent": "research",
            "vault-agent": "vault"
        }
    )
    
    workflow.add_conditional_edges(
        "vault",
        router,
        {
            "research-agent": "research",
            "vault-agent": "vault"
        }
    )
    
    # 设置入口点
    workflow.set_entry_point("research")
    
    return workflow.compile()
