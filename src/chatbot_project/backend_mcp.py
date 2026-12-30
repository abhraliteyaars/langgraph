from dotenv import load_dotenv
from langgraph.graph import StateGraph, START, END
from langchain_openai import ChatOpenAI
from typing import Annotated
from langchain_core.messages import BaseMessage,HumanMessage
from langgraph.graph.message import add_messages
from typing import Literal
import requests
import os

#persistence
from langgraph.checkpoint.memory import MemorySaver

#db
# from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
import aiosqlite

#tools
from langgraph.prebuilt import ToolNode, tools_condition
# from langchain_community.tools import DuckDuckGoSearchRun
from langchain_core.tools import tool

#async
import asyncio

#mcp
from langchain_mcp_adapters.client import MultiServerMCPClient


#setup llm
load_dotenv()

alphav_key = os.getenv('ALPHAVANTAGE_API_KEY')

llm = ChatOpenAI(model='gpt-6-luna', reasoning_effort="none")


# MCP client for local FastMCP server
client = MultiServerMCPClient(
    {
        "arith": {
            "transport": "stdio",
            "command": "python3",          
            "args": ["/Users/abhranilpal/Documents/AI/Langgraph/chatbot_project/src/chatbot_project/mcp_calculator.py"],
        },
        "movies": {
            "transport": "stdio",
            "command": "python3",
            "args": ["/Users/abhranilpal/Documents/AI/Langgraph/chatbot_project/src/chatbot_project/mcp_movie_rag.py"],
},
        "stock": {
            "transport": "stdio",
            "command": "python3",          
            "args": ["/Users/abhranilpal/Documents/AI/Langgraph/chatbot_project/src/chatbot_project/mcp_stock_news.py"],
        }
    }
    
)




#state
class chatMessages:
    messages: Annotated[list[BaseMessage],add_messages]

async def build_graph():
    # tools list
    tools = await client.get_tools()

    #llm with tools
    llm_with_tools = llm.bind_tools(tools)

    async def chat_node(state:chatMessages):
        prompt = state['messages']

        response = await llm_with_tools.ainvoke(prompt)

        state['messages'] = response
        return state

    #tool node
    tool_node = ToolNode(tools, handle_tool_errors=True)

    conn = await aiosqlite.connect('chatbot.db')

    checkpointer = AsyncSqliteSaver(conn)

    #state graph
    graph = StateGraph(chatMessages)

    graph.add_node('llm_chat',chat_node)
    graph.add_node('tools',tool_node)

    # add edges
    graph.add_edge(START,'llm_chat')
    graph.add_conditional_edges('llm_chat', tools_condition)
    graph.add_edge('tools', 'llm_chat')


    workflow = graph.compile(checkpointer = checkpointer)

    return workflow

async def main():
    workflow = await build_graph()


    #non-streaming
#     initial_state = {
#     "messages":[HumanMessage(content="What is the price of Google? Did the AI call happen using async?")]
# }

#     CONFIG = {'configurable':{'thread_id':'2'}}
#     response = await workflow.ainvoke(initial_state,config=CONFIG)
#     print (response['messages'][-1].text)

    #streaming
    content = "What is the price of Google? Did the AI call happen using async?"

    initial_state = {
    "messages":[HumanMessage(content=content)]
    }

    CONFIG={'configurable':{'thread_id':2}}

    async for message_chunk,metadata in workflow.astream(
        initial_state,
        config = CONFIG,
        stream_mode= 'messages'
    ):
        if metadata['langgraph_node'] == 'llm_chat' and message_chunk.text:
            print(message_chunk.text, end="", flush=True)
    await workflow.checkpointer.conn.close()

# returns each saved thread ID once, most recently used first
async def unique_threads(workflow):
    threads = []
    async for checkpoint in workflow.checkpointer.alist(None):
        thread_id = checkpoint.config['configurable']['thread_id']
        if thread_id not in threads:
            threads.append(thread_id)
    return threads


if __name__ == "__main__":
    asyncio.run(main())
