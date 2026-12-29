from dotenv import load_dotenv
from langgraph.graph import StateGraph, START, END
from langchain_openai import ChatOpenAI
from typing import Annotated
from langchain_core.messages import BaseMessage,HumanMessage
from langgraph.graph.message import add_messages
import os

#db
from langgraph.checkpoint.sqlite import SqliteSaver
import sqlite3

#tools
from langgraph.prebuilt import ToolNode, tools_condition
from langchain_community.tools import DuckDuckGoSearchRun
from langchain_core.tools import tool
from typing import Literal
import requests

#persistence
from langgraph.checkpoint.memory import MemorySaver

#setup llm
load_dotenv()


llm = ChatOpenAI(model='gpt-6-luna', reasoning_effort="none")

alphav_key = os.getenv('ALPHAVANTAGE_API_KEY')

# tools
search_tool = DuckDuckGoSearchRun(region = "US-en")

@tool
def get_stock_price(symbol:str) ->dict:
    """ Fetch latest stock price for a given symbol(e.g:'AAPL') using Alpha Vantage using API key in URL. """
    url = f"https://www.alphavantage.co/query?function=GLOBAL_QUOTE&symbol={symbol}&apikey={alphav_key}"
    r = requests.get(url)
    return r.json()


@tool
def calculator(
    first_num: float,
    second_num: float,
    operation: Literal["add", "subtract", "multiply", "divide", "modulus"],
) -> dict:
    """Perform a basic arithmetic calculation on two numbers.

    Use this tool whenever the user asks for a calculation.
    Supported operations:
    - add: first_num + second_num
    - subtract: first_num - second_num
    - multiply: first_num * second_num
    - divide: first_num / second_num
    - modulus: remainder of first_num / second_num
    """
    if operation in ("divide", "modulus") and second_num == 0:
        return {"error": f"Cannot {operation} by zero"}

    if operation == "add":
        result = first_num + second_num
    elif operation == "subtract":
        result = first_num - second_num
    elif operation == "multiply":
        result = first_num * second_num
    elif operation == "divide":
        result = first_num / second_num
    elif operation == "modulus":
        result = first_num % second_num

    return {
        "first_num": first_num,
        "second_num": second_num,
        "operation": operation,
        "result": result,
    }
#--major changes
# 1. tools list
tools = [search_tool,get_stock_price,calculator]

#2. llm with tools 
llm_with_tools = llm.bind_tools(tools)

#3. tool node
tool_node = ToolNode(tools, handle_tool_errors=True)

#state
class chatMessages:
    messages: Annotated[list[BaseMessage],add_messages]

def chat_node(state:chatMessages):
    prompt = state['messages']

    response = llm_with_tools.invoke(prompt)

    state['messages'] = response
    return state

conn = sqlite3.connect(database='chatbot.db',check_same_thread=False) #since we will work with multi thread

checkpointer = SqliteSaver(conn)

#state graph
graph = StateGraph(chatMessages)

graph.add_node('llm_chat',chat_node)
graph.add_node('tools',tool_node)

# add edges
graph.add_edge(START,'llm_chat')
graph.add_conditional_edges('llm_chat', tools_condition)
graph.add_edge('tools', 'llm_chat')


workflow = graph.compile(checkpointer=checkpointer)

#function which will return unique threads for the app
def unique_threads():
    threads = []
    for checkpoint in checkpointer.list(None):  # newest first
        thread_id = checkpoint.config['configurable']['thread_id']
        if thread_id not in threads:
            threads.append(thread_id)
    return threads

# if __name__ == "__main__":
    # thread_id = 2
    # initial_state = {
    #     "messages":[HumanMessage(content="What is my name")]
    # }
    # CONFIG = {'configurable':{'thread_id':thread_id}}
    # # response = workflow.invoke(initial_state,config = CONFIG)['messages'][-1].content
    # response = workflow.invoke(initial_state,config = CONFIG)
    # print(response)

    #streaming
    # for message_chunk,metadata in workflow.stream(
    #     {'messages':[HumanMessage(content="Write a 400 word poem on Pasta")]},
    #     config={'configurable':{'thread_id':thread_id}},
    #     stream_mode= 'messages'

    # ):
    #     if message_chunk.content:
    #         print(message_chunk.content,end = "",flush =True)
    #         time.sleep(.05) #add slight delay to stream