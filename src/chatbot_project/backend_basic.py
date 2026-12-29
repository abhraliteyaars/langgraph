#this is the most basic chatbot logic - we will build on top of this
from dotenv import load_dotenv
from langgraph.graph import StateGraph, START, END
from langchain_openai import ChatOpenAI
from typing import Annotated
from langchain_core.messages import BaseMessage,HumanMessage
from langgraph.graph.message import add_messages
import time

#setup llm
load_dotenv()
llm = ChatOpenAI(model='gpt-6-luna', reasoning_effort="none")

#state
class chatMessages:
    messages: Annotated[list[BaseMessage],add_messages]

def chat_node(state:chatMessages):
    prompt = state['messages']

    response = llm.invoke(prompt)

    state['messages'] = response
    return state

#state graph
graph = StateGraph(chatMessages)

# add nodes
graph.add_node('chat_node',chat_node)

# add edges
graph.add_edge(START,'chat_node')
graph.add_edge('chat_node',END)

workflow = graph.compile()

if __name__ == "__main__":
    initial_state = {
        "messages":['Hi']
    }
    response = workflow.invoke(initial_state)['messages'][-1].content
    print(response)
