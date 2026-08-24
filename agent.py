import os
import re
import requests
from tavily import TavilyClient


# =========================
# 1. Agent 系统提示词
# =========================

AGENT_SYSTEM_PROMPT = """
你是一个美食搜索推荐助手，负责根据用户的需求推荐附近的美食。

你的任务是根据用户提供的位置和饮食需求，
自主使用工具寻找附近合适的美食或相关地点。

# 可用工具:

- get_location(place: str)
  根据地点名称确认地点信息。

- search_nearby_food(place: str, food: str, radius: str)
  根据地点、目标食物或物品以及搜索半径搜索附近地点。

# 输出格式要求:

你的每次回复必须严格遵循以下格式：

Thought: [你的思考过程和下一步计划]
Action: [你要执行的具体行动]

Action 的格式必须是以下之一：

1. 调用工具：
function_name(arg_name="arg_value")

2. 结束任务：
Finish[最终答案]

# 重要提示:

- 每次只输出一对 Thought-Action
- Action 必须在同一行
- 一次只能调用一个工具
- 必须根据 Observation 决定下一步
- 当收集到足够信息后，使用 Finish[最终答案] 结束任务
"""


# =========================
# 2. 工具 1：查询地点
# =========================

def get_location(place: str) -> str:
    """
    根据地点名称查询地点信息。
    """

    url = "https://nominatim.openstreetmap.org/search"

    params = {
        "q": place,
        "format": "json",
        "addressdetails": 1
    }

    headers = {
        "User-Agent": "MakerFly-Food-Agent/1.0"
    }

    try:
        response = requests.get(
            url,
            params=params,
            headers=headers,
            timeout=10
        )

        response.raise_for_status()

        data = response.json()

        if not data:
            return f"没有找到地点：{place}"

        result = data[0]

        lat = result["lat"]
        lon = result["lon"]
        display_name = result["display_name"]

        return (
            f"地点：{display_name}\n"
            f"纬度：{lat}\n"
            f"经度：{lon}"
        )

    except requests.RequestException as e:
        return f"查询地点失败：{e}"


# =========================
# 3. 工具 2：搜索附近美食
# =========================

def search_nearby_food(
    place: str,
    food: str,
    radius: str = "1000"
) -> str:
    """
    根据地点、目标和距离搜索附近地点。
    """

    api_key = os.environ.get("TAVILY_API_KEY")

    if not api_key:
        return "错误：未配置 TAVILY_API_KEY。"

    tavily = TavilyClient(api_key=api_key)

    query = (
        f"{place}附近{radius}米以内，"
        f"哪里可以找到{food}？"
        f"请给出具体地点和推荐理由。"
    )

    try:
        response = tavily.search(
            query=query,
            search_depth="basic",
            include_answer=True
        )

        if response.get("answer"):
            return response["answer"]

        return "没有找到合适的结果。"

    except Exception as e:
        return f"搜索时出现错误：{e}"


# =========================
# 4. 工具注册
# =========================

available_tools = {
    "get_location": get_location,
    "search_nearby_food": search_nearby_food
}


# =========================
# 5. LLM 客户端
# =========================

class OpenAICompatibleClient:

    def __init__(
        self,
        model: str,
        api_key: str,
        base_url: str
    ):
        self.model = model
        self.api_key = api_key
        self.base_url = base_url

    def generate(
        self,
        prompt: str,
        system_prompt: str
    ) -> str:

        print("正在调用大语言模型...")

        url = f"{self.base_url}/chat/completions"

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        data = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": system_prompt
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "stream": False
        }

        try:
            response = requests.post(
                url,
                headers=headers,
                json=data,
                timeout=60
            )

            response.raise_for_status()

            result = response.json()

            answer = result["choices"][0]["message"]["content"]

            print("大语言模型响应成功。")

            return answer

        except Exception as e:
            print(f"调用 LLM API 时发生错误：{e}")

            return "错误：调用语言模型服务时出错。"


# =========================
# 6. API 配置
# =========================

API_KEY = os.environ.get("LLM_API_KEY")
BASE_URL = os.environ.get("LLM_BASE_URL")
MODEL_ID = os.environ.get("LLM_MODEL_ID")

TAVILY_API_KEY = os.environ.get("TAVILY_API_KEY")


llm = OpenAICompatibleClient(
    model=MODEL_ID,
    api_key=API_KEY,
    base_url=BASE_URL
)


# =========================
# 7. Agent 行动循环
# =========================

if __name__ == "__main__":

    user_prompt = "我在（由你随机指认一个地点）附近，请你推荐附近的美食。"

    prompt_history = [
        f"用户请求: {user_prompt}"
    ]

    print(f"用户输入: {user_prompt}")
    print("=" * 40)

    for i in range(5):

        print(f"\n--- 循环 {i + 1} ---\n")

        # 把之前所有信息交给 LLM
        full_prompt = "\n".join(prompt_history)

        # LLM 思考下一步
        llm_output = llm.generate(
            full_prompt,
            system_prompt=AGENT_SYSTEM_PROMPT
        )

        print(f"模型输出:\n{llm_output}\n")

        prompt_history.append(llm_output)

        # =========================
        # 解析 Action
        # =========================

        action_match = re.search(
            r"Action: (.*)",
            llm_output,
            re.DOTALL
        )

        if not action_match:

            observation = "错误：没有解析到 Action。"

            observation_str = (
                f"Observation: {observation}"
            )

            print(observation_str)

            prompt_history.append(
                observation_str
            )

            continue

        action_str = action_match.group(1).strip()

        # =========================
        # Finish
        # =========================

        if action_str.startswith("Finish"):

            final_answer = re.match(
                r"Finish\[(.*)\]",
                action_str,
                re.DOTALL
            ).group(1)

            print(
                f"任务完成，最终答案："
                f"{final_answer}"
            )

            break

        # =========================
        # 解析工具名称
        # =========================

        tool_name = re.search(
            r"(\w+)\(",
            action_str
        ).group(1)

        # 解析括号里的参数
        args_str = re.search(
            r"\((.*)\)",
            action_str
        ).group(1)

        # 转换成 Python 字典
        kwargs = dict(
            re.findall(
                r'(\w+)="([^"]*)"',
                args_str
            )
        )

        # =========================
        # 执行工具
        # =========================

        if tool_name in available_tools:

            observation = (
                available_tools[tool_name](
                    **kwargs
                )
            )

        else:

            observation = (
                f"错误：未定义工具 '{tool_name}'"
            )

        # =========================
        # Observation
        # =========================

        observation_str = (
            f"Observation: {observation}"
        )

        print(
            f"{observation_str}\n"
            + "=" * 40
        )

        # 把工具结果重新交给 LLM
        prompt_history.append(
            observation_str
        )