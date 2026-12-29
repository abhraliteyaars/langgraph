from dotenv import load_dotenv
from langgraph.graph import StateGraph, START, END
from langchain_openai import ChatOpenAI
from typing import Annotated
from langchain_core.messages import BaseMessage,HumanMessage
from langgraph.graph.message import add_messages
from langgraph.checkpoint.sqlite import SqliteSaver
import sqlite3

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

conn = sqlite3.connect(database='chatbot.db',check_same_thread=False) #since we will work with multi thread

checkpointer = SqliteSaver(conn)

#state graph
graph = StateGraph(chatMessages)

# add nodes
graph.add_node('chat_node',chat_node)

# add edges
graph.add_edge(START,'chat_node')
graph.add_edge('chat_node',END)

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