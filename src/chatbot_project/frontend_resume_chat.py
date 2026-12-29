## tasks to be executed
## 1. Add 3 sections in sidebar - Name of app(title), 'New chat'(btn), 'My conversations'(subtitle)
## 2. generate a dynamic thread id for new session
## 3. show the current session thread id in sidebar
## 4. if someone clicks on 'New chat'(btn) we shoudl get a new chat - session history + thread id
## 5. store all the thread_ids when someone clicks New chat and display them as clickable btns on sidebar
## 6. if user clicks on thread_id button the entire conversation related to the thread should load

import streamlit as st
from backend_memory_saver import workflow,HumanMessage
import uuid # to generate random thread id

# ************************ helper functions ********************(new)
def gen_thread_id():
    return uuid.uuid4()

def reset_session():
    st.session_state['message_history'] = []
    st.session_state['thread_id'] = gen_thread_id()
    add_thread_id(st.session_state['thread_id'])
    

def add_thread_id(thread_id):
    if 'thread_id' not in st.session_state['thread_id_list']:
        st.session_state['thread_id_list'].append(st.session_state['thread_id'])

def get_conversation(thread_id):
        CONFIG = {'configurable':{'thread_id':st.session_state['thread_id']}}
        return workflow.get_state(config = CONFIG).values['messages']


#************************ initialize session state ********************
if 'message_history' not in st.session_state:
    st.session_state['message_history'] = []

#new
if 'thread_id' not in st.session_state:
    st.session_state['thread_id'] = gen_thread_id()

if 'thread_id_list' not in st.session_state:
    st.session_state['thread_id_list'] = []
    add_thread_id(st.session_state['thread_id'])
    

# ************************ Sidebar ********************(new)
st.sidebar.title('Langgraph Chatbot')

if st.sidebar.button('New chat'):
    reset_session()

st.sidebar.title('My conversations')
for thread_id in st.session_state['thread_id_list']:
    if st.sidebar.button(str(thread_id)):
        st.session_state['thread_id'] = thread_id
        raw_conversation  = get_conversation(thread_id)

        message_thread = []
        for message in raw_conversation:
            if isinstance(message,HumanMessage):
                role = 'user'
            else:
                role = 'assistant'
            message_thread.append({'role':role,'content':message.content})
        st.session_state['message_history'] = message_thread

#final format --[{'role':'user','content':'Hi'},{'role':'assistant','content':'Hello'}]

#print the conversation
for message in st.session_state['message_history']:
    with st.chat_message(message['role']):
        st.text(message['content'])

user_input = st.chat_input("Type here")


if user_input:
    CONFIG = {'configurable':{'thread_id':st.session_state['thread_id']}}

    with st.chat_message('user'):
        st.text(user_input)

    st.session_state['message_history'].append({'role':'user','content':user_input})

    #streaming response
    with st.chat_message('assistant'):
    
        response = st.write_stream(message_chunk.content for message_chunk,metadata in workflow.stream(
            {'messages':[HumanMessage(content=user_input)]},
            config=CONFIG,
            stream_mode= 'messages'
        )
        )
    
    st.session_state['message_history'].append({'role':'assistant','content':response})



print(st.session_state)