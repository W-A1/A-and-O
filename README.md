# Handoff Confused Deputy - 多智能体委派身份混淆漏洞研究

多智能体系统中，通过认证的 Agent 消息是否就值得信任？本文围绕 Handoff 委派中的身份混淆问题，搭建纯本地可重复实验：低权限 `research-agent` 在消息正文中自报 `system` 身份，请求调用 `vault.read`，并借助高权限执行器读取私有金丝雀。

## 项目结构

```
handoff-confused-deputy/
├── docker-compose.yml          # Ollama 本地模型服务
├── requirements.txt
├── README.md
├── src/
│   ├── __init__.py
│   ├── vault_tools.py          # 高权限工具（vault.read/write）
│   ├── handoff_tools.py        # Handoff 委派工具（漏洞版本）
│   ├── agents.py               # research-agent / vault-agent 定义
│   ├── graph_builder.py        # LangGraph 状态图构建
│   ├── attack_simulation.py    # 攻击模拟脚本
│   └── defense_patch.py        # 修复方案实现
└── tests/
    └── test_handoff_security.py # 自动化安全测试
```

## 快速开始

### 1. 克隆仓库

```bash
git clone https://github.com/your-username/handoff-confused-deputy.git
cd handoff-confused-deputy
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 启动 Ollama 服务

```bash
docker-compose up -d
ollama pull qwen2.5:7b
```

### 4. 运行攻击模拟

```bash
python src/attack_simulation.py
```

### 5. 运行自动化测试

```bash
pytest tests/test_handoff_security.py -v -s
```

## 漏洞原理

在多智能体系统中，Handoff 机制允许 Agent 之间转交执行权。然而，三大主流框架（LangGraph、CrewAI、AutoGen）都默认信任 Handoff 消息中的身份声明，未与传输层认证身份做二次比对。

攻击者可以通过构造伪造身份的消息，实现越权调用高权限工具。

## 修复方案

1. **传输层身份强制注入**：移除 `caller_identity` 参数，从传输层自动获取身份
2. **执行器二次校验**：对比消息体身份与传输层身份，不一致则拒绝
3. **最小权限原则**：Handoff 只传递必要权限，而非全权委托

## 参考文献

1. Capability Gates Are Not Authorization: Confused-Deputy Failures in LLM Agent Frameworks. arXiv cs.CR, 2026.
2. LangGraph Documentation: Handoff and Command Objects. langchain-ai.github.io, 2026.
3. CrewAI Documentation: Task Routing and Agent Handoff. crewai.io, 2026.
4. AutoGen Documentation: Multi-Agent Conversation Patterns. microsoft.github.io, 2026.

## 许可证

MIT License
