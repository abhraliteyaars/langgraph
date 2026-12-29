import streamlit as st
from backend_tools import workflow,HumanMessage,unique_threads
import uuid # to generate random thread id

# ************************ helper functions ********************
def gen_thread_id():
    return str(uuid.uuid4()) # string, to match the ids read back from the database

def reset_session():
    st.session_state['message_history'] = []
    st.session_state['thread_id'] = gen_thread_id()
    # add_thread_id(st.session_state['thread_id'])


def add_thread_id(thread_id):
    if thread_id not in st.session_state['thread_id_list']:
        st.session_state['thread_id_list'].insert(0,thread_id)

def get_conversation(thread_id):
        CONFIG = {'configurable':{'thread_id':thread_id}}
        # a thread with no saved messages yet has empty state, so default to []
        return workflow.get_state(config = CONFIG).values.get('messages', [])

#moves latest thread to top
def move_to_top(thread_id):
    threads = st.session_state['thread_id_list']
    if thread_id in threads:
        threads.remove(thread_id)
    threads.insert(0, thread_id)


#************************ initialize session state ********************
if 'message_history' not in st.session_state:
    st.session_state['message_history'] = []

if 'thread_id' not in st.session_state:
    st.session_state['thread_id'] = gen_thread_id()

if 'thread_id_list' not in st.session_state:
    st.session_state['thread_id_list'] = unique_threads()
    
# add_thread_id(st.session_state['thread_id'])
    

# ************************ Sidebar ********************
st.sidebar.title('Langgraph Chatbot')

if st.sidebar.button('New chat'):
    reset_session()

st.sidebar.title('My conversations')
# current chat has no messages yet: show it, but don't store it
if st.session_state['thread_id'] not in st.session_state['thread_id_list']:
    st.sidebar.button(f"{st.session_state['thread_id']} (new)")

for thread_id in st.session_state['thread_id_list']:
    if st.sidebar.button(str(thread_id)):
        st.session_state['thread_id'] = thread_id
        raw_conversation  = get_conversation(thread_id)

        message_thread = []
        for message in raw_conversation:

            if message.type not in ('human', 'ai') or not message.text:
                continue  # skip tool results and tool requests
            role = 'user' if message.type == 'human' else 'assistant'
            message_thread.append({'role': role, 'content': message.text})
        st.session_state['message_history'] = message_thread
        st.rerun()  # redraw the sidebar without the empty chat

#final format --[{'role':'user','content':'Hi'},{'role':'assistant','content':'Hello'}]

#print the conversation
for message in st.session_state['message_history']:
    with st.chat_message(message['role']):
        st.text(message['content'])

user_input = st.chat_input("Type here")


if user_input:
    # CONFIG = {'configurable':{'thread_id':st.session_state['thread_id']}}

    #to enable thread id based tracking in langsmith --observability
    CONFIG = {
        'configurable':{'thread_id':st.session_state['thread_id']},
        'metadata':{
            'thread_id':st.session_state['thread_id']
        }
        }

    with st.chat_message('user'):
        st.text(user_input)

    st.session_state['message_history'].append({'role':'user','content':user_input})
    move_to_top(st.session_state['thread_id'])

    #streaming response
    with st.chat_message('assistant'):
    
        response = st.write_stream(
            message_chunk.text
            for message_chunk, metadata in workflow.stream(
                {'messages': [HumanMessage(content=user_input)]},
                config=CONFIG,
                stream_mode='messages',
            )
            if metadata['langgraph_node'] == 'llm_chat' and message_chunk.text
        )
            
    st.session_state['message_history'].append({'role':'assistant','content':response})
    st.rerun()



print(st.session_state)