from langchain_core.prompts import PromptTemplate
from langchain_classic.chains import LLMChain
from langchain_openai import ChatOpenAI

llm = ChatOpenAI(model='gpt-3.5-turbo', temperature=0.7)
prompt = PromptTemplate.from_template("帮我写一篇{topic}的文章，语气要活泼一点")
chain = LLMChain(llm=llm, prompt=prompt)
result = chain.run({'topic':'面试自我介绍'})
print(result)