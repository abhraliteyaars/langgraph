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
from langgraph.checkpoint.sqlite import SqliteSaver
import sqlite3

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

llm = ChatOpenAI(model='gpt-6-luna', reasoning_effort="none")

#tools


# MCP client for local FastMCP server
client = MultiServerMCPClient(
    {
        "arith": {
            "transport": "stdio",
            "command": "python3",          
            "args": ["/Users/abhranilpal/Documents/AI/Langgraph/chatbot_project/src/chatbot_project/mcp_calculator.py"],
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


    #state graph
    graph = StateGraph(chatMessages)

    graph.add_node('llm_chat',chat_node)
    graph.add_node('tools',tool_node)

    # add edges
    graph.add_edge(START,'llm_chat')
    graph.add_conditional_edges('llm_chat', tools_condition)
    graph.add_edge('tools', 'llm_chat')


    workflow = graph.compile()

    return workflow

async def main():
    workflow = await build_graph()

    initial_state = {
        "messages":[HumanMessage(content="What is the price of Google?")]
    }
    # CONFIG = {'configurable':{'thread_id':thread_id}}
    response = await workflow.ainvoke(initial_state)
    print (response['messages'][-1].content)

if __name__ == "__main__":
    asyncio.run(main())
