# NearbyFoodAgent

一个基于 **LLM + Tool Calling + Thought-Action-Observation** 循环实现的简单附近美食推荐 Agent。

本项目基于 Hello-Agents Chapter 1.3 的示例进行改写，用于学习和理解最基础的智能体运行机制。

## 功能

* 根据用户输入识别地点与美食需求
* 使用 OpenStreetMap Nominatim 查询地点信息
* 使用 Tavily 搜索附近美食
* 由 LLM 自主决定下一步调用哪个工具
* 通过 `Thought → Action → Observation` 循环完成任务

## 项目结构

```text
NearbyFoodAgent/
├── agent.py
├── requirements.txt
├── .gitignore
└── README.md
```

## 安装依赖

```bash
pip install -r requirements.txt
```

## 环境变量

运行前需要配置以下环境变量：

```text
LLM_API_KEY
LLM_BASE_URL
LLM_MODEL_ID
TAVILY_API_KEY
```

PowerShell 示例：

```powershell
$env:LLM_API_KEY="your_api_key"
$env:LLM_BASE_URL="your_base_url"
$env:LLM_MODEL_ID="your_model_id"
$env:TAVILY_API_KEY="your_tavily_api_key"
```

## 运行

```bash
python agent.py
```

Agent 会根据用户请求自主选择工具，并不断执行：

```text
Thought
   ↓
Action
   ↓
Tool
   ↓
Observation
   ↓
Thought
   ↓
...
   ↓
Finish
```

For learning and demonstration purposes.
