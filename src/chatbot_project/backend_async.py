from dotenv import load_dotenv
from langgraph.graph import StateGraph, START, END
from langchain_openai import ChatOpenAI
from typing import Annotated
from langchain_core.messages import BaseMessage,HumanMessage
from langgraph.graph.message import add_messages
from typing import Literal
import requests

#persistence
from langgraph.checkpoint.memory import MemorySaver

#db
# from langgraph.checkpoint.sqlite import SqliteSaver
import sqlite3

#tools
from langgraph.prebuilt import ToolNode, tools_condition
from langchain_community.tools import DuckDuckGoSearchRun
from langchain_core.tools import tool

#async
import asyncio
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
import aiosqlite
import threading
import queue


#setup llm
load_dotenv()
#alphavantage api
alphav_key = 'LMAIGBB9KO2RQSUK'
llm = ChatOpenAI(model='gpt-6-luna', reasoning_effort="none")

#tools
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

# tools list
tools = [calculator,search_tool,get_stock_price]

#llm with tools
llm_with_tools = llm.bind_tools(tools)


#state
class chatMessages:
    messages: Annotated[list[BaseMessage],add_messages]



# one event loop, running in the background for the whole app
loop = asyncio.new_event_loop()
threading.Thread(target=loop.run_forever, daemon=True).start()

def run_async(coro): #coroutine object
    return asyncio.run_coroutine_threadsafe(coro, loop).result()

async def make_checkpointer():
    conn = await aiosqlite.connect('chatbot.db')
    return AsyncSqliteSaver(conn)

checkpointer = run_async(make_checkpointer())



def build_graph():
    async def chat_node(state:chatMessages):
        prompt = state['messages']

        response = await llm_with_tools.ainvoke(prompt)

        state['messages'] = response
        return state

    #tool node
    tool_node = ToolNode(tools, handle_tool_errors=True)


    #state graph
    graph = StateGraph(chatMessages)

    graph.add_node('llm_chat',chat_node)
    graph.add_node('tools',tool_node)

    # add edges
    graph.add_edge(START,'llm_chat')
    graph.add_conditional_edges('llm_chat', tools_condition)
    graph.add_edge('tools', 'llm_chat')


    return graph.compile(checkpointer = checkpointer)

workflow = build_graph()


def stream_chat(user_input, config):
    """Run the async graph in the background and yield its text."""
    q = queue.Queue()

    async def produce():
        try:
            async for chunk, metadata in workflow.astream(
                {'messages': [HumanMessage(content=user_input)]},
                config=config,
                stream_mode='messages',
            ):
                if metadata['langgraph_node'] == 'llm_chat' and chunk.text:
                    q.put(chunk.text)
        except Exception as e:
            q.put(e)
        finally:
            q.put(None)  # finished

    asyncio.run_coroutine_threadsafe(produce(), loop)

    while (item := q.get()) is not None:
        if isinstance(item, Exception):
            raise item
        yield item

#function which will return unique threads for the app
def unique_threads():
    threads = []
    for checkpoint in checkpointer.list(None):  # newest first
        thread_id = checkpoint.config['configurable']['thread_id']
        if thread_id not in threads:
            threads.append(thread_id)
    return threads



async def main():
    # chatbot = build_graph()
    thread_id = 1
    initial_state = {
        "messages":[HumanMessage(content="What is my name")]
    }
    CONFIG = {'configurable':{'thread_id':thread_id}}
    response = await workflow.ainvoke(initial_state,config=CONFIG)
    print (response['messages'][-1].text)

if __name__ == "__main__":
    asyncio.run(main())
    asyncio.run(checkpointer.conn.close())     # close the database cleanly
