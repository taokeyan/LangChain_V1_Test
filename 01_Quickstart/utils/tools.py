# 从 LangChain 导入 tool 装饰器和 ToolRuntime，用于定义可被 Agent 调用的工具及其运行上下文类型
from langchain.tools import tool, ToolRuntime
# 从当包中导入 Context 模型，用于在工具运行时携带用户等上下文信息
from .models import Context
# 从当前包中导入 LoggerManager，用于获取日志记录器实例
from .logger import LoggerManager
from .weather import fetch_realtime_weather
# Author:@南哥AGI研习社 (B站 or YouTube 搜索“南哥AGI研习社”)
# 获取全局日志实例，用于在工具加载和调用过程中记录日志
logger = LoggerManager.get_logger()
# user_id → 所在城市（示例：生产环境可改为查数据库 / 用户画像）
_USER_CITY = {
    # "1": "北京",
    # "2": "上海",
}
# 定义一个函数，用于构建并返回当前 Agent 可用的工具列表
def get_tools():
    @tool(
        "get_weather_for_location",
        description="查询指定城市的当前实时天气（气温、体感、湿度、风速等）。city 填中文或英文城市名。",
    )
    def get_weather_for_location(city: str) -> str:
        return fetch_realtime_weather(city)
    @tool(
        "get_user_location",
        description="根据用户 ID 获取用户所在城市名称，用于查询「我这里/外面」等未指明地点的天气。",
    )
    def get_user_location(runtime: ToolRuntime[Context]) -> str:
        user_id = runtime.context.user_id.strip()
        city = _USER_CITY.get(user_id)
        if city:
            return city
        return f"未知用户ID「{user_id}」，请在提问中直接说明城市（如北京、上海）。"
    tools = [
        get_weather_for_location,
        get_user_location,
    ]
    logger.info("获取并提供的工具列表: %s", [t.name for t in tools])
    return tools
