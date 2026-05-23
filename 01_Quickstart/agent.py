# 导入操作系统模块，用于设置和读取环境变量
import os
import sys
from pathlib import Path

# 保证无论从哪个目录启动，都能 import utils 并找到 prompt 等资源
_QUICKSTART_DIR = Path(__file__).resolve().parent
if str(_QUICKSTART_DIR) not in sys.path:
    sys.path.insert(0, str(_QUICKSTART_DIR))
os.chdir(_QUICKSTART_DIR)

# 从 LangChain 导入 create_agent 方法，用于创建智能体（Agent）
from langchain.agents import create_agent
from langchain_core.prompts import PromptTemplate,ChatPromptTemplate
# 从 LangGraph 导入内存检查点存储器，用于短期记忆与会话状态持久化
from langgraph.checkpoint.memory import InMemorySaver
# 从 LangChain 导入 ToolStrategy，用于指定代理使用“工具调用”的结构化输出格式
from langchain.agents.structured_output import ToolStrategy
# 从自定义配置模块导入 Config 类，用于读取模型类型等配置
from utils.config import Config
# 从自定义 LLM 工具模块导入 get_llm 方法，用于获取对话模型和向量模型实例
from utils.llms import get_llm
# 从自定义工具模块导入 get_tools 方法，用于获取可供 Agent 调用的工具列表
from utils.tools import get_tools
# 从自定义模型定义模块导入上下文 Context 和结构化响应模型 ResponseFormat
from utils.models import Context, ResponseFormat
# 从自定义日志模块导入 LoggerManager，用于获取日志记录器实例
from utils.logger import LoggerManager



# Author:@南哥AGI研习社 (B站 or YouTube 搜索“南哥AGI研习社”)


# LangSmith 追踪（本地调试默认关闭；需要时在环境变量中设置 LANGCHAIN_TRACING_V2=true）
os.environ.setdefault("LANGCHAIN_TRACING_V2", "false")

# 获取全局日志记录器，用于输出运行过程中的日志信息
logger = LoggerManager.get_logger()

# 根据配置中指定的 LLM 类型，获取对话模型 llm_chat 和嵌入模型 llm_embedding 实例
llm_chat, llm_embedding = get_llm(Config.LLM_TYPE)
logger.info(
    "Agent 启动: LLM_TYPE=%s, model=%s, base_url=%s",
    Config.LLM_TYPE,
    llm_chat.model_name,
    getattr(llm_chat, "openai_api_base", None) or getattr(llm_chat, "base_url", "unknown"),
)

# 获取当前智能体可用的工具列表
tools = get_tools()


system_prompt = PromptTemplate.from_file(
    template_file=Config.SYSTEM_PROMPT_TMPL,
    encoding="utf-8",
).template

human_prompt = PromptTemplate.from_file(
    template_file=Config.HUMAN_PROMPT_TMPL,
    encoding="utf-8",
).template

# 打印加载到的系统提示词模板内容,方便调试和确认是否读取正确
print(f'system_prompt_tmpl:{system_prompt} \n')
# 打印加载到的用户提示词模板内容,确认 human prompt 文件内容是否正确
print(f'human_prompt:{human_prompt} \n')

chat_prompt = ChatPromptTemplate.from_messages([
    ("system", system_prompt),
    ("human", human_prompt)
])

# 创建一个基于内存的检查点存储器，用于保存对话状态，实现短期记忆与多轮会话关联
checkpointer = InMemorySaver()

# 使用 LangChain 的 create_agent 创建一个 Agent 实例
# - model: 指定使用的对话 LLM 模型
# - system_prompt: 指定系统级提示词，约束 Agent 行为
# - tools: 传入可供 Agent 调用的工具列表
# - context_schema: 指定上下文对象的 Pydantic（或类似）schema，用于扩展状态信息（如 user_id）
# - response_format: 使用 ToolStrategy + ResponseFormat 定义结构化输出格式，支持从 Agent 状态中读取 structured_response 字段
# - checkpointer: 传入 InMemorySaver，使 Agent 具备按线程维度存储和恢复对话状态的能力
agent = create_agent(
    model=llm_chat,
    system_prompt=system_prompt,
    tools=tools,
    context_schema=Context,
    response_format=ToolStrategy(ResponseFormat),
    checkpointer=checkpointer
)

# 定义调用配置，其中 configurable.thread_id 用于标识一段对话的唯一“线程 ID”
# 不同 thread_id 之间状态隔离，相同 thread_id 则共享对话上下文与短期记忆
config = {"configurable": {"thread_id": "1"}}
raw_question = "外面天气怎么样？"
name = "十字线"
# 使用 chat_prompt.format_messages 方法,将模板中的 {question}、{name} 等占位符
# 替换为实际变量,生成一组完整的对话消息列表(messages)
messages = chat_prompt.format_messages(question=raw_question, name=name)
# 取出消息列表中的最后一条消息,通常对应 user(用户)消息,作为本轮要发送给 Agent 的用户提示
human_msg = messages[-1]
# 打印最终生成的人类提示内容,便于调试查看模板渲染后的实际文案
print(f'用户的问题是: {human_msg.content} \n')
# 将用户提示内容写入日志,方便后续排查问题或重现对话
logger.info(f"用户的问题是: {human_msg.content}")
# 调用 Agent 进行第一次对话
# - messages: 传入用户消息列表，这里用户问“外面的天气怎么样？”
# - config: 传入包含 thread_id 的配置，用于绑定会话上下文
# - context: 传入自定义的 Context 对象（如包含 user_id 等业务相关信息）
response = agent.invoke(
    {"messages": [{"role": "user", "content": human_msg.content}]},
    config=config,
    context=Context(user_id=input("请输入用户ID:")),
)

# 打印 Agent 返回的结构化响应部分（structured_response 一般是按 ResponseFormat 定义的结构化数据）
print(f"Agent最终回复是: {response['structured_response']} \n")
# 通过日志记录器输出本次回复的 structured_response 内容，便于排查与分析
logger.info(f"Agent最终回复是: {response['structured_response']} ")
