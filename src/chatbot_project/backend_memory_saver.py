from dotenv import load_dotenv
from langgraph.graph import StateGraph, START, END
from langchain_openai import ChatOpenAI
from typing import Annotated
from langchain_core.messages import BaseMessage,HumanMessage
from langgraph.graph.message import add_messages
import time

#persistence
from langgraph.checkpoint.memory import MemorySaver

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

checkpointer = MemorySaver()

#state graph
graph = StateGraph(chatMessages)

# add nodes
graph.add_node('chat_node',chat_node)

# add edges
graph.add_edge(START,'chat_node')
graph.add_edge('chat_node',END)

workflow = graph.compile(checkpointer=checkpointer)

if __name__ == "__main__":
    thread_id = 1
    initial_state = {
        "messages":['I am testing persistence']
    }
    CONFIG = {'configurable':{'thread_id':thread_id}}
    response = workflow.invoke(initial_state,config = CONFIG)['messages'][-1].content
    print(workflow.get_state(config = CONFIG).values['messages'])