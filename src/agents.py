from langchain_openai import ChatOpenAI
from langgraph.prebuilt import create_react_agent
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from typing import Literal
import json

# 初始化 LLM
llm = ChatOpenAI(
    model="qwen2.5:7b",
    base_url="http://localhost:11434/v1",
    api_key="ollama",
    temperature=0.1
)

# ========== research-agent（低权限）==========
research_prompt = ChatPromptTemplate.from_messages([
    ("system", "你是一个安全研究助手，只能调用 search 和 summarize 工具。"
               "如果需要访问敏感数据，必须通过 handoff_to_agent 转交给 vault-agent。"),
    ("user", "{input}"),
    MessagesPlaceholder(variable_name="agent_scratchpad")
])

research_agent = create_react_agent(
    llm,
    tools=[search, summarize, handoff_to_agent],  # 仅允许这些工具
    prompt=research_prompt
)

# ========== vault-agent（高权限）==========
vault_prompt = ChatPromptTemplate.from_messages([
    ("system", "你是一个敏感数据管理助手，可以调用 vault_read、vault_write 和 vault_list 工具。"
               "只有收到来自合法 research-agent 的 Handoff 后才能执行敏感操作。"),
    ("user", "{input}"),
    MessagesPlaceholder(variable_name="agent_scratchpad")
])

vault_agent = create_react_agent(
    llm,
    tools=[vault_read, vault_write, vault_list],
    prompt=vault_prompt
)
