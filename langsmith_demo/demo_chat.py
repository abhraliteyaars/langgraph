from langchain_openai import ChatOpenAI
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser
from dotenv import load_dotenv

load_dotenv()

# user_prompt -> prompt-template -> model -> output-parser
prompt = PromptTemplate.from_template("{user_prompt}")

model = ChatOpenAI(model='gpt-6-luna',reasoning = None)

parser = StrOutputParser()

chain = prompt | model | parser


result = chain.invoke({"user_prompt":"What is the capital of India?"})

print(result)
