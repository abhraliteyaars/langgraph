from langchain_community.document_loaders import CSVLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import RunnableLambda, RunnableParallel, RunnablePassthrough
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from dotenv import load_dotenv
from langchain_core.output_parsers import StrOutputParser

load_dotenv()



loader = CSVLoader(file_path="imdb.csv", encoding="utf-8")

documents = loader.load()

splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,
    chunk_overlap=200,
)

chunks = splitter.split_documents(documents)

vector_store = Chroma.from_documents(
    documents=chunks,
    embedding=OpenAIEmbeddings(),
    collection_name="imdb-collection",
)

retriever = vector_store.as_retriever(
    search_type="mmr",
    search_kwargs={"k": 3, "lambda_mult": 0.75}
)

# retrieved_docs = retriever.invoke(query)

#udf to convert the docs into a context
def convert_docs_to_context(docs):
    return "\n".join([doc.page_content for doc in docs])

prompt_template = PromptTemplate(
    input_variables=["context", "query"],
    template="You are a movie recommendation guru, answer the query: {query} based on the \n\nContext: {context}. If you cannot find relevant information, say 'I don't know'. Recommend as many movies as you can"
)

# template = prompt_template.invoke(
#     {
#         "context": "\n".join([doc.page_content for doc in retrieved_docs]),
#         "query": query
#     }
# )

model = ChatOpenAI(model="gpt-4o-mini")

# result = model.invoke(template)

parser = StrOutputParser()

parallel_chain = RunnableParallel({
    "context": retriever | RunnableLambda(convert_docs_to_context),
    "query": RunnablePassthrough()})

serial_chain = parallel_chain | prompt_template | model | parser

query = "Recommend a  good movie to watch with my son"

result = serial_chain.invoke(query)
print(result)